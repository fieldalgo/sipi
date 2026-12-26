# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Closed-form and exhaustive checks of the experimental COM estimate.

The component checks and their tolerances were registered before the
implementation (sipi-lab notes/com-estimate-2026-12-26/registration.md):
H_r against the Butterworth closed forms, the CTLE reused unchanged, the
transmitter FFE grid against a hand count, the DFE clip exactly, the ISI PDF
against 2^K enumeration, A_ni against Gaussian and dual-Dirac closed forms
and sigma_N against the H_r-only closed form.
"""
import itertools

import numpy as np
import pytest
from scipy.special import ndtri

from sipi import rlgc_network
from sipi import com_estimate as ce
from sipi import eye_diagram
from sipi.com_estimate import (ComParameters, EyeCancelled, com_estimate, dfe_weights,
                               interference_amplitude, interference_pmf, rx_filter_spectrum,
                               rx_noise_sigma, tx_ffe_grid)

FB = 25.78125e9


def test_rx_filter_half_power_and_energy_closed_forms():
    f_r = .75*FB
    assert abs(abs(rx_filter_spectrum(f_r, f_r))**2-.5) <= 1e-12
    f = np.linspace(0, 400*f_r, 4_000_001)
    x = f/f_r
    h = rx_filter_spectrum(f, f_r)
    np.testing.assert_allclose(np.abs(h)**2, 1/(1+x**8), rtol=1e-12, atol=1e-300)
    energy = np.trapezoid(np.abs(h)**2, f)
    closed = np.pi*f_r/(8*np.sin(np.pi/8))
    assert abs(energy/closed-1) <= 1e-6


def test_noise_sigma_matches_receiver_filter_closed_form():
    f_r = .75*FB
    eta0 = 5.2e-17
    f = np.linspace(0, 400*f_r, 4_000_001)
    sigma = rx_noise_sigma(f, rx_filter_spectrum(f, f_r), eta0)
    closed = np.sqrt(eta0*np.pi*f_r/(8*np.sin(np.pi/8)))
    assert abs(sigma/closed-1) <= 1e-6


def test_ctle_is_the_eye_diagram_function():
    assert ce.ctle_spectrum is eye_diagram.ctle_spectrum
    f = np.linspace(0, 2*FB, 101)
    p = ComParameters()
    a = ce.ctle_spectrum(f, dc_gain_db=-6, fz=p.ctle_fz, fp1=p.ctle_fp1, fp2=p.ctle_fp2)
    b = eye_diagram.ctle_spectrum(f, dc_gain_db=-6, fz=FB/4, fp1=FB/4, fp2=FB)
    assert np.array_equal(a, b)


def test_kr4_tx_ffe_grid_matches_hand_count():
    grid = tx_ffe_grid(ComParameters())
    # c(-1) in -0.18..0 (10 values), c(1) in -0.38..0 (20 values), |c(-1)| + |c(1)| <= 0.38:
    # for |c(-1)| = 0.02 i the post tap takes 20 - i values, so sum_{i=0}^{9} (20 - i) = 155.
    assert grid.shape == (155, 3)
    assert np.all(grid[:, 1] >= .62-1e-12)
    np.testing.assert_allclose(np.abs(grid).sum(axis=1), 1, rtol=0, atol=1e-12)
    assert len({tuple(np.round(r, 9)) for r in grid}) == 155
    assert tx_ffe_grid(ComParameters(tx_main_min=1.)).tolist() == [[0., 1., 0.]]


def test_dfe_clip_is_exact():
    cursors = np.array([1.7, -.4, .05, -2.5, .3])
    weights = dfe_weights(cursors, 2., (1., .1, .1, 1.))
    assert weights.tolist() == [.85, -.1, .025, -1.]


def test_isi_pdf_matches_exhaustive_enumeration():
    rng = np.random.default_rng(93)
    step = 1e-5
    for k in range(1, 9):
        isi = rng.integers(-300, 301, k)*step
        jitter = rng.integers(-40, 41, 2)*step
        level, pmf = interference_pmf(isi, jitter, step)
        exact = {}
        values = np.concatenate([isi, jitter])
        for signs in itertools.product((-1, 1), repeat=len(values)):
            key = int(round(np.dot(signs, values)/step))
            exact[key] = exact.get(key, 0.)+.5**len(values)
        got = dict(zip(np.round(level/step).astype(int).tolist(), pmf))
        assert set(got) == set(exact)
        assert max(abs(got[key]-exact[key]) for key in exact) <= 1e-12


def test_gaussian_only_interference_is_closed_form():
    for sigma in (1e-4, 7.3e-4, 2e-3):
        for der0 in (1e-5, 1e-12):
            a = interference_amplitude([], [], sigma, der0, 1e-5)
            assert abs(a/(-sigma*ndtri(der0))-1) <= 1e-9


def test_dual_dirac_only_interference_is_closed_form():
    # Three jitter terms: the worst sum has probability 1/8 >= DER_0, so A_ni = sum |a_k|.
    jitter = np.array([3e-4, -1.2e-4, 5e-5])
    a = interference_amplitude([], jitter, 0., 1e-5, 1e-5)
    assert abs(a-np.abs(jitter).sum()) <= 1e-9
    # With one term the two-point distribution reaches DER_0 at -|a| exactly.
    assert abs(interference_amplitude([], [2e-4], 0., .3, 1e-5)-2e-4) <= 1e-9


def _channel(length):
    f = np.round(np.arange(5, 4001)*1e7)
    L = np.array([[300e-9, 30e-9], [30e-9, 300e-9]])
    C = np.array([[120e-12, -10e-12], [-10e-12, 120e-12]])
    r = np.hypot(5., 1.72e-3*np.sqrt(f))
    R = np.array([[[x, .1*x], [.1*x, x]] for x in r])
    G = np.array([2*np.pi*fi*.015*C for fi in f])
    net = rlgc_network(f, R=R, L=L, G=G, C=C, length=length, names=['p', 'n']).mixed_mode()
    return f, net.s[:, 1, 0]


SMALL = ComParameters(window_ui=512, pre_ui=32, ctle_dc_gains_db=(-8., -4., 0.),
                      tx_pre_values=(-.1, 0.), tx_post_values=(-.2, -.1, 0.))


def test_com_estimate_internal_consistency():
    f, sdd21 = _channel(.3)
    r = com_estimate(f, sdd21, SMALL)
    assert r.evaluated == 3*6
    assert np.isclose(r.com_db, 20*np.log10(r.signal/r.interference), rtol=0, atol=1e-12)
    total = r.sigma_tx**2+r.sigma_isi**2+r.sigma_n**2+r.sigma_jitter_rj**2+r.sigma_jitter_dd**2
    assert np.isclose(r.fom_db, 10*np.log10(r.signal**2/total), rtol=0, atol=1e-12)
    assert np.isclose(r.sigma_tx, r.signal*10**(-27/20), rtol=1e-14)
    assert np.isclose(r.sigma_jitter_dd, 5*r.sigma_jitter_rj, rtol=1e-14)
    assert r.ctle_dc_gain_db in SMALL.ctle_dc_gains_db
    assert abs(r.tx_ffe.pre)+r.tx_ffe.main+abs(r.tx_ffe.post) == pytest.approx(1, abs=1e-12)
    assert r.pulse.values[r.sample_index] == pytest.approx(r.signal, rel=0, abs=0)
    assert np.all(np.abs(r.dfe_weights) <= 1)
    assert 0 < r.interference and r.com_db > 0
    again = com_estimate(f, sdd21, SMALL)
    assert again.com_db == r.com_db and again.fom_db == r.fom_db


def test_sampling_point_meets_modified_mueller_muller():
    f, sdd21 = _channel(.3)
    r = com_estimate(f, sdd21, SMALL)
    v, t, m = r.pulse.values, r.sample_index, SMALL.samples_per_ui

    def d(k):
        b1 = np.clip(v[k+m]/v[k], -1, 1)
        return v[k-m]-(v[k+m]-b1*v[k])
    assert (d(t-1) < 0 <= d(t)) or (d(t) < 0 <= d(t+1))
    neighbour = t-1 if d(t) >= 0 else t+1
    assert abs(d(t)) <= abs(d(neighbour))


def test_more_loss_lowers_com():
    short = com_estimate(*_channel(.3), SMALL)
    long = com_estimate(*_channel(.6), SMALL)
    assert long.com_db < short.com_db and long.fom_db < short.fom_db


def test_cancellation_and_validation():
    f, sdd21 = _channel(.3)
    with pytest.raises(EyeCancelled):
        com_estimate(f, sdd21, SMALL, should_stop=lambda: True)
    with pytest.raises(TypeError):
        com_estimate(f, sdd21, {'bit_rate': FB})
    with pytest.raises(ValueError):
        com_estimate(np.concatenate(([0.], f[1:])), sdd21, SMALL)
    with pytest.raises(ValueError):
        ComParameters(tx_pre_values=(.1,))
    with pytest.raises(ValueError):
        ComParameters(der0=.6)
    with pytest.raises(ValueError):
        ComParameters(dfe_bmax=(-1.,))
    with pytest.raises(ValueError):
        com_estimate(f, sdd21, ComParameters(tx_main_min=1., tx_pre_values=(-.1,),
                                             tx_post_values=(-.1,)))
    with pytest.raises(ValueError):
        interference_amplitude([], [], 1e-3, .5, 1e-5)


def test_not_exported_from_sipi():
    import sipi
    assert not {'com_estimate', 'ComParameters', 'ComEstimate'} & set(sipi.__all__)
