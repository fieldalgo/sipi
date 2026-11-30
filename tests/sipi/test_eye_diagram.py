# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Closed-form and exhaustive checks of the experimental bit and statistical eyes.

Tolerances come from errors measured on this implementation (numpy 2.5,
scipy 1.18, Linux x86-64) with margin, and are compared in each test with an
independent prototype's measurements where it reported them.
"""
import itertools
import tracemalloc

import numpy as np
import pytest
from scipy.optimize import brentq
from scipy.special import ndtr

from sipi import rlgc_network
from sipi.eye_engine import (TimeGrid, TimeResponse, gaussian_limit, pulse_response,
                             terminated_transfer)
from sipi.eye_diagram import (MAX_BITS, Aggressor, EyeCancelled, bit_eye, ctle_spectrum,
                              cursors, peak_distortion, prbs, statistical_eye, tx_ffe)
from sipi.eye_diagram import _jitter_kernel

UI = 100e-12


def rc(t, tau):
    """Exact one-UI rectangular pulse through a single-pole RC (unit DC gain)."""
    a = np.exp(-UI/tau)
    rise = 1-np.exp(-np.clip(t, 0, None)/tau)
    fall = (1-a)*np.exp(-np.clip(t-UI, 0, None)/tau)
    return np.where(t < 0, 0., np.where(t < UI, rise, fall))


def rc_pulse(tau, spui=32, window_ui=64):
    g = TimeGrid(UI, spui, window_ui)
    return TimeResponse(g, g.time, rc(g.time, tau), 'pulse')


def lfsr(order, taps, count):
    """Independent bit-by-bit Fibonacci LFSR, all-ones seed."""
    state = [1]*order
    out = []
    for _ in range(count):
        bit = state[-order] ^ state[-taps]
        state.append(bit)
        out.append(bit)
    return np.array(out, dtype=np.uint8)


@pytest.mark.parametrize('order,taps', [(7, 6), (9, 5), (11, 9), (15, 14)])
def test_prbs_matches_bitwise_lfsr_and_period(order, taps):
    period = 2**order-1
    bits = prbs(order, 2*period)
    np.testing.assert_array_equal(bits[:period], lfsr(order, taps, period))
    np.testing.assert_array_equal(bits[:period], bits[period:])
    assert int(bits[:period].sum()) == 2**(order-1)
    assert len(prbs(order)) == period


def test_prbs_limits():
    assert len(prbs(31, MAX_BITS)) == MAX_BITS
    with pytest.raises(ValueError):
        prbs(31, MAX_BITS+1)
    with pytest.raises(ValueError):
        prbs(8)


@pytest.mark.parametrize('tau_ui', [.25, .4])
def test_rc_worst_height_is_two_one_minus_two_a(tau_ui):
    # Phase-0 cursors (1-a)*a**j sum to a, so the worst-case height is
    # 2*(1-2a). PRBS15 contains every pattern that matters (a**15 < 1e-11).
    # Measured: equal to 1.6e-15.
    a = np.exp(-1/tau_ui)
    pulse = rc_pulse(tau_ui*UI)
    pda = peak_distortion(pulse)
    eye = bit_eye(pulse, prbs(15))
    assert pda.metrics.best_phase == 0 == eye.metrics.best_phase
    assert abs(pda.metrics.height-2*(1-2*a)) < 1e-12
    assert abs(eye.metrics.height-2*(1-2*a)) < 1e-12
    np.testing.assert_allclose(eye.metrics.heights, pda.metrics.heights, rtol=0, atol=1e-12)
    assert eye.histogram.sum() == 2*32*len(prbs(15))


def closed_form_width(tau):
    """Width [UI] where h0 - sum_k |h_k| > 0, crossings by root finding."""
    lags = np.arange(-2, 60)

    def margin(phi):
        h = rc(UI*(1+phi+lags), tau)
        return 2*h[lags == 0][0]-np.sum(np.abs(h))
    return brentq(margin, 0, .999999, xtol=1e-14)-brentq(margin, -.999999, 0, xtol=1e-14)


def test_rc_eye_width_matches_closed_form():
    # tau = 0.4 UI: closed form 0.96574, bit eye 0.96582 at 32 samples/UI
    # (prototype 0.9657 vs 0.9658); linear crossing interpolation converges
    # with samples per UI. Measured differences 7.6e-5 (32), 1.8e-5 (64).
    exact = closed_form_width(.4*UI)
    assert abs(exact-.96574) < 1e-4
    errors = []
    for spui in (32, 64):
        pulse = rc_pulse(.4*UI, spui)
        eye = bit_eye(pulse, prbs(15))
        pda = peak_distortion(pulse)
        assert abs(eye.metrics.width-pda.metrics.width) < 1e-12
        errors.append(abs(eye.metrics.width-exact))
    assert errors[0] < 2e-4 and errors[1] < 5e-5 and errors[0]/errors[1] > 3


def enumerated_ber(c0, others, voltage, sigma):
    patterns = np.array(list(itertools.product([-1., 1.], repeat=len(others))))
    isi = patterns @ others
    upper = ndtr((voltage[:, None]-c0-isi[None, :])/sigma).mean(axis=1)
    lower = ndtr(-(voltage[:, None]+c0-isi[None, :])/sigma).mean(axis=1)
    return .5*(upper+lower)


@pytest.mark.parametrize('row', [24, 32, 40], ids=['phase-0.25', 'phase0', 'phase+0.25'])
def test_statistical_eye_matches_exhaustive_patterns(row):
    # RC tau = 0.6 UI, cursors above 1e-9 (12-13 of them, 2**K patterns),
    # Gaussian noise 0.05 V. Max |log10 BER difference| for BER > 1e-15,
    # measured 0.0032, 0.0034, 0.0024 (prototype 0.004).
    pulse = rc_pulse(.6*UI)
    table = cursors(pulse)
    c = table.values[row]
    c0 = c[table.main]
    others = np.delete(c, table.main)
    others = others[np.abs(others) > 1e-9]
    eye = statistical_eye(pulse, noise_sigma=.05, voltage_bins=1024)
    exact = enumerated_ber(c0, others, eye.voltage, .05)
    keep = exact > 1e-15
    assert np.max(abs(np.log10(eye.ber[row, keep])-np.log10(exact[keep]))) < .01


def test_noiseless_statistical_eye_is_peak_distortion():
    pulse = rc_pulse(.4*UI)
    pda = peak_distortion(pulse)
    eye = statistical_eye(pulse, target_ber=1e-300, voltage_bins=1024)
    open_phases = np.count_nonzero(pda.metrics.heights > 0)
    assert eye.width == open_phases/32
    step = eye.voltage[1]-eye.voltage[0]
    assert abs(eye.height-pda.metrics.height) <= 2*step


def test_jitter_kernel_moments():
    spui = 32
    shifts, kernel = _jitter_kernel(spui, .1, 0., 0.)
    x = shifts/spui
    np.testing.assert_array_equal(kernel, kernel[::-1])
    assert abs(kernel.sum()-1) < 1e-15 and abs(kernel @ x) < 1e-17
    # Bin-integrated Gaussian of 3.2 bins rms: Sheppard's variance
    # rj^2 + 1/(12 spui^2); measured relative difference below 1e-12.
    assert abs(kernel @ x**2-(.1**2+1/(12*spui**2))) < 1e-9*.1**2
    shifts, kernel = _jitter_kernel(spui, 0., 4/spui, 0.)
    np.testing.assert_array_equal(shifts[kernel > 0], [-2, 2])


@pytest.mark.parametrize('dj,sj', [(4/32, 0.), (0., 2/32)], ids=['dual-dirac', 'sinusoidal'])
def test_timing_jitter_closes_noiseless_width(dj, sj):
    # Dual Dirac +-2 samples shrinks the BER-0 run by exactly 4 samples;
    # sinusoidal amplitude 2 samples reaches +-2 samples, also 4.
    pulse = rc_pulse(.4*UI)
    base = statistical_eye(pulse, target_ber=1e-300)
    jittered = statistical_eye(pulse, target_ber=1e-300, dj=dj, sj=sj)
    assert abs(base.width-jittered.width-4/32) < 1e-15


def test_tx_ffe_cancels_rc_post_cursors():
    # Taps [1, -a] cancel every phase-0 post-cursor of an RC pulse exactly:
    # (1-a)a^j - a(1-a)a^(j-1) = 0. Height 2(1-a). Measured 4e-18 and 0.
    tau = .4*UI
    a = np.exp(-UI/tau)
    equalized = tx_ffe(rc_pulse(tau), [1., -a], 0)
    table = cursors(equalized)
    phase0 = table.values[32]
    assert np.max(abs(np.delete(phase0, table.main))) < 1e-15
    assert abs(peak_distortion(equalized).metrics.heights[32]-2*(1-a)) < 1e-14
    assert abs(bit_eye(equalized, prbs(15)).metrics.heights[32]-2*(1-a)) < 1e-14


@pytest.mark.parametrize('taps', [1, 2, 3])
def test_ideal_dfe_height(taps):
    # Removing post-cursors 1..n leaves sum_{j>n} (1-a)a^j = a^(n+1).
    tau = .4*UI
    a = np.exp(-UI/tau)
    pulse = rc_pulse(tau)
    pda = peak_distortion(pulse, dfe_taps=taps)
    eye = bit_eye(pulse, prbs(15), dfe_taps=taps)
    np.testing.assert_allclose(pda.dfe_weights, (1-a)*a**np.arange(1, taps+1), rtol=1e-14)
    assert abs(pda.metrics.heights[32]-2*(1-a-a**(taps+1))) < 1e-12
    assert abs(eye.metrics.heights[32]-2*(1-a-a**(taps+1))) < 1e-12


def test_ctle_closed_form_and_double_pole_pulse():
    # A zero on the RC pole leaves 1/(1+jf/fp)^2 (2.5e-16). Its unlimited
    # pulse converges second order: 1.67e-3, 3.76e-4, 8.79e-5 at 16..64/UI.
    fc = 1/(2*np.pi*.4*UI)
    fp = 3*fc
    tau = 1/(2*np.pi*fp)

    def step(t):
        t = np.clip(t, 0, None)
        return np.where(t > 0, 1-(1+t/tau)*np.exp(-t/tau), 0.)
    errors = []
    for spui in (16, 32, 64):
        g = TimeGrid(UI, spui, 64)
        f = g.frequency
        h = ctle_spectrum(f, dc_gain_db=0., fz=fc, fp1=fp, fp2=fp)/(1+1j*f/fc)
        np.testing.assert_allclose(h, 1/(1+1j*f/fp)**2, rtol=0, atol=1e-15)
        pulse = pulse_response(g, h)
        errors.append(np.max(abs(pulse.values-(step(pulse.time)-step(pulse.time-UI)))))
    assert errors[-1] < 2e-4 and errors[0]/errors[1] > 3.5 and errors[1]/errors[2] > 3.5
    assert abs(ctle_spectrum([0.], dc_gain_db=-6., fz=1e9, fp1=1e10, fp2=2e10)[0]
               - 10**(-6/20)) < 1e-15


def test_synchronous_crosstalk():
    # An aggressor with the victim's pulse scaled by b adds b*sum|c_j| = b at
    # phase 0 (the RC cursors sum to 1): worst height 2(1-2a-b).
    tau = .4*UI
    a = np.exp(-UI/tau)
    pulse = rc_pulse(tau)
    scaled = TimeResponse(pulse.grid, pulse.time, .1*pulse.values, 'pulse')
    victim = prbs(15)
    aggressor_bits = prbs(15)[::-1].copy()
    pda = peak_distortion(pulse, aggressors=[Aggressor(scaled, aggressor_bits)])
    assert abs(pda.metrics.heights[32]-2*(1-2*a-.1)) < 1e-12
    # A one-UI edge offset equals the aggressor pattern delayed by one bit.
    shifted = bit_eye(pulse, victim, aggressors=[Aggressor(scaled, aggressor_bits, offset=32)])
    rolled = bit_eye(pulse, victim, aggressors=[Aggressor(scaled, np.roll(aggressor_bits, 1))])
    np.testing.assert_allclose(shifted.metrics.heights, rolled.metrics.heights, rtol=0, atol=1e-12)
    assert np.all(shifted.metrics.heights >= pda.metrics.heights-1e-12)
    noiseless = statistical_eye(pulse, aggressors=[Aggressor(scaled, aggressor_bits)],
                                target_ber=1e-300, voltage_bins=1024)
    step = noiseless.voltage[1]-noiseless.voltage[0]
    assert abs(noiseless.height-pda.metrics.height) <= 2*step


def test_channel_pulse_bit_eye_bounds_and_budget_checks():
    g = TimeGrid(UI, 32, 64)
    f = g.frequency
    line = rlgc_network(f, R=[[5.]], L=[[250e-9]], G=[[1e-3]], C=[[100e-12]],
                        length=.1, z_ref=50.)
    h = terminated_transfer(line, drive={'near:1': 1.}, observe={'far:1': 1.},
                            terminations={'near:1': 40., 'far:1': 60.})
    pulse = pulse_response(g, h.transfer*gaussian_limit(f, 30e-12).spectrum)
    pda = peak_distortion(pulse)
    eye = bit_eye(pulse, prbs(9), block_bits=100)
    assert np.all(eye.metrics.heights >= pda.metrics.heights-1e-12)
    whole = bit_eye(pulse, prbs(9))
    np.testing.assert_allclose(eye.metrics.heights, whole.metrics.heights, rtol=0, atol=1e-12)
    np.testing.assert_array_equal(eye.histogram, whole.histogram)
    with pytest.raises(EyeCancelled):
        bit_eye(pulse, prbs(9), block_bits=10, should_stop=lambda: True)
    with pytest.raises(EyeCancelled):
        statistical_eye(pulse, max_seconds=1e-9)
    with pytest.raises(ValueError, match='MAX_SAMPLES_PER_UI'):
        g128 = TimeGrid(UI, 128, 8)
        bit_eye(TimeResponse(g128, g128.time, rc(g128.time, 40e-12), 'pulse'), prbs(7))
    with pytest.raises(ValueError, match='voltage_bins'):
        bit_eye(pulse, prbs(7), voltage_bins=2048)
    with pytest.raises(ValueError, match='post_cursors'):
        long = TimeGrid(UI, 4, 1100)
        bit_eye(TimeResponse(long, long.time, rc(long.time, 40e-12), 'pulse'), prbs(7))
    with pytest.raises(ValueError, match='0/1'):
        bit_eye(pulse, [0, 2, 1])
    with pytest.raises(TypeError):
        bit_eye(h, prbs(7))


def _coarse_clock():
    """A stand-in for the time module whose monotonic clock never ticks.

    On Windows time.monotonic() advances in ticks of about 15.6 ms, so a calculation that ends
    inside one tick reads 0 s elapsed. The budget must be read from the fine clock.
    """
    import time
    import types
    return types.SimpleNamespace(monotonic=lambda: 0., perf_counter=time.perf_counter)


def test_time_budget_does_not_depend_on_the_coarse_monotonic_clock(monkeypatch):
    from sipi import eye_diagram
    monkeypatch.setattr(eye_diagram, '_time', _coarse_clock())
    with pytest.raises(EyeCancelled, match='max_seconds'):
        statistical_eye(rc_pulse(.4*UI), max_seconds=1e-9)
    with pytest.raises(EyeCancelled, match='max_seconds'):
        bit_eye(rc_pulse(.4*UI), prbs(9), block_bits=10, max_seconds=1e-9)


def test_two_to_the_twenty_bits_fit_a_small_memory_bound():
    # 2**20 bits at 32 samples/UI, 4096-bit blocks: measured peak 21 MB in
    # 1.8 s (prototype streamed 36 MB vs 1.8 GB unblocked).
    pulse = rc_pulse(.4*UI)
    bits = prbs(23, 2**20)
    tracemalloc.start()
    try:
        eye = bit_eye(pulse, bits)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert peak < 64e6
    assert eye.histogram.sum() == 2*32*2**20
    a = np.exp(-1/.4)
    assert abs(eye.metrics.height-2*(1-2*a)) < 1e-12


def test_statistical_eye_without_isi_is_gaussian_tail():
    # A single 0.05 V cursor with 0.01 V noise: BER(0 V) = Q(5) = 2.87e-7;
    # measured equal (relative 0).
    g = TimeGrid(UI, 32, 8)
    values = np.zeros(g.count)
    values[g.pre_samples+16] = .05
    eye = statistical_eye(TimeResponse(g, g.time, values, 'pulse'), noise_sigma=.01,
                          voltage_bins=513, target_ber=1e-6)
    centre = int(np.argmin(abs(eye.voltage)))
    assert eye.voltage[centre] == 0
    assert abs(eye.ber[32, centre]/ndtr(-5.)-1) < 1e-12
