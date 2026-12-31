# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Asynchronous aggressors at another bit rate: closed forms and enumeration."""
import itertools

import numpy as np
import pytest
from scipy.special import ndtr

from sipi.eye_engine import TimeGrid, TimeResponse
from sipi.eye_diagram import (AsyncAggressor, bit_eye, cursors, peak_distortion, prbs,
                              statistical_eye, _async_terms, _async_wave, _phase_sets)
from test_eye_diagram import UI, rc, rc_pulse

SIGMA = 30e-12/1.6832


def box(t, width):
    """Unit rectangle of ``width`` through the 30 ps Gaussian, delayed 5 sigma."""
    return ndtr((t-5*SIGMA)/SIGMA)-ndtr((t-5*SIGMA-width)/SIGMA)


def aggressor(ratio, spui=32, scale=.2):
    period = ratio*UI
    g = TimeGrid(period, spui, 16, 2)
    return TimeResponse(g, g.time, scale*box(g.time, period), 'pulse')


@pytest.mark.parametrize('ratio', [.77, 1.31])
def test_bit_eye_with_free_running_aggressor_matches_closed_form(ratio):
    # Victim and aggressor waveforms are sums of closed-form Gaussian boxes
    # evaluated at the victim sample times. Heights agree to 5.2e-11 (0.77)
    # and 4.3e-13 (1.31); the aggressor's phase sweeps, so the bit eye comes
    # within 1.2e-8 of the async worst case (never below it).
    gv = TimeGrid(UI, 32, 16, 2)
    victim = TimeResponse(gv, gv.time, box(gv.time, UI), 'pulse')
    bits, abits, start = prbs(9), prbs(7), .123*UI
    item = AsyncAggressor(aggressor(ratio), abits, start=start)
    eye = bit_eye(victim, bits, aggressors=[item])
    peak = cursors(victim).peak
    k = np.arange(len(bits))
    times = k[None, :]*UI+gv.time[peak]+np.arange(-32, 32)[:, None]*gv.dt
    a, b = 2.*bits-1, 2.*abits-1
    y = sum(a[(k-j) % len(bits)][None, :]*box(times-(k-j)[None, :]*UI, UI) for j in range(-3, 14))
    period = ratio*UI
    for j in range(int(np.floor((times.min()-start)/period))-14, int(np.ceil((times.max()-start)/period))+2):
        y = y+b[j % len(abits)]*.2*box(times-start-j*period, period)
    one = bits == 1
    exact = y[:, one].min(axis=1)-y[:, ~one].max(axis=1)
    assert np.max(abs(eye.metrics.heights-exact)) < 1e-9
    worst = peak_distortion(victim, aggressors=[item])
    gap = eye.metrics.heights-worst.metrics.heights
    assert np.all(gap >= -1e-12) and np.max(gap) < 1e-7      # measured up to 1.2e-8


def test_async_waveform_interpolation_is_second_order():
    # Linear interpolation of the exactly superposed aggressor samples at
    # arbitrary times: 3.5e-3, 9.0e-4, 2.3e-4 for 8, 16, 32 samples/UI
    # (aggressor amplitude 0.2).
    times = np.linspace(0, 200*UI, 100001)[None, :]
    abits = prbs(7)
    b = 2.*abits-1
    period = .77*UI
    exact = sum(b[j % 127]*.2*box(times[0]-.123*UI-j*period, period) for j in range(-20, 300))
    errors = []
    for spui in (8, 16, 32):
        term = _async_terms([AsyncAggressor(aggressor(.77, spui), abits, start=.123*UI)])[0]
        errors.append(np.max(abs(_async_wave(term, times)[0]-exact)))
    assert errors[-1] < 3e-4 and all(3.5 < errors[i]/errors[i+1] < 4.5 for i in range(2))


