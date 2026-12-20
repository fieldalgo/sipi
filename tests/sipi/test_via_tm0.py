# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Via as an axisymmetric TM0 document: identity with simcase (V1), consistency (V5), refusals."""
import json
import math
import os
from pathlib import Path

import numpy as np
import pytest
from scipy.constants import c as SPEED_OF_LIGHT, epsilon_0, mu_0

from sipi import Backdrill, Board, BoardVia, GroundViaRing, PlaneConductor, Via, ViaDielectric, ViaMetal, circle
from sipi.via_tm0 import LEAD_IN_WALL_RADII, analyze_via_tm0, refer_and_renormalise, via_tm0_document

MM = 1e-3
T = 35e-6


def four_layer(**changes):
    """four_layer_pads of the independent capacitance reference, ring of 8 at 1.17 mm."""
    args = dict(metals=[ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'plane'),
                        ViaMetal('L4', 'signal')],
                dielectrics=[ViaDielectric(.2*MM, 4.3), ViaDielectric(1.*MM, 4.5, .01), ViaDielectric(.2*MM, 4.3)],
                drill_diameter=.3*MM, pads={'L1': .6*MM, 'L4': .6*MM}, antipads={'L2': .8*MM, 'L3': .8*MM},
                ground_vias=GroundViaRing(8, 1.17*MM, .2*MM), entry='L1', exit='L4')
    args.update(changes)
    return Via(**args)


# ------------------------------------------------------------------ the document

def test_document_restates_the_via():
    via = four_layer()
    doc = via_tm0_document(via, [1e9, 2e9], metal_thickness=T)
    component = doc['geometry']['components']['via']
    wall = via.equivalent_radius().radius
    lead = LEAD_IN_WALL_RADII*wall
    assert component['domain'] == {'xmin': 0, 'xmax': round(wall*1e6, 6),
                                   'ymin': round((-T/2-lead)*1e6, 6), 'ymax': round((1.4*MM+T/2+lead)*1e6, 6)}
    features = {x['name']: x for x in component['features']}
    assert sorted(features) == ['barrel', 'dielectric_0', 'dielectric_1', 'dielectric_2', 'pad_L1', 'pad_L4',
                                'plane_L2', 'plane_L3']
    # Every metal is a centred slab of the metal thickness; planes reach the wall. The
    # document's lengths lie on the picometre grid, and simcase reads each as an exact number
    # of picometres, so the planes reach the wall exactly there; the sum of two such decimals
    # as binary doubles need not round back to xmax (it does not for macOS's ring radius).
    for name in ('pad_L1', 'pad_L4', 'plane_L2', 'plane_L3'):
        assert features[name]['material'] is None and features[name]['h'] == pytest.approx(T*1e6, abs=1e-6)
    pm = lambda micrometres: round(micrometres*1e6)
    for name in ('plane_L2', 'plane_L3'):
        assert pm(features[name]['x'])+pm(features[name]['w']) == pm(component['domain']['xmax'])
    assert features['pad_L1']['y']+features['pad_L1']['h']/2 == pytest.approx(1.4e3, abs=1e-6)
    # exp(+j omega t) eps_r (1 - j tan_delta) becomes {re, im} under exp(-i omega t).
    assert doc['materials']['dielectric_1'] == {'relative_permittivity': {'re': 4.5, 'im': 4.5*.01}}
    assert doc['materials']['dielectric_0'] == {'relative_permittivity': 4.3}
    assert doc['physics']['via'] == {'type': 'em.tm0_axisymmetric', 'ports': ['top', 'bottom'],
                                     'frequency': {'unit': 'Hz', 'values': [1e9, 2e9]}}
    finer = via_tm0_document(via, [1e9], metal_thickness=T, refinement=1)
    assert float(finer['mesh']['element_size'].split()[0]) == pytest.approx(
        float(doc['mesh']['element_size'].split()[0])/2, abs=1e-6)


@pytest.mark.parametrize('change,message', [
    (dict(entry='L1', exit='L3', pads={'L1': .6*MM, 'L3': .6*MM}, antipads={'L2': .8*MM, 'L4': .8*MM},
          metals=[ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'signal'),
                  ViaMetal('L4', 'plane')]), 'inner layer'),
    (dict(entry='L1', exit='L3', pads={'L1': .6*MM, 'L3': .6*MM}, antipads={'L2': .8*MM, 'L4': .8*MM},
          metals=[ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'signal'),
                  ViaMetal('L4', 'plane')], backdrill=Backdrill(.1*MM, .5*MM)), 'backdrilled'),
], ids=['inner-exit', 'backdrill'])
def test_unrepresentable_vias_are_refused_by_name(change, message):
    with pytest.raises(ValueError, match=message):
        via_tm0_document(four_layer(**change), [1e9], metal_thickness=T)


