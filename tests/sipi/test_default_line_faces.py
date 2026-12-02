# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""transmission-line/10: per-face roughness on the default panel path between two grounds.

Each face's surface law multiplies that face's share of the panel current Gram,
R = sum_b Re(Zs_b) * parts_b, the formulation of the existing face documents.
Version 10 delegates to sipi.method-transmission-line/3, which runs the existing
sipi.two-ground-face-panel-transmission-line/1 document unchanged.
"""
import json

import numpy as np
import pytest

from sipi import CrossSectionDocument
from sipi.constants import mu_0
from sipi.default_line import DefaultPanelTransmissionLineDocument as Line, DEFAULT_PANEL_CONTROLS
from sipi.execution import execute_saved, normalize_saved, saved_schemas
from sipi.method_line import MethodTransmissionLineDocument as Method
from sipi.templates import coupled_microstrip, microstrip, stripline, unbacked_coplanar

MESH = dict(edge_size=2.5e-6, far_size=.1e-3, grade=.05)
F = (1e9, 1e10)
FACES = ('bottom', 'top', 'left', 'right')
SMOOTH = dict(kind='smooth')
RQ = 1e-6
ROUGH = dict(kind='hammerstad', rms_m=RQ)
HURAY = dict(kind='cannonball-huray', rz_10point_m=5e-6)
SIGMA = 58e6
PANEL = DEFAULT_PANEL_CONTROLS[('ground', 'ground', 'open')]


def metal(roughness=SMOOTH):
    return dict(conductivity=SIGMA, relative_permeability=1., roughness=roughness)


def section(kind='stripline'):
    make = dict(stripline=lambda: stripline(width=.2e-3, plane_spacing=.5e-3, eps_r=4, thickness=17.5e-6),
                microstrip=lambda: microstrip(width=.3e-3, substrate_height=.2e-3, eps_r=4, thickness=35e-6),
                unbacked=lambda: unbacked_coplanar(width=.3e-3, gap=.2e-3, ground_width=1e-3,
                                                   substrate_height=.2e-3, eps_r=4, thickness=35e-6))[kind]
    return CrossSectionDocument(make(), mesh=MESH)


def faces(reference=None, **rough):
    """Per-face signal metals; faces not named are smooth."""
    return dict(kind='surface-faces', ground_thickness=35e-6,
                reference=metal() if reference is None else reference,
                conductors={'signal': {face: metal(rough.get(face, SMOOTH)) for face in FACES}})


def whole(roughness=SMOOTH, reference=None):
    return dict(kind='surface-boundaries', ground_thickness=35e-6, conductors={'signal': metal(roughness)},
                reference=metal(roughness) if reference is None else reference)


def line(conductor, kind='stripline', schema='sipi.transmission-line/10', **extra):
    return Line.from_dict(dict(schema=schema, cross_section=section(kind).to_dict(), frequency_hz=list(F),
                               materials={}, conductor=conductor, length_m=.02, reference_ohms=50., **extra))


_RESULTS = {}


def analyzed(name, conductor, schema='sipi.transmission-line/10'):
    key = (name, schema)
    if key not in _RESULTS:
        _RESULTS[key] = line(conductor, schema=schema).analyze()
    return _RESULTS[key]


def test_version_10_defaults_per_face_metals_to_the_two_ground_face_panel_line():
    assert 'sipi.transmission-line/10' in saved_schemas()
    assert 'sipi.method-transmission-line/3' in saved_schemas()
    doc = line(faces(top=ROUGH))
    data = doc.to_dict()
    assert data['current_method'] == 'panel' and data['panel'] == PANEL
    text = doc.dumps()
    assert Line.loads(text).dumps() == text and normalize_saved(text) == text
    assert line(faces(top=ROUGH), current_method='panel', panel=PANEL).dumps() == text
    assert doc.method_document().to_dict()['schema'] == 'sipi.method-transmission-line/3'
    equivalent = doc.equivalent_document().to_dict()
    assert equivalent['schema'] == 'sipi.two-ground-face-panel-transmission-line/1'
    assert equivalent['panel'] == PANEL
    assert equivalent['conductors'] == data['conductor']['conductors']
    # A single reference metal covers both planes; explicit surfaces pass through.
    assert equivalent['reference'] == dict(kind='surfaces', bottom=metal(), top=metal(), sides=None, conductors={})
    surfaces = dict(kind='surfaces', bottom=metal(ROUGH), top=metal(), sides=None, conductors={})
    assert line(faces(reference=surfaces)).equivalent_document().to_dict()['reference'] == surfaces


def test_version_10_runs_everything_else_exactly_as_version_9():
    for kind in ('stripline', 'microstrip', 'unbacked'):
        for conductor in (whole(ROUGH), dict(whole(ROUGH), kind='surface', conductivity=SIGMA,
                                              relative_permeability=1., roughness=ROUGH)):
            if conductor['kind'] == 'surface':
                conductor = {k: conductor[k] for k in ('kind', 'conductivity', 'ground_thickness',
                                                       'relative_permeability', 'roughness')}
            nine, ten = line(conductor, kind, 'sipi.transmission-line/9'), line(conductor, kind)
            assert ten.equivalent_document().dumps() == nine.equivalent_document().dumps()
            assert {k: v for k, v in ten.to_dict().items() if k != 'schema'} == \
                {k: v for k, v in nine.to_dict().items() if k != 'schema'}
    p1 = line(faces(top=ROUGH), current_method='volume-p1')
    assert p1.equivalent_document().dumps() == \
        line(faces(top=ROUGH), schema='sipi.transmission-line/9', current_method='volume-p1').equivalent_document().dumps()


@pytest.mark.parametrize('schema', ['sipi.transmission-line/8', 'sipi.transmission-line/9'])
def test_earlier_versions_keep_refusing_per_face_panel_metals(schema):
    with pytest.raises(ValueError, match='surface-faces \\(per-face metal\\) has no panel default'):
        line(faces(top=ROUGH), schema=schema)
    with pytest.raises(ValueError, match='does not support surface-faces \\(per-face metal\\); '):
        line(faces(top=ROUGH), schema=schema, current_method='panel')
    method = 'sipi.method-transmission-line/' + ('1' if schema.endswith('8') else '2')
    with pytest.raises(ValueError, match='surface or surface-boundaries'):
        Method.from_dict(dict(schema=method, line=dict(line(faces(), current_method='volume-p1').line.to_dict()),
                              current_method='panel', panel=PANEL))


@pytest.mark.parametrize('kind', ['microstrip', 'unbacked'])
def test_other_boundaries_refuse_per_face_panel_metals_without_fallback(kind):
    conductor = faces(top=ROUGH)
    if kind == 'unbacked':
        conductor['reference'] = dict(kind='surfaces', bottom=None, top=None, sides=None,
                                      conductors={t.name: metal() for t in section(kind).section.traces if t.ground})
    with pytest.raises(ValueError, match='only between two grounds with open sides') as error:
        line(conductor, kind)
    assert "current_method 'volume-p1'" in str(error.value)
    panel = DEFAULT_PANEL_CONTROLS[('ground', 'open', 'open') if kind == 'microstrip' else ('open', 'open', 'open')]
    with pytest.raises(ValueError, match='outside two grounds with open sides'):
        line(conductor, kind, current_method='panel', panel=panel)
    seven = line(conductor, kind, current_method='volume-p1').line
    with pytest.raises(ValueError, match='only between two grounds with open sides'):
        Method.from_dict(dict(schema='sipi.method-transmission-line/3', line=seven.to_dict(),
                              current_method='panel', panel=panel))
    assert line(conductor, kind, current_method='volume-p1').current_method == 'volume-p1'


def test_same_model_on_every_face_reproduces_the_single_model_result():
    for roughness in (SMOOTH, HURAY):
        name = roughness['kind']
        single = analyzed('whole-' + name, whole(roughness))
        nine = analyzed('whole-' + name, whole(roughness), 'sipi.transmission-line/9')
        per_face = analyzed('faces-' + name, faces(reference=metal(roughness), **{f: roughness for f in FACES}))
        for key in 'RLGC':  # version 10 runs version 9's document for whole metals
            np.testing.assert_array_equal(getattr(single, key), getattr(nine, key))
        np.testing.assert_array_equal(per_face.C, single.C)  # same dielectric mesh and vacuum C0
        np.testing.assert_array_equal(per_face.G, single.G)
        np.testing.assert_allclose(per_face.R, single.R, rtol=1e-12, atol=0)
        np.testing.assert_allclose(per_face.L, single.L, rtol=1e-12, atol=0)
        np.testing.assert_allclose(per_face.network.s, single.network.s, rtol=0, atol=1e-12)


def _hammerstad_resistance(f, rms):
    """Independent smooth Rs and Hammerstad factor, not the package's surface law."""
    rs = np.sqrt(np.pi*np.asarray(f)*mu_0/SIGMA)
    delta = 1/np.sqrt(np.pi*np.asarray(f)*mu_0*SIGMA)
    return rs, 1+2/np.pi*np.arctan(1.4*(rms/delta)**2)


