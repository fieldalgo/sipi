# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Closed-form, independent-circuit and periodic-transform checks of the eye engine.

Tolerances come from measured errors of this implementation (numpy 2.5,
scipy 1.18, Linux x86-64), each with an order-of-magnitude margin, and agree
in order with an independent prototype's measurements quoted per test.
"""
import numpy as np
import pytest
from scipy.special import log_ndtr, ndtr

from sipi import LineNetwork, periodic_impulse, periodic_response, rlgc_network
from sipi.eye_engine import (PRECURSOR_AREA_WARNING, TimeGrid, causality_report,
                             gaussian_limit, impulse_response, mode_conversion,
                             network_diagnostics, network_input, pulse_response,
                             resample_transfer, terminated_transfer)

UI = 100e-12
RISE = 30e-12
L, C = 250e-9, 100e-12          # 50 ohm, 2e8 m/s
TAU = 0.7345e-9                 # not a multiple of the sample interval


def grid(samples_per_ui=16, window_ui=64):
    return TimeGrid(UI, samples_per_ui, window_ui, 4)


def line(frequency, length=TAU*2e8, R=0., G=0.):
    return rlgc_network(frequency, R=[[R]], L=[[L]], G=[[G]], C=[[C]],
                        length=length, z_ref=50.)


def analytic_line(frequency, length=TAU*2e8, R=0., G=0.):
    """Scalar uniform line from its closed-form ABCD matrix (no matrix exponential)."""
    w = 2j*np.pi*np.asarray(frequency, float)
    series, shunt = R+w*L, G+w*C
    lossless_dc = (series == 0) & (shunt == 0)
    gamma = np.sqrt(series*shunt)
    zc = np.sqrt(np.where(lossless_dc, L/C, series/np.where(lossless_dc, 1, shunt)))
    a, b, c = np.cosh(gamma*length), zc*np.sinh(gamma*length), np.sinh(gamma*length)/zc
    den = 2*a+b/50.+c*50.
    s = np.empty((len(w), 2, 2), complex)
    s[:, 0, 0] = s[:, 1, 1] = (b/50.-c*50.)/den
    s[:, 0, 1] = s[:, 1, 0] = 2/den
    return LineNetwork(frequency, s, 50., ('near:1', 'far:1'))


def through(network, **terminations):
    return terminated_transfer(network, drive={'near:1': 1.}, observe={'far:1': 1.},
                               terminations=terminations or None)


def rect_gauss(t, start, width, sigma, period):
    """Unit rectangle [start, start+width] convolved with a Gaussian, folded periodically."""
    return sum(ndtr((t-k*period-start)/sigma)-ndtr((t-k*period-start-width)/sigma)
               for k in range(-3, 4))


def mismatched_reference(time, gauss, period, zs, zl, zc=50.):
    gs, gl = (zs-zc)/(zs+zc), (zl-zc)/(zl+zc)
    return sum(zc/(zc+zs)*(1+gl)*(gs*gl)**k
               * rect_gauss(time, (2*k+1)*TAU+gauss.delay, UI, gauss.sigma, period)
               for k in range(60))


def test_time_grid_contract():
    g = grid()
    assert TimeGrid.from_bit_rate(10e9, 16, 64) == g and g.nyquist == 8/UI
    assert g.count == 1024 and g.dt == UI/16 and g.pre_samples == 64
    assert g.time[g.pre_samples] == 0 and len(g.frequency) == 513
    np.testing.assert_allclose(g.frequency[1], 1/(64*UI), rtol=1e-15)
    for bad in (dict(samples_per_ui=1), dict(window_ui=True), dict(pre_ui=64)):
        with pytest.raises(ValueError):
            TimeGrid(**{**dict(unit_interval=UI, samples_per_ui=16, window_ui=64, pre_ui=4), **bad})


def test_lossless_matched_pulse_is_delayed_gaussian_rectangle():
    # Closed form: H = exp(-j w tau)/2. Prototype measured 6.7e-16; here 1.0e-15.
    g = grid()
    f = g.frequency
    transfer = through(line(f)).transfer
    np.testing.assert_allclose(transfer, .5*np.exp(-2j*np.pi*f*TAU), atol=1e-12, rtol=0)
    resampled = resample_transfer(f, transfer, g, dc='given', band_taper=0)
    assert abs(resampled.fitted_delay-TAU) < 1e-20 and resampled.notes == ()
    gauss = gaussian_limit(f, RISE)
    pulse = pulse_response(g, resampled.transfer*gauss.spectrum)
    reference = .5*rect_gauss(g.time, TAU+gauss.delay, UI, gauss.sigma, g.period)
    assert np.max(abs(pulse.values-reference)) < 1e-14


def test_mismatched_line_matches_reflection_series():
    # Source 25 ohm, load 150 ohm: sum of delayed reflections, exact on-grid (5.9e-14).
    g = grid()
    f = g.frequency
    gauss = gaussian_limit(f, RISE)
    reference = mismatched_reference(g.time, gauss, g.period, 25., 150.)
    transfer = through(line(f), **{'near:1': 25., 'far:1': 150.}).transfer
    pulse = pulse_response(g, transfer*gauss.spectrum)
    assert np.max(abs(pulse.values-reference)) < 1e-12


def test_mismatched_resampling_converges_second_order_without_dc():
    # Linear interpolation of the delay-removed ripple: measured 4.63e-6 and
    # 1.10e-6 at 2 and 1 MHz data spacing (ratio 4.2; DC error 7.9e-10 and
    # 5.0e-11; the earlier magnitude-linear DC gave 4.08e-6 and 9.64e-7). Prototype reported 2.8e-8
    # for its own (unrecorded) spacing; the rate, not that value, is checked here.
    g = grid()
    gauss = gaussian_limit(g.frequency, RISE)
    reference = mismatched_reference(g.time, gauss, g.period, 25., 150.)
    errors = []
    for step in (2e6, 1e6):
        f = np.arange(1, int(round(100e9/step))+1)*step
        transfer = through(analytic_line(f), **{'near:1': 25., 'far:1': 150.}).transfer
        resampled = resample_transfer(f, transfer, g, dc='extrapolate', band_taper=0)
        assert resampled.notes[0].startswith('DC extrapolated')
        assert abs(resampled.dc_value-1/(1+1/6)) < 1e-4
        pulse = pulse_response(g, resampled.transfer*gauss.spectrum)
        errors.append(np.max(abs(pulse.values-reference)))
    assert errors[1] < 2e-6 and errors[0]/errors[1] > 3.5


def test_lossy_dc_extrapolation_matches_given_dc():
    # Constant R, G and 40/60 ohm ends. Extrapolated vs exact DC: measured
    # 1.65e-12 at 2 MHz, 6.46e-11 at 5 MHz with the even real-part fit (the
    # earlier magnitude-linear rule: 3.2e-8 and 2.0e-7; prototype 4.7e-9).
    g = grid()
    gauss = gaussian_limit(g.frequency, RISE)
    ends = {'near:1': 40., 'far:1': 60.}
    differences = []
    for step in (5e6, 2e6):
        f = np.arange(0, int(round(100e9/step))+1)*step
        transfer = through(analytic_line(f, .15, R=5., G=1e-3), **ends).transfer
        given = resample_transfer(f, transfer, g, dc='given', band_taper=0)
        extrapolated = resample_transfer(f[1:], transfer[1:], g, dc='extrapolate', band_taper=0)
        assert abs(extrapolated.dc_value-given.dc_value) < 1e-4*given.dc_value
        a, b = (pulse_response(g, x.transfer*gauss.spectrum).values for x in (given, extrapolated))
        differences.append(np.max(abs(a-b)))
    assert differences[1] < 1e-7 and differences[0]/differences[1] > 4


@pytest.mark.parametrize('first, noted', [(5e6, False), (150e6, False), (1e9, True), (75e9, True)])
def test_extrapolated_band_note_changes_notes_only(monkeypatch, first, noted):
    # f0 * UI: 5e-4, 0.015 (below the 0.02 threshold), 0.1, 7.5.
    import sipi.eye_engine as engine
    g = grid()
    f = np.arange(first, 100e9+1, 5e6)
    transfer = through(analytic_line(f, .15, R=5., G=1e-3), **{'near:1': 40., 'far:1': 60.}).transfer
    with_note = resample_transfer(f, transfer, g, dc='extrapolate')
    monkeypatch.setattr(engine, 'EXTRAPOLATED_BAND_WARNING', np.inf)
    without = resample_transfer(f, transfer, g, dc='extrapolate')
    assert np.array_equal(with_note.transfer, without.transfer)
    assert with_note.dc_value == without.dc_value
    extra = [n for n in with_note.notes if n not in without.notes]
    assert len(extra) == int(noted) and len(with_note.notes) == len(without.notes)+int(noted)
    if noted:
        assert extra[0].startswith(f'data start at {first:.6g} Hz') and 'bandpass' in extra[0]


@pytest.mark.parametrize('z, R, length, measured', [
    (60., 0., .15, (1.34e-6, 1.22e-7)), (60., 5., .15, (1.30e-6, 1.15e-7)),
    (80., 20., .3, (7.34e-5, 1.55e-5)), (30., 0., .1, (1.45e-6, 3.63e-7))])
def test_even_dc_extrapolation_of_reflection_and_transmission(z, R, length, measured):
    # 10 MHz..20 GHz data without DC; S11 and S21 of a z-ohm line in 50 ohm,
    # true DC from the same closed form at 0 Hz. The earlier magnitude-linear
    # rule was off by 2.1e-5..1.7e-2 (S11) and 7.4e-5..1.5e-3 (S21) here.
    f = np.arange(1, 2001)*10e6
    net = rlgc_network(f, R=[[R]], L=[[250e-9*z/50]], G=[[0.]], C=[[100e-12*50/z]],
                       length=length, z_ref=50.)
    exact = rlgc_network(np.array([0.]), R=[[R]], L=[[250e-9*z/50]], G=[[0.]],
                         C=[[100e-12*50/z]], length=length, z_ref=50.).s[0]
    for i, gate in zip((0, 1), measured):
        resampled = resample_transfer(f, net.s[:, i, 0], grid(), dc='extrapolate')
        assert abs(resampled.dc_value-exact[i, 0].real) < 10*gate
        assert not any('unreliable' in n for n in resampled.notes)


def test_sqrt_f_resistance_needs_the_model_dc_sample():
    # R = R0 + Rs sqrt(f) (with equal internal reactance) has no even
    # expansion at 0 Hz: from 10 MHz data the extrapolated S21 DC misses the
    # closed form by 4.0e-3 and the unreliable note appears, while the model's
    # own 0 Hz sample (what dc 'model' supplies) is exact by construction.
    l, z0, R0, Rs = .15, 50., 4., 1e-3
    def s21(f):
        w = 2*np.pi*f
        Z = R0+Rs*np.sqrt(f)*(1+1j)+1j*w*250e-9
        Y = 1j*w*100e-12+1e-12
        g, zc = np.sqrt(Z*Y), np.sqrt(Z/Y)
        A, B, C = np.cosh(g*l), zc*np.sinh(g*l), np.sinh(g*l)/zc
        return 2/(2*A+B/z0+C*z0)
    f = np.arange(1, 2001)*10e6
    exact = 2*z0/(R0*l+2*z0)
    extrapolated = resample_transfer(f, s21(f), grid(), dc='extrapolate')
    assert abs(extrapolated.dc_value-exact) == pytest.approx(4.0e-3, rel=.05)
    assert any(n.startswith('DC extrapolation is unreliable') for n in extrapolated.notes)
    model = resample_transfer(np.r_[0., f], np.r_[exact, s21(f)], grid(), dc='given')
    assert model.dc_value == pytest.approx(exact, abs=1e-15)


def test_dc_extrapolation_spread_note_and_clip():
    # Samples 1-2 give DC 1.1333 and samples 2-3 a value 1.17 away: noted and
    # clipped to max(1, max |H|) = 1.
    f = np.arange(1, 100)*1e9
    h = np.full(len(f), .5+0j)
    h[:2] = .9, .2
    resampled = resample_transfer(f, h, grid(), dc='extrapolate', band_taper=0)
    assert resampled.dc_value == 1.
    assert any(n.startswith('DC extrapolation is unreliable') for n in resampled.notes)
    assert any('exceeds 1 in magnitude; clipped to 1' in n for n in resampled.notes)


def test_analytic_line_helper_matches_rlgc_network():
    f = np.linspace(0, 1e11, 9)
    for R, G in ((0., 0.), (5., 1e-3)):
        np.testing.assert_allclose(analytic_line(f, .15, R, G).s, line(f, .15, R, G).s,
                                   atol=1e-12, rtol=0)


def test_rc_terminated_shunt_capacitor_closed_form_and_width():
    # 100 ohm source and load around a shunt C: H = 1/2/(1+j w tau), tau = RC/2.
    # Gaussian-filtered RC step has an erfc closed form. Measured 2.2e-16;
    # 50 % pulse width agrees to 5e-7 UI at 64 samples/UI (prototype 1e-4 UI).
    g = grid(64)
    f = g.frequency
    tau, z0 = 20e-12, 50.
    y = 2j*np.pi*f*(2*tau/100.)
    s = np.empty((len(f), 2, 2), complex)
    s[:, 0, 0] = s[:, 1, 1] = -y*z0/(2+y*z0)
    s[:, 0, 1] = s[:, 1, 0] = 2/(2+y*z0)
    network = LineNetwork(f, s, z0, ('in', 'out'))
    transfer = terminated_transfer(network, drive={'in': 1.}, observe={'out': 1.},
                                   terminations={'in': 100., 'out': 100.}).transfer
    np.testing.assert_allclose(transfer, .5/(1+2j*np.pi*f*tau), atol=1e-14, rtol=0)
    gauss = gaussian_limit(f, RISE)
    sigma = gauss.sigma

    def step(t):
        return ndtr(t/sigma)-np.exp(-t/tau+sigma**2/(2*tau**2)+log_ndtr(t/sigma-sigma/tau))

    def reference(t):
        return .5*(step(t-gauss.delay)-step(t-gauss.delay-UI))

    pulse = pulse_response(g, transfer*gauss.spectrum)
    assert np.max(abs(pulse.values-reference(pulse.time))) < 1e-14

    def width(t, v):
        k, half = np.argmax(v), np.max(v)/2
        i = k - np.argmax(v[k::-1] <= half)
        j = k + np.argmax(v[k:] <= half)
        left = t[i]+(half-v[i])*(t[i+1]-t[i])/(v[i+1]-v[i])
        right = t[j-1]+(half-v[j-1])*(t[j]-t[j-1])/(v[j]-v[j-1])
        return (right-left)/UI

    fine = np.linspace(-1e-10, 1e-9, 200001)
    assert abs(width(pulse.time, pulse.values)-width(fine, reference(fine))) < 5e-6


def test_gaussian_limit_rise_time():
    g = grid(64)
    gauss = gaussian_limit(g.frequency, RISE)
    assert gauss.delay == 5*gauss.sigma
    np.testing.assert_allclose(gauss.sigma*2*0.8416212335729143, RISE, rtol=1e-15)
    step = np.cumsum(impulse_response(g, gauss.spectrum).values)
    t = g.time
    t20, t80 = (np.interp(level, step[g.pre_samples:g.pre_samples+200],
                          t[g.pre_samples:g.pre_samples+200]) for level in (.2, .8))
    assert abs((t80-t20)-RISE) < 1e-3*RISE      # linear interpolation of 64/UI samples


def test_impulse_matches_existing_periodic_transform():
    # Odd window: the engine and periodic_impulse/periodic_response use the same
    # harmonics. Matched ends give 2*H = S21. Measured 4.9e-17 (prototype 5.6e-16).
    g = TimeGrid(UI, 15, 63, 4)
    network = line(g.frequency, .15, R=5., G=1e-3)
    impulse = impulse_response(g, 2*through(network).transfer)
    weights = np.fft.ifftshift(periodic_impulse(network).weights[:, 1, 0])
    assert np.max(abs(np.roll(weights, g.pre_samples)-impulse.values)) < 1e-15
    incident = np.zeros((g.count, 2))
    incident[0, 0] = 1.
    reflected = periodic_response(network, incident).reflected[:, 1]
    assert np.max(abs(np.roll(reflected, g.pre_samples)-impulse.values)) < 1e-15
    np.testing.assert_allclose(np.sum(impulse.values), 2*through(network).transfer[0].real,
                               rtol=1e-12)


def coupled(frequency):
    return rlgc_network(frequency, R=[[8., 1.], [1., 8.]],
                        L=[[300e-9, 60e-9], [60e-9, 320e-9]], G=[[1e-3, -1e-4], [-1e-4, 1e-3]],
                        C=[[110e-12, -20e-12], [-20e-12, 100e-12]], length=.08, z_ref=50.,
                        names=['p', 'n'])


def nodal_reference(network, drive, observe, terminations):
    """Independent impedance-matrix solve: (Z + Zt) I = Vs, observed w.(Z I)."""
    root = np.sqrt(network.z_ref)
    eye = np.eye(len(root))
    result = []
    for s in network.s:
        z = root[:, None]*(eye+s) @ np.linalg.inv(eye-s)*root[None, :]
        current = np.linalg.solve(z+np.diag(terminations), drive)
        result.append(observe @ (z @ current))
    return np.array(result)


@pytest.mark.parametrize('ends', [(50., 50., 50., 50.), (45., 55., 60., 40.)],
                         ids=['mode-referenced', 'asymmetric'])
@pytest.mark.parametrize('case', ['dd', 'cd', 'next', 'fext'])
def test_terminated_differential_conversion_and_crosstalk(case, ends):
    f = np.linspace(1e7, 2e10, 41)
    network = coupled(f)
    names = network.port_names        # near:p near:n far:p far:n
    drive, observe = {
        'dd': ({'near:p': .5, 'near:n': -.5}, {'far:p': 1., 'far:n': -1.}),
        'cd': ({'near:p': .5, 'near:n': -.5}, {'far:p': .5, 'far:n': .5}),
        'next': ({'near:p': 1.}, {'near:n': 1.}),
        'fext': ({'near:p': 1.}, {'far:n': 1.}),
    }[case]
    terminations = dict(zip(names, ends))
    result = terminated_transfer(network, drive=drive, observe=observe, terminations=terminations)
    vector = lambda m: np.array([m.get(p, 0.) for p in names])
    reference = nodal_reference(network, vector(drive), vector(observe), np.array(ends))
    assert np.max(abs(result.transfer-reference)) < 1e-12*np.max(abs(reference))
    mixed = network.mixed_mode().s     # d_near, d_far, c_near, c_far
    if case == 'dd' and ends[0] == ends[1] == ends[2] == ends[3]:
        # 50 ohm per wire = 100 ohm differential / 25 ohm common references, so
    # H = Sdd21/2 even with mode conversion: no common wave is incident.
        np.testing.assert_allclose(result.transfer, mixed[:, 1, 0]/2, rtol=0, atol=1e-13)
    if case == 'dd' and ends[0] != ends[1]:
        # Mode-reference Sdd21 alone does not give the asymmetrically terminated answer.
        assert np.max(abs(result.transfer-mixed[:, 1, 0]/2)) > 1e-3


def test_network_diagnostics_report_passivity_and_reciprocity():
    f = np.linspace(0, 2e10, 11)
    lossless = network_diagnostics(line(f))
    assert abs(lossless.passivity_max_sigma-1) < 1e-12 and lossless.passive()
    assert lossless.reciprocity_max < 1e-13   # measured 2.3e-14
    lossy = network_diagnostics(coupled(f))
    assert lossy.passivity_max_sigma < 1 and lossy.reciprocity_max < 1e-13
    s = np.array(coupled(f).s)
    s[:, 2, 0] *= 1.5
    active = network_diagnostics(LineNetwork(f, s, 50., coupled(f).port_names))
    assert lossless.warnings == () and lossy.warnings == ()
    assert not active.passive() and active.passivity_max_sigma > 1
    assert 'not passive' in active.warnings[0]
    np.testing.assert_allclose(active.reciprocity_error, abs(s[:, 2, 0]-s[:, 0, 2]), rtol=1e-15)


def lossy_precursor(R, G):
    g = grid()
    f = g.frequency
    count = len(f)
    network = rlgc_network(f, R=np.reshape(R(f), (count, 1, 1)), L=[[L]],
                           G=np.reshape(G(f), (count, 1, 1)), C=[[C]], length=.1, z_ref=50.)
    spectrum = through(network).transfer*gaussian_limit(f, RISE).spectrum
    return causality_report(impulse_response(g, spectrum))


@pytest.mark.parametrize('model', ['tan-delta-and-sqrt-f', 'tan-delta', 'sqrt-f'])
def test_noncausal_loss_models_warn(model):
    # Constant tan(delta)=0.02 with constant C and/or R = 1e-3*sqrt(f) ohm/m
    # with constant L: measured precursor area 2.9e-3, 1.1e-3, 1.8e-3
    # (prototype 2.1e-3 for its simple noncausal model).
    tand = lambda f: 2*np.pi*f*C*.02
    root = lambda f: 1e-3*np.sqrt(f)
    zero = lambda f: np.zeros_like(f)
    R, G = {'tan-delta-and-sqrt-f': (lambda f: 5+root(f), tand),
            'tan-delta': (zero, tand), 'sqrt-f': (root, zero)}[model]
    report = lossy_precursor(R, G)
    assert report.precursor_area_fraction > 5*PRECURSOR_AREA_WARNING
    assert any('noncausal' in w for w in report.warnings)


def test_causal_constant_rlgc_has_no_precursor_warning():
    # Constant RLGC is causal: measured 3.4e-16 (prototype 5.3e-6 with its grid).
    report = lossy_precursor(lambda f: np.full_like(f, 5.), lambda f: np.full_like(f, 1e-3))
    assert report.precursor_area_fraction < 1e-12 and report.warnings == ()


def test_window_wraparound_warning():
    g = TimeGrid(UI, 16, 8, 2)        # -0.2..0.6 ns; arrival 0.48 ns + 5 sigma
    f = g.frequency
    spectrum = through(line(f, .48e-9*2e8)).transfer*gaussian_limit(f, RISE).spectrum
    report = causality_report(impulse_response(g, spectrum))
    assert any('wrap' in w for w in report.warnings)


def test_saved_circuit_network_object():
    f = np.linspace(0, 2e10, 5)
    data = dict(kind='rlgc', frequency_hz=f.tolist(), R=[[0.]], L=[[L]], G=[[0.]],
                C=[[C]], length_m=.1, reference_ohms=50., names=['1'])
    network = network_input(data)
    np.testing.assert_array_equal(network.s, line(f, .1).s)


def test_strict_inputs():
    f = np.linspace(0, 2e10, 5)
    network = line(f)
    g = grid()
    with pytest.raises(ValueError, match='unknown port'):
        terminated_transfer(network, drive={'x': 1.}, observe={'far:1': 1.})
    with pytest.raises(ValueError, match='nonzero'):
        terminated_transfer(network, drive={'near:1': 0.}, observe={'far:1': 1.})
    with pytest.raises(ValueError, match='scalar'):
        terminated_transfer(network, drive={'near:1': [1., 2.]}, observe={'far:1': 1.})
    with pytest.raises(ValueError, match='single-ended'):
        coupled_network = coupled(f).mixed_mode()
        terminated_transfer(coupled_network, drive={'d_near': 1.}, observe={'d_far': 1.})
    h = through(network).transfer
    with pytest.raises(ValueError, match='0 Hz'):
        resample_transfer(f[1:], h[1:], g, dc='given')
    with pytest.raises(ValueError, match="dc='given'"):
        resample_transfer(f, h, g, dc='extrapolate')
    with pytest.raises(ValueError):
        resample_transfer(f, h, g, dc='guess')
    with pytest.raises(ValueError):
        resample_transfer(f, h[:-1], g, dc='given')
    with pytest.raises(ValueError):
        pulse_response(g, np.ones(10))
    narrow = resample_transfer(f, h, g, dc='given')
    assert any('exceeds the data band' in n for n in narrow.notes)
    assert np.all(narrow.transfer[g.frequency > f[-1]] == 0)


# Cases of the independent prototype (UI 100 ps, 50 ohm, 0.1 m or 0.3 m lines,
# 30 ps Gaussian), rewritten here with its stated settings.

def prototype_reference(time, gauss, period, zs, zl, delay=.1/2e8):
    gs, gl = (zs-50)/(zs+50), (zl-50)/(zl+50)
    return sum(50/(zs+50)*(1+gl)*(gs*gl)**m
               * rect_gauss(time, (2*m+1)*delay+gauss.delay, UI, gauss.sigma, period)
               for m in range(40))


@pytest.mark.parametrize('zs,zl,gate', [(50., 50., 1e-14), (30., 80., 1e-14)])
def test_prototype_lossless_line_cases(zs, zl, gate):
    # Measured 7.5e-16 and 1.2e-15 (prototype 6.7e-16 and 2.8e-8).
    g = TimeGrid(UI, 32, 64)
    f = g.frequency
    gauss = gaussian_limit(f, RISE)
    transfer = through(line(f, .1), **{'near:1': zs, 'far:1': zl}).transfer
    pulse = pulse_response(g, transfer*gauss.spectrum)
    assert np.max(abs(pulse.values-prototype_reference(g.time, gauss, g.period, zs, zl))) < gate


def test_prototype_dc_free_band_limited_resampling():
    # 10 MHz..50 GHz data without DC, grid Nyquist 160 GHz, default 10 % band
    # taper: measured 4.70e-9 (prototype 4.7e-9), dominated by the band edge.
    g = TimeGrid(UI, 32, 64)
    gauss = gaussian_limit(g.frequency, RISE)
    f = np.arange(1, 5001)*10e6
    resampled = resample_transfer(f, analytic_line(f, .1).s[:, 1, 0]/2, g, dc='extrapolate')
    assert abs(resampled.fitted_delay-.1/2e8) < 1e-20 and resampled.dc_value == .5
    assert resampled.data_band == 50e9 and resampled.nyquist == 160e9
    assert any('exceeds the data band' in n for n in resampled.notes)
    error = np.max(abs(pulse_response(g, resampled.transfer*gauss.spectrum).values
                       - prototype_reference(g.time, gauss, g.period, 50., 50.)))
    assert 1e-9 < error < 1e-8


def test_unlimited_rc_pulse_converges_first_order():
    # H = 1/(1+j w 0.4 UI) is not band limited: max error at t >= 0 against the
    # exact RC pulse is 1.58e-2, 7.91e-3, 3.96e-3, 1.98e-3 at 16..128 samples/UI
    # (prototype 1.6e-2, 7.9e-3, 4.0e-3, 2.0e-3).
    tau = .4*UI
    errors = []
    for spui in (16, 32, 64, 128):
        g = TimeGrid(UI, spui, 64)
        pulse = pulse_response(g, 1/(1+2j*np.pi*g.frequency*tau))
        t = np.clip(pulse.time, 0, None)
        exact = (1-np.exp(-t/tau))-np.where(t > UI, 1-np.exp(-np.clip(t-UI, 0, None)/tau), 0)
        errors.append(np.max(abs(pulse.values-exact)[pulse.time >= 0]))
    ratios = np.array(errors[:-1])/errors[1:]
    assert errors[-1] < 2.5e-3 and np.all(abs(ratios-2) < .05)


def lossy_model(f, kind, k=1.2e-3):
    w = 2*np.pi*f
    resistance = 5+k*np.sqrt(f)
    if kind == 'constant-tan-delta':
        inductance, conductance, capacitance = np.full_like(f, L), w*.02*C, np.full_like(f, C)
    else:   # internal inductance matching sqrt(f) R, Debye dielectric
        inductance = L+k*np.sqrt(f)/w
        y = 1j*w*C*(1+.15/(1+1j*w/(2*np.pi*8e9)))
        conductance, capacitance = y.real, y.imag/w
    return [np.reshape(x, (len(f), 1, 1)) for x in (resistance, inductance, conductance, capacitance)]


@pytest.fixture(scope='module')
def lossy_data():
    f = np.arange(1, 5001)*10e6
    result = {}
    for kind in ('causal', 'constant-tan-delta'):
        R, Lf, G, Cf = lossy_model(f, kind)
        result[kind] = rlgc_network(f, R=R, L=Lf, G=G, C=Cf, length=.3, z_ref=50.)
    return f, result


@pytest.mark.parametrize('kind,window_ui,area,noncausal,wrap', [
    # measured: 5.38e-6; 2.06e-3; short window 2.55e-4 with tail 1.1e-7.
    ('causal', 1024, (1e-6, 2e-5), False, False),
    ('constant-tan-delta', 1024, (1e-3, 4e-3), True, True),
    ('causal', 128, (1e-4, 1e-3), True, True),
], ids=['causal', 'constant-tan-delta', 'causal-short-window'])
def test_prototype_lossy_resampled_causality(lossy_data, kind, window_ui, area, noncausal, wrap):
    # 0.3 m line, 10 MHz..50 GHz data without DC (prototype 5.3e-6 and 2.1e-3).
    f, networks = lossy_data
    network = networks[kind]
    diagnostics = network_diagnostics(network)
    assert diagnostics.passivity_max_sigma < 1 and diagnostics.reciprocity_max < 1e-13
    g = TimeGrid(UI, 32, window_ui)
    resampled = resample_transfer(f, network.s[:, 1, 0], g, dc='extrapolate')
    assert any('shorter than 1/(data spacing)' in n for n in resampled.notes) == (window_ui < 1000)
    spectrum = resampled.transfer*gaussian_limit(g.frequency, RISE).spectrum
    report = causality_report(impulse_response(g, spectrum))
    assert area[0] < report.precursor_area_fraction < area[1]
    assert any('noncausal' in w for w in report.warnings) == noncausal
    assert any('wrap around' in w for w in report.warnings) == wrap


def test_mode_conversion_report():
    f = np.linspace(1e7, 2e10, 21)
    report = mode_conversion(coupled(f))
    mixed = coupled(f).mixed_mode().s
    np.testing.assert_array_equal(report.scd21, mixed[:, 3, 0])
    assert report.max_abs_scd21 > 1e-3 and report.max_abs_sdc21 > 1e-3
    symmetric = rlgc_network(f, R=[[8., 1.], [1., 8.]], L=[[300e-9, 60e-9], [60e-9, 300e-9]],
                             G=[[0., 0.], [0., 0.]], C=[[110e-12, -20e-12], [-20e-12, 110e-12]],
                             length=.08, z_ref=50.)
    assert mode_conversion(symmetric).max_abs_scd21 < 1e-13   # measured roundoff 1.9e-14


def test_load_network_replaces_network_input():
    # 1D-2: load_network is the new name; network_input stays one release as an alias
    # that warns and returns the same network.
    from sipi.eye_engine import load_network
    f = np.linspace(0, 2e10, 5)
    data = dict(kind='rlgc', frequency_hz=f.tolist(), R=[[0.]], L=[[L]], G=[[0.]],
                C=[[C]], length_m=.1, reference_ohms=50., names=['1'])
    new = load_network(data)
    with pytest.warns(DeprecationWarning, match='load_network'):
        old = network_input(data)
    np.testing.assert_array_equal(old.s, new.s)
    np.testing.assert_array_equal(new.s, line(f, .1).s)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        load_network(data)                    # the new name does not warn
