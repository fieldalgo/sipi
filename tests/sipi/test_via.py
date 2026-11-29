# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""sipi.via/1: exact references (V1), independent FEM (V4), internal consistency (V7)."""
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import pytest
from scipy.constants import epsilon_0
from crosscheck import require_tool
from sipi.via import CAVITY_WARNING
from sipi import (Backdrill, GroundViaRing, LineNetwork, Via, ViaDielectric, ViaDocument, ViaMetal,
                  ground_ring_equivalent_radius)

MM = 1e-3
REFERENCE = Path(__file__).with_name('reference_values')/'scikit_fem'


def four_layer(*, tan=0., ring=None, entry='L1', exit='L4'):
    """Symmetric 4-layer board: two planes, a 1 mm core and a through via."""
    return Via([ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'plane'), ViaMetal('L4', 'signal')],
               [ViaDielectric(.2*MM, 4.3, tan), ViaDielectric(1.*MM, 4.5, tan), ViaDielectric(.2*MM, 4.3, tan)],
               .3*MM, {'L1': .6*MM, 'L4': .6*MM}, {'L2': .8*MM, 'L3': .8*MM},
               ring or GroundViaRing(4, 1.*MM, .3*MM), entry, exit)


def stub_via(*, tan=0.):
    """Six layers, exit on L3: the barrel below L3 is an open stub through two planes."""
    metals = [ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'signal'),
              ViaMetal('L4', 'plane'), ViaMetal('L5', 'plane'), ViaMetal('L6', 'signal')]
    dielectrics = [ViaDielectric(t, e, tan) for t, e in
                   [(.1*MM, 3.7), (.2*MM, 4.0), (.3*MM, 4.2), (.2*MM, 4.0), (.1*MM, 3.7)]]
    return Via(metals, dielectrics, .25*MM, {'L1': .5*MM, 'L3': .5*MM},
               {'L2': .7*MM, 'L4': .7*MM, 'L5': .7*MM}, GroundViaRing(6, 1.*MM, .25*MM), 'L1', 'L3')


@pytest.fixture(scope='module')
def through():
    f = np.array([0., 1e7, 1e8, 1e9, 3e9, 6e9])
    return four_layer().analyze(f), four_layer(tan=.02).analyze(f)


@pytest.fixture(scope='module')
def stub():
    return stub_via().analyze(np.array([0., 1e7, 1e9, 3e9, 6e9]))


# ------------------------------------------------------------------ V1 exact

@pytest.mark.parametrize('drill,ring', [(.25*MM, GroundViaRing(1, 1.*MM, .25*MM)),
                                        (.2*MM, GroundViaRing(1, .6*MM, .3*MM))], ids=['equal', 'unequal'])
def test_ring_fem_matches_the_two_cylinder_formula(drill, ring):
    exact = ground_ring_equivalent_radius(drill, ring)
    assert exact.method == 'acosh'
    a, b, d = drill/2, ring.drill_diameter/2, ring.ring_radius
    assert math.log(exact.radius/a) == pytest.approx(math.acosh((d*d-a*a-b*b)/(2*a*b)), rel=1e-14)
    errors = []
    for level in (0, 1):
        fem = ground_ring_equivalent_radius(drill, ring, refinement=level, method='fem')
        assert fem.method == 'fem2d' and fem.mesh_nodes > 0
        errors.append(abs(math.log(fem.radius/a)/math.log(exact.radius/a)-1))
    print('ring acosh vs 2D FEM, relative ln error by level', errors)
    assert errors[0] < 2e-3 and errors[1] < errors[0]


@pytest.mark.parametrize('count', [3, 6])
def test_ring_fem_approaches_the_thin_wire_limit(count):
    # Line charges: ln(r_eq/a) = ln(R/a) - ln(N b/R)/N, exact as a, b -> 0.
    a, ring_radius, b = .05*MM, 1.*MM, .01*MM
    fem = ground_ring_equivalent_radius(2*a, GroundViaRing(count, ring_radius, 2*b))
    thin = math.log(ring_radius/a)-math.log(count*b/ring_radius)/count
    assert math.log(fem.radius/a) == pytest.approx(thin, rel=2e-3)


