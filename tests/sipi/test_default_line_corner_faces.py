# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""transmission-line/12: corner-power face panels by default under a bottom ground.

Version 12 delegates to sipi.method-transmission-line/5. Under a bottom ground
with open top and sides a surface-faces conductor with the panel method runs
sipi.grounded-corner-face-panel-transmission-line/1 (corner-power densities,
2*value(128) - value(64)) instead of the first-order constant panels of
version 11; every other input runs what version 11 runs. The corner face
values are compared with the volume method in
test_crosscheck_skfem_microstrip_faces.py's corner cases and with the
constant panels here only as a loose consistency check.
"""
import json

import numpy as np
import pytest

from sipi import CrossSectionDocument
from sipi.default_line import (DefaultPanelTransmissionLineDocument as Line, DEFAULT_CORNER_FACE_CONTROLS,
                               DEFAULT_PANEL_CONTROLS, default_corner_face_controls, default_panel_controls)
from sipi.execution import execute_saved, normalize_saved, saved_schemas
from sipi.method_line import MethodTransmissionLineDocument as Method
from sipi.templates import coupled_microstrip, grounded_coplanar, microstrip, stripline

TWELVE = 'sipi.transmission-line/12'
ELEVEN = 'sipi.transmission-line/11'
F = (1e9, 1e10)
FACES = ('bottom', 'top', 'left', 'right')
SMOOTH = dict(kind='smooth')
ROUGH = dict(kind='hammerstad', rms_m=1e-6)
HURAY = dict(kind='cannonball-huray', rz_10point_m=5e-6)
BOX = dict(box_width=2e-3, air_height=1e-3)  # the open box of the version 11 tests
MICRO = dict(single=lambda: microstrip(width=.3e-3, substrate_height=.2e-3, eps_r=4, thickness=35e-6, **BOX),
             pair=lambda: coupled_microstrip(width=.3e-3, gap=.2e-3, substrate_height=.2e-3, eps_r=4,
                                             thickness=35e-6, **BOX))
MESH = dict(edge_size=5e-6, far_size=.1e-3, grade=.1)
_RESULTS = {}


def metal(roughness=SMOOTH):
    return dict(conductivity=58e6, relative_permeability=1., roughness=roughness)


def names(kind):
    return [t.name for t in MICRO[kind]().traces if not t.ground]


def faces(kind, reference=None, **rough):
    return dict(kind='surface-faces', ground_thickness=35e-6, reference=metal() if reference is None else reference,
                conductors={name: {face: metal(rough.get(face, SMOOTH)) for face in FACES} for name in names(kind)})


def whole(kind, roughness=SMOOTH):
    return dict(kind='surface-boundaries', ground_thickness=35e-6, reference=metal(roughness),
                conductors={name: metal(roughness) for name in names(kind)})


def line(kind, conductor, schema=TWELVE, section=None, **extra):
    cross = CrossSectionDocument(MICRO[kind]() if section is None else section, mesh=MESH)
    return Line.from_dict(dict(schema=schema, cross_section=cross.to_dict(), frequency_hz=list(F), materials={},
                               conductor=conductor, length_m=.02, reference_ohms=50., **extra))


def analyzed(kind, schema):
    key = (kind, schema)
    if key not in _RESULTS:
        _RESULTS[key] = execute_saved(line(kind, faces(kind, top=HURAY), schema).dumps())
    return _RESULTS[key]


@pytest.mark.parametrize('kind', ['single', 'pair'])
def test_version_12_defaults_microstrip_face_metals_to_corner_face_panels(kind):
    assert {TWELVE, 'sipi.method-transmission-line/5',
            'sipi.grounded-corner-face-panel-transmission-line/1'} <= set(saved_schemas())
    doc = line(kind, faces(kind, top=ROUGH))
    data = doc.to_dict()
    controls = default_corner_face_controls(MICRO[kind]())
    assert controls == dict(DEFAULT_CORNER_FACE_CONTROLS,
                            ground_modes=default_panel_controls(MICRO[kind]())['ground_modes'])
    assert data['current_method'] == 'panel' and data['panel'] == controls
    assert controls == dict(panels_per_edge=64, ground_modes=512, interpolation_degree=24, extrapolate=True)
    text = doc.dumps()
    assert Line.loads(text).dumps() == text and normalize_saved(text) == text
    assert line(kind, faces(kind, top=ROUGH), current_method='panel', panel=controls).dumps() == text
    method = doc.method_document().to_dict()
    assert method['schema'] == 'sipi.method-transmission-line/5'
    equivalent = doc.equivalent_document().to_dict()
    assert equivalent['schema'] == 'sipi.grounded-corner-face-panel-transmission-line/1'
    assert equivalent['panel'] == controls and equivalent['conductors'] == data['conductor']['conductors']
    assert equivalent['reference'] == dict(kind='surfaces', bottom=metal(), top=None, sides=None, conductors={})
    assert Method.from_dict(method).equivalent_document().dumps() == doc.equivalent_document().dumps()
    # Version 11 and method-line/4 keep the constant panels for the same input.
    eleven = line(kind, faces(kind, top=ROUGH), ELEVEN)
    assert eleven.to_dict()['panel'] == default_panel_controls(MICRO[kind]())
    assert eleven.equivalent_document().to_dict()['schema'] == 'sipi.grounded-face-panel-transmission-line/1'
    assert Method.from_dict(dict(method, schema='sipi.method-transmission-line/4',
                                 panel=eleven.to_dict()['panel'])).equivalent_document().dumps() \
        == eleven.equivalent_document().dumps()


def test_version_12_runs_everything_else_exactly_as_version_11():
    strip = stripline(width=.2e-3, plane_spacing=.5e-3, eps_r=4, thickness=17.5e-6)
    strip_faces = dict(kind='surface-faces', ground_thickness=35e-6, reference=metal(),
                       conductors={'signal': {face: metal(ROUGH if face == 'top' else SMOOTH) for face in FACES}})
    cases = [('single', whole('single', ROUGH), None, {}), ('pair', whole('pair', HURAY), None, {}),
             ('single', faces('single', top=ROUGH), None, dict(current_method='volume-p1')),
             ('single', strip_faces, strip, {}),
             ('single', dict(whole('single', ROUGH), conductors={'signal': metal(ROUGH)}), strip, {})]
    for kind, conductor, section, extra in cases:
        eleven = line(kind, conductor, ELEVEN, section, **extra)
        twelve = line(kind, conductor, TWELVE, section, **extra)
        assert twelve.equivalent_document().dumps() == eleven.equivalent_document().dumps()
        assert {k: v for k, v in twelve.to_dict().items() if k != 'schema'} == \
            {k: v for k, v in eleven.to_dict().items() if k != 'schema'}
        assert twelve.method_document().to_dict()['schema'] == 'sipi.method-transmission-line/5'


def test_corner_refusals_are_reported_without_constant_panel_fallback():
    conductor = faces('single', top=ROUGH)
    # The constant-panel controls of version 11 are not corner controls.
    with pytest.raises(ValueError, match='panel controls has missing or unknown fields'):
        line('single', conductor, current_method='panel', panel=default_panel_controls(MICRO['single']()))
    with pytest.raises(ValueError, match='interpolation_degree'):
        line('single', conductor, panel=dict(DEFAULT_CORNER_FACE_CONTROLS, ground_modes=512,
                                             interpolation_degree=14))
    # Three traces at 256 extrapolated subdivisions exceed the shared 4096-panel budget.
    three = grounded_coplanar(width=.3e-3, gap=.2e-3, ground_width=.3e-3, substrate_height=.2e-3, eps_r=4,
                              thickness=35e-6, box_width=4e-3, air_height=2e-3)
    grounds = {t.name: metal() for t in three.traces if t.ground}
    conductor = faces('single', reference=dict(kind='surfaces', bottom=metal(), top=None, sides=None,
                                               conductors=grounds))
    with pytest.raises(ValueError, match='corner panel count exceeds the shared limit of 4096'):
        line('single', conductor, section=three, panel=dict(DEFAULT_CORNER_FACE_CONTROLS, panels_per_edge=256,
                                                            ground_modes=512))
    # The default runs that section on corner panels; it is never rewritten to constant panels.
    doc = line('single', conductor, section=three)
    assert doc.equivalent_document().to_dict()['schema'] == 'sipi.grounded-corner-face-panel-transmission-line/1'


@pytest.mark.parametrize('kind', ['single', 'pair'])
def test_execution_records_the_corner_face_panel_line(kind):
    doc = line(kind, faces(kind, top=HURAY))
    out = analyzed(kind, TWELVE)
    assert out['status'] == 'complete' and out['input'] == json.loads(doc.dumps())
    result = out['result']
    assert result['current_method'] == dict(
        method='panel', equivalent_schema='sipi.grounded-corner-face-panel-transmission-line/1')
    solver = result['current_solver']
    assert solver['kind'] == 'grounded-corner-power-face-panels'
    assert solver['whole_current']['kind'] == 'grounded-corner-power-panels'
    assert result['conductor_boundaries']['labels'] == solver['labels'] == \
        [f'signal:{s}:{f}' for s in names(kind) for f in FACES] + ['reference:bottom']
    direct = execute_saved(doc.equivalent_document().dumps())['result']
    assert {k: v for k, v in result.items() if k != 'current_method'} == direct


@pytest.mark.parametrize('kind', ['single', 'pair'])
def test_corner_and_constant_face_lines_agree_to_the_constant_panel_error(kind):
    """The default changes the face currents by the first-order constant-panel error only.

    Version 11 runs the constant panels at 64 subdivisions per edge; the
    corner extrapolation removes their corner error. Loose bounds, measured
    with the defaults (see the CHANGELOG entry): C and L within 1e-3, R within 2e-2.
    """
    corner, constant = (analyzed(kind, schema)['result'] for schema in (TWELVE, ELEVEN))
    for key, rtol in (('C_f_per_m', 1e-3), ('L_h_per_m', 1e-3), ('R_ohm_per_m', 2e-2)):
        a, b = (np.asarray(r[key]) for r in (corner, constant))
        assert np.max(np.abs(a - b)) <= rtol*np.max(np.abs(b)), key


THIRTEEN = 'sipi.transmission-line/13'


@pytest.mark.parametrize('kind', ['single', 'pair'])
def test_version_13_runs_the_same_defaults_on_three_extrapolation_levels(kind):
    assert {THIRTEEN, 'sipi.method-transmission-line/6',
            'sipi.grounded-corner-face-panel-transmission-line/2'} <= set(saved_schemas())
    doc = line(kind, faces(kind, top=ROUGH), THIRTEEN)
    data = doc.to_dict()
    assert data['current_method'] == 'panel' and data['panel'] == default_corner_face_controls(MICRO[kind]())
    text = doc.dumps()
    assert Line.loads(text).dumps() == text and normalize_saved(text) == text
    method = doc.method_document().to_dict()
    assert method['schema'] == 'sipi.method-transmission-line/6'
    equivalent = doc.equivalent_document().to_dict()
    assert equivalent['schema'] == 'sipi.grounded-corner-face-panel-transmission-line/2'
    twelve = line(kind, faces(kind, top=ROUGH)).equivalent_document().to_dict()
    assert equivalent == dict(twelve, schema=equivalent['schema'])
    assert Method.from_dict(method).equivalent_document().dumps() == doc.equivalent_document().dumps()


def test_version_13_runs_everything_else_exactly_as_version_12():
    strip = stripline(width=.2e-3, plane_spacing=.5e-3, eps_r=4, thickness=17.5e-6)
    strip_faces = dict(kind='surface-faces', ground_thickness=35e-6, reference=metal(),
                       conductors={'signal': {face: metal(ROUGH if face == 'top' else SMOOTH) for face in FACES}})
    cases = [('single', whole('single', ROUGH), None, {}), ('pair', whole('pair', HURAY), None, {}),
             ('single', faces('single', top=ROUGH), None, dict(current_method='volume-p1')),
             ('single', strip_faces, strip, {}),
             ('single', dict(whole('single', ROUGH), conductors={'signal': metal(ROUGH)}), strip, {})]
    for kind, conductor, section, extra in cases:
        twelve = line(kind, conductor, TWELVE, section, **extra)
        thirteen = line(kind, conductor, THIRTEEN, section, **extra)
        assert thirteen.equivalent_document().dumps() == twelve.equivalent_document().dumps()
        assert {k: v for k, v in thirteen.to_dict().items() if k != 'schema'} == \
            {k: v for k, v in twelve.to_dict().items() if k != 'schema'}
        assert thirteen.method_document().to_dict()['schema'] == 'sipi.method-transmission-line/6'


def test_version_13_refuses_subdivisions_three_levels_cannot_use():
    conductor = faces('single', top=ROUGH)
    for count in (16, 34):
        with pytest.raises(ValueError, match='multiple of 4 in 32..256'):
            line('single', conductor, THIRTEEN, panel=dict(DEFAULT_CORNER_FACE_CONTROLS, panels_per_edge=count,
                                                           ground_modes=512))
        # Version 12 keeps admitting them (two levels).
        line('single', conductor, panel=dict(DEFAULT_CORNER_FACE_CONTROLS, panels_per_edge=count, ground_modes=512))


@pytest.mark.parametrize('kind', ['single', 'pair'])
def test_execution_records_three_levels_and_equals_the_corner_face_line_2(kind):
    doc = line(kind, faces(kind, top=HURAY), THIRTEEN)
    out = analyzed(kind, THIRTEEN)
    assert out['status'] == 'complete' and out['input'] == json.loads(doc.dumps())
    result = out['result']
    assert result['current_method'] == dict(
        method='panel', equivalent_schema='sipi.grounded-corner-face-panel-transmission-line/2')
    assert result['current_solver']['settings'] == dict(default_corner_face_controls(MICRO[kind]()),
                                                        extrapolation_stages=3)
    direct = execute_saved(doc.equivalent_document().dumps())['result']
    assert {k: v for k, v in result.items() if k != 'current_method'} == direct


@pytest.mark.parametrize('kind', ['single', 'pair'])
def test_three_and_two_extrapolation_levels_agree_to_the_preregistered_bounds(kind):
    """Criteria fixed before measuring (HQ sipi-transmission-line-13-three-stage, S4).

    Against version 12, per frequency relative to that matrix's largest entry:
    R within 1e-3, L within 1e-4; C and G are the same dielectric-mesh values.
    """
    three, two = (analyzed(kind, schema)['result'] for schema in (THIRTEEN, TWELVE))
    for key in ('C_f_per_m', 'G_s_per_m'):
        assert three[key] == two[key], key
    for key, rtol in (('R_ohm_per_m', 1e-3), ('L_h_per_m', 1e-4)):
        a, b = (np.asarray(r[key]) for r in (three, two))
        scale = np.max(np.abs(b), axis=tuple(range(1, b.ndim)), keepdims=True)
        assert np.max(np.abs(a - b) / scale) <= rtol, key
