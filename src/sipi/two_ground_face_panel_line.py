# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Strict saved face currents, matched dielectric fields and network results.

``sipi.two-ground-face-panel-transmission-line/2`` is version 1 with one more
field, ``ground_bands``: a list (inner to outer, at most 16) of
``{"half_width_m": w, "bottom": <surface metal>, "top": <surface metal>}``.
Band k covers both grounded planes where the distance from the signals' centre
(midpoint of their leftmost and rightmost x) is above the previous half width
(0 for the first) and at most w, on both sides; the bottom part takes
``bottom`` and the top part ``top``. Beyond the last half width the planes keep
``reference.bottom`` and ``reference.top``. The engine
(``solve_two_ground_rectangle_ground_bands``) splits both planes at those x
positions and returns the edges result of the unsplit solve bit for bit. The
field is required in version 2; an empty list is version 1 exactly. A band
edge outside the box is refused at normalization. Version 1 never reads it.
"""
from dataclasses import dataclass
import json

from ._two_ground_mesh_reuse import _reuse_mesh
from .document import CrossSectionDocument, _keys
from .dielectric import (dielectric_from_dict, dielectric_to_dict,
    _material_samples, _dispersive_from_mesh)
from .face_conductor import GroundBandMetals, _band_breaks, _face_samples
from .fem_shape_line import _mesh_record
from .line_model import _surface_metal
from .network import _frequencies, _scalar, rlgc_network
from .shape_face_panel_line import _metals
from .two_ground_face_conductor import (TwoGroundFaceCurrentFactors, _arguments,
    two_ground_conductor_loss_by_face)
from .two_ground_panel_line import (TwoGroundPanelTransmissionLineDocument,
    TwoGroundPanelTransmissionLineResult, TwoGroundPanelLineError,
    two_ground_current_record)

__all__ = ['TwoGroundFacePanelTransmissionLineDocument',
    'TwoGroundFacePanelTransmissionLineResult', 'TwoGroundFacePanelLineError',
    'two_ground_face_current_record']
_SCHEMA = 'sipi.two-ground-face-panel-transmission-line/1'
_BANDED_SCHEMA = 'sipi.two-ground-face-panel-transmission-line/2'
_FIELDS = ('schema', 'cross_section', 'frequency_hz', 'materials', 'conductors',
           'reference', 'ground_thickness_m', 'length_m', 'reference_ohms', 'panel')


def two_ground_bands(value):
    """Parsed two-plane ground bands: (half widths, bottom metals, top metals, normalized records)."""
    if not isinstance(value, list) or len(value) > 16:
        raise ValueError('ground_bands must be a list of at most 16 bands, inner to outer')
    widths, bottom, top, records = [], [], [], []
    for band in value:
        _keys(band, ('half_width_m', 'bottom', 'top'), where='ground band')
        widths.append(_scalar('ground band half_width_m', band['half_width_m']))
        lower, lower_record = _surface_metal(band['bottom'], 'sipi.transmission-line/7')
        upper, upper_record = _surface_metal(band['top'], 'sipi.transmission-line/7')
        bottom.append(lower)
        top.append(upper)
        records.append(dict(half_width_m=widths[-1], bottom=lower_record, top=upper_record))
    if any(b <= a for a, b in zip(widths, widths[1:])):
        raise ValueError('ground band half widths must increase strictly from the inner band outward')
    return tuple(widths), tuple(bottom), tuple(top), records


def _banded(data, section, reference):
    """The reference with the document's ground bands (version 2), checked inside the box."""
    if data['schema'] not in BANDED_SCHEMAS:
        return reference, None
    widths, bottom, top, records = two_ground_bands(data['ground_bands'])
    if not widths:
        return reference, records
    _band_breaks(section, widths)
    return GroundBandMetals(reference, widths, bottom, top), records


#: versions with the ground_bands field, by the class that reads them
BANDED_SCHEMAS = (_BANDED_SCHEMA, 'sipi.two-ground-corner-face-panel-transmission-line/2')


def two_ground_face_current_record(factors, settings):
    """Detached SI face records with the original whole-current evidence."""
    return dict(kind='two-ground-rectangle-face-panels', settings=dict(settings),
        names=list(factors.names), labels=list(factors.labels),
        vacuum_capacitance_f_per_m=factors.C0.tolist(),
        surface_current_factors_per_m=factors.parts.tolist(),
        current_integrals=factors.current_integrals.tolist(),
        whole_current=two_ground_current_record(factors.base, settings))


class TwoGroundFacePanelLineError(TwoGroundPanelLineError):
    """Retain exact input, completed face work and actual dielectric mesh."""
    def __init__(self, cause, *, stage, input_json, factors, settings, mesh_observation):
        ValueError.__init__(self, str(cause))
        self.stage = stage
        self.cause_type = type(cause).__name__
        self.input_json = input_json
        self.current_factors = factors
        self._record = json.dumps(dict(type=type(self).__name__, message=str(self),
            stage=stage, cause_type=self.cause_type, input=json.loads(input_json),
            current_solver=None if factors is None else two_ground_face_current_record(factors, settings),
            dielectric_mesh=mesh_observation), allow_nan=False)


@dataclass(frozen=True)
class TwoGroundFacePanelTransmissionLineResult(TwoGroundPanelTransmissionLineResult):
    """Same-geometry RLGC with immutable face controls and mesh identity."""
    current_factors: TwoGroundFaceCurrentFactors

    def __post_init__(self):
        if not isinstance(self.current_factors, TwoGroundFaceCurrentFactors):
            raise TypeError('current_factors must retain two-ground face currents')
        super().__post_init__()

    def current_record(self):
        return two_ground_face_current_record(self.current_factors, self.panel_settings)


