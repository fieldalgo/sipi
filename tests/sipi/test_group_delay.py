# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Group delay: exact delay lines, first-order RC closed form and difference order."""
import math

import numpy as np
import pytest

from sipi import LineNetwork, group_delay, rlgc_network
from sipi.network_comparison import NetworkComparisonDocument


def two_port(f, s21, names=('a', 'b')):
    f = np.asarray(f, dtype=float)
    s = np.zeros((len(f), 2, 2), complex)
    s[:, 1, 0] = s[:, 0, 1] = s21
    return LineNetwork(f, s, [50., 50.], names)


def nonuniform(n, low=1e6, high=1e9, seed=3):
    rng = np.random.default_rng(seed)
    steps = rng.uniform(.5, 1.5, n-1)
    return low + (high-low)*np.concatenate([[0], np.cumsum(steps)])/steps.sum()


@pytest.mark.parametrize('grid', ['uniform', 'nonuniform'])
def test_pure_delay_is_exact_on_any_grid(grid):
    tau = 1.3e-9
    f = np.linspace(1e6, 1e9, 41) if grid == 'uniform' else nonuniform(41)
    result = group_delay(two_port(f, np.exp(-2j*np.pi*f*tau)), 'b', 'a')
    assert result.valid.all()
    np.testing.assert_allclose(result.group_delay_s, tau, rtol=1e-12, atol=0)
    # Method form on the network, identical values.
    np.testing.assert_array_equal(two_port(f, np.exp(-2j*np.pi*f*tau)).group_delay('b', 'a').group_delay_s,
                                  result.group_delay_s)


def test_reference_delay_allows_a_grid_coarser_than_pi_per_step():
    tau = 10e-9
    f = np.linspace(1e8, 1e9, 7)  # 150 MHz steps: 1.5 cycles of phase per step
    net = two_port(f, np.exp(-2j*np.pi*f*tau))
    assert not np.allclose(group_delay(net, 'b', 'a').group_delay_s, tau)  # unwrapping is ambiguous
    exact = group_delay(net, 'b', 'a', reference_delay_s=9.9e-9)
    np.testing.assert_allclose(exact.group_delay_s, tau, rtol=1e-12)


def rc(f, tau):
    return 1/(1 + 2j*np.pi*f*tau)


def rc_error(n, tau=1e-9):
    # Smoothly stretched (logarithmic) grid: refinement keeps the grid shape, so the
    # observed order is that of the differences, not of a changing random pattern.
    f = np.logspace(6, 9.5, n)
    omega = 2*np.pi*f
    result = group_delay(two_port(f, rc(f, tau)), 'b', 'a')
    exact = tau/(1 + (omega*tau)**2)
    return np.max(np.abs(result.group_delay_s - exact))/tau


def test_first_order_rc_matches_closed_form_with_second_order_convergence():
    errors = [rc_error(n) for n in (41, 81, 161, 321)]
    # Doubling the point count about halves every step: second order gives ~4x.
    rates = [math.log2(a/b) for a, b in zip(errors, errors[1:])]
    print('RC group-delay max relative errors', errors, 'observed orders', rates)
    assert errors[-1] < 1e-4 and min(rates) > 1.8


def test_lossless_matched_line_delay_is_length_over_velocity():
    L, C, length = 400e-9, 160e-12, .25   # 50 ohm, 8 ns/m
    f = np.linspace(1e7, 2e9, 60)
    net = rlgc_network(f, R=[[0.]], L=[[L]], G=[[0.]], C=[[C]], length=length, names=['s'])
    result = net.group_delay('far:s', 'near:s')
    np.testing.assert_allclose(result.group_delay_s, length*math.sqrt(L*C), rtol=1e-10)


def test_mixed_mode_entries_have_odd_and_even_delays():
    # Odd and even modes both matched to the mixed-mode references (100 and 25 ohm).
    Lo, Co, Le, Ce = 300e-9, 120e-12, 500e-9, 200e-12
    L = [[(Lo+Le)/2, (Le-Lo)/2], [(Le-Lo)/2, (Lo+Le)/2]]
    C = [[(Co+Ce)/2, (Ce-Co)/2], [(Ce-Co)/2, (Co+Ce)/2]]
    f = np.linspace(1e7, 1e9, 50)
    net = rlgc_network(f, R=np.zeros((2, 2)), L=L, G=np.zeros((2, 2)), C=C, length=.1, names=['p', 'n'])
    mixed = net.mixed_mode()
    np.testing.assert_allclose(mixed.group_delay('d_far', 'd_near').group_delay_s, .1*math.sqrt(Lo*Co), rtol=1e-10)
    np.testing.assert_allclose(mixed.group_delay('c_far', 'c_near').group_delay_s, .1*math.sqrt(Le*Ce), rtol=1e-10)


