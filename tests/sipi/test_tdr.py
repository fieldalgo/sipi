# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""TDR/TDT against closed forms: matched line, impedance step, L and C discontinuities, pairs."""
import math

import numpy as np
import pytest
from scipy.special import ndtr

from sipi import LumpedNetworkDocument, rlgc_network
from sipi.connection import cascade_networks
from sipi.tdr import FIRST_ORDER_NOTE, tdr, tdt

V = 1.5e8          # propagation velocity of every test line, m/s
Z80 = 0.8416212335729143


def line(z0, delay, frequency, z_ref=50.):
    """Lossless line of characteristic impedance z0 and one-way delay [s]."""
    return rlgc_network(frequency, R=[[0.]], L=[[z0/V]], G=[[0.]], C=[[1/(z0*V)]], length=delay*V,
                        z_ref=z_ref, names=['s'])


def crossing(time, values, level):
    k = int(np.argmax(values >= level))
    return time[k-1] + (level - values[k-1])*(time[k] - time[k-1])/(values[k] - values[k-1])


def ex_gaussian(t, tau, sigma):
    """Step response of j w tau/(1 + j w tau) seen through a Gaussian of std sigma."""
    return np.exp(sigma**2/(2*tau**2) - t/tau)*ndtr(t/sigma - sigma/tau)


def test_matched_line_profile_is_flat_and_notes_state_the_limit():
    f = np.arange(0, 50e9 + 1, .1e9)
    result = tdr(line(50., .5e-9, f), 'near:s', t20_80=30e-12, dt=2e-12, duration=3e-9)
    assert np.max(np.abs(result.impedance - 50)) < 1e-9
    assert FIRST_ORDER_NOTE in result.notes and result.distance is None
    # No DC reflection: the precursor area check would divide by ~0 and is skipped with a note.
    assert any('precursor area check is skipped' in note for note in result.notes)
    assert result.to_dict()['kind'] == 'tdr'


def test_impedance_step_gives_rho_0p2_arriving_at_twice_the_delay():
    f = np.arange(0, 100e9 + 1, .1e9)
    tau1 = .3e-9
    joined = cascade_networks(line(50., tau1, f), line(75., 1e-9, f), port_names=('near', 'far'))
    joined = joined.renormalized([50., 75.])          # far end matched: no second reflection
    t20_80 = 20e-12
    result = tdr(joined, 'near', t20_80=t20_80, dt=1e-12, duration=4e-9, velocity=V)
    sigma = t20_80/(2*Z80)
    t = result.time
    plateau = (t > 2*tau1 + 8*sigma) & (t < 2e-9)
    np.testing.assert_allclose(result.values[plateau], .2, atol=1e-9)
    np.testing.assert_allclose(result.impedance[plateau], 75., atol=1e-7)
    before = (t > 0) & (t < 2*tau1 - 8*sigma)
    assert np.max(np.abs(result.values[before])) < 1e-9
    arrival = crossing(t, result.values, .1)          # 50 % of the reflected step
    assert arrival == pytest.approx(2*tau1, abs=1e-14)
    # Distance only from the velocity given: v t/2 puts the step at the first line's length.
    assert crossing(result.distance, result.values, .1) == pytest.approx(tau1*V, rel=1e-6)
    # The reflected edge keeps the incident 20-80 % rise (an ideal step has no bandwidth limit).
    rise = crossing(t, result.values, .16) - crossing(t, result.values, .04)
    assert rise == pytest.approx(t20_80, rel=1e-6)


@pytest.mark.parametrize('t20_80', [20e-12, 40e-12])
def test_series_l_and_shunt_c_follow_the_ex_gaussian_closed_form(t20_80):
    f = np.arange(0, 100e9 + 1, .1e9)
    sigma = t20_80/(2*Z80)
    L, C = 1e-9, .4e-12                       # tau_L = L/(2 Z0) = 10 ps, tau_C = Z0 C/2 = 10 ps
    series = LumpedNetworkDocument(f, inductance=L).analyze()
    shunt = LumpedNetworkDocument(f, capacitance=C, placement='shunt').analyze()
    for network, tau, sign in ((series, L/100, 1), (shunt, 50*C/2, -1)):
        result = tdr(network, 'near', t20_80=t20_80, dt=.5e-12, duration=2e-9, pre_time=.2e-9)
        expected = sign*ex_gaussian(result.time, tau, sigma)
        # The trapezoidal step is second order in dt: 3e-5 at 0.5 ps (1.2e-4 at 1 ps).
        assert np.max(np.abs(result.values - expected)) < 5e-5
        peak = np.max(sign*result.values)
        assert peak == pytest.approx(np.max(sign*expected), abs=5e-5)
    errors = []
    for dt in (1e-12, .5e-12, .25e-12):
        result = tdr(series, 'near', t20_80=t20_80, dt=dt, duration=2e-9, pre_time=.2e-9)
        errors.append(np.max(np.abs(result.values - ex_gaussian(result.time, L/100, sigma))))
    assert all(3.5 < a/b < 4.5 for a, b in zip(errors, errors[1:]))
    # A slower edge lowers the peak: the closed form depends on the rise time.
    fast = np.max(ex_gaussian(np.linspace(-1e-10, 2e-10, 30001), L/100, 20e-12/(2*Z80)))
    slow = np.max(ex_gaussian(np.linspace(-1e-10, 2e-10, 30001), L/100, 40e-12/(2*Z80)))
    assert slow < fast