def test_one_rough_face_adds_its_own_current_share():
    smooth = analyzed('faces-smooth', faces())
    parts = smooth.conductor.factors.parts[:, 0, 0]
    labels = smooth.conductor.factors.labels
    assert labels == tuple('signal:signal:'+f for f in FACES) + ('reference:bottom', 'reference:top')
    rs, factor = _hammerstad_resistance(F, RQ)
    np.testing.assert_allclose(smooth.R[:, 0, 0], rs*parts.sum(), rtol=1e-10, atol=0)
    signal = parts[:4].sum()
    every = analyzed('faces-all-rough', faces(**{f: ROUGH for f in FACES}))
    increase_all = every.R[:, 0, 0]-smooth.R[:, 0, 0]
    np.testing.assert_allclose(increase_all, rs*(factor-1)*signal, rtol=1e-10, atol=0)
    for i, face in enumerate(FACES):
        rough = analyzed('faces-' + face, faces(**{face: ROUGH}))
        increase = rough.R[:, 0, 0]-smooth.R[:, 0, 0]
        assert np.all(increase > 0)
        np.testing.assert_allclose(increase, rs*(factor-1)*parts[i], rtol=1e-10, atol=0)
        # The same increase follows from two whole-metal solves and the face's share.
        np.testing.assert_allclose(increase, increase_all*parts[i]/signal, rtol=1e-10, atol=0)
        np.testing.assert_array_equal(rough.C, smooth.C)
    shares = parts[:4]/signal
    np.testing.assert_allclose(shares.sum(), 1, rtol=1e-12)
    # Wide top and bottom faces carry more current than the thin sides.
    assert shares[0] > .25 and shares[1] > .25 and shares[2] < .25 and shares[3] < .25


