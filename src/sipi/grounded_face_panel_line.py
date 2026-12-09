# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Saved bottom-ground (microstrip) lines with per-face metals on one panel solve.

``sipi.grounded-face-panel-transmission-line/1`` is the bottom-ground
counterpart of ``sipi.two-ground-face-panel-transmission-line/1``: a bottom
ground with open top and sides, finite rectangular or tapered traces, four
explicit surface laws per signal (bottom, top, left, right), one law for the
bottom plane and a whole or per-face law for each ground trace. The conductor
currents come from one bottom-ground panel solve split over the straight
faces; C and G come from the same saved volume mesh and vacuum C0 as
``sipi.panel-transmission-line``.

``sipi.grounded-face-panel-transmission-line/2`` is version 1 with one more
field, ``ground_bands``: a list (inner to outer, at most 16) of
``{"half_width_m": w, "metal": <surface metal>}``, with the meaning of the same
field of ``sipi.grounded-corner-face-panel-transmission-line/3``. Band k covers
the bottom plane where the distance from the signals' centre (midpoint of their
leftmost and rightmost x) is above the previous half width (0 for the first)
and at most w, on both sides, and takes that metal; beyond the last half width
the bottom keeps ``reference.bottom``. The engine integrates its own constant-
panel bottom-current series over those x bands
(``solve_grounded_rectangle_ground_bands``, edges result bit for bit the
unsplit solve's); everything else is version 1. An empty list is version 1
with an empty split. A band edge outside the box is refused at normalization.
Version 1 never reads the field.
"""
from collections.abc import Mapping
from dataclasses import dataclass
import json

from ._validation import _json_loads
from .dielectric import dielectric_from_dict, dielectric_to_dict, _material_samples, _dispersive_from_mesh
from .document import CrossSectionDocument, _keys, _unique_object
from .face_conductor import GroundBandMetals, _face_samples
from .grounded_face_conductor import (GroundedFaceCurrentFactors, _expand, _section, ground_breaks,
                                      grounded_conductor_loss_by_face)
from .line_model import _surface_metal
from .network import _frequencies, _scalar, rlgc_network
from .panel_line import PanelCurrentError, PanelTransmissionLineResult, _panel_options
from .shape_face_panel_line import _metals

__all__ = ['GroundedFacePanelTransmissionLineDocument', 'GroundedFacePanelTransmissionLineResult',
           'grounded_face_current_record']
_SCHEMA = 'sipi.grounded-face-panel-transmission-line/1'
_BANDED_SCHEMA = 'sipi.grounded-face-panel-transmission-line/2'
_FIELDS = ('schema', 'cross_section', 'frequency_hz', 'materials', 'conductors', 'reference',
           'ground_thickness_m', 'length_m', 'reference_ohms', 'panel')


def ground_bands(value):
    """Parsed ground bands: (half widths, metals, normalized records); refusals name the field."""
    if not isinstance(value, list) or len(value) > 16:
        raise ValueError('ground_bands must be a list of at most 16 bands, inner to outer')
    widths, metals, records = [], [], []
    for band in value:
        _keys(band, ('half_width_m', 'metal'), where='ground band')
        widths.append(_scalar('ground band half_width_m', band['half_width_m']))
        metal, record = _surface_metal(band['metal'], 'sipi.transmission-line/7')
        metals.append(metal)
        records.append(dict(half_width_m=widths[-1], metal=record))
    if any(b <= a for a, b in zip(widths, widths[1:])):
        raise ValueError('ground band half widths must increase strictly from the inner band outward')
    return tuple(widths), tuple(metals), records


def banded(reference, widths, metals):
    """The reference metals with the ground bands, or unchanged without bands."""
    return GroundBandMetals(reference, widths, metals) if widths else reference


def grounded_whole_current_record(factors, settings):
    """The record ``execute_saved`` writes for the whole-conductor panel line."""
    return dict(kind='grounded-rectangle-panels', settings=dict(settings),
                ground_trace_names=list(factors.ground_trace_names),
                vacuum_capacitance_f_per_m=factors.C0.tolist(),
                surface_current_factors_per_m=factors.parts.tolist(),
                current_integrals=factors.current_integrals.tolist(),
                diagnostics=dict(factors.diagnostics))


def grounded_face_current_record(factors, settings):
    """Detached SI face records with the whole-conductor record of the same solve."""
    return dict(kind='grounded-rectangle-face-panels', settings=dict(settings),
                names=list(factors.names), labels=list(factors.labels),
                vacuum_capacitance_f_per_m=factors.C0.tolist(),
                surface_current_factors_per_m=factors.parts.tolist(),
                current_integrals=factors.current_integrals.tolist(),
                edge_partition_error=factors.edge_partition_error,
                whole_current=grounded_whole_current_record(factors.base, settings))


@dataclass(frozen=True)
class GroundedFacePanelTransmissionLineResult(PanelTransmissionLineResult):
    """Matched RLGC with the face currents and the whole-conductor currents they split."""
    current_factors: GroundedFaceCurrentFactors
    panel_settings: Mapping

    def __post_init__(self):
        if not isinstance(self.current_factors, GroundedFaceCurrentFactors):
            raise TypeError('current_factors must retain bottom-ground face currents')
        super().__post_init__()

    def current_record(self):
        return grounded_face_current_record(self.current_factors, self.panel_settings)


class GroundedFacePanelTransmissionLineDocument:
    """Explicit SI input: bottom ground, open top and sides, per-face surface laws.

    ``conductors`` maps every signal to its bottom/top/left/right metals.
    ``reference`` is ``kind='surfaces'`` with a bottom metal, ``top`` and
    ``sides`` null, and ``conductors`` mapping exactly the ground traces to a
    whole metal (applied to all four faces) or four face metals. ``panel`` holds
    panels_per_edge, ground_modes and interpolation_degree with the limits of
    ``sipi.panel-transmission-line``. Normalization performs local material,
    geometry and resource admission without a field solve. A current-stage
    refusal raises ``PanelCurrentError``; there is no fallback.

    ``schema='sipi.grounded-face-panel-transmission-line/2'`` also takes
    ``ground_bands`` (required in that version; an empty list splits nothing)
    and splits the bottom plane into those metal bands.
    """
    def __init__(self, cross_section, frequency, *, materials, conductors, reference,
                 ground_thickness, length, z_ref=50., panels_per_edge=64, ground_modes=512,
                 interpolation_degree=14, schema=_SCHEMA, ground_bands=None):
        if not isinstance(cross_section, CrossSectionDocument):
            raise TypeError('cross_section must be a CrossSectionDocument')
        if not isinstance(materials, dict):
            raise ValueError('materials must be an object')
        data = dict(schema=schema, cross_section=cross_section.to_dict(),
            frequency_hz=_frequencies(frequency).tolist(),
            materials={name: dielectric_to_dict(value) for name, value in materials.items()},
            conductors=conductors, reference=reference, ground_thickness_m=ground_thickness,
            length_m=length, reference_ohms=z_ref, panel=dict(panels_per_edge=panels_per_edge,
                ground_modes=ground_modes, interpolation_degree=interpolation_degree))
        if ground_bands is not None:
            data['ground_bands'] = ground_bands
        self._data = self._validate(data)

    @staticmethod
    def _validate(data):
        if not isinstance(data, dict) or data.get('schema') not in (_SCHEMA, _BANDED_SCHEMA):
            raise ValueError('unsupported grounded-face-panel-transmission-line schema')
        is_banded = data['schema'] == _BANDED_SCHEMA
        _keys(data, _FIELDS+(('ground_bands',) if is_banded else ()), where='bottom-ground face panel line')
        cross = CrossSectionDocument.from_dict(data['cross_section'])
        section = cross.section
        if (section.bottom, section.top, section.sides) != ('ground', 'open', 'open'):
            raise ValueError('bottom-ground face panel line requires bottom ground and open top/sides')
        checked = _section(section)
        if not isinstance(data['materials'], dict):
            raise ValueError('materials must be an object')
        materials = {name: dielectric_from_dict(value) for name, value in data['materials'].items()}
        f, _ = _material_samples(section, data['frequency_hz'], materials)
        conductors, reference, records, ref_record = _metals(data)
        thickness = _scalar('ground_thickness_m', data['ground_thickness_m'])
        if not isinstance(data['panel'], dict):
            raise ValueError('panel controls must be an object')
        panel = _panel_options(checked, data['panel'])
        widths, band_metals, band_records = ground_bands(data['ground_bands']) if is_banded else ((), (), None)
        if widths:
            ground_breaks(checked, widths)
        _face_samples(checked, f, conductors, _expand(banded(reference, widths, band_metals)), thickness)
        out = dict(schema=data['schema'], cross_section=cross.to_dict(), frequency_hz=f.tolist(),
            materials={name: dielectric_to_dict(value) for name, value in materials.items()},
            conductors=records, reference=ref_record, ground_thickness_m=thickness,
            length_m=_scalar('length_m', data['length_m'], zero=True),
            reference_ohms=_scalar('reference_ohms', data['reference_ohms']), panel=panel)
        if is_banded:
            out['ground_bands'] = band_records
        return out

    @classmethod
    def from_dict(cls, data):
        out = cls.__new__(cls)
        out._data = cls._validate(data)
        return out

    @classmethod
    def loads(cls, text):
        def reject(value):
            raise ValueError('nonfinite JSON number: ' + value)
        return cls.from_dict(_json_loads(text, object_pairs_hook=_unique_object, parse_constant=reject))

    def dumps(self):
        return json.dumps(self._data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)

    def to_dict(self):
        return json.loads(self.dumps())

    @property
    def cross_section(self):
        return CrossSectionDocument.from_dict(self.to_dict()['cross_section'])

    @property
    def panel_options(self):
        return dict(self._data['panel'])

    def analyze(self):
        data = self.to_dict()
        doc = self.cross_section
        section = doc.section
        materials = {name: dielectric_from_dict(value) for name, value in data['materials'].items()}
        f, samples = _material_samples(section, data['frequency_hz'], materials)
        conductors, reference, _, _ = _metals(data)
        if data['schema'] == _BANDED_SCHEMA:
            widths, band_metals, _ = ground_bands(data['ground_bands'])
            reference = banded(reference, widths, band_metals)
        try:
            loss = grounded_conductor_loss_by_face(section, f, conductors=conductors, reference=reference,
                ground_thickness=data['ground_thickness_m'], **data['panel'])
        except ValueError as exc:
            raise PanelCurrentError(exc, input_json=self.dumps(), method='panel',
                                    ground_modes=data['panel']['ground_modes']) from exc
        factors = loss.factors
        meshed = section.mesh(**doc.mesh_options)
        if tuple(meshed.signals) != factors.names:
            raise ValueError('dielectric mesh changed panel signal order')
        dielectric = _dispersive_from_mesh(meshed, f, samples, c0=factors.C0)
        network = rlgc_network(f, R=loss.R, L=dielectric.L+loss.L_internal, G=dielectric.G, C=dielectric.C,
                               length=data['length_m'], z_ref=data['reference_ohms'], names=dielectric.names)
        return GroundedFacePanelTransmissionLineResult(dielectric, loss, network, self.dumps(),
                                                       doc.mesh_options, factors, data['panel'])

