# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""sipi.differential-via/1: independent 2D reference, limits, symmetry and consistency."""
import json
import math
from pathlib import Path

import numpy as np
import pytest
from scipy.constants import epsilon_0, mu_0
from sipi import (DifferentialVia, DifferentialViaDocument, GroundViaRing, LineNetwork, Via,
                  ViaDielectric, ViaDocument, ViaMetal, ViaSection, pair_capacitance_2d)
from sipi.via import _assemble as single_assemble

MM = 1e-3
REFERENCE = Path(__file__).with_name('reference_values')/'scikit_fem'
RECORD = json.loads((REFERENCE/'via_pair_2d.json').read_text())


def pair(*, pitch=1.*MM, ring=None, tan=0., entry='L1', exit='L4'):
    return DifferentialVia(
        metals=[ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'plane'), ViaMetal('L4', 'signal')],
        dielectrics=[ViaDielectric(.2*MM, 4.3, tan), ViaDielectric(1.*MM, 4.5, tan), ViaDielectric(.2*MM, 4.3, tan)],
        drill_diameter=.25*MM, pads={'L1': .45*MM, 'L4': .45*MM}, antipads={'L2': .7*MM, 'L3': .7*MM},
        ground_vias=ring or GroundViaRing(6, 1.4*MM, .25*MM), entry=entry, exit=exit, pitch=pitch)


def stub_pair(*, pitch=1.*MM, ring=None):
    """Exit on L3: the barrels below L3 form a coupled open stub through two planes."""
    metals = [ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'signal'),
              ViaMetal('L4', 'plane'), ViaMetal('L5', 'plane'), ViaMetal('L6', 'signal')]
    dielectrics = [ViaDielectric(t, e, .015) for t, e in
                   [(.1*MM, 3.7), (.2*MM, 4.0), (.3*MM, 4.2), (.2*MM, 4.0), (.1*MM, 3.7)]]
    return DifferentialVia(metals=metals, dielectrics=dielectrics, drill_diameter=.25*MM,
                           pads={'L1': .45*MM, 'L3': .45*MM}, antipads={'L2': .7*MM, 'L4': .7*MM, 'L5': .7*MM},
                           ground_vias=ring or GroundViaRing(8, 1.4*MM, .25*MM), entry='L1', exit='L3',
                           pitch=pitch)


F = np.array([0., 1e7, 1e9, 3e9])


@pytest.fixture(scope='module')
def lossless():
    return pair().analyze(F)


@pytest.fixture(scope='module')
def stubbed():
    return stub_pair().analyze(F)


# ------------------------------------------------------------------ V4 independent 2D FEM

@pytest.mark.parametrize('row', RECORD['cases'], ids=[row['case']['name'] for row in RECORD['cases']])
def test_pair_capacitance_matches_the_independent_p2_reference(row):
    # Stored scikit-fem P2 values on an independent Delaunay mesh (last
    # refinement change <= 4e-5). Measured at refinement 0: self +0.080..0.087 %,
    # mutual +0.13..0.15 %; refinement 1 cuts both about fourfold.
    case = row['case']
    assert row['last_refinement_change'] < 1e-4
    reference = np.array(row['matrix_f_per_m'])
    ring = GroundViaRing(case['count'], case['ring_radius'], 2*case['b'])
    result = pair_capacitance_2d(2*case['a'], case['pitch'], ring)
    self_error = result.matrix[0, 0]/reference[0, 0]-1
    mutual_error = result.matrix[0, 1]/reference[0, 1]-1
    print(case['name'], 'self', self_error, 'mutual', mutual_error, 'asymmetry', result.asymmetry)
    assert abs(self_error) < 1.5e-3 and abs(mutual_error) < 2.5e-3
    assert result.asymmetry < 1e-4


def test_pair_capacitance_converges_towards_the_reference():
    row = RECORD['cases'][0]
    case, reference = row['case'], np.array(row['matrix_f_per_m'])
    ring = GroundViaRing(case['count'], case['ring_radius'], 2*case['b'])
    errors = [np.max(abs(pair_capacitance_2d(2*case['a'], case['pitch'], ring, refinement=k).matrix/reference-1))
              for k in (0, 1)]
    print('pair 2D error by refinement', errors)
    assert errors[1] < errors[0]/2


# ------------------------------------------------------------------ limits