def test_uniform_middle_section_is_the_exact_coaxial_capacitance():
    # No planes; pads only at the ends. 1 mm sections are > 7 decay lengths
    # (wall-a)/pi from the pads, so the middle two are coaxial: 2 pi eps h/ln(w/a).
    metals = [ViaMetal(f'L{i}', 'signal') for i in range(1, 6)]
    via = Via(metals, [ViaDielectric(1.*MM, 4.)]*4, .3*MM, {'L1': .4*MM, 'L5': .4*MM}, {},
              GroundViaRing(8, 1.*MM, .2*MM), 'L1', 'L5')
    wall = .6*MM
    result = via.capacitance(wall)
    exact = 2*np.pi*epsilon_0*4.*1.*MM/math.log(wall/.15e-3)
    for value in result.sections[1:3]:
        assert value == pytest.approx(exact, rel=1e-3)
    assert result.sections[0] > exact and result.sections[3] > exact
    assert result.sections[0] == pytest.approx(result.sections[3], rel=1e-3)
    # The coaxial baseline is the same formula, so the middle excess vanishes.
    assert result.coaxial[1] == pytest.approx(exact, rel=1e-14)
    assert max(abs(x) for x in result.excess[1:3]) < 1e-3*exact
    assert min(result.excess[0], result.excess[3]) > 0


def pad_stack(pad, h, antipad=.6*MM):
    """Pad on L1 over a thin dielectric h to the L2 plane; antipad under the pad."""
    return Via([ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'signal')],
               [ViaDielectric(h, 4.), ViaDielectric(.5*MM, 4.)], .2*MM, {'L1': pad, 'L3': .4*MM},
               {'L2': antipad}, GroundViaRing(8, 3.*MM, .2*MM), 'L1', 'L3')


def test_pad_and_antipad_excess_approach_the_parallel_plate_limit():
    # Growing the pad radius from 0.6 to 0.8 mm, or the antipad from 0.3 to
    # 0.45 mm, changes the overlap area A; the excess changes by eps A / h plus
    # the field above the pad, a relative term proportional to h. Measured:
    # pad ratio 1.0604 (h = 50 um), 1.0321 (25 um); extrapolated 1.0037.
    # Only the pad case has a clean area limit; see the antipad note below.
    wall, eps = 2.*MM, 4.*epsilon_0
    ratios = []
    for h in (.05*MM, .025*MM):
        small, large = (pad_stack(d, h).capacitance(wall) for d in (1.2*MM, 1.6*MM))
        plate = eps*np.pi*((.8*MM)**2-(.6*MM)**2)/h
        ratios.append((large.excess[0]-small.excess[0])/plate)
        assert large.sections[1] == pytest.approx(small.sections[1], rel=1e-3)
    print('pad excess / parallel plate by h', ratios)
    assert 0 < ratios[1]-1 < .6*(ratios[0]-1)
    assert abs(2*ratios[1]-ratios[0]-1) < 1e-2
    wide = pad_stack(1.2*MM, .05*MM, antipad=.9*MM).capacitance(wall)
    narrow = pad_stack(1.2*MM, .05*MM).capacitance(wall)
    plate = eps*np.pi*((.45*MM)**2-(.3*MM)**2)/(.05*MM)
    ratio = (narrow.excess[0]-wide.excess[0])/plate
    print('antipad excess / parallel plate', ratio)
    # Opening the antipad removes plate area but adds hole perimeter, whose
    # edge fringing returns part of it: measured 0.80 of the plate term here.
    assert .7 < ratio < 1


def test_air_lid_truncation_is_negligible(monkeypatch):
    # Default air of 2 wall radii vs 8: measured -5.6e-6 total, -1.1e-5 end
    # sections, against a 0.15 % discretization error (V4) at refinement 0.
    import sipi.via as module
    row = next(r for r in RECORD['cases'] if r['case']['name'] == 'four_layer_pads')
    via, wall = _reference_via(row['case']), row['case']['wall_radius']
    default = via.capacitance(wall)
    monkeypatch.setattr(module, '_AIR_HEIGHT', 8.)
    tall = via.capacitance(wall)
    discretization = abs(default.capacitance/row['capacitance_f']-1)
    change = max(abs(np.array(default.sections)/np.array(tall.sections)-1))
    print('air lid 2 vs 8 wall radii', change, 'discretization', discretization)
    assert change < discretization/10