def test_statistical_eye_averages_aggressor_phase():
    # Victim RC (tau 0.4 UI), aggressor RC at 0.77x the UI and 8 samples/UI,
    # noise 0.04 V. Reference: exhaustive patterns of victim and aggressor
    # cursors for each aggressor phase, averaged. Max |log10 BER difference|
    # for BER > 1e-15: 0.0024, 0.0046, 1.1e-5 at phases 0, -0.25, +0.25 UI.
    victim = rc_pulse(.4*UI)
    ga = TimeGrid(.77*UI, 8, 6, 1)
    pa = TimeResponse(ga, ga.time, .15*rc(ga.time*(UI/(.77*UI)), .3*UI), 'pulse')
    eye = statistical_eye(victim, noise_sigma=.04, aggressors=[AsyncAggressor(pa, prbs(7))],
                          voltage_bins=1024)
    table = cursors(victim)
    sets = _phase_sets(ga, pa.values)
    v = eye.voltage
    for row in (24, 32, 40):
        c = table.values[row]
        c0 = c[table.main]
        others = np.delete(c, table.main)
        others = others[abs(others) > 1e-9]
        exact = np.zeros(len(v))
        for phase in sets:
            terms = np.concatenate([others, phase[abs(phase) > 1e-9]])
            isi = np.array(list(itertools.product([-1., 1.], repeat=len(terms)))) @ terms
            exact += .5*ndtr((v[:, None]-c0-isi)/.04).mean(axis=1)
            exact += .5*ndtr(-(v[:, None]+c0-isi)/.04).mean(axis=1)
        exact /= len(sets)
        keep = exact > 1e-15
        assert np.max(abs(np.log10(eye.ber[row, keep])-np.log10(exact[keep]))) < .01
    worst = peak_distortion(victim, aggressors=[AsyncAggressor(pa, prbs(7))])
    alone = peak_distortion(victim)
    np.testing.assert_allclose(alone.metrics.heights-worst.metrics.heights,
                               2*np.max(np.sum(abs(sets), axis=1)), rtol=1e-14)


def test_async_inputs():
    victim = rc_pulse(.4*UI)
    item = AsyncAggressor(aggressor(.77), prbs(7), start=[0., 1.])
    with pytest.raises(ValueError, match='scalar'):
        bit_eye(victim, prbs(7), aggressors=[item])
    with pytest.raises(ValueError, match='AsyncAggressor'):
        bit_eye(victim, prbs(7), aggressors=['x'])


# Aggressor transmitter jitter (sipi-lab notes/aggressor-jitter-2026-12-31).

def _dd_case(levels_pam4=False):
    from sipi.eye_diagram import Aggressor
    g = TimeGrid(UI, 32, 8)
    peak = g.pre_samples+16
    v = np.zeros(g.count)
    v[peak] = .3
    a = np.zeros(g.count)
    a[peak-4], a[peak+4] = .05, .08          # 4 samples before and after phase 0
    return (TimeResponse(g, g.time, v, 'pulse'), TimeResponse(g, g.time, a, 'pulse'), Aggressor)


@pytest.mark.parametrize('pam4', [False, True], ids=['nrz', 'pam4'])
def test_timing_jitter_dual_dirac_is_the_exact_mixture(pam4):
    # Dual Dirac 2*4/32 UI moves the aggressor by -4 or +4 samples with weight 1/2:
    # at phase 0 its term is a level times 0.05 or 0.08. Noise 0: BER is a step
    # function; away from its steps the engine equals the closed form exactly
    # (measured 0.0 at 297 of 301 voltages for NRZ).
    from sipi.eye_diagram import pam4_levels, pam4_statistical_eye
    victim, agg, Aggressor = _dd_case()
    bits = [0, 1, 1, 0, 1, 0, 0, 1]
    item = Aggressor(agg, bits, timing_jitter=(0., 8/32, 0.), modulation='pam4' if pam4 else 'nrz')
    if pam4:
        eye = pam4_statistical_eye(victim, aggressors=[item], voltage_bins=301)
        levels, ber = pam4_levels(), eye.ber[1, 32]          # middle threshold
        lower, upper = levels[1], levels[2]
    else:
        eye = statistical_eye(victim, aggressors=[item], voltage_bins=301)
        levels, ber = np.array([-1., 1.]), eye.ber[32]
        lower, upper = -1., 1.
    v, c0, m = eye.voltage, .3, len(levels)
    exact = np.zeros(len(v))
    for x in (.05, .08):
        for level in levels:
            term = level*x
            # threshold between lower and upper: errors of those two levels, per bit
            exact += .5/m*((v < lower*c0+term)+(v > upper*c0+term))/(m*np.log2(m))
    support = np.array([lv*c0+lx*x for lv in (lower, upper) for lx in levels for x in (.05, .08)])
    far = np.min(np.abs(v[:, None]-support[None, :]), axis=1) > 1e-3
    assert far.sum() > 250
    np.testing.assert_array_equal(ber[far], exact[far])