def test_symmetric_stripline_swaps_top_bottom_and_left_right():
    sec = section().section
    signal = next(t for t in sec.traces if not t.ground)
    assert abs(signal.y + signal.thickness/2 - sec.height/2) <= 1e-12*sec.height  # centred between planes
    pairs = (('top', 'bottom'), ('left', 'right'))
    for a, b in pairs:
        first, second = analyzed('faces-' + a, faces(**{a: ROUGH})), analyzed('faces-' + b, faces(**{b: ROUGH}))
        np.testing.assert_allclose(first.R, second.R, rtol=1e-12, atol=0)
        np.testing.assert_allclose(first.L, second.L, rtol=1e-12, atol=0)
    planes = []
    for rough_plane in ('bottom', 'top'):
        reference = dict(kind='surfaces', bottom=metal(), top=metal(), sides=None, conductors={})
        reference[rough_plane] = metal(ROUGH)
        planes.append(analyzed('plane-' + rough_plane, faces(reference=reference)))
    np.testing.assert_allclose(planes[0].R, planes[1].R, rtol=1e-12, atol=0)
    smooth = analyzed('faces-smooth', faces())
    parts = smooth.conductor.factors.parts[:, 0, 0]
    rs, factor = _hammerstad_resistance(F, RQ)
    np.testing.assert_allclose(planes[0].R[:, 0, 0]-smooth.R[:, 0, 0], rs*(factor-1)*parts[4], rtol=1e-10, atol=0)


def test_two_solve_average_workaround_misweights_a_rough_top_face():
    """The old workaround averages a smooth and a rough whole-conductor solve.

    That gives each half of the signal current the rough law. The per-face
    result weights the rough law by the top face's own current share instead.
    """
    smooth = analyzed('whole-smooth-signal', whole(SMOOTH, reference=metal()))
    rough = analyzed('whole-rough-signal', whole(ROUGH, reference=metal()))
    average = (smooth.R+rough.R)/2
    per_face = analyzed('faces-top', faces(top=ROUGH))
    np.testing.assert_allclose(analyzed('faces-smooth', faces()).R, smooth.R, rtol=1e-12, atol=0)
    parts = per_face.conductor.factors.parts[:, 0, 0]
    share = parts[1]/parts[:4].sum()
    expected = smooth.R+share*(rough.R-smooth.R)
    np.testing.assert_allclose(per_face.R, expected, rtol=1e-10, atol=0)
    np.testing.assert_allclose(average-per_face.R, (.5-share)*(rough.R-smooth.R), rtol=1e-8, atol=0)
    assert np.all(average[:, 0, 0] > per_face.R[:, 0, 0])  # the average overstates a one-face roughness