def test_board_thickness_and_band_refusals():
    board = BoardVia(**{k: getattr(four_layer(), k) for k in ('metals', 'dielectrics', 'drill_diameter', 'pads',
                                                               'antipads', 'ground_vias', 'entry', 'exit')},
                     board=Board(circle((0, 0), 6*MM), rim='shorted', via_position=(0, 0)))
    with pytest.raises(ValueError, match='sipi.via/2'):
        via_tm0_document(board, [1e9], metal_thickness=T)
    copper = BoardVia(**{k: getattr(four_layer(), k) for k in ('metals', 'dielectrics', 'drill_diameter', 'pads',
                                                                'antipads', 'ground_vias', 'entry', 'exit')},
                      plane_conductor=PlaneConductor(5.8e7, 35e-6))
    with pytest.raises(ValueError, match='perfect conductors'):
        via_tm0_document(copper, [1e9], metal_thickness=T)
    with pytest.raises(ValueError, match='every dielectric thickness'):
        via_tm0_document(four_layer(), [1e9], metal_thickness=.2*MM)
    with pytest.raises(ValueError, match='> 0 Hz'):
        via_tm0_document(four_layer(), [0., 1e9], metal_thickness=T)
    limit = next(x['limit_hz'] for x in four_layer().frequency_limit()[1] if x['criterion'] == 'return_loop')
    via_tm0_document(four_layer(), [limit], metal_thickness=T)
    with pytest.raises(ValueError, match='return_loop'):
        via_tm0_document(four_layer(), [limit*1.001], metal_thickness=T)
    with pytest.raises(ValueError, match='refinement'):
        via_tm0_document(four_layer(), [1e9], metal_thickness=T, refinement=4)


def test_reference_planes_and_renormalisation_restated():
    # Independent restatement: shift the planes, conjugate, then go through Z = Z0 (I+S)(I-S)^-1.
    rng = np.random.default_rng(7)
    f = np.array([1e8, 3e9])
    raw = rng.normal(size=(2, 2, 2))+1j*rng.normal(size=(2, 2, 2))
    raw = .3*(raw+raw.swapaxes(1, 2))
    z0, lead, zr = 124.84, 3.6e-3, 50.
    got = refer_and_renormalise(f, raw, z0, lead, zr)
    for k, x in enumerate(raw):
        beta = 2*np.pi*f[k]/SPEED_OF_LIGHT
        moved = np.conj(x)*np.exp(2j*beta*lead)
        z = z0*np.linalg.solve((np.eye(2)-moved).T, (np.eye(2)+moved).T).T
        expected = np.linalg.solve((z+zr*np.eye(2)).T, (z-zr*np.eye(2)).T).T
        assert np.max(abs(got[k]-expected)) < 1e-13
    # Matched reference: renormalisation is the identity.
    assert np.max(abs(refer_and_renormalise(f, raw, zr, 0., zr)-np.conj(raw))) < 1e-15


# ------------------------------------------------------------------ V1 identity, V5 consistency

@pytest.fixture(scope='module')
def solved():
    via = four_layer()
    return via, analyze_via_tm0(via, [1e7, 1e9, 3e9], metal_thickness=T)


def test_v1_engine_result_is_simcase_bit_for_bit(solved):
    import simcase
    via, result = solved
    direct = simcase.run(simcase.Document(via_tm0_document(via, [1e7, 1e9, 3e9], metal_thickness=T)), verbose=False)
    assert result.document == via_tm0_document(via, [1e7, 1e9, 3e9], metal_thickness=T)
    assert result.engine_ports == tuple(direct.ports) == ('top', 'bottom')
    assert np.array_equal(result.engine_scattering, direct.scattering_parameter)
    wall = via.equivalent_radius().radius
    z0 = math.sqrt(mu_0/epsilon_0)*math.log(wall/(.15*MM))/(2*np.pi)
    assert result.coax_impedance == pytest.approx(z0, rel=1e-15)
    assert np.max(abs(direct.characteristic_impedance-z0)) < 1e-9*z0
    restated = refer_and_renormalise(result.network.frequency, direct.scattering_parameter, z0,
                                     LEAD_IN_WALL_RADII*wall, 50.)
    assert np.max(abs(result.network.s-restated)) < 1e-13
    assert result.network.port_names == ('entry', 'exit')