def test_low_frequency_limit_is_series_inductance_and_total_shunt_capacitance(through, stub):
    # S11 -> j omega (L_through/Z0 - C_total Z0)/2 for an electrically small via.
    for result, index in ((through[0], 1), (stub, 1)):
        omega = 2*np.pi*result.network.frequency[index]
        through_l = sum(s.inductance for s in result.sections if s.role == 'through')
        expected = .5j*omega*(through_l/50-result.capacitance*50)
        assert result.network.s[index, 0, 0] == pytest.approx(expected, rel=2e-3)
    s = through[0].network.s[0]
    assert np.allclose(s, [[0, 1], [1, 0]], atol=1e-14)


# ------------------------------------------------------------------ V4 independent FEM

def _reference_via(case):
    metals = [ViaMetal(n, 'plane' if n in case['antipads'] else 'signal') for n in case['metals']]
    dielectrics = [ViaDielectric(t, e) for t, e in zip(case['thickness'], case['eps_r'])]
    entry, exit = case['pads']
    backdrill = (Backdrill(case['backdrill_depth'], case['backdrill_diameter'])
                 if 'backdrill_depth' in case else None)
    return Via(metals, dielectrics, case['drill_diameter'], case['pads'], case['antipads'],
               GroundViaRing(8, 1.3*case['wall_radius'], .2*MM), entry, exit, backdrill)


RECORD = json.loads((REFERENCE/'via_axisymmetric.json').read_text())


@pytest.mark.parametrize('row', RECORD['cases'], ids=[row['case']['name'] for row in RECORD['cases']])
def test_capacitance_matches_the_independent_p2_reference(row):
    # Stored scikit-fem P2 values (last refinement change <= 3e-5); see the generator.
    assert row['last_refinement_change'] < 1e-4
    result = _reference_via(row['case']).capacitance(row['case']['wall_radius'])
    total = result.capacitance/row['capacitance_f']-1
    sections = np.array(result.sections)/np.array(row['sections_f'])-1
    print(row['case']['name'], 'total', total, 'sections', sections)
    assert abs(total) < 2e-3
    assert np.max(abs(sections)) < 5e-3
    assert result.energy_capacitance == pytest.approx(result.capacitance, rel=1e-9)


def test_refinement_converges_towards_the_reference():
    row = next(r for r in RECORD['cases'] if r['case']['name'] == 'four_layer_pads')
    via = _reference_via(row['case'])
    results = [via.capacitance(row['case']['wall_radius'], refinement=k) for k in (0, 1)]
    errors = [abs(r.capacitance/row['capacitance_f']-1) for r in results]
    excess = np.array([r.excess for r in results])
    change = np.max(abs(excess[1]/excess[0]-1))
    print('four_layer_pads error by refinement', errors, 'pad/antipad excess change', change)
    assert errors[1] < errors[0]/2
    assert np.all(excess > 0) and change < 1e-2