def test_execution_records_the_face_panel_line():
    doc = line(faces(top=HURAY))
    out = execute_saved(doc.dumps())
    assert out['status'] == 'complete' and out['input'] == json.loads(doc.dumps())
    result = out['result']
    assert result['current_method'] == dict(method='panel',
                                            equivalent_schema='sipi.two-ground-face-panel-transmission-line/1')
    assert result['current_solver']['kind'] == 'two-ground-rectangle-face-panels'
    assert result['conductor_boundaries']['labels'] == ['signal:signal:'+f for f in FACES] + \
        ['reference:bottom', 'reference:top']
    direct = execute_saved(doc.equivalent_document().dumps())['result']
    assert {k: v for k, v in result.items() if k != 'current_method'} == direct


# transmission-line/11: per-face metals under a bottom ground with open top and
# sides (microstrip), single and coupled, through
# sipi.grounded-face-panel-transmission-line/1 on one bottom-ground panel solve.
# The independent volume comparison of the face values is in
# test_crosscheck_skfem_microstrip_faces.py.
ELEVEN = 'sipi.transmission-line/11'
BOX = dict(box_width=2e-3, air_height=1e-3)  # a small open box keeps each analysis near one second
MICRO = dict(single=lambda: microstrip(width=.3e-3, substrate_height=.2e-3, eps_r=4, thickness=35e-6, **BOX),
             pair=lambda: coupled_microstrip(width=.3e-3, gap=.2e-3, substrate_height=.2e-3, eps_r=4,
                                             thickness=35e-6, **BOX))
MICRO_MESH = dict(edge_size=5e-6, far_size=.1e-3, grade=.1)


def micro_section(kind):
    return CrossSectionDocument(MICRO[kind](), mesh=MICRO_MESH)


def micro_names(kind):
    return [t.name for t in MICRO[kind]().traces if not t.ground]


def micro_faces(kind, reference=None, **rough):
    """Per-face metals on every signal; faces not named are smooth."""
    return dict(kind='surface-faces', ground_thickness=35e-6, reference=metal() if reference is None else reference,
                conductors={name: {face: metal(rough.get(face, SMOOTH)) for face in FACES}
                            for name in micro_names(kind)})


def micro_whole(kind, roughness=SMOOTH):
    return dict(kind='surface-boundaries', ground_thickness=35e-6, reference=metal(roughness),
                conductors={name: metal(roughness) for name in micro_names(kind)})


def micro_line(kind, conductor, schema=ELEVEN, **extra):
    return Line.from_dict(dict(schema=schema, cross_section=micro_section(kind).to_dict(), frequency_hz=list(F),
                               materials={}, conductor=conductor, length_m=.02, reference_ohms=50., **extra))


def micro(kind, name, conductor, schema=ELEVEN):
    key = ('micro', kind, name, schema)
    if key not in _RESULTS:
        _RESULTS[key] = micro_line(kind, conductor, schema).analyze()
    return _RESULTS[key]