def test_coupling_vanishes_as_the_pitch_grows():
    # Ring 0.9 mm outside each barrel, ground vias about 0.8 mm apart.
    couplings = []
    for pitch in (1*MM, 2*MM, 4*MM, 8*MM):
        radius = pitch/2+.9*MM
        ring = GroundViaRing(math.ceil(2*math.pi*radius/(.8*MM)), radius, .25*MM)
        couplings.append(pair_capacitance_2d(.25*MM, pitch, ring).coupling)
    print('C12/C11 by pitch', couplings)
    assert all(-1 < c < 0 for c in couplings)
    assert all(abs(b) < abs(a)/2 for a, b in zip(couplings, couplings[1:]))
    assert abs(couplings[-1]) < .01


def single_path(result):
    """Two-port from the pair's own diagonal: what the p barrel would be alone."""
    f = result.network.frequency
    a = .25*MM/2
    inductance = mu_0/(2*np.pi)*math.log(result.self_radius.radius/a)
    sections = [ViaSection(s.top, s.bottom, s.role, s.capacitance[0, 0], inductance*s.length, s.loss_tangent)
                for s in result.sections]
    roles = [s.role for s in sections]
    upper, lower = roles.index('through'), len(roles)-roles[::-1].index('through')
    return single_assemble(f, sections, upper, lower, inductance, 50.)


def test_wide_pair_reduces_to_two_single_vias():
    f = np.array([1e7, 3e8, 1e9])
    differences = []
    for pitch in (2*MM, 8*MM):
        radius = pitch/2+.9*MM
        ring = GroundViaRing(math.ceil(2*math.pi*radius/(.8*MM)), radius, .25*MM)
        result = pair(pitch=pitch, ring=ring).analyze(f)
        alone = single_path(result).s
        s = result.network.s
        p_path = s[:, [0, 2]][:, :, [0, 2]]
        crosstalk = max(np.max(abs(s[:, 0, [1, 3]])), np.max(abs(s[:, 2, [1, 3]])))
        differences.append((float(np.max(abs(p_path-alone))), float(crosstalk)))
    print('pair p-path vs single via, crosstalk', differences)
    assert differences[1][0] < differences[0][0]/2 and differences[1][1] < differences[0][1]/2
    assert differences[1][0] < 5e-3


# ------------------------------------------------------------------ V7 consistency and V1 limits

def test_symmetric_pair_has_no_mode_conversion(lossless, stubbed):
    for result in (lossless, stubbed):
        mixed = result.mixed_mode()
        assert mixed.port_names == ('d_near', 'd_far', 'c_near', 'c_far')
        assert np.max(abs(mixed.s[:, :2, 2:])) < 1e-12
        assert np.max(abs(mixed.s[:, 2:, :2])) < 1e-12
        s = result.network.s
        assert np.max(abs(s[:, 0, 0]-s[:, 1, 1])) < 1e-12 and np.max(abs(s[:, 0, 2]-s[:, 1, 3])) < 1e-12


def test_reciprocity_unitarity_and_passivity(lossless, stubbed):
    s = lossless.network.s
    assert np.max(abs(s-s.swapaxes(1, 2))) < 1e-12
    gram = np.einsum('fji,fjk->fik', s.conj(), s)
    assert np.max(abs(gram-np.eye(4))) < 1e-10
    s = stubbed.network.s
    assert np.max(abs(s-s.swapaxes(1, 2))) < 1e-12
    absorbed = [np.linalg.eigvalsh(np.eye(4)-x.conj().T@x) for x in s]
    assert min(map(min, absorbed)) > -1e-12 and max(map(max, absorbed[1:])) > 0


def test_sections_keep_the_single_via_diagonal_and_the_2d_coupling(lossless):
    single = pair().capacitance(lossless.self_radius.radius)
    assert lossless.single_energy_capacitance == pytest.approx(lossless.single_capacitance, rel=1e-9)
    c2d = lossless.pair_capacitance.matrix
    assert lossless.self_radius.radius == pytest.approx(.125*MM*math.exp(2*np.pi*epsilon_0/c2d[0, 0]), rel=1e-14)
    for section, value, eps in zip(lossless.sections, single.sections, pair().section_permittivity()):
        assert section.capacitance[0, 0] == pytest.approx(value, rel=1e-12)
        assert section.capacitance[0, 1] == pytest.approx(eps*section.length*c2d[0, 1], rel=1e-12)
        assert np.allclose(section.inductance_per_length@c2d, mu_0*epsilon_0*np.eye(2), rtol=0, atol=1e-12*mu_0*epsilon_0)
        assert 0 < section.odd_impedance < section.even_impedance