def test_reference_generator_replays_the_stored_value():
    require_tool('scikit-fem')
    import importlib.metadata as metadata
    if metadata.version('scikit-fem') != RECORD['tool_version']:
        pytest.fail(f"stored reference needs scikit-fem=={RECORD['tool_version']}")
    spec = importlib.util.spec_from_file_location('via_axisymmetric', REFERENCE/'via_axisymmetric.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    row = next(r for r in RECORD['cases'] if r['case']['name'] == 'four_layer_pads')
    stored = next(level for level in row['levels'] if level['level'] == 1)
    total, sections, dofs = module.solve(row['case'], 1)
    assert dofs == stored['dofs']
    assert total == pytest.approx(stored['capacitance_f'], rel=1e-9)
    assert sections == pytest.approx(stored['sections_f'], rel=1e-9)


# ------------------------------------------------------------------ V7 consistency

def test_charge_equals_energy_and_sections_sum_to_the_total(through, stub):
    for result in (*through, stub):
        assert result.energy_capacitance == pytest.approx(result.capacitance, rel=1e-9)
        assert sum(s.capacitance for s in result.sections) == pytest.approx(result.capacitance, rel=1e-12)


def test_reciprocity_lossless_unitarity_and_lossy_passivity(through, stub):
    lossless, lossy = through
    for result in (lossless, stub):
        s = result.network.s
        assert np.max(abs(s-s.swapaxes(1, 2))) < 1e-12
        gram = np.einsum('fji,fjk->fik', s.conj(), s)
        assert np.max(abs(gram-np.eye(2))) < 1e-10
    s = lossy.network.s
    assert np.max(abs(s-s.swapaxes(1, 2))) < 1e-12
    absorbed = [np.linalg.eigvalsh(np.eye(2)-x.conj().T@x) for x in s]
    assert min(map(min, absorbed)) > -1e-12 and max(map(max, absorbed[1:])) > 0


def test_mirror_symmetric_board_has_equal_port_reflections(through):
    s = through[0].network.s
    assert np.max(abs(s[:, 0, 0]-s[:, 1, 1])) < 1e-3*np.max(abs(s[:, 0, 0]))
    sections = through[0].sections
    assert sections[0].capacitance == pytest.approx(sections[-1].capacitance, rel=1e-3)


def test_swapping_entry_and_exit_reverses_the_ports_exactly(through):
    swapped = four_layer(entry='L4', exit='L1').analyze(through[0].network.frequency)
    assert np.array_equal(swapped.network.s, through[0].network.s[:, ::-1, ::-1])
    assert swapped.network.port_names == ('entry', 'exit')


def test_dielectric_loss_weights_and_sections(through, stub):
    lossy = through[1]
    for section in lossy.sections:
        assert 0 < section.loss_tangent <= .02+1e-15
    # The core section's field lies in the lossy core; end sections share air.
    assert lossy.sections[1].loss_tangent == pytest.approx(.02, rel=1e-6)
    assert lossy.sections[0].loss_tangent < .02
    roles = [s.role for s in stub.sections]
    assert roles == ['through', 'through', 'stub', 'stub', 'stub']
    assert all(s.loss_tangent == 0 for s in stub.sections)


def test_stub_lowers_transmission_towards_its_quarter_wave(stub):
    # The 0.6 mm open stub resonates far above f_max; within the band its
    # shunt capacitance still makes |S21| fall monotonically with frequency.
    s21 = abs(stub.network.s[:, 1, 0])
    assert np.all(np.diff(s21) < 0)


def test_end_capacitance_is_an_exact_share_of_the_total(through, stub):
    # The field beyond the barrel ends (air above/below the board, inside the
    # coaxial wall) is part of the end sections; it is reported, not removed.
    from sipi.via import _cell_charge
    via = four_layer()
    coords, triangles, _, _, signal, solution = via._solve(through[0].equivalent_radius.radius, 0)
    cells = _cell_charge(coords, triangles, signal, solution)
    assert cells.sum() == pytest.approx(through[0].capacitance, rel=1e-12)
    top, bottom = through[0].end_capacitance
    print('end capacitance four-layer fF', top*1e15, bottom*1e15, 'share', top/through[0].capacitance)
    assert top == pytest.approx(bottom, rel=1e-3)          # mirror-symmetric board
    assert 0 < top < through[0].sections[0].capacitance
    record = through[0].record()
    assert record['end_capacitance_f'] == dict(top=top, bottom=bottom)
    assert 'pad layer' in record['port_reference']
    top, bottom = stub.end_capacitance
    print('end capacitance stub via fF', top*1e15, bottom*1e15)
    assert 0 < bottom < top < stub.sections[0].capacitance


def test_result_record_is_json_and_names_f_max(through):
    record = through[0].record()
    text = json.dumps(record, allow_nan=False)
    assert json.loads(text)['schema'] == 'sipi.via-result/1'
    assert record['f_max_hz'] == min(rule['limit_hz'] for rule in record['f_max_basis'])
    assert {rule['criterion'] for rule in record['f_max_basis']} == {'return_loop', 'section_length'}
    assert record['equivalent_radius_method'] == 'fem2d'
    assert isinstance(through[0].network, LineNetwork)
    # Ring radius 1.0 mm: the cavity warning plus the inductance warning.
    assert record['warnings'][0] == CAVITY_WARNING and len(record['warnings']) == 2
    assert 'underestimates the inductance' in record['warnings'][1]
    assert through[0].warnings == tuple(record['warnings'])


def test_large_ring_warning_threshold():
    small = four_layer(ring=GroundViaRing(4, .99*MM, .3*MM))
    assert small.model_warnings() == (CAVITY_WARNING,)
    assert len(four_layer(ring=GroundViaRing(4, 1.*MM, .3*MM)).model_warnings()) == 2


# ------------------------------------------------------------------ strict inputs

def test_frequencies_above_f_max_are_rejected_before_meshing():
    via = four_layer()
    f_max, basis = via.frequency_limit()
    assert f_max == pytest.approx(3e8/math.sqrt(4.5)/(10*2.3*MM), rel=1e-3)
    with pytest.raises(ValueError, match='f_max'):
        via.analyze([1e9, 1.01*f_max])
    with pytest.raises(ValueError, match='return_loop'):
        ViaDocument(via, [1.01*f_max])
    ViaDocument(via, [f_max])


def test_distant_ground_via_lowers_f_max_to_hundreds_of_megahertz():
    far = four_layer(ring=GroundViaRing(4, 10*MM, .3*MM))
    assert 5e8 < far.frequency_limit()[0] < 1e9


def test_open_ring_through_a_plane_pair_cavity_is_rejected():
    # Three return vias do not suppress the cavity either (full-wave: |dS21|
    # 0.60 near 9.4 GHz on an 8 mm board, below f_max); four are required.
    for count in (1, 2, 3):
        with pytest.raises(ValueError, match='plane-pair cavity.*fewer than four.*at least four'):
            four_layer(ring=GroundViaRing(count, 1.*MM, .3*MM))
    four_layer(ring=GroundViaRing(4, 1.*MM, .3*MM))
    # One plane, no cavity: a single ground via is accepted.
    via = Via([ViaMetal('top', 'signal'), ViaMetal('gnd', 'plane'), ViaMetal('bot', 'signal')],
              [ViaDielectric(.2*MM, 4.), ViaDielectric(.2*MM, 4.)], .2*MM, {'top': .4*MM, 'bot': .4*MM},
              {'gnd': .5*MM}, GroundViaRing(1, .6*MM, .3*MM), 'top', 'bot')
    assert via.equivalent_radius().method == 'acosh'
    # Without a cavity only the always-on cavity warning applies (ring 0.6 mm).
    assert via.model_warnings() == (CAVITY_WARNING,)


def bad(**changes):
    base = dict(metals=[ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'plane'),
                        ViaMetal('L4', 'signal')],
                dielectrics=[ViaDielectric(.2*MM, 4.3), ViaDielectric(1.*MM, 4.5), ViaDielectric(.2*MM, 4.3)],
                drill_diameter=.3*MM, pads={'L1': .6*MM, 'L4': .6*MM}, antipads={'L2': .8*MM, 'L3': .8*MM},
                ground_vias=GroundViaRing(4, 1.*MM, .3*MM), entry='L1', exit='L4', backdrill=None)
    base.update(changes)
    return Via(**base)