@pytest.mark.parametrize('kind', ['single', 'pair'])
def test_version_11_defaults_microstrip_face_metals_to_the_bottom_ground_face_panel_line(kind):
    from sipi.default_line import default_panel_controls
    assert {ELEVEN, 'sipi.method-transmission-line/4',
            'sipi.grounded-face-panel-transmission-line/1'} <= set(saved_schemas())
    doc = micro_line(kind, micro_faces(kind, top=ROUGH))
    data = doc.to_dict()
    controls = default_panel_controls(MICRO[kind]())
    assert data['current_method'] == 'panel' and data['panel'] == controls
    text = doc.dumps()
    assert Line.loads(text).dumps() == text and normalize_saved(text) == text
    assert micro_line(kind, micro_faces(kind, top=ROUGH), current_method='panel', panel=controls).dumps() == text
    method = doc.method_document().to_dict()
    assert method['schema'] == 'sipi.method-transmission-line/4'
    equivalent = doc.equivalent_document().to_dict()
    assert equivalent['schema'] == 'sipi.grounded-face-panel-transmission-line/1'
    assert equivalent['panel'] == controls and equivalent['conductors'] == data['conductor']['conductors']
    # A single reference metal covers the bottom plane; there is no top plane or side wall.
    assert equivalent['reference'] == dict(kind='surfaces', bottom=metal(), top=None, sides=None, conductors={})
    surfaces = dict(kind='surfaces', bottom=metal(ROUGH), top=None, sides=None, conductors={})
    assert micro_line(kind, micro_faces(kind, reference=surfaces)).equivalent_document().to_dict()['reference'] \
        == surfaces
    # Version 10 and method-line/3 keep refusing the same input, with their old messages.
    with pytest.raises(ValueError, match='only between two grounds with open sides; '):
        micro_line(kind, micro_faces(kind, top=ROUGH), schema='sipi.transmission-line/10')
    with pytest.raises(ValueError, match='only between two grounds with open sides'):
        Method.from_dict(dict(method, schema='sipi.method-transmission-line/3'))
    assert Method.from_dict(method).equivalent_document().dumps() == doc.equivalent_document().dumps()


def test_version_11_runs_everything_else_exactly_as_version_10():
    cases = [(faces(top=ROUGH), 'stripline', {}), (faces(top=ROUGH), 'stripline', dict(current_method='volume-p1')),
             (micro_faces('single', top=ROUGH), None, dict(current_method='volume-p1'))]
    for kind in ('stripline', 'microstrip', 'unbacked'):
        cases.append((whole(ROUGH), kind, {}))
    for conductor, kind, extra in cases:
        if kind is None:
            ten = micro_line('single', conductor, 'sipi.transmission-line/10', **extra)
            eleven = micro_line('single', conductor, **extra)
        else:
            ten = line(conductor, kind, **extra)
            eleven = line(conductor, kind, ELEVEN, **extra)
        assert eleven.equivalent_document().dumps() == ten.equivalent_document().dumps()
        assert {k: v for k, v in eleven.to_dict().items() if k != 'schema'} == \
            {k: v for k, v in ten.to_dict().items() if k != 'schema'}
    # Open boxes (no ground plane) still refuse per-face metals with the panel method.
    conductor = faces(top=ROUGH)
    conductor['reference'] = dict(kind='surfaces', bottom=None, top=None, sides=None,
                                  conductors={t.name: metal() for t in section('unbacked').section.traces if t.ground})
    with pytest.raises(ValueError, match='or under a bottom ground with open top and sides; '):
        line(conductor, 'unbacked', ELEVEN)
    with pytest.raises(ValueError, match='outside two grounds with open sides or under a bottom ground'):
        line(conductor, 'unbacked', ELEVEN, current_method='panel',
             panel=DEFAULT_PANEL_CONTROLS[('open', 'open', 'open')])


@pytest.mark.parametrize('kind', ['single', 'pair'])
def test_microstrip_same_model_on_every_face_reproduces_the_whole_conductor_panel_result(kind):
    for roughness in (SMOOTH, HURAY):
        name = roughness['kind']
        single = micro(kind, 'whole-' + name, micro_whole(kind, roughness), 'sipi.transmission-line/10')
        assert type(single.current_factors).__name__ == 'PanelCurrentFactors'  # the existing whole panel line
        per_face = micro(kind, 'faces-' + name, micro_faces(kind, reference=metal(roughness),
                                                            **{f: roughness for f in FACES}))
        np.testing.assert_array_equal(per_face.C, single.C)  # same dielectric mesh and vacuum C0
        np.testing.assert_array_equal(per_face.G, single.G)
        np.testing.assert_array_equal(per_face.current_factors.C0, single.current_factors.C0)
        np.testing.assert_allclose(per_face.R, single.R, rtol=1e-12, atol=0)
        np.testing.assert_allclose(per_face.L, single.L, rtol=1e-12, atol=0)
        np.testing.assert_allclose(per_face.network.s, single.network.s, rtol=0, atol=1e-12)


