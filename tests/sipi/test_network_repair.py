# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Measured-network diagnostics and explicit repairs: invariance, exact reports, idempotence."""
import numpy as np
import pytest

from sipi import LineNetwork, diagnose_network, repair_network, rlgc_network

# Allowance for SVD reconstruction rounding (a few ulp), not a product tolerance.
ROUND = 1e-14
F = np.array([1e7, 2e8, 5e8, 1e9, 1.5e9, 3e9])


def lossy_pair():
    L = [[400e-9, 80e-9], [80e-9, 400e-9]]
    C = [[160e-12, -20e-12], [-20e-12, 160e-12]]
    return rlgc_network(F, R=[[5., .5], [.5, 5.]], L=L, G=[[2e-3, 0.], [0., 2e-3]], C=C,
                        length=.08, names=['p', 'n'])


def symmetric(net):
    return LineNetwork(net.frequency, (net.s + net.s.swapaxes(1, 2))/2, net.z_ref, net.port_names)


def sigma(s):
    return np.linalg.svd(s, compute_uv=False)[..., 0]


def test_passive_reciprocal_network_is_reported_and_left_bit_identical():
    net = symmetric(lossy_pair())
    d = diagnose_network(net)
    assert d.passive and d.to_dict()['passivity']['violating_ranges_hz'] == []
    assert d.to_dict()['reciprocity']['max_abs_s_minus_transpose'] == 0
    assert d.to_dict()['causality'] == 'not assessed'
    for kwargs in (dict(), dict(passivity_limit=1.), dict(symmetrize=True),
                   dict(symmetrize=True, passivity_limit=1.)):
        result = repair_network(net, **kwargs)
        np.testing.assert_array_equal(result.repaired.s, net.s)
        np.testing.assert_array_equal(result.repaired.frequency, net.frequency)
        assert all(c['changed_samples'] == 0 and c['max_abs_entry_change'] == 0 for c in result.changes)
        assert result.original is net


def injected():
    """A passive pair with gain 1.08 at 1 GHz and 1.5 GHz and a small nonreciprocity."""
    base = symmetric(lossy_pair())  # bit-symmetric, so only the injected entry is nonreciprocal
    s = np.array(base.s)
    s[3:5] *= 1.08
    s[1, 0, 2] += .01   # S13 != S31 at 200 MHz
    return LineNetwork(base.frequency, s, base.z_ref, base.port_names)


def test_diagnosis_values_match_direct_computation():
    net = injected()
    d = diagnose_network(net).to_dict()
    expected = sigma(net.s)
    assert d['passivity']['max_singular_value'] == expected.max()
    assert d['passivity']['violating_samples'] == int((expected > 1).sum())
    assert d['passivity']['violating_ranges_hz'] == [[1e9, 1.5e9]]
    assert d['reciprocity']['frequency_hz'] == 2e8
    assert d['reciprocity']['max_abs_s_minus_transpose'] == pytest.approx(.01, rel=1e-6)
    assert d['grid']['has_dc'] is False and d['grid']['min_step_hz'] == 1.9e8
    assert d['grid']['step_relative_spread'] == pytest.approx((1.5e9-1.9e8)/1.5e9)
    tolerant = diagnose_network(net, passivity_tolerance=1.).to_dict()
    assert tolerant['passivity']['violating_samples'] == 0


def test_passivity_clipping_reports_exactly_what_changed():
    net = injected()
    before = sigma(net.s)
    result = repair_network(net, passivity_limit=1.)
    (change,) = result.changes
    after = sigma(result.repaired.s)
    assert np.all(after <= 1 + ROUND)
    assert result.after.to_dict()['passivity']['max_singular_value'] == after.max()
    delta = result.repaired.s - net.s
    entry = np.max(np.abs(delta), axis=(1, 2))
    assert change['max_abs_entry_change'] == entry.max() > 0
    assert change['changed_frequency_hz'] == [1e9, 1.5e9] == F[before > 1].tolist()
    # Clipping singular values to 1 changes S by exactly sigma_max - 1 in spectral norm.
    norm = np.linalg.norm(delta, ord=2, axis=(1, 2))
    np.testing.assert_allclose(norm[before > 1], before[before > 1] - 1, rtol=1e-12)
    assert change['max_spectral_norm_change'] == pytest.approx((before - 1).max(), rel=1e-12)
    # Samples within the limit are untouched bit for bit; the input is unchanged.
    np.testing.assert_array_equal(result.repaired.s[before <= 1], net.s[before <= 1])
    np.testing.assert_array_equal(net.s, injected().s)
    # A stricter limit leaves margin.
    strict = repair_network(net, passivity_limit=.99)
    assert sigma(strict.repaired.s).max() <= .99*(1 + ROUND)


