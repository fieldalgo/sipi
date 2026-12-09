# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""sipi.grounded-corner-face-panel-transmission-line/1: microstrip face metals on corner-power panels.

The document has the fields of sipi.grounded-face-panel-transmission-line/1 with the corner
controls (``extrapolate`` added). Normalization admits the controls and the panel budget without
a field solve; traces near the side walls or the top are left to the engine's wall-scaled boxes. The face currents are galerkin's
``solve_grounded_corner_rectangle_edges`` edges, labelled as Trace faces and reduced exactly as on
the constant-panel path; the independent volume comparison is in
test_crosscheck_skfem_microstrip_faces.py.
"""
import json

import numpy as np
import pytest

from sipi import CrossSection, CrossSectionDocument
from sipi.execution import execute_saved, normalize_saved, saved_schemas
from sipi.grounded_corner_face_panel_line import GroundedCornerFacePanelTransmissionLineDocument as Document
from sipi.grounded_face_panel_line import GroundedFacePanelTransmissionLineDocument as ConstantDocument
from sipi.templates import coupled_microstrip, grounded_coplanar, microstrip
import sipi.grounded_corner_conductor as current

SCHEMA = 'sipi.grounded-corner-face-panel-transmission-line/1'
F = (1e9, 1e10)
FACES = ('bottom', 'top', 'left', 'right')
MESH = dict(edge_size=2e-5, far_size=.4e-3, grade=.3)
SHAPE = dict(substrate_height=.2e-3, eps_r=4., thickness=35e-6, air_height=2.8e-3, box_width=6e-3)
SECTIONS = {'single': lambda: microstrip(width=.3e-3, **SHAPE),
            'pair': lambda: coupled_microstrip(width=.3e-3, gap=.2e-3, **SHAPE)}
DEFAULTS = dict(panels_per_edge=64, ground_modes=512, interpolation_degree=24, extrapolate=True)


def metal(sigma=58e6, roughness=None):
    return dict(conductivity=sigma, relative_permeability=1., roughness=roughness or dict(kind='smooth'))


def faces():
    return dict(zip(FACES, [metal(x) for x in (58e6, 35e6, 21e6, 45e6)]))


def reference(conductors=None):
    return dict(kind='surfaces', bottom=metal(45e6), top=None, sides=None, conductors=conductors or {})


def document(kind='single', cls=Document, section=None, **panel):
    section = section or SECTIONS[kind]()
    conductors = {t.name: faces() for t in section.traces if not t.ground}
    grounds = {t.name: metal(40e6) for t in section.traces if t.ground}
    return cls(CrossSectionDocument(section, mesh=MESH), F, materials={}, conductors=conductors,
               reference=reference(grounds), ground_thickness=35e-6, length=.02, **panel)


def forbidden(*args, **kwargs):
    pytest.fail('field solve reached during input admission')


def test_field_free_separate_schema_roundtrip_and_defaults(monkeypatch):
    monkeypatch.setattr(current, '_solver', forbidden)
    monkeypatch.setattr(CrossSection, 'mesh', forbidden)
    assert SCHEMA in saved_schemas()
    for kind in SECTIONS:
        doc = document(kind)
        text = doc.dumps()
        assert json.loads(text)['schema'] == SCHEMA and doc.panel_options == DEFAULTS
        assert Document.loads(text).dumps() == text and normalize_saved(text) == text
    single = document(panels_per_edge=96, extrapolate=False)
    assert single.panel_options == dict(DEFAULTS, panels_per_edge=96, extrapolate=False)


@pytest.mark.parametrize('panel, message', [
    (dict(extrapolate=1), 'extrapolate must be true or false'),
    (dict(extrapolate='yes'), 'extrapolate must be true or false'),
    (dict(panels_per_edge=258), r'panels_per_edge must be an integer in \[16, 256\]'),
    (dict(panels_per_edge=514, extrapolate=False), r'panels_per_edge must be an integer in \[16, 512\]'),
    (dict(panels_per_edge=66.0), 'panels_per_edge must be an integer'),
    (dict(panels_per_edge=34 + 1), 'must be even'),
    (dict(ground_modes=130 + 1), 'must be even'),
    (dict(interpolation_degree=14), r'interpolation_degree must be an integer in \[24, 24\]'),
])
def test_invalid_controls_are_refused_at_normalization(panel, message, monkeypatch):
    monkeypatch.setattr(current, '_solver', forbidden)
    with pytest.raises(ValueError, match=message):
        document(**panel)


def test_saved_panel_controls_are_exact(monkeypatch):
    monkeypatch.setattr(current, '_solver', forbidden)
    data = document().to_dict()
    for change in ({'extra': 1}, None):
        bad = json.loads(json.dumps(data))
        if change is None:
            del bad['panel']['extrapolate']
        else:
            bad['panel'].update(change)
        with pytest.raises(ValueError):
            Document.from_dict(bad)
    constant = json.loads(json.dumps(data))
    constant['schema'] = 'sipi.grounded-face-panel-transmission-line/1'
    with pytest.raises(ValueError):          # the constant-panel schema never takes the corner controls
        ConstantDocument.from_dict(constant)


def test_panel_budget_is_refused_before_any_solve_and_wall_clearance_is_not(monkeypatch):
    monkeypatch.setattr(current, '_solver', forbidden)
    narrow = coupled_microstrip(width=.3e-3, gap=.2e-3, substrate_height=.2e-3, eps_r=4., thickness=35e-6,
                                air_height=1e-3, box_width=2e-3)        # pair extent 0.8 mm, 0.6 mm to the sides
    document(section=narrow)                  # the engine resolves it with wall-scaled boxes in analyze()
    low = microstrip(width=.3e-3, substrate_height=.2e-3, eps_r=4., thickness=35e-6, air_height=.05e-3,
                     box_width=6e-3)                                      # 0.15 mm to the top
    document(section=low)
    wide = grounded_coplanar(width=.3e-3, gap=.2e-3, ground_width=.5e-3, substrate_height=.2e-3, eps_r=4.,
                             thickness=35e-6, air_height=5.8e-3, box_width=12e-3)
    document(section=wide, panels_per_edge=128)                           # 3*4*(256-6) = 3000 panels
    with pytest.raises(ValueError, match='exceeds the shared limit of 4096'):
        document(section=wide, panels_per_edge=256)                       # 3*4*(512-6) = 6072


def _engine(section, **panel):
    from galerkin.panel_electrostatics import solve_grounded_corner_rectangle_edges
    polygons = [t.corners() + np.array([section.width / 2, 0.]) for t in section.traces]
    return solve_grounded_corner_rectangle_edges(polygons, box_size=(section.width, section.height), **panel)


def test_single_strip_faces_are_the_engine_edges_relabelled():
    section = SECTIONS['single']()
    factors = current.grounded_corner_face_current_factors(section, panels_per_edge=16)
    edges = _engine(section, panels_per_edge=16, extrapolation_stages=2)   # what SIPI asks the engine for
    # Trace.corners() runs counter-clockwise from the bottom-left corner: edges bottom, right, top, left.
    np.testing.assert_array_equal(factors.parts[:4], edges.edge_current_gram[[0, 2, 3, 1]])
    np.testing.assert_array_equal(factors.parts[4], edges.whole.current_gram[1])
    assert factors.labels[:4] == tuple(f'signal:signal:{face}' for face in FACES)
    assert factors.reference_labels == ('reference:bottom',)
    assert factors.base.diagnostics['panel_count'] == 4 * (32 - 6)


def test_grounded_coplanar_faces_partition_with_ground_traces():
    section = grounded_coplanar(width=.3e-3, gap=.2e-3, ground_width=.5e-3, substrate_height=.2e-3, eps_r=4.,
                                thickness=35e-6, air_height=5.8e-3, box_width=12e-3)
    # 32, not 16: at 16 the engine refuses this section's extrapolated face Grams as not PSD
    factors = current.grounded_corner_face_current_factors(section, panels_per_edge=32)
    grounds = [t.name for t in section.traces if t.ground]
    assert factors.reference_labels == ('reference:bottom',) + tuple(
        f'reference:ground:{name}:{face}' for name in grounds for face in FACES)
    assert factors.edge_partition_error <= 1e-10 and factors.current_error <= 1e-10
    np.testing.assert_allclose(factors.current_integrals.sum(axis=0), 0, atol=1e-10)


@pytest.fixture(scope='module')
def executed():
    out = {}
    for kind in SECTIONS:
        out[kind] = execute_saved(document(kind).dumps())
    return out


@pytest.mark.parametrize('kind', list(SECTIONS))
def test_execution_records_the_corner_solver_and_its_settings(kind, executed):
    result = executed[kind]['result']
    record = result['current_solver']
    assert record['kind'] == 'grounded-corner-power-face-panels'
    assert record['whole_current']['kind'] == 'grounded-corner-power-panels'
    assert record['settings'] == DEFAULTS
    n = len([t for t in SECTIONS[kind]().traces if not t.ground])
    parts = np.asarray(record['surface_current_factors_per_m'])
    whole = np.asarray(record['whole_current']['surface_current_factors_per_m'])
    np.testing.assert_allclose(parts[:4 * n].reshape(n, 4, n, n).sum(axis=1), whole[:n], rtol=1e-10, atol=0)
    assert record['whole_current']['diagnostics']['panel_count'] == 4 * n * (128 - 6)


@pytest.mark.parametrize('kind', list(SECTIONS))
def test_against_the_constant_panel_document_at_128(kind, executed):
    corner = executed[kind]['result']
    constant = execute_saved(document(kind, ConstantDocument, panels_per_edge=128, ground_modes=512,
                                      interpolation_degree=14).dumps())['result']
    # C and G come from the same saved volume mesh; L differs only through the panel C0 and the
    # internal inductance (measured 1.3e-5, 1.4e-5)
    for key in ('C_f_per_m', 'G_s_per_m'):
        np.testing.assert_array_equal(np.asarray(corner[key]), np.asarray(constant[key]))
    np.testing.assert_allclose(np.asarray(corner['L_h_per_m']), np.asarray(constant['L_h_per_m']), rtol=1e-4, atol=0)
    r_corner, r_constant = (np.asarray(x['R_ohm_per_m']) for x in (corner, constant))
    # Different face metals weight the faces' shares; the constant panels overstate the side faces
    # by about 0.6 % at 128, so the totals differ by a fraction of that (measured 8.9e-4, 1.3e-3).
    assert np.max(abs(r_corner - r_constant) / abs(r_constant)) <= 5e-3
    assert np.max(abs(r_corner - r_constant) / abs(r_constant)) > 1e-6


class _Recorded(Exception):
    pass


def test_saved_documents_ask_the_engine_for_two_extrapolation_stages(monkeypatch):
    # sipi.transmission-line/12 and this schema were measured with the engine's two-level
    # extrapolation; the engine's default became three levels (openphysics#633), so the stage
    # count is passed explicitly and is not a saved panel control.
    seen = []

    def recording(polygons, **kwargs):
        seen.append(kwargs)
        raise _Recorded
    monkeypatch.setattr(current, '_solver', lambda: recording)
    section = SECTIONS['single']()
    with pytest.raises(_Recorded):
        current.grounded_corner_face_current_factors(section)
    with pytest.raises(_Recorded):
        document('single').analyze()
    assert [k['extrapolation_stages'] for k in seen] == [2, 2]
    assert 'extrapolation_stages' not in current._CONTROLS
    assert 'extrapolation_stages' not in document('single').to_dict()['panel']


@pytest.mark.parametrize('stages, panel, message', [
    (4, {}, 'extrapolation_stages must be 2 or 3'),
    (True, {}, 'extrapolation_stages must be 2 or 3'),
    (3, dict(panels_per_edge=16), 'multiple of 4 in 32..256'),
    (3, dict(panels_per_edge=34), 'multiple of 4 in 32..256'),
])
def test_extrapolation_stages_are_refused_before_any_solve(stages, panel, message, monkeypatch):
    monkeypatch.setattr(current, '_solver', forbidden)
    with pytest.raises(ValueError, match=message):
        current.grounded_corner_face_current_factors(SECTIONS['single'](), extrapolation_stages=stages, **panel)


def test_the_engine_must_offer_extrapolation_stages(monkeypatch):
    def old_engine(polygons, *, box_size, panels_per_edge=64, ground_modes=512, interpolation_degree=24,
                   extrapolate=True):
        pytest.fail('an engine without extrapolation_stages was called')
    import galerkin.panel_electrostatics as panels
    monkeypatch.setattr(panels, 'solve_grounded_corner_rectangle_edges', old_engine)
    with pytest.raises(RuntimeError, match='explicit shared resolution controls'):
        current.grounded_corner_face_current_factors(SECTIONS['single']())


SCHEMA2 = 'sipi.grounded-corner-face-panel-transmission-line/2'


def test_version_2_is_version_1_with_three_extrapolation_levels(monkeypatch):
    monkeypatch.setattr(current, '_solver', forbidden)
    one, two = document('single'), document('single', schema=SCHEMA2)
    a, b = one.to_dict(), two.to_dict()
    assert b == dict(a, schema=SCHEMA2)
    text = two.dumps()
    assert Document.loads(text).dumps() == text and normalize_saved(text) == text
    for count in (16, 34, 258):
        with pytest.raises(ValueError, match='panels_per_edge|multiple of 4 in 32..256'):
            document('single', schema=SCHEMA2, panels_per_edge=count)
    # Without extrapolation the level count does not restrict the subdivisions.
    document('single', schema=SCHEMA2, panels_per_edge=18, extrapolate=False)
    with pytest.raises(ValueError, match='unsupported grounded-corner-face-panel-transmission-line schema'):
        Document.from_dict(dict(a, schema='sipi.grounded-corner-face-panel-transmission-line/4'))


def test_version_2_asks_the_engine_for_three_levels(monkeypatch):
    seen = []

    def recording(polygons, **kwargs):
        seen.append(kwargs)
        raise _Recorded
    monkeypatch.setattr(current, '_solver', lambda: recording)
    for doc in (document('single', schema=SCHEMA2), document('single')):
        with pytest.raises(_Recorded):
            doc.analyze()
    assert [k['extrapolation_stages'] for k in seen] == [3, 2]