def test_differential_pair_profile_reads_zdiff():
    f = np.arange(0, 40e9 + 1, .01e9)
    Lo, Co = 45/V, 1/(45*V)                   # odd mode 45 ohm -> Zdiff 90 ohm
    Le, Ce = 60/V, 1/(60*V)
    L = [[(Lo+Le)/2, (Le-Lo)/2], [(Le-Lo)/2, (Lo+Le)/2]]
    C = [[(Co+Ce)/2, (Ce-Co)/2], [(Ce-Co)/2, (Co+Ce)/2]]
    tau = 1e-9
    pair = rlgc_network(f, R=np.zeros((2, 2)), L=L, G=np.zeros((2, 2)), C=C, length=tau*V, names=['p', 'n'])
    # The window spans 1/(data spacing) = 100 ns, so nothing wraps (see the window test below).
    result = tdr(pair, 'd_near', t20_80=30e-12, dt=2e-12, duration=100e-9, mixed_mode=True)
    assert result.reference_ohms == 100. and result.basis == 'mixed-mode'
    plateau = (result.time > .2e-9) & (result.time < 1.8e-9)
    np.testing.assert_allclose(result.impedance[plateau], 90., atol=1e-5)
    common = tdr(pair, 'c_near', t20_80=30e-12, dt=2e-12, duration=100e-9, mixed_mode=True)
    np.testing.assert_allclose(common.impedance[plateau], 30., atol=1e-5)   # Zeven/2
    transmitted = tdt(pair, 'd_near', 'd_far', t20_80=30e-12, dt=2e-12, duration=6e-9, mixed_mode=True)
    assert crossing(transmitted.time, transmitted.values, transmitted.values[-200:].mean()/2) == \
        pytest.approx(tau, abs=1e-12)


def test_band_limit_sets_the_spatial_resolution():
    f = np.arange(0, 150e9 + 1, .05e9)
    short = 50e-12                            # 75 ohm section, 100 ps round trip
    section = cascade_networks(cascade_networks(line(50., .2e-9, f), line(75., short, f),
                                                port_names=('a', 'b')),
                               line(50., .5e-9, f), port_names=('near', 'far'))
    fast = tdr(section, 'near', t20_80=10e-12, dt=1e-12, duration=20e-9)   # 1/(50 MHz)
    slow = tdr(section, 'near', t20_80=200e-12, dt=1e-12, duration=20e-9)
    assert np.nanmax(fast.impedance) > 74.9          # the section is resolved
    assert np.nanmax(slow.impedance) < 62.           # a slow edge cannot resolve 100 ps
    # Multiple reflections inside the section (lattice levels, Gamma = 0.2, T T' = 0.96):
    # 0.2, then 0.2 - 0.2*0.96 = 0.008, then 0.008 - 0.96*0.2**3 = 0.00032. The first-order
    # profile therefore shows about 50.8 ohm behind the section although that line is 50 ohm.
    t = fast.time
    for start, level in ((.43e-9, .2), (.53e-9, .008), (.63e-9, .00032)):
        window = (t > start) & (t < start + .04e-9)
        np.testing.assert_allclose(fast.values[window], level, atol=1e-6)
    assert fast.impedance[(t > .53e-9) & (t < .57e-9)].mean() == pytest.approx(50*1.008/.992, rel=1e-6)


def test_tdt_of_a_matched_line_and_argument_checks():
    f = np.arange(0, 50e9 + 1, .1e9)
    network = line(50., .5e-9, f)
    result = tdt(network, 'near:s', 'far:s', t20_80=30e-12, dt=2e-12, duration=3e-9, eps_eff=4.)
    assert crossing(result.time, result.values, .5) == pytest.approx(.5e-9, abs=1e-13)
    assert result.values[-1] == pytest.approx(1, abs=1e-9) and result.impedance is None
    assert result.velocity == pytest.approx(299792458./2)
    with pytest.raises(ValueError, match='not both'):
        tdr(network, 'near:s', t20_80=30e-12, dt=2e-12, duration=3e-9, velocity=V, eps_eff=4.)
    with pytest.raises(ValueError, match="port 'x' is not one of"):
        tdr(network, 'x', t20_80=30e-12, dt=2e-12, duration=3e-9)
    with pytest.raises(ValueError, match="dc='extrapolate' needs data without a 0 Hz"):
        tdr(network, 'near:s', t20_80=30e-12, dt=2e-12, duration=3e-9, dc='extrapolate')
    coarse = tdr(network, 'near:s', t20_80=30e-12, dt=20e-12, duration=3e-9)
    assert any('reduce dt' in note for note in coarse.notes)


def test_a_window_shorter_than_one_over_the_data_spacing_wraps_and_is_noted():
    # Measured: 60 ohm line, 100 MHz data, 30 ps edge: a 4 ns window reads the line
    # 1.09 ohm low; windows of 10 ns (= 1/df) and 20 ns agree within 5e-6 ohm.
    f = np.arange(0, 401)*.1e9
    network = line(60., 1e-9, f)
    errors = {}
    for duration in (4e-9, 10e-9, 20e-9):
        result = tdr(network, 'near:s', t20_80=30e-12, dt=2e-12, duration=duration, pre_time=.2e-9)
        plateau = (result.time > .2e-9) & (result.time < 1.8e-9)
        errors[duration] = np.max(np.abs(result.impedance[plateau] - 60))
        noted = any('shorter than 1/(data spacing)' in note for note in result.notes)
        assert noted == (duration < 10e-9)
    assert errors[4e-9] > .5 and errors[10e-9] < 1e-5 and errors[20e-9] < 1e-5