@pytest.mark.parametrize('kind', ['single', 'pair'])
def test_microstrip_face_grams_sum_to_the_whole_conductor_grams_and_match_the_faces(kind):
    from sipi.grounded_face_conductor import _face_order, _solver, grounded_face_current_factors
    from sipi.panel_conductor import panel_surface_current_factors
    sec = MICRO[kind]()
    controls = dict(panels_per_edge=64, ground_modes=512, interpolation_degree=14)
    factors = grounded_face_current_factors(sec, **controls)
    whole_factors = panel_surface_current_factors(sec, **controls)
    for key in ('parts', 'current_integrals', 'C0'):  # the same solve as the whole-conductor path, bit for bit
        np.testing.assert_array_equal(getattr(factors.base, key), getattr(whole_factors, key))
    n = len(factors.names)
    names = micro_names(kind)
    assert factors.labels == tuple(f'signal:{s}:{f}' for s in names for f in FACES) + ('reference:bottom',)
    parts = factors.parts
    grouped = np.concatenate((parts[:4*n].reshape(n, 4, n, n).sum(axis=1), parts[4*n:]))
    scale = np.max(abs(whole_factors.parts))
    assert np.max(abs(grouped - whole_factors.parts))/scale <= 1e-12
    np.testing.assert_array_equal(parts[4*n], whole_factors.parts[n])  # the bottom plane is one surface
    integrals = factors.current_integrals[:4*n].reshape(n, 4, n).sum(axis=1)
    np.testing.assert_allclose(integrals, np.eye(n), rtol=0, atol=1e-12)
    np.testing.assert_allclose(factors.current_integrals[4*n], -np.ones(n), rtol=0, atol=1e-12)
    assert factors.edge_partition_error <= 1e-12
    # Each labelled face is the edge with that face's end points (either direction).
    polygons = [t.corners() + np.array([sec.width/2, 0.]) for t in sec.traces]
    shared = _solver()(polygons, box_size=(sec.width, sec.height), **controls)
    order = _face_order(shared, polygons, list(range(n)), max(sec.width, sec.height))
    for c, trace in enumerate(sec.traces):
        x0, x1, y0, y1 = trace.x0 + sec.width/2, trace.x1 + sec.width/2, trace.y, trace.y1
        expected = dict(bottom={(x0, y0), (x1, y0)}, top={(x0, y1), (x1, y1)},
                        left={(x0, y0), (x0, y1)}, right={(x1, y0), (x1, y1)})
        for f, face in enumerate(FACES):
            edge = order[4*c + f]
            ends = {tuple(shared.edge_starts[edge]), tuple(shared.edge_ends[edge])}
            assert len(ends) == 2 and all(min(np.hypot(a - x, b - y) for x, y in expected[face]) <= 1e-15
                                          for a, b in ends)
    diagonal = np.array([parts[4*c:4*c+4, c, c] for c in range(n)])
    assert np.all(np.argmax(diagonal, axis=1) == 0)      # the face towards the ground carries the most
    assert np.all(diagonal[:, 0] > 2.5*diagonal[:, 1])   # bottom vs top of a microstrip (stripline: equal)
    if kind == 'pair':  # mirror symmetry of the pair swaps conductors and left/right
        mirror = parts[[4, 5, 7, 6, 0, 1, 3, 2]][:, ::-1, ::-1]
        assert np.max(abs(mirror - parts[:8]))/scale <= 1e-9


def test_microstrip_face_currents_converge_with_panels():
    """First-order panel convergence of each face and of the whole conductor."""
    from sipi.grounded_face_conductor import grounded_face_current_factors
    sec = MICRO['pair']()
    levels = [grounded_face_current_factors(sec, panels_per_edge=count, ground_modes=512,
                                            interpolation_degree=14).parts for count in (32, 64, 128)]
    faces_ = [p[:8].reshape(2, 4, 2, 2)[:, :, [0, 0, 1], [0, 1, 1]] for p in levels]
    first, second = (np.abs(b - a)/np.abs(b) for a, b in zip(faces_, faces_[1:]))
    assert np.max(second) <= 1e-2                            # measured 7.4e-3 (35 um side faces)
    big = first > 1e-3                                       # entries still moving at 32 -> 64
    ratio = second[big]/first[big]
    assert np.all((ratio > .3) & (ratio < .7))               # halved per doubling: first order
    # The whole conductor also converges at first order, and its entries, scaled by the
    # largest, change about ten times less than a face's: summing the faces cancels most of
    # their opposite errors (sides high, wide faces low). Measured 1.8e-3 and 7.0e-4 against
    # face self terms of up to 1.5e-2 and 6.9e-3; the small mutual entry alone changes 1.3e-2.
    wholes = [p[:8].reshape(2, 4, 2, 2).sum(axis=1) for p in levels]
    whole_first, whole_second = (np.max(abs(b - a))/np.max(abs(b)) for a, b in zip(wholes, wholes[1:]))
    assert whole_second < .2*np.max(second) and .3 < whole_second/whole_first < .7


