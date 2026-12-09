# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Saved bottom-ground (microstrip) lines with per-face metals on corner-power panels.

``sipi.grounded-corner-face-panel-transmission-line/1`` is
``sipi.grounded-face-panel-transmission-line/1`` with the conductor currents
of ``galerkin.panel_electrostatics.solve_grounded_corner_rectangle_edges``:
corner-power densities at both ends of every edge and, by default, the
two-level extrapolation 2*value(2n) - value(n). Inputs, metals, the dielectric
path (C and G from the saved volume mesh and the panel vacuum C0) and the
saved result fields are those of the constant-panel document; the separate
schema never reinterprets a saved constant-panel input.

``sipi.grounded-corner-face-panel-transmission-line/2`` has the same fields and
asks the engine for its three-level extrapolation
(value(n/2) - 18*value(n) + 32*value(2n)) / 15 instead (``extrapolation_stages=3``;
with extrapolation, panels_per_edge is a multiple of 4 in 32..256). Its current
record's settings add ``extrapolation_stages``. Version 1 keeps two levels.

``sipi.grounded-corner-face-panel-transmission-line/3`` is version 2 with one
more field, ``ground_bands``: a list (inner to outer, at most 16) of
``{"half_width_m": w, "metal": <surface metal>}``. Band k covers the bottom
plane where the distance from the signals' centre (midpoint of their leftmost
and rightmost x) is above the previous half width (0 for the first) and at most
w, on both sides, and takes that metal; beyond the last half width the bottom
keeps ``reference.bottom``. The engine splits its own bottom-current series at
those x positions (``solve_grounded_corner_rectangle_ground_bands``); the
conductor and dielectric results of version 2 are otherwise unchanged, and with
every band metal equal to the bottom metal R and L agree with version 2 to
rounding. An empty list is version 2 with an empty split. A band edge outside
the box is refused at normalization. Versions 1 and 2 never read the field.
"""
from dataclasses import dataclass

from .dielectric import dielectric_from_dict, dielectric_to_dict, _material_samples, _dispersive_from_mesh
from .document import CrossSectionDocument, _keys
from .face_conductor import GroundBandMetals, _face_samples
from .grounded_corner_conductor import (_CONTROLS, _options, _stages, ground_breaks,
                                        grounded_corner_conductor_loss_by_face)
from .grounded_face_conductor import _expand
from .line_model import _surface_metal
from .grounded_face_panel_line import (GroundedFacePanelTransmissionLineDocument,
                                       GroundedFacePanelTransmissionLineResult, grounded_face_current_record)
from .network import _frequencies, _scalar, rlgc_network
from .panel_line import PanelCurrentError
from .shape_face_panel_line import _metals

__all__ = ['GroundedCornerFacePanelTransmissionLineDocument', 'GroundedCornerFacePanelTransmissionLineResult',
           'grounded_corner_face_current_record']
_SCHEMA = 'sipi.grounded-corner-face-panel-transmission-line/1'
# Each version and the engine's extrapolation level count it asks for.
_STAGES = {_SCHEMA: 2, 'sipi.grounded-corner-face-panel-transmission-line/2': 3,
           'sipi.grounded-corner-face-panel-transmission-line/3': 3}
_FIELDS = ('schema', 'cross_section', 'frequency_hz', 'materials', 'conductors', 'reference',
           'ground_thickness_m', 'length_m', 'reference_ohms', 'panel')
# Versions with the ground_bands field.
_BANDED = ('sipi.grounded-corner-face-panel-transmission-line/3',)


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


def grounded_corner_face_current_record(factors, settings):
    """The constant-panel face record with the corner kinds and the corner settings."""
    record = grounded_face_current_record(factors, settings)
    record['kind'] = 'grounded-corner-power-face-panels'
    record['whole_current']['kind'] = 'grounded-corner-power-panels'
    return record


@dataclass(frozen=True)
class GroundedCornerFacePanelTransmissionLineResult(GroundedFacePanelTransmissionLineResult):
    """Matched RLGC with the corner-power face currents and the whole currents they split."""

    def current_record(self):
        return grounded_corner_face_current_record(self.current_factors, self.panel_settings)


class GroundedCornerFacePanelTransmissionLineDocument(GroundedFacePanelTransmissionLineDocument):
    """Explicit SI input: bottom ground, open top and sides, per-face surface laws, corner panels.

    The fields are those of ``sipi.grounded-face-panel-transmission-line/1``;
    ``panel`` holds panels_per_edge (even, 16..256 with extrapolation, 16..512
    without), ground_modes (even, 64..4096), interpolation_degree (24) and
    extrapolate (default true). The finest level must stay within 4096
    panels, checked at normalization without a field solve. Traces closer to
    the side walls or the top than their own extent are resolved by the
    engine's wall-scaled boxes; a cluster needing more than 256 of them is
    refused in analyze(). A current-stage refusal raises
    ``PanelCurrentError``; there is no fallback.

    ``schema='sipi.grounded-corner-face-panel-transmission-line/2'`` asks for
    three extrapolation levels; with extrapolation its panels_per_edge must be a
    multiple of 4 in 32..256, checked at normalization.
    """
    def __init__(self, cross_section, frequency, *, materials, conductors, reference,
                 ground_thickness, length, z_ref=50., panels_per_edge=64, ground_modes=512,
                 interpolation_degree=24, extrapolate=True, schema=_SCHEMA, ground_bands=None):
        if not isinstance(cross_section, CrossSectionDocument):
            raise TypeError('cross_section must be a CrossSectionDocument')
        if not isinstance(materials, dict):
            raise ValueError('materials must be an object')
        data = dict(schema=schema, cross_section=cross_section.to_dict(),
            frequency_hz=_frequencies(frequency).tolist(),
            materials={name: dielectric_to_dict(value) for name, value in materials.items()},
            conductors=conductors, reference=reference, ground_thickness_m=ground_thickness,
            length_m=length, reference_ohms=z_ref, panel=dict(panels_per_edge=panels_per_edge,
                ground_modes=ground_modes, interpolation_degree=interpolation_degree,
                extrapolate=extrapolate))
        if ground_bands is not None:
            data['ground_bands'] = ground_bands
        self._data = self._validate(data)

    @staticmethod
    def _validate(data):
        if not isinstance(data, dict) or data.get('schema') not in _STAGES:
            raise ValueError('unsupported grounded-corner-face-panel-transmission-line schema')
        is_banded = data['schema'] in _BANDED
        _keys(data, _FIELDS+(('ground_bands',) if is_banded else ()), where='bottom-ground corner face panel line')
        cross = CrossSectionDocument.from_dict(data['cross_section'])
        section = cross.section
        if (section.bottom, section.top, section.sides) != ('ground', 'open', 'open'):
            raise ValueError('bottom-ground corner face panel line requires bottom ground and open top/sides')
        if not isinstance(data['materials'], dict):
            raise ValueError('materials must be an object')
        materials = {name: dielectric_from_dict(value) for name, value in data['materials'].items()}
        f, _ = _material_samples(section, data['frequency_hz'], materials)
        conductors, reference, records, ref_record = _metals(data)
        thickness = _scalar('ground_thickness_m', data['ground_thickness_m'])
        if not isinstance(data['panel'], dict):
            raise ValueError('panel controls must be an object')
        _keys(data['panel'], _CONTROLS, where='panel controls')
        checked, _, panel = _options(section, **data['panel'])
        _stages(_STAGES[data['schema']], panel['extrapolate'], panel['panels_per_edge'])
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

    def analyze(self):
        data = self.to_dict()
        doc = self.cross_section
        section = doc.section
        materials = {name: dielectric_from_dict(value) for name, value in data['materials'].items()}
        f, samples = _material_samples(section, data['frequency_hz'], materials)
        conductors, reference, _, _ = _metals(data)
        if data['schema'] in _BANDED:
            widths, band_metals, _ = ground_bands(data['ground_bands'])
            reference = banded(reference, widths, band_metals)
        stages = _STAGES[data['schema']]
        try:
            loss = grounded_corner_conductor_loss_by_face(section, f, conductors=conductors, reference=reference,
                ground_thickness=data['ground_thickness_m'], **data['panel'], extrapolation_stages=stages)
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
        settings = data['panel'] if stages == 2 else dict(data['panel'], extrapolation_stages=stages)
        return GroundedCornerFacePanelTransmissionLineResult(dielectric, loss, network, self.dumps(),
                                                             doc.mesh_options, factors, settings)
