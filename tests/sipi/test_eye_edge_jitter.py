# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Transmitted-edge jitter: exact spectral edge shifts and the linear approximation."""
import numpy as np
import pytest
from scipy.special import ndtr

from sipi.eye_engine import TimeGrid, gaussian_limit, pulse_response
from sipi.eye_diagram import bit_eye, cursors, pam4_bit_eye, pam4_symbols, pam4_levels, prbs
from sipi.eye_edge_jitter import edge_jitter_waveform, waveform_eye

UI = 100e-12
DELAY = .5e-9


def setup(spui=32, symbols=127):
    # The independent prototype's case: PRBS7 period on a 127-UI grid,
    # H = Gaussian(30 ps) exp(-j w 0.5 ns)/2.
    g = TimeGrid(UI, spui, symbols, 0)
    gauss = gaussian_limit(g.frequency, 30e-12)
    return g, gauss, .5*gauss.spectrum*np.exp(-2j*np.pi*g.frequency*DELAY)


def test_without_jitter_both_methods_are_the_pulse_superposition():
    # Measured 2.4e-15; the waveform eye equals the cursor bit eye to 2.8e-15.
    g, _, h = setup()
    bits = prbs(7)
    a = 2.*bits-1
    pulse = pulse_response(g, h)
    expected = sum(ak*np.roll(pulse.values, k*32) for k, ak in enumerate(a))
    for method in ('exact', 'linear'):
        y = edge_jitter_waveform(g, h, a, method=method).values
        assert np.max(abs(y-expected)) < 1e-13
    eye = waveform_eye(edge_jitter_waveform(g, h, a), bits, cursors(pulse).peak)[0]
    assert np.max(abs(eye.heights-bit_eye(pulse, bits).metrics.heights)) < 1e-13


def test_exact_edges_match_closed_form_gaussian_steps():
    # Each edge is a Gaussian step 0.5*Phi((t - kT - j_k T - delays)/sigma),
    # folded over periods; RJ 0.02 UI. Measured 3.3e-14. A constant 2-sample
    # jitter equals a 2-sample shift (2.4e-15).
    g, gauss, h = setup()
    a = 2.*prbs(7)-1
    j = np.random.default_rng(1).normal(0, .02, 127)
    y = edge_jitter_waveform(g, h, a, j).values
    step = a-np.roll(a, 1)
    t = g.time
    raw = sum(step[k]*sum(.5*ndtr((t-(k+j[k])*UI-DELAY-gauss.delay-m*g.period)/gauss.sigma)
                          for m in range(-2, 3)) for k in np.flatnonzero(step))
    mean = .5*UI*(a.sum()-np.sum(step*j))/g.period
    assert np.max(abs(y-(raw-raw.mean()+mean))) < 1e-12
    shifted = edge_jitter_waveform(g, h, a, np.full(127, 2/32)).values
    assert np.max(abs(shifted-np.roll(edge_jitter_waveform(g, h, a).values, 2))) < 1e-13


@pytest.mark.parametrize('rj,low,high', [(.005, .012, .022), (.01, .025, .045),
                                         (.02, .05, .09), (.05, .12, .22)])
def test_linearized_edge_jitter_error(rj, low, high):
    # rms(linear - exact)/rms(exact - no jitter), RJ seed 1: measured 1.68 %,
    # 3.36 %, 6.71 %, 16.6 % (prototype 3-16 %), growing linearly with RJ.
    g, _, h = setup()
    a = 2.*prbs(7)-1
    j = np.random.default_rng(1).normal(0, rj, 127)
    base = edge_jitter_waveform(g, h, a).values
    exact = edge_jitter_waveform(g, h, a, j).values
    linear = edge_jitter_waveform(g, h, a, j, method='linear').values
    ratio = np.sqrt(np.mean((linear-exact)**2))/np.sqrt(np.mean((exact-base)**2))
    assert low < ratio < high


def test_jitter_closes_pam4_waveform_eyes_and_inputs():
    g, _, h = setup(16, 128)
    bits = prbs(7, 256)
    index = pam4_symbols(bits)
    a = pam4_levels()[index]
    pulse = pulse_response(g, h)
    clean = waveform_eye(edge_jitter_waveform(g, h, a), index, cursors(pulse).peak)
    noisy = waveform_eye(edge_jitter_waveform(g, h, a, np.random.default_rng(2).normal(0, .03, 128)),
                         index, cursors(pulse).peak)
    reference = pam4_bit_eye(pulse, bits)
    for i in range(3):
        assert np.max(abs(clean[i].heights-reference.eyes[i].heights)) < 1e-13
        assert noisy[i].width < clean[i].width
    with pytest.raises(ValueError, match='window_ui'):
        edge_jitter_waveform(g, h, a[:-1])
    with pytest.raises(ValueError, match='method'):
        edge_jitter_waveform(g, h, a, method='taylor')
    with pytest.raises(ValueError, match='jitter'):
        edge_jitter_waveform(g, h, a, np.zeros(3))
