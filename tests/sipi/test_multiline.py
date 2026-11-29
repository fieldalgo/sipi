# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Multiline propagation-constant extraction against closed-form synthetic lines.

The test networks are built from independent ABCD algebra (telegrapher line,
lumped launches) and converted to S here, so the extraction is checked against
the exact gamma = sqrt((R + j w L)(G + j w C)) without sharing its T-matrix code.
"""
import numpy as np
import pytest

from crosscheck import Stopwatch, emit, make_record, observable, require_tool
from sipi import LineNetwork, rlgc_network
from sipi.multiline import extract_multiline
from sipi.touchstone import loads_touchstone

C0 = 299_792_458.0
F = np.linspace(0.05e9, 40e9, 300)


def rlgc(f):
    w = 2*np.pi*f
    r = 4 + 0.6*np.sqrt(f/1e6)          # skin-effect-like R, ohm/m
    l, c = 2.9e-7, 1.15e-10             # Z0 ~ 50.2 ohm, eps_eff ~ 3.0
    g = w*c*0.004                       # constant loss tangent
    return r, l, g, c


def exact_gamma(f):
    r, l, g, c = rlgc(f)
    w = 2*np.pi*f
    return np.sqrt((r+1j*w*l)*(g+1j*w*c))


def line_abcd(f, length):
    r, l, g, c = rlgc(f)
    w = 2*np.pi*f
    z, y = r+1j*w*l, g+1j*w*c
    gam, zc = np.sqrt(z*y), np.sqrt(z/y)
    ch, sh = np.cosh(gam*length), np.sinh(gam*length)
    return np.array([[ch, zc*sh], [sh/zc, ch]]).transpose(2, 0, 1)


def launch_abcd(f, rs, ls, cp, flip=False):
    """Series R + jwL then shunt C (or the reverse order when flip)."""
    w = 2*np.pi*f
    one, zero = np.ones_like(f), np.zeros_like(f)
    series = np.array([[one, rs+1j*w*ls], [zero, one]]).transpose(2, 0, 1)
    shunt = np.array([[one, zero], [1j*w*cp, one]]).transpose(2, 0, 1)
    return shunt @ series if flip else series @ shunt


def abcd_to_s(m, z0=50.0):
    a, b, c, d = m[:, 0, 0], m[:, 0, 1], m[:, 1, 0], m[:, 1, 1]
    den = a + b/z0 + c*z0 + d
    s = np.empty((len(m), 2, 2), complex)
    s[:, 0, 0] = (a + b/z0 - c*z0 - d)/den
    s[:, 0, 1] = 2*(a*d - b*c)/den
    s[:, 1, 0] = 2/den
    s[:, 1, 1] = (-a + b/z0 - c*z0 + d)/den
    return s


def launches(f):
    return launch_abcd(f, 0.3, 0.4e-9, 0.15e-12), launch_abcd(f, 0.2, 0.25e-9, 0.3e-12, flip=True)


def measured(f, lengths, noise=0.0, seed=0):
    """Same asymmetric launches on every line; optional complex Gaussian S noise."""
    a, b = launches(f)
    rng = np.random.default_rng(seed)
    out = []
    for length in lengths:
        s = abcd_to_s(a @ line_abcd(f, length) @ b)
        if noise:
            s = s + noise*(rng.standard_normal(s.shape) + 1j*rng.standard_normal(s.shape))
        out.append(LineNetwork(f, s, 50.0, ('p1', 'p2')))
    return out


def test_three_lines_recover_exact_gamma_through_unknown_launches():
    lengths = [0.025, 0.075, 0.15]
    r = extract_multiline(measured(F, lengths), lengths)
    g = exact_gamma(F)
    assert np.max(np.abs(r.gamma-g)/np.abs(g)) < 1e-9
    w = 2*np.pi*F
    assert np.allclose(r.eps_eff, (g.imag*C0/w)**2, rtol=1e-9)
    assert np.allclose(r.alpha_db_per_m, 20/np.log(10)*g.real, rtol=1e-8)
    assert r.pairs == ((0, 1), (0, 2), (1, 2))
    assert r.branch_consistent.all()
    assert np.nanmax(r.residual_beta) < 1e-6 and np.nanmax(r.residual_alpha) < 1e-6
    # pair (0, 1) passes a half wavelength: separation stays positive overall
    assert r.separation.min() > 0.05


def test_two_lines_give_gamma_without_consistency_indicators():
    lengths = [0.02, 0.05]
    r = extract_multiline(measured(F, lengths), lengths)
    g = exact_gamma(F)
    assert np.max(np.abs(r.gamma-g)/np.abs(g)) < 1e-9
    assert np.all(np.isnan(r.residual_beta)) and r.branch_consistent is None


def test_order_of_inputs_does_not_matter():
    lengths = [0.15, 0.025, 0.075]
    a = extract_multiline(measured(F, lengths), lengths)
    b = extract_multiline(measured(F, sorted(lengths)), sorted(lengths))
    assert np.allclose(a.gamma, b.gamma, rtol=1e-12)
    assert list(a.lengths) == sorted(lengths)


def test_many_wraps_with_and_without_hint():
    # dL = 0.3 m: beta dL ~ 2 pi * 70 at 40 GHz.
    lengths = [0.01, 0.11, 0.31]
    g = exact_gamma(F)
    r = extract_multiline(measured(F, lengths), lengths)
    assert np.max(np.abs(r.gamma-g)/np.abs(g)) < 1e-8
    # Start where the longest pair already exceeds a full turn: the hint picks the branch.
    f = F[F > 1e9]
    r = extract_multiline(measured(f, lengths), lengths, eps_eff_hint=3.0)
    assert np.max(np.abs(r.gamma-exact_gamma(f))/np.abs(exact_gamma(f))) < 1e-8
    assert r.branch_consistent.all()


def test_wrong_hint_is_flagged_as_branch_inconsistent():
    lengths = [0.01, 0.06, 0.135]     # dL 0.05, 0.075, 0.125 (and 0.05 again)
    true = (exact_gamma(F[:1]).imag*C0/(2*np.pi*F[:1]))[0]**2
    beta = 2*np.pi*F[0]*np.sqrt(true)/C0
    wrong = ((beta+60.0)*C0/(2*np.pi*F[0]))**2   # 60 rad/m off: pairs round differently
    r = extract_multiline(measured(F, lengths), lengths, eps_eff_hint=wrong)
    # The pairs start on different branches, which the first sample shows. Every
    # pair then follows the combined (wrong) prediction, so later samples can look
    # consistent: only the start of the band reveals a wrong hint.
    assert not r.branch_consistent[0] and r.residual_beta[0] > 5.0
    assert np.max(np.abs(r.gamma.imag-exact_gamma(F).imag)) > 10.0


def test_residual_grows_with_measurement_noise():
    lengths = [0.025, 0.075, 0.15]
    med = []
    for sigma in (0.0, 1e-5, 1e-4, 1e-3):
        r = extract_multiline(measured(F, lengths, noise=sigma, seed=3), lengths)
        med.append(np.median(r.residual_beta))
        err = np.median(np.abs(r.gamma.imag-exact_gamma(F).imag))
        if sigma:
            # the indicator is of the same order as the actual beta error
            assert 0.1 < med[-1]/err < 10
    assert med[0] < 1e-9
    assert med[1] < med[2] < med[3]
    assert 5 < med[2]/med[1] < 20 and 5 < med[3]/med[2] < 20


def test_touchstone_round_trip():
    lengths = [0.025, 0.075, 0.15]
    nets = [loads_touchstone(n.touchstone(), ports=2) for n in measured(F, lengths)]
    r = extract_multiline(nets, lengths)
    g = exact_gamma(F)
    assert np.max(np.abs(r.gamma-g)/np.abs(g)) < 1e-9


def test_sipi_rlgc_lines_with_dc_sample():
    # Lines made by rlgc_network directly (identity launches), DC included.
    f = np.concatenate(([0.0], F))
    lengths = [0.02, 0.07]
    r_, l_, g_, c_ = rlgc(f)
    nets = [rlgc_network(f, R=r_[:, None, None], L=[[l_]], G=g_[:, None, None], C=[[c_]], length=x)
            for x in lengths]
    r = extract_multiline(nets, lengths)
    g = exact_gamma(f[1:])
    assert np.max(np.abs(r.gamma[1:]-g)/np.abs(g)) < 1e-9
    # DC: G(0) = 0 so gamma(0) = sqrt(R G) = 0 and eps_eff is undefined.
    assert np.isnan(r.eps_eff[0]) and abs(r.gamma[0]) < 1e-6


@pytest.mark.parametrize('kwargs,match', [
    (dict(lengths=[0.1]), 'at least two'),
    (dict(lengths=[0.1, 0.1]), 'distinct'),
    (dict(lengths=[0.1, -0.2]), 'nonnegative'),
    (dict(lengths=[0.1, 0.2], eps_eff_hint=-1), 'eps_eff_hint'),
])
def test_rejects_bad_lengths_and_hint(kwargs, match):
    lengths = kwargs.pop('lengths')
    nets = measured(F, [0.1, 0.2])[:len(lengths)]
    with pytest.raises(ValueError, match=match):
        extract_multiline(nets, lengths, **kwargs)


def test_rejects_mismatched_networks():
    a, b = measured(F, [0.1, 0.2])
    with pytest.raises(ValueError, match='identical frequencies'):
        extract_multiline([a, measured(F[:-1], [0.2])[0]], [0.1, 0.2])
    other = LineNetwork(F, b.s, 25.0, b.port_names)
    with pytest.raises(ValueError, match='reference impedances'):
        extract_multiline([a, other], [0.1, 0.2])
    four = rlgc_network(F, R=np.zeros((2, 2)), L=np.diag([3e-7, 3e-7]), G=np.zeros((2, 2)),
                        C=np.diag([1e-10, 1e-10]), length=0.1)
    with pytest.raises(ValueError, match='two-port'):
        extract_multiline([a, four], [0.1, 0.2])
    with pytest.raises(TypeError):
        extract_multiline([a, b.s], [0.1, 0.2])
    zero = LineNetwork(F, np.zeros_like(b.s), 50.0, b.port_names)
    with pytest.raises(ValueError, match='S21 is zero'):
        extract_multiline([a, zero], [0.1, 0.2])


def beta_rms(f, lengths, sigma, seeds, estimate):
    """Median over frequency of the RMS-over-seeds relative beta error."""
    g = exact_gamma(f)
    err = [np.abs(estimate(measured(f, lengths, noise=sigma, seed=s)).imag-g.imag)/g.imag
           for s in seeds]
    return float(np.median(np.sqrt(np.mean(np.square(err), axis=0))))


def test_short_pair_through_half_wave_degeneracy_does_not_derail():
    # Pair (10, 14 mm) passes beta dL = pi near 22 GHz, where its two eigenvalues
    # meet. Tracking each pair on its own history let noise swap the assignment
    # there for good (1051 flagged frequencies over 20 seeds at this noise, median
    # beta error 2.5e-4); predicting every pair from the combined gamma keeps all
    # pairs on one branch.
    lengths = [0.010, 0.014, 0.060, 0.150]
    for seed in range(10):
        r = extract_multiline(measured(F, lengths, noise=3e-3, seed=seed), lengths)
        assert r.branch_consistent.all()
    err = beta_rms(F, lengths, 3e-3, range(10), lambda n: extract_multiline(n, lengths).gamma)
    assert err < 1.5e-4


def test_five_lines_heavy_noise_stay_on_branch():
    lengths = [0.010, 0.020, 0.045, 0.090, 0.180]
    flagged = sum(int(np.sum(~extract_multiline(measured(F, lengths, noise=1e-2, seed=s),
                                                lengths).branch_consistent)) for s in range(20))
    assert flagged <= 5          # was 3173 of 6000 before combined tracking
    err = beta_rms(F, lengths, 1e-2, range(20), lambda n: extract_multiline(n, lengths).gamma)
    assert err < 5e-4            # was 0.11


def reflect_short(f):
    """Ideal short at the line reference plane seen through each launch."""
    a, b = (abcd_to_s(m) for m in launches(f))
    s = np.zeros((len(f), 2, 2), complex)
    s[:, 0, 0] = a[:, 0, 0] - a[:, 0, 1]*a[:, 1, 0]/(1 + a[:, 1, 1])
    s[:, 1, 1] = b[:, 1, 1] - b[:, 1, 0]*b[:, 0, 1]/(1 + b[:, 0, 0])
    return s


def test_five_lines_heavy_noise_against_nist_multiline_trl():
    # Pre-registered limit of the independent comparison (2026-11-29): median beta
    # error at most 1.5 times scikit-rf NISTMultilineTRL on the same noisy data.
    skrf = require_tool('scikit-rf')
    from skrf.calibration import NISTMultilineTRL
    import warnings
    lengths, sigma, seeds = [0.010, 0.020, 0.045, 0.090, 0.180], 1e-2, range(20)
    freq = skrf.Frequency.from_f(F, unit='Hz')
    g = exact_gamma(F)
    ours, ref = [], []
    clock = Stopwatch()
    for seed in seeds:
        rng = np.random.default_rng(1000+seed)
        nets = measured(F, lengths, noise=sigma, seed=seed)
        refl = reflect_short(F)
        refl = refl + sigma*(rng.standard_normal(refl.shape)+1j*rng.standard_normal(refl.shape))
        with clock('openphysics'):
            ours.append(extract_multiline(nets, lengths).gamma)
        meas = [skrf.Network(frequency=freq, s=np.array(nets[0].s), z0=50),
                skrf.Network(frequency=freq, s=refl, z0=50)]
        meas += [skrf.Network(frequency=freq, s=np.array(n.s), z0=50) for n in nets[1:]]
        with clock('reference'), warnings.catch_warnings():
            warnings.simplefilter('ignore')
            cal = NISTMultilineTRL(meas, Grefls=[-1], l=lengths, er_est=3.0)
            cal.run()
            ref.append(np.asarray(cal.gamma))

    def med(est):
        e = [np.abs(x.imag-g.imag)/g.imag for x in est]
        return float(np.median(np.sqrt(np.mean(np.square(e), axis=0))))
    ratio = med(ours)/med(ref)
    record = make_record(case='multiline-gamma-noisy-5-lines', physics='multiline propagation constant',
        api='sipi.multiline.extract_multiline', discretization='pair eigenvalues, combined-gamma tracking',
        tool='scikit-rf', tool_discretization='NISTMultilineTRL gamma (DeGroot, Jargon, Marks 2002)',
        matched=['same noisy line S (20 seeds, sigma 1e-2)', 'lengths, frequencies, 50 ohm'],
        not_matched=['scikit-rf also receives a noisy reflect standard and er_est 3.0'],
        observables=[observable('beta error ratio', '1', 'median RMS beta error, sipi / NIST', ratio, 1.5)],
        analytical_acceptance='exact gamma of closed-form lines (this module)', stopwatch=clock)
    record['openphysics']['distribution'] = 'sipi'
    emit(record)
    assert ratio <= 1.5

