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


# Package model (stage 1, registered in sipi-lab notes/com-extension-2026-12-27/registration-package.md)

from sipi.com_estimate import Package, abcd_to_s, package_gamma, package_transfer, s_to_abcd

R0 = 50.


def _star(a, b):
    """Cascade two-port S matrices by the scattering (Redheffer) formula, independent of ABCD."""
    d = 1-a[:, 1, 1]*b[:, 0, 0]
    out = np.empty_like(a)
    out[:, 0, 0] = a[:, 0, 0]+a[:, 0, 1]*b[:, 0, 0]*a[:, 1, 0]/d
    out[:, 0, 1] = a[:, 0, 1]*b[:, 0, 1]/d
    out[:, 1, 0] = b[:, 1, 0]*a[:, 1, 0]/d
    out[:, 1, 1] = b[:, 1, 1]+b[:, 1, 0]*a[:, 1, 1]*b[:, 0, 1]/d
    return out


def _shunt_s(f, c):
    """S of a differential shunt C/2 in reference 2 R0: the Annex 93A per-pad form."""
    x = 1j*2*np.pi*f*c*R0
    out = np.empty((len(f), 2, 2), dtype=complex)
    out[:, 0, 0] = out[:, 1, 1] = -x/(2+x)
    out[:, 0, 1] = out[:, 1, 0] = 2/(2+x)
    return out


F = np.linspace(1e7, 5e10, 501)


def test_shunt_capacitance_matches_closed_form_and_is_lossless():
    c = 2.5e-13
    m = np.zeros((len(F), 2, 2), dtype=complex)
    m[:, 0, 0] = m[:, 1, 1] = 1
    m[:, 1, 0] = 1j*2*np.pi*F*c/2
    s = abcd_to_s(m, 2*R0)
    np.testing.assert_allclose(s, _shunt_s(F, c), rtol=0, atol=1e-12)
    np.testing.assert_allclose(np.abs(s[:, 0, 0])**2+np.abs(s[:, 1, 0])**2, 1, rtol=0, atol=1e-12)
    np.testing.assert_allclose(s_to_abcd(s, 2*R0), m, rtol=0, atol=1e-12)


def test_lossless_matched_line_and_zero_length():
    p = Package(c_d=0, c_p=0, r_d=R0, length_mm=30., z_c=2*R0, a1=0., a2=0.)
    thru = np.zeros((len(F), 2, 2), dtype=complex)
    thru[:, 0, 1] = thru[:, 1, 0] = 1
    h = package_transfer(F, thru, p)
    np.testing.assert_allclose(np.abs(h), 1, rtol=0, atol=1e-12)
    zero = Package(c_d=0, c_p=0, r_d=R0, length_mm=0.)
    rng = np.random.default_rng(1)
    s = (rng.normal(size=(len(F), 2, 2))+1j*rng.normal(size=(len(F), 2, 2)))*.3
    assert np.array_equal(package_transfer(F, s, zero), s[:, 1, 0])
    # One lossless matched line alone: S11 = 0 and |S21| = 1 through the ABCD form.
    gl = package_gamma(F, 0, 0, 0, 6.141e-3)*30
    m = np.empty((len(F), 2, 2), dtype=complex)
    m[:, 0, 0] = m[:, 1, 1] = np.cosh(gl)
    m[:, 0, 1] = 2*R0*np.sinh(gl)
    m[:, 1, 0] = np.sinh(gl)/(2*R0)
    sl = abcd_to_s(m, 2*R0)
    assert np.max(np.abs(sl[:, 0, 0])) <= 1e-12
    np.testing.assert_allclose(np.abs(sl[:, 1, 0]), 1, rtol=0, atol=1e-12)


def test_line_attenuation_is_the_published_real_part():
    g0, a1, a2, tau = 1e-4, 1.734e-3, 1.455e-4, 6.141e-3
    g = package_gamma(F, g0, a1, a2, tau)
    fg = F/1e9
    np.testing.assert_allclose(g.real, g0+a1*np.sqrt(fg)+a2*fg, rtol=1e-12, atol=0)
    assert package_gamma([0.], g0, a1, a2, tau)[0] == g0