@pytest.mark.parametrize('changes,message', [
    (dict(pads={'L1': .6*MM}), 'exit layer'),
    (dict(pads={'L1': .6*MM, 'L4': .6*MM, 'L2': .6*MM}), 'plane layer'),
    (dict(pads={'L1': .3*MM, 'L4': .6*MM}), 'larger than drill'),
    (dict(antipads={'L2': .8*MM}), 'needs an antipad'),
    (dict(antipads={'L2': .8*MM, 'L3': .8*MM, 'L1': .8*MM}), 'signal layer'),
    (dict(antipads={'L2': .8*MM, 'L3': .8*MM, 'L9': .8*MM}), 'unknown metal'),
    (dict(entry='L4'), 'different layers'),
    (dict(entry='L2'), 'signal layer'),
    (dict(dielectrics=[ViaDielectric(.2*MM, 4.3)]*2), 'between each pair'),
    (dict(metals=[ViaMetal('L1', 'signal')]*4), 'unique'),
    (dict(ground_vias=GroundViaRing(4, .5*MM, .3*MM)), 'outside every pad'),
    (dict(backdrill=Backdrill(.3*MM, .5*MM)), 'port layer'),
    (dict(backdrill=Backdrill(.1*MM, .25*MM)), 'backdrill diameter'),
    (dict(drill_diameter=True), 'finite real'),
], ids=lambda x: x if isinstance(x, str) else None)
def test_invalid_geometry_is_rejected(changes, message):
    with pytest.raises(ValueError, match=message):
        bad(**changes)