def test_v5_reciprocal_and_passive(solved):
    s = solved[1].network.s
    assert np.max(abs(s-s.swapaxes(1, 2))) <= 1e-10
    absorbed = [np.linalg.eigvalsh(np.eye(2)-x.conj().T@x) for x in s]
    assert min(map(min, absorbed)) >= -1e-10


def test_swapped_ports_reverse_the_network(solved):
    via, result = solved
    swapped = analyze_via_tm0(four_layer(entry='L4', exit='L1'), [1e7, 1e9, 3e9], metal_thickness=T)
    assert np.array_equal(swapped.engine_scattering, result.engine_scattering)
    assert np.array_equal(swapped.network.s, result.network.s[:, ::-1, ::-1])
    record = result.record()
    assert record['schema'] == 'sipi.via-tm0-result/1' and record['f_max_hz'] == result.f_max


def test_every_mesh_control_selects_something():
    # Post hoc (added after the comparisons above were run): a control whose selector resolves to
    # nothing is accepted silently by the engine, so removing any one control must change the mesh.
    import copy
    import simcase
    doc = via_tm0_document(four_layer(), [1e9], metal_thickness=T)
    nodes = len(simcase.run(simcase.Document(doc), verbose=False).mesh.nodes)
    for k in range(len(doc['mesh']['controls'])):
        reduced = copy.deepcopy(doc)
        reduced['mesh']['controls'].pop(k)
        assert len(simcase.run(simcase.Document(reduced), verbose=False).mesh.nodes) != nodes


# ------------------------------------------------------------------ V2 against the via model (heavy)

def _v2_vias():
    record = json.loads((Path(__file__).with_name('reference_values')/'scikit_fem'/'via_axisymmetric.json').read_text())
    rows = {r['case']['name']: r['case'] for r in record['cases']}

    def reference(case, pads, exit):
        metals = [ViaMetal(n, 'plane' if n in case['antipads'] else 'signal') for n in case['metals']]
        dielectrics = [ViaDielectric(t, e) for t, e in zip(case['thickness'], case['eps_r'])]
        return Via(metals, dielectrics, case['drill_diameter'], pads, case['antipads'],
                   GroundViaRing(8, 1.3*case['wall_radius'], .2*MM), 'L1', exit)
    four, eight = rows['four_layer_pads'], rows['through_8layer_stub']
    return {'four_layer_pads': reference(four, four['pads'], 'L4'),
            'through_8layer_L1_L8': reference(eight, {'L1': .5*MM, 'L8': .5*MM}, 'L8'),
            'board_example': Via([ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'plane'),
                                  ViaMetal('L4', 'signal')],
                                 [ViaDielectric(.15*MM, 4., .01), ViaDielectric(.4*MM, 4., .01),
                                  ViaDielectric(.15*MM, 4., .01)],
                                 .25*MM, {'L1': .5*MM, 'L4': .5*MM}, {'L2': .7*MM, 'L3': .7*MM},
                                 GroundViaRing(4, .6*MM, .25*MM), 'L1', 'L4')}


def _without_end_capacitance(network, end, z_ref=50.):
    """The via model's S with its end capacitance (top, bottom) removed as a shunt at each port."""
    eye = np.eye(2)
    w = 2*np.pi*network.frequency
    out = []
    for k, s in enumerate(network.s):
        y = np.linalg.solve((eye+s).T, (eye-s).T).T/z_ref
        y -= np.diag([1j*w[k]*end[0], 1j*w[k]*end[1]])
        out.append(np.linalg.solve((eye+z_ref*y).T, (eye-z_ref*y).T).T)
    return np.array(out)


# Refinement 2 takes 18-98 minutes per case on four cores; defined only when asked for.
if os.environ.get('SIPI_VIA_TM0_V2') == '1':
    @pytest.mark.parametrize('name', ['four_layer_pads', 'through_8layer_L1_L8', 'board_example'])
    def test_v2_matches_the_via_model_below_a_quarter_of_f_max(name):
        via = _v2_vias()[name]
        f_max = via.frequency_limit()[0]
        f = np.linspace(f_max/40, f_max, 21)
        f = f[f <= f_max/4*(1+1e-12)]
        model = via.analyze(f)
        reference = _without_end_capacitance(model.network, model.end_capacitance)
        tm0 = analyze_via_tm0(via, f, metal_thickness=T, refinement=2).network.s
        d21, d11 = abs(tm0[:, 1, 0]-reference[:, 1, 0]), abs(tm0[:, 0, 0]-reference[:, 0, 0])
        print(name, 'max |dS21|', d21.max(), 'max |dS11|', d11.max())
        assert d21.max() <= .02 and d11.max() <= .02
