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
from sipi.templates import microstrip, stripline, unbacked_coplanar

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