@pytest.mark.parametrize('factory,message', [
    (lambda: ViaDielectric(.1*MM, .9), 'eps_r'),
    (lambda: ViaDielectric(-.1*MM, 4.), 'thickness'),
    (lambda: ViaDielectric(.1*MM, 4., 1.), 'tan_delta'),
    (lambda: ViaMetal('L1', 'power'), 'role'),
    (lambda: ViaMetal(' ', 'signal'), 'name'),
    (lambda: GroundViaRing(True, 1.*MM, .3*MM), 'count'),
    (lambda: GroundViaRing(0, 1.*MM, .3*MM), 'count'),
    (lambda: GroundViaRing(8, .3*MM, .3*MM), 'overlap'),
    (lambda: Backdrill(0., .4*MM), 'depth'),
    (lambda: four_layer().analyze([1e9], refinement=4), 'refinement'),
    (lambda: four_layer().analyze([1e9], z_ref=0), 'z_ref'),
    (lambda: four_layer().analyze([2e9, 1e9]), 'increasing'),
    (lambda: four_layer().capacitance(.35*MM), 'equivalent radius'),
    (lambda: ground_ring_equivalent_radius(.3*MM, GroundViaRing(1, .2*MM, .2*MM)), 'touch'),
], ids=['eps', 'thickness', 'tan', 'role', 'name', 'bool-count', 'zero-count', 'overlap', 'depth',
        'refinement', 'z_ref', 'order', 'wall', 'touch'])
def test_invalid_parts_are_rejected(factory, message):
    with pytest.raises(ValueError, match=message):
        factory()


def test_backdrill_pad_in_the_hole_and_small_antipad_are_rejected():
    stub = stub_via()
    kwargs = dict(metals=stub.metals, dielectrics=stub.dielectrics, drill_diameter=stub.drill_diameter,
                  antipads=stub.antipads, ground_vias=stub.ground_vias, entry='L1', exit='L3')
    with pytest.raises(ValueError, match='backdrilled hole'):
        Via(pads={'L1': .5*MM, 'L3': .5*MM, 'L6': .5*MM}, backdrill=Backdrill(.35*MM, .4*MM), **kwargs)
    with pytest.raises(ValueError, match='larger than the backdrill'):
        Via(pads={'L1': .5*MM, 'L3': .5*MM}, backdrill=Backdrill(.35*MM, .75*MM), **kwargs)
    drilled = Via(pads={'L1': .5*MM, 'L3': .5*MM}, backdrill=Backdrill(.35*MM, .4*MM), **kwargs)
    assert drilled.section_boundaries()[-1] == .35*MM
    assert [round(x/MM, 12) for x in drilled.section_boundaries()] == [.9, .8, .6, .35]


# ------------------------------------------------------------------ document

def test_document_round_trip_and_replay(through):
    document = ViaDocument(four_layer(), through[0].network.frequency.tolist())
    text = document.dumps()
    restored = ViaDocument.loads(text)
    assert restored.dumps() == text
    data = json.loads(text)
    assert data['schema'] == 'sipi.via/1' and data['mesh'] == {'refinement': 0}
    replay = restored.analyze()
    assert np.array_equal(replay.network.s, through[0].network.s)
    assert replay.record() == through[0].record()


@pytest.mark.parametrize('edit,message', [
    (lambda d: d.update(schema='sipi.via/2'), 'schema'),
    (lambda d: d.update(length_unit='mm'), 'length unit'),
    (lambda d: d.update(extra=1), 'unknown fields'),
    (lambda d: d.pop('backdrill'), 'missing'),
    (lambda d: d['ground_vias'].update(count=1.0), 'count'),
    (lambda d: d['stackup']['metals'][0].update(kind='x'), 'unknown fields'),
    (lambda d: d['mesh'].update(refinement=-1), 'refinement'),
    (lambda d: d.update(frequency_hz=[1e9, 1e12]), 'f_max'),
    (lambda d: d.update(pads=[]), 'object'),
    (lambda d: d['ports'].update(exit='L2'), 'signal layer'),
], ids=['schema', 'unit', 'extra', 'missing', 'float-count', 'metal-field', 'refinement', 'band', 'pads',
        'port'])
def test_document_rejects_invalid_input(edit, message):
    data = ViaDocument(four_layer(), [1e9]).to_dict()
    edit(data)
    with pytest.raises(ValueError, match=message):
        ViaDocument.from_dict(data)


def test_document_rejects_duplicate_keys_and_nonfinite_numbers():
    text = ViaDocument(four_layer(), [1e9]).dumps()
    with pytest.raises(ValueError, match='duplicate'):
        ViaDocument.loads(text.replace('"reference_ohms": 50.0', '"reference_ohms": 50.0, "reference_ohms": 50.0'))
    with pytest.raises(ValueError, match='nonfinite'):
        ViaDocument.loads(text.replace('"reference_ohms": 50.0', '"reference_ohms": NaN'))