def test_cascade_matches_independent_scattering_cascade():
    p = Package(c_d=(2.5e-13, 0), c_p=(0, 0), r_d=R0, length_mm=(12., 0.), z_c=78.2)
    thru = np.zeros((len(F), 2, 2), dtype=complex)
    thru[:, 0, 1] = thru[:, 1, 0] = 1
    rng = np.random.default_rng(2)
    ch = (rng.normal(size=(len(F), 2, 2))+1j*rng.normal(size=(len(F), 2, 2)))*.2
    ch[:, 0, 1] = ch[:, 1, 0]
    # Independent: shunt (Annex 93A form) then the line in S, by the scattering cascade.
    gl = package_gamma(F, p.gamma0, p.a1, p.a2, p.tau)*12.
    rho = (p.z_c-2*R0)/(p.z_c+2*R0)
    e = np.exp(-gl)
    den = 1-rho**2*e**2
    line = np.empty((len(F), 2, 2), dtype=complex)
    line[:, 0, 0] = line[:, 1, 1] = rho*(1-e**2)/den
    line[:, 0, 1] = line[:, 1, 0] = (1-rho**2)*e/den
    expect = _star(_star(_shunt_s(F, 2.5e-13), line), ch)
    np.testing.assert_allclose(package_transfer(F, ch, p), expect[:, 1, 0], rtol=0, atol=1e-12)


def test_termination_transfer_closed_forms():
    rng = np.random.default_rng(3)
    s = (rng.normal(size=(len(F), 2, 2))+1j*rng.normal(size=(len(F), 2, 2)))*.3
    same = Package(c_d=0, c_p=0, length_mm=0., r_d=R0)
    assert np.array_equal(package_transfer(F, s, same), s[:, 1, 0])
    thru = np.zeros((len(F), 2, 2), dtype=complex)
    thru[:, 0, 1] = thru[:, 1, 0] = 1
    for rd in ((55., 55.), (40., 70.), (100., 30.)):
        h = package_transfer(F, thru, Package(c_d=0, c_p=0, length_mm=0., r_d=rd))
        # EMF behind 2 r_d,TX into 2 r_d,RX: twice the load voltage per EMF.
        np.testing.assert_allclose(h, 2*rd[1]/(rd[0]+rd[1]), rtol=0, atol=1e-12)


def test_package_off_reproduces_the_minimum_estimate_bit_for_bit():
    f, sdd21 = _channel(.3)
    s = np.zeros((len(f), 2, 2), dtype=complex)
    s[:, 1, 0] = s[:, 0, 1] = sdd21
    plain = com_estimate(f, sdd21, SMALL)
    off = com_estimate(f, s, ComParameters(**{**SMALL.__dict__,
                                                'package': Package(c_d=0, c_p=0, length_mm=0., r_d=R0)}))
    assert (off.com_db, off.fom_db, off.ctle_dc_gain_db, off.tx_ffe) == \
        (plain.com_db, plain.fom_db, plain.ctle_dc_gain_db, plain.tx_ffe)
    assert np.array_equal(off.pulse.values, plain.pulse.values)


def test_package_input_validation():
    f, sdd21 = _channel(.3)
    with pytest.raises(ValueError):
        com_estimate(f, sdd21, ComParameters(**{**SMALL.__dict__, 'package': Package()}))
    with pytest.raises(ValueError):
        Package(r_d=0)
    with pytest.raises(TypeError):
        ComParameters(package={'c_d': 1e-13})


# Crosstalk (stage 2, registered in sipi-lab notes/com-extension-2026-12-27/registration-crosstalk.md)

from sipi.com_estimate import crosstalk_phase, icn, _phase_lags
from sipi.eye_diagram import tx_ffe as _tx_ffe
from sipi.eye_engine import TimeGrid, TimeResponse