def _micro_rough_increase(kind, faces_rough):
    smooth = micro(kind, 'faces-smooth', micro_faces(kind))
    rough = micro(kind, 'faces-' + '-'.join(faces_rough), micro_faces(kind, **{f: ROUGH for f in faces_rough}))
    np.testing.assert_array_equal(rough.C, smooth.C)
    return smooth, rough.R - smooth.R


@pytest.mark.parametrize('kind', ['single', 'pair'])
def test_microstrip_top_only_and_bottom_only_roughness(kind):
    """R rises by the rough face's own current share, R = sum_b Re(Zs_b) parts_b."""
    rs, factor = _hammerstad_resistance(F, RQ)
    n = len(micro_names(kind))
    increases = {}
    for face in ('top', 'bottom'):
        smooth, increase = _micro_rough_increase(kind, (face,))
        parts = smooth.conductor.factors.parts
        index = FACES.index(face)
        share = sum(parts[4*c + index] for c in range(n))  # that face of every signal
        np.testing.assert_allclose(increase, (rs*(factor-1))[:, None, None]*share, rtol=1e-10, atol=1e-12)
        increases[face] = increase
    # On a microstrip the face towards the ground carries most of the signal current.
    assert np.all(increases['bottom'][:, 0, 0] > 2.5*increases['top'][:, 0, 0])
    np.testing.assert_allclose(micro(kind, 'faces-smooth', micro_faces(kind)).R,
                               micro(kind, 'whole-smooth', micro_whole(kind), 'sipi.transmission-line/10').R,
                               rtol=1e-12, atol=0)


def test_microstrip_two_solve_average_misweights_one_rough_face():
    smooth = micro('single', 'whole-smooth-signal', dict(micro_whole('single'), reference=metal()),
                   'sipi.transmission-line/10')
    rough = micro('single', 'whole-rough-signal', dict(micro_whole('single', ROUGH), reference=metal()),
                  'sipi.transmission-line/10')
    for face in ('top', 'bottom'):
        per_face = micro('single', 'faces-' + face, micro_faces('single', **{face: ROUGH}))
        parts = per_face.conductor.factors.parts[:, 0, 0]
        share = parts[FACES.index(face)]/parts[:4].sum()
        np.testing.assert_allclose(per_face.R, smooth.R + share*(rough.R - smooth.R), rtol=1e-10, atol=0)
        average = (smooth.R + rough.R)/2
        np.testing.assert_allclose(average - per_face.R, (.5 - share)*(rough.R - smooth.R), rtol=1e-8, atol=0)


@pytest.mark.parametrize('kind', ['single', 'pair'])
def test_execution_records_the_bottom_ground_face_panel_line(kind):
    doc = micro_line(kind, micro_faces(kind, top=HURAY))
    out = execute_saved(doc.dumps())
    assert out['status'] == 'complete' and out['input'] == json.loads(doc.dumps())
    result = out['result']
    assert result['current_method'] == dict(method='panel',
                                            equivalent_schema='sipi.grounded-face-panel-transmission-line/1')
    solver = result['current_solver']
    assert solver['kind'] == 'grounded-rectangle-face-panels'
    assert result['conductor_boundaries']['labels'] == solver['labels'] == \
        [f'signal:{s}:{f}' for s in micro_names(kind) for f in FACES] + ['reference:bottom']
    direct = execute_saved(doc.equivalent_document().dumps())['result']
    assert {k: v for k, v in result.items() if k != 'current_method'} == direct
    # The whole-conductor record is the one the whole-conductor panel line writes, value for value.
    whole_doc = micro_line(kind, micro_whole(kind, HURAY), 'sipi.transmission-line/10')
    assert solver['whole_current'] == execute_saved(whole_doc.dumps())['result']['current_solver']