def test_symmetrize_is_idempotent_and_never_raises_the_singular_value():
    net = injected()
    once = repair_network(net, symmetrize=True)
    twice = repair_network(once.repaired, symmetrize=True)
    np.testing.assert_array_equal(twice.repaired.s, once.repaired.s)
    assert twice.changes[0]['changed_samples'] == 0
    assert once.changes[0]['changed_frequency_hz'] == [2e8]
    assert once.changes[0]['max_abs_entry_change'] == pytest.approx(.005, rel=1e-9)
    assert np.all(sigma(once.repaired.s) <= sigma(net.s) * (1 + ROUND))
    np.testing.assert_array_equal(once.repaired.s, once.repaired.s.swapaxes(1, 2))


def test_symmetrize_then_clip_keeps_symmetry_and_passivity():
    result = repair_network(injected(), symmetrize=True, passivity_limit=1.)
    s = result.repaired.s
    assert [c['repair'] for c in result.changes] == ['symmetrize', 'passivity']
    assert np.max(np.abs(s - s.swapaxes(1, 2))) < ROUND
    assert np.all(sigma(s) <= 1 + ROUND)
    again = repair_network(result.repaired, passivity_limit=1.)
    assert again.changes[0]['max_abs_entry_change'] < ROUND


def test_dc_extrapolation_methods_against_the_line_dc_value():
    f = np.array([0., 1e6, 2e6, 5e7, 1e9])
    full = rlgc_network(f, R=[[2.]], L=[[400e-9]], G=[[1e-4]], C=[[160e-12]], length=.1, names=['s'])
    missing = LineNetwork(f[1:], full.s[1:], full.z_ref, full.port_names)
    for method, tolerance in (('real-linear', 1e-4), ('real-even-quadratic', 1e-6)):
        result = repair_network(missing, dc_method=method)
        assert result.repaired.frequency[0] == 0 and result.changes[0]['added_frequency_hz'] == [0.]
        dc = result.repaired.s[0]
        assert np.all(dc.imag == 0)
        assert np.max(np.abs(dc - full.s[0])) < tolerance, method
        np.testing.assert_array_equal(result.repaired.s[1:], missing.s)
    given = repair_network(missing, dc_method='given', dc_value=full.s[0].real)
    np.testing.assert_array_equal(given.repaired.s[0], full.s[0].real)
    with pytest.raises(ValueError, match='already has a DC sample'):
        repair_network(full, dc_method='real-linear')
    with pytest.raises(ValueError, match='give real values'):
        repair_network(missing, dc_method='given', dc_value=full.s[0] + 1e-3j)
    with pytest.raises(ValueError, match='dc_method must be'):
        repair_network(missing, dc_method='cubic')
    with pytest.raises(ValueError, match='needs dc_method given'):
        repair_network(missing, dc_value=full.s[0].real)


def test_dc_sample_is_included_in_later_repairs_and_argument_checks():
    net = injected()
    result = repair_network(net, dc_method='real-even-quadratic', symmetrize=True, passivity_limit=1.)
    assert [c['repair'] for c in result.changes] == ['dc', 'symmetrize', 'passivity']
    assert result.repaired.frequency[0] == 0
    assert result.after.to_dict()['passivity']['max_singular_value'] <= 1 + ROUND
    with pytest.raises(ValueError, match='passivity_limit'):
        repair_network(net, passivity_limit=0)
    with pytest.raises(ValueError, match='symmetrize must be'):
        repair_network(net, symmetrize='yes')
    with pytest.raises(ValueError, match='passivity_tolerance'):
        diagnose_network(net, passivity_tolerance=-1)
    with pytest.raises(TypeError):
        repair_network(net.s)


def test_mixed_mode_networks_are_diagnosed_in_their_own_basis():
    mixed = symmetric(lossy_pair()).mixed_mode()
    d = diagnose_network(mixed).to_dict()
    assert d['basis'] == 'mixed-mode' and d['port_names'] == ['d_near', 'd_far', 'c_near', 'c_far']
    assert d['passivity']['violating_samples'] == 0
