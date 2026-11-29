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