def test_timing_jitter_zero_is_today_and_free_running_jitter_changes_nothing():
    from sipi.eye_diagram import Aggressor
    victim, agg, _ = _dd_case()
    bits = [0, 1, 1, 0, 1]
    base = statistical_eye(victim, noise_sigma=.01, aggressors=[Aggressor(agg, bits)])
    zero = statistical_eye(victim, noise_sigma=.01,
                           aggressors=[Aggressor(agg, bits, timing_jitter=(0., 0., 0.))])
    np.testing.assert_array_equal(base.ber, zero.ber)
    gv = TimeGrid(UI, 32, 16, 2)
    victim = TimeResponse(gv, gv.time, box(gv.time, UI), 'pulse')
    plain = statistical_eye(victim, noise_sigma=.01, aggressors=[AsyncAggressor(aggressor(.77), prbs(7))])
    moved = statistical_eye(victim, noise_sigma=.01, aggressors=[
        AsyncAggressor(aggressor(.77), prbs(7), timing_jitter=(.05, .1, .02))])
    np.testing.assert_array_equal(plain.ber, moved.ber)
    for bad in ((-.1, 0., 0.), (0., np.nan, 0.), (0., 0.), 'abc'):
        with pytest.raises(ValueError, match='timing_jitter'):
            statistical_eye(victim, aggressors=[AsyncAggressor(aggressor(.77), prbs(7),
                                                               timing_jitter=bad)])


def test_jittered_free_running_waveform_matches_closed_form_boxes():
    # Each aggressor edge k moves by its own j_k [UI]; the waveform is the sum of
    # closed-form Gaussian steps at the moved edges. Linear interpolation of the
    # step response on the 32-sample grid keeps it within the interpolation bound
    # (measured largest error 2.7e-4 V); with no jitter the new path equals the
    # unjittered one to rounding.
    from sipi.eye_diagram import _async_jittered_wave
    ratio, abits, start = .77, prbs(7), .123*UI
    term = _async_terms([AsyncAggressor(aggressor(ratio), abits, start=start)])[0]
    times = np.arange(127)[None, :]*UI+np.arange(-32, 32)[:, None]*UI/32+2e-9
    np.testing.assert_allclose(_async_jittered_wave(term, times, lambda k: np.zeros(len(k)), 1.),
                               _async_wave(term, times), rtol=0, atol=1e-14)
    seen = {}

    def draws(k):
        seen['k'] = k
        seen['j'] = .05*np.random.default_rng(3).standard_normal(len(k))
        return seen['j']
    wave = _async_jittered_wave(term, times, draws, 1.)
    k, j, period = seen['k'], seen['j'], ratio*UI
    a = .2*(2.*np.asarray(abits)[k[:-1] % len(abits)]-1)
    edge = start+(k+j)*period
    step = lambda t: ndtr((t-5*SIGMA)/SIGMA)
    exact = sum(a[i]*(step(times-edge[i])-step(times-edge[i+1])) for i in range(len(a)))
    # Bound: per edge |delta a| dt^2/8 max|S''|, max|S''| = phi'(1)/sigma^2.
    dt, curvature = period/32, .2420/SIGMA**2
    delta = np.abs(np.diff(np.concatenate([[a[0]], a])))
    near = np.abs(times[..., None]-edge[None, None, :len(a)]-5*SIGMA) < 10*SIGMA
    bound = (near*delta).sum(axis=-1)*dt**2/8*curvature
    assert np.all(np.abs(wave-exact) <= bound+1e-12)
    assert np.max(np.abs(wave-exact)) > 0          # jittered, interpolated: not trivially equal
    with pytest.raises(ValueError, match='bound'):
        _async_jittered_wave(term, times, lambda k: np.full(len(k), 2.), 1.)