class TwoGroundFacePanelTransmissionLineDocument(TwoGroundPanelTransmissionLineDocument):
    """Explicit SI input for separate trace-face and two-foil surface laws.

    The separate versioned schema never reinterprets a whole-surface document.
    Normalization performs local material, geometry and resource admission
    without a field solve or an optional shared-capability import.
    ``schema='sipi.two-ground-face-panel-transmission-line/2'`` also takes
    ``ground_bands`` (required in that version; module docstring).
    """
    def __init__(self, cross_section, frequency, *, materials, conductors, reference,
            ground_thickness, length, z_ref=50., panels_per_edge=32,
            ground_modes=128, interpolation_degree=12, schema=_SCHEMA, ground_bands=None):
        if not isinstance(cross_section, CrossSectionDocument):
            raise TypeError('cross_section must be a CrossSectionDocument')
        if not isinstance(materials, dict):
            raise ValueError('materials must be an object')
        data = dict(schema=schema, cross_section=cross_section.to_dict(),
            frequency_hz=_frequencies(frequency).tolist(),
            materials={name:dielectric_to_dict(value) for name,value in materials.items()},
            conductors=conductors, reference=reference, ground_thickness_m=ground_thickness,
            length_m=length, reference_ohms=z_ref, panel=dict(panels_per_edge=panels_per_edge,
                ground_modes=ground_modes, interpolation_degree=interpolation_degree))
        if ground_bands is not None:
            data['ground_bands'] = ground_bands
        self._data = self._validate(data)

    @staticmethod
    def _validate(data):
        if not isinstance(data, dict) or data.get('schema') not in (_SCHEMA, _BANDED_SCHEMA):
            raise ValueError('unsupported two-ground-face-panel-transmission-line schema')
        _keys(data, _FIELDS+(('ground_bands',) if data['schema'] == _BANDED_SCHEMA else ()),
              where='two-ground face panel line')
        cross = CrossSectionDocument.from_dict(data['cross_section'])
        section = cross.section
        if not isinstance(data['materials'], dict):
            raise ValueError('materials must be an object')
        materials = {name:dielectric_from_dict(value) for name,value in data['materials'].items()}
        f, _ = _material_samples(section, data['frequency_hz'], materials)
        conductors, reference, records, ref_record = _metals(data)
        thickness = _scalar('ground_thickness_m', data['ground_thickness_m'])
        _keys(data['panel'], ('panels_per_edge', 'ground_modes', 'interpolation_degree'),
              where='panel controls')
        checked, count, modes, degree, _ = _arguments(section, **data['panel'])
        reference, band_records = _banded(data, checked, reference)
        _face_samples(section, f, conductors, reference, thickness)
        if 'ground' in (t.name for t in section.traces):
            raise ValueError("'ground' is reserved by the shared capacitance API")
        out = dict(schema=data['schema'], cross_section=cross.to_dict(), frequency_hz=f.tolist(),
            materials={name:dielectric_to_dict(value) for name,value in materials.items()},
            conductors=records, reference=ref_record, ground_thickness_m=thickness,
            length_m=_scalar('length_m', data['length_m'], zero=True),
            reference_ohms=_scalar('reference_ohms', data['reference_ohms']),
            panel=dict(panels_per_edge=count, ground_modes=modes, interpolation_degree=degree))
        if band_records is not None:
            out['ground_bands'] = band_records
        return out

    def analyze(self):
        data = self.to_dict()
        cross = self.cross_section
        section, options = cross.section, self.current_options
        factors, mesh_observation, stage = None, None, 'material-admission'
        try:
            materials = {name:dielectric_from_dict(value) for name,value in data['materials'].items()}
            f, samples = _material_samples(section, data['frequency_hz'], materials)
            stage = 'conductor-admission'
            conductors, reference, _, _ = _metals(data)
            checked = _arguments(section, **options)[0]
            reference, _ = _banded(data, checked, reference)
            _face_samples(section, f, conductors, reference, data['ground_thickness_m'])
            stage = 'current'
            loss = two_ground_conductor_loss_by_face(section, f, conductors=conductors,
                reference=reference, ground_thickness=data['ground_thickness_m'], **options)
            factors = loss.factors
            stage = 'mesh'
            meshed = _reuse_mesh(cross, section)
            mesh_observation = _mesh_record(meshed)
            if tuple(meshed.signals) != factors.names:
                raise ValueError('dielectric mesh changed two-ground face signal order')
            stage = 'dielectric'
            dielectric = _dispersive_from_mesh(meshed, f, samples, c0=factors.C0)
            stage = 'network'
            network = rlgc_network(f, R=loss.R, L=dielectric.L+loss.L_internal,
                G=dielectric.G, C=dielectric.C, length=data['length_m'],
                z_ref=data['reference_ohms'], names=dielectric.names)
            return TwoGroundFacePanelTransmissionLineResult(dielectric, loss, network,
                self.dumps(), cross.mesh_options, factors, options,
                json.dumps(mesh_observation, sort_keys=True))
        except Exception as exc:
            raise TwoGroundFacePanelLineError(exc, stage=stage, input_json=self.dumps(),
                factors=factors, settings=options, mesh_observation=mesh_observation) from exc