def test_worst_phase_is_the_exhaustive_maximum_and_sigma_is_the_closed_form():
    rng = np.random.default_rng(5)
    v = rng.normal(size=32*64)
    phase, cur = crosstalk_phase(v, 32)
    sums = [np.sum(v[k::32]**2) for k in range(32)]
    assert phase == int(np.argmax(sums))
    assert np.array_equal(cur, v[phase::32])
    # A known single-phase aggressor: cursors 3, -4 at phase 7 give sigma_xt = 5.
    w = np.zeros(32*16)
    w[7], w[7+32] = 3., -4.
    phase, cur = crosstalk_phase(w, 32)
    assert phase == 7 and abs(np.sqrt(np.sum(cur**2))-5.) <= 1e-12


def test_ffe_crosstalk_energy_quadratic_form_matches_direct_filtering():
    rng = np.random.default_rng(6)
    grid = TimeGrid(1/FB, 32, 128, 8)
    base = TimeResponse(grid, grid.time, rng.normal(size=grid.count), 'pulse')
    lags = _phase_lags(base.values, 32)
    for taps in ((-.18, .64, -.18), (0., 1., 0.), (-.1, .7, -.2)):
        c = np.array(taps)
        weights = np.array([np.sum(c**2), 2*(c[0]*c[1]+c[1]*c[2]), 2*c[0]*c[2]])
        direct = np.sum(_tx_ffe(base, c, 1).values.reshape(-1, 32)**2, axis=0)
        np.testing.assert_allclose(weights @ lags, direct, rtol=1e-12, atol=1e-12)


def test_crosstalk_is_linear_in_aggressor_amplitude():
    f, sdd21 = _channel(.3)
    one = ComParameters(**{**SMALL.__dict__, 'ctle_dc_gains_db': (-4.,), 'tx_pre_values': (-.1,),
                           'tx_post_values': (-.1,)})
    a = com_estimate(f, sdd21, one, fext=[.05*sdd21], next=[.02*sdd21])
    b = com_estimate(f, sdd21, ComParameters(**{**one.__dict__, 'fext_amplitude': .8, 'next_amplitude': 1.2}),
                     fext=[.05*sdd21], next=[.02*sdd21])
    assert abs(b.sigma_xt/a.sigma_xt-2) <= 1e-12
    assert abs(b.icn/a.icn-2) <= 1e-12


def test_distribution_with_crosstalk_cursors_matches_enumeration():
    rng = np.random.default_rng(7)
    step = 1e-5
    isi = rng.integers(-200, 201, 5)*step
    xt = rng.integers(-300, 301, 5)*step
    level, pmf = interference_pmf(np.concatenate([isi, xt]), [], step)
    exact = {}
    values = np.concatenate([isi, xt])
    for signs in itertools.product((-1, 1), repeat=len(values)):
        key = int(round(np.dot(signs, values)/step))
        exact[key] = exact.get(key, 0.)+.5**len(values)
    got = dict(zip(np.round(level/step).astype(int).tolist(), pmf))
    assert set(got) == set(exact)
    assert max(abs(got[k]-exact[k]) for k in exact) <= 1e-12


def test_icn_is_a_power_sum():
    f = np.arange(5, 4001)*1e7
    rng = np.random.default_rng(8)
    a, b, c = ((rng.normal(size=len(f))+1j*rng.normal(size=len(f)))*.01 for _ in range(3))
    both = icn(f, [a, b], [c])
    parts = icn(f, [a])**2+icn(f, [b])**2+icn(f, next=[c])**2
    assert abs(both**2/parts-1) <= 1e-12
    assert icn(f) == 0.
    with pytest.raises(ValueError):
        icn(f[::-1], [a])


def test_no_aggressors_is_bit_identical():
    f, sdd21 = _channel(.3)
    plain = com_estimate(f, sdd21, SMALL)
    empty = com_estimate(f, sdd21, SMALL, fext=[], next=[])
    assert (empty.com_db, empty.fom_db, empty.sigma_xt, empty.icn) == (plain.com_db, plain.fom_db, 0., 0.)
    assert np.array_equal(empty.pulse.values, plain.pulse.values)