def test_low_frequency_differential_limit(lossless, stubbed):
    # Sdd11 -> j omega (L_d/Zd - C_d Zd)/2 with L_d = 2(L11-L12) h_through,
    # C_d = sum (C11-C12)/2 over all sections (G_d = omega tan C_d) and Zd = 100 ohm.
    for result in (lossless, stubbed):
        omega = 2*np.pi*result.network.frequency[1]
        l_d = sum(2*(s.inductance_per_length[0, 0]-s.inductance_per_length[0, 1])*s.length
                  for s in result.sections if s.role == 'through')
        c_d = sum((s.capacitance[0, 0]-s.capacitance[0, 1])/2 for s in result.sections)
        g_d = sum(omega*s.loss_tangent*(s.capacitance[0, 0]-s.capacitance[0, 1])/2 for s in result.sections)
        expected = .5*(1j*omega*l_d/100.-(1j*omega*c_d+g_d)*100.)
        assert result.mixed_mode().s[1, 0, 0] == pytest.approx(expected, rel=2e-3)
    assert np.allclose(lossless.network.s[0], np.block([[np.zeros((2, 2)), np.eye(2)], [np.eye(2), np.zeros((2, 2))]]),
                       atol=1e-14)


def test_swapping_entry_and_exit_reverses_the_ports_exactly(lossless):
    swapped = pair(entry='L4', exit='L1').analyze(F)
    order = [2, 3, 0, 1]
    assert np.array_equal(swapped.network.s, lossless.network.s[:, order][:, :, order])
    assert swapped.network.port_names == ('entry_p', 'entry_n', 'exit_p', 'exit_n')


def test_record_and_f_max_include_the_pair_pitch(lossless):
    record = lossless.record()
    assert json.loads(json.dumps(record, allow_nan=False))['schema'] == 'sipi.differential-via-result/1'
    criteria = {rule['criterion'] for rule in record['f_max_basis']}
    assert criteria == {'return_loop', 'section_length', 'pair_pitch'}
    assert record['end_capacitance_f']['top'] > 0 and 'pad layer' in record['port_reference']
    assert len(record['warnings']) == 2 and 'cavity resonances' in record['warnings'][0]
    assert record['f_max_hz'] == min(rule['limit_hz'] for rule in record['f_max_basis'])
    assert isinstance(lossless.network, LineNetwork)
    with pytest.raises(ValueError, match='f_max'):
        pair().analyze([1e9, 1.01*record['f_max_hz']])


# ------------------------------------------------------------------ strict inputs

@pytest.mark.parametrize('changes,message', [
    (dict(pitch=.7*MM), 'antipads of the two barrels'),
    (dict(pitch=0.), 'pitch'),
    (dict(pitch=True), 'finite real'),
    (dict(ring=GroundViaRing(6, .8*MM, .25*MM)), 'both barrels'),
    (dict(ring=GroundViaRing(2, 2.*MM, .25*MM)), 'plane-pair cavity'),
    (dict(ring=GroundViaRing(3, 2.*MM, .25*MM)), 'fewer than four'),
], ids=['overlap', 'zero', 'bool', 'ground-too-close', 'open-ring', 'three-vias'])
def test_invalid_pairs_are_rejected(changes, message):
    with pytest.raises(ValueError, match=message):
        pair(**changes)


def test_pitch_is_required():
    with pytest.raises(TypeError):
        DifferentialVia(metals=[ViaMetal('L1', 'signal'), ViaMetal('L2', 'signal')], dielectrics=[ViaDielectric(1*MM, 4.)],
                        drill_diameter=.25*MM, pads={'L1': .45*MM, 'L2': .45*MM}, antipads={},
                        ground_vias=GroundViaRing(6, 1.4*MM, .25*MM), entry='L1', exit='L2')


def test_document_round_trip_replay_and_type_checks(lossless):
    document = DifferentialViaDocument(pair(), F.tolist())
    text = document.dumps()
    data = json.loads(text)
    assert data['schema'] == 'sipi.differential-via/1' and data['pitch'] == 1.*MM
    restored = DifferentialViaDocument.loads(text)
    assert restored.dumps() == text
    replay = restored.analyze()
    assert np.array_equal(replay.network.s, lossless.network.s)
    with pytest.raises(TypeError):
        ViaDocument(pair(), [1e9])
    with pytest.raises(TypeError):
        DifferentialViaDocument(Via(**{k: getattr(pair(), k) for k in
                                       ('metals', 'dielectrics', 'drill_diameter', 'pads', 'antipads',
                                        'ground_vias', 'entry', 'exit')}), [1e9])
    missing = dict(data)
    missing.pop('pitch')
    with pytest.raises(ValueError, match='missing'):
        DifferentialViaDocument.from_dict(missing)
    wrong = dict(data, schema='sipi.via/1')
    with pytest.raises(ValueError, match='schema'):
        DifferentialViaDocument.from_dict(wrong)
    with pytest.raises(ValueError, match='unknown'):
        ViaDocument.from_dict(data)