def test_samples_at_or_below_the_magnitude_floor_are_nan_and_split_runs():
    tau = 1e-9
    f = np.linspace(1e6, 1e9, 11)
    s21 = np.exp(-2j*np.pi*f*tau)
    s21[4] = 0.
    s21[8] *= 1e-7
    exact_zero = group_delay(two_port(f, s21), 'b', 'a')
    assert list(np.flatnonzero(~exact_zero.valid)) == [4]
    assert np.isnan(exact_zero.group_delay_s[4]) and np.isnan(exact_zero.unwrapped_phase_rad[4])
    np.testing.assert_allclose(exact_zero.group_delay_s[exact_zero.valid], tau, rtol=1e-12)
    floored = group_delay(two_port(f, s21), 'b', 'a', magnitude_floor=1e-6)
    # Sample 8 is below the floor; sample 9 is then a run of two with sample 10.
    assert list(np.flatnonzero(~floored.valid)) == [4, 8]
    s21[9] = 0.
    lone = group_delay(two_port(f, s21), 'b', 'a', magnitude_floor=1e-6)
    assert list(np.flatnonzero(~lone.valid)) == [4, 8, 9, 10]  # sample 10 alone has no derivative
    with pytest.raises(ValueError, match='magnitude_floor'):
        group_delay(two_port(f, s21), 'b', 'a', magnitude_floor=-1)
    with pytest.raises(ValueError, match='ports must be among a, b'):
        group_delay(two_port(f, s21), 'b', 'x')
    with pytest.raises(ValueError, match='at least two'):
        group_delay(two_port(f[:1], s21[:1]), 'b', 'a')


def test_comparison_group_delay_quantity_and_undefined_samples():
    L, C = 400e-9, 160e-12
    f = list(np.linspace(1e7, 2e9, 30))
    def record(length):
        return dict(kind='rlgc', frequency_hz=f, R=[[0.]], L=[[L]], G=[[0.]], C=[[C]],
                    length_m=length, reference_ohms=50., names=['s'])
    measured_net = rlgc_network(f, R=[[0.]], L=[[L]], G=[[0.]], C=[[C]], length=.12, names=['s'])
    measured = dict(kind='touchstone', text=measured_net.touchstone(), ports=2, port_names=['P1', 'P2'])
    q = dict(name='tau21', kind='group_delay_s', output_port='far:s', input_port='near:s', limit=1e-12,
             magnitude_floor=0.)
    kw = dict(provenance=dict(label='synthetic'), reference=dict(kind='require-equal'),
              ports=[dict(measured='P1', model='near:s'), dict(measured='P2', model='far:s')],
              frequency=dict(grid='model', interpolation='none', outside='reject'))
    doc = NetworkComparisonDocument(measured, record(.1), quantities=[q], **kw)
    result = doc.analyze().to_dict()['quantities'][0]
    # Model 20 mm shorter: model minus measured delay is -0.02 m * 8 ns/m.
    np.testing.assert_allclose(result['difference'], -.02*math.sqrt(L*C), rtol=1e-9)
    assert result['unit'] == 's' and result['passed'] is False and result['undefined_frequency_hz'] == []
    same = NetworkComparisonDocument(measured, record(.12), quantities=[q], **kw).analyze().to_dict()
    assert same['quantities'][0]['max_abs_difference'] == 0 and same['passed'] is True
    with pytest.raises(ValueError, match='explicit magnitude_floor'):
        NetworkComparisonDocument(measured, record(.1), quantities=[{k: v for k, v in q.items()
                                                                     if k != 'magnitude_floor'}], **kw)
    with pytest.raises(ValueError, match='applies to group_delay_s only'):
        NetworkComparisonDocument(measured, record(.1), quantities=[dict(q, kind='complex')], **kw)
    # S11 of a matched line is ~0: a floor above it leaves the quantity undefined everywhere.
    s11 = dict(q, name='tau11', output_port='near:s', magnitude_floor=.5)
    with pytest.raises(ValueError, match="'tau11': group delay is undefined at every aligned sample"):
        NetworkComparisonDocument(measured, record(.1), quantities=[s11], **kw).analyze()
