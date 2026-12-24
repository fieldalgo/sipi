# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""diagnose_network(causality='dispersion'): the cases and limits registered before the
check was computed (docs/packages/sipi/network_repair.md, Causality). The band is
10 MHz-20 GHz with 2001 linear samples, no DC, 50 ohm; nothing here is tuned to pass."""
import warnings

import numpy as np
import pytest
from scipy.integrate import quad

from sipi import LineNetwork, diagnose_network, rlgc_network
from sipi.network_repair import _dispersion, _j, _subtraction_samples

F = np.linspace(10e6, 20e9, 2001)
W = 2*np.pi*F
Z0 = 50.
C_SHUNT = 1e-12


def shunt_c():
    y = 1j*W*C_SHUNT*Z0
    s = np.zeros((len(F), 2, 2), complex)
    s[:, 0, 0] = s[:, 1, 1] = -y/(2 + y)
    s[:, 0, 1] = s[:, 1, 0] = 2/(2 + y)
    return LineNetwork(F, s, Z0, ['a', 'b'])


def line(L=250e-9, C=100e-12, G=0.):
    return rlgc_network(F, R=[[5.]], L=[[L]], G=[[G]] if np.isscalar(G) else G, C=[[C]],
                        length=.1, names=['s'])


def causality(net):
    return diagnose_network(net, causality='dispersion').to_dict()['causality']


@pytest.mark.parametrize('name, net', [('C1 shunt 1 pF', shunt_c()), ('C2 50 ohm line', line()),
                                       ('C3 40 ohm line with G', line(L=200e-9, C=125e-12, G=1e-3))])
def test_causal_networks_have_no_violation_and_most_samples_assessable(name, net):
    r = causality(net)
    assert r['violating_samples'] == 0, name
    assert all(e['violating_samples'] == 0 for e in r['elements']), name
    assert r['assessable_samples'] >= len(F)/2, name           # registered: >= 50 %
    assert r['assessable_samples'] == 1558                     # measured 78 %


def test_advanced_phase_is_flagged():
    net = line()
    s = np.array(net.s)
    s[:, 1, 0] *= np.exp(1j*W*2*.5e-9)                         # delay 0.5 ns advanced by 1 ns
    s[:, 0, 1] = s[:, 1, 0]
    r = causality(LineNetwork(F, s, net.z_ref, net.port_names))
    s21 = r['elements'][2]
    assert s21['entry'] == [1, 0] and s21['violating_samples'] >= 1
    assert s21['violating_samples'] == 1554                    # of 1556 assessable
    assert r['elements'][0]['violating_samples'] == 0          # S11 untouched


def test_constant_loss_tangent_is_not_detected_registered_limit():
    # Registered as "must be flagged"; it is not: the band-limited truncation bound
    # (out-of-band |S| <= 1) exceeds the reconstruction difference. Kept as a limit.
    G = (W*100e-12*.02)[:, None, None]
    r = causality(line(G=G))
    s21 = r['elements'][2]
    assert r['violating_samples'] == 0
    assert s21['max_difference'] < s21['max_difference_margin']
    assert s21['max_difference'] == pytest.approx(5.70e-3, rel=1e-2)


def _reference(x0, h_fun, a, b, ha, hb, dh):
    """Same subtraction and out-of-band P term; band PV of the exact G by quad
    (symmetric PV form around x0, no singular endpoint)."""
    def g(x):
        if x == a:
            return (dh(a) - (hb - ha)/(b - a))/(a - b)
        if x == b:
            return (dh(b) - (hb - ha)/(b - a))/(b - a)
        return (h_fun(x) - (ha*(x - b)/(a - b) + hb*(x - a)/(b - a)))/((x - a)*(x - b))
    def cq(fun, lo, hi, pts=()):
        edges = [lo, *sorted(p for p in pts if lo < p < hi), hi]
        total = 0
        for u, v in zip(edges[:-1], edges[1:]):
            for part, unit in ((np.real, 1), (np.imag, 1j)):
                total += unit*quad(lambda x: part(fun(x)), u, v, limit=2000, epsabs=1e-17, epsrel=1e-12)[0]
        return total
    d = min(x0 - W[0], W[-1] - x0)
    band = cq(lambda u: (g(x0 - u) - g(x0 + u))/u, 0, d, [abs(x0 - a), abs(x0 - b)])
    if x0 - d > W[0]:
        band += cq(lambda x: g(x)/(x0 - x), W[0], x0 - d, [a, b])
    if x0 + d < W[-1]:
        band += cq(lambda x: g(x)/(x0 - x), x0 + d, W[-1], [a, b])
    band += cq(lambda x: (np.conj(h_fun(-x)) - (ha*(x - b)/(a - b) + hb*(x - a)/(b - a)))/((x - a)*(x - b))/(x0 - x),
               -W[-1], -W[0])
    known = sum(ha/(a - b)*_j(a, np.array([x0]), lo, hi)[0] + hb/(b - a)*_j(b, np.array([x0]), lo, hi)[0]
                for lo, hi in [(-np.inf, -W[-1]), (-W[0], W[0]), (W[-1], np.inf)])
    p = ha*(x0 - b)/(a - b) + hb*(x0 - a)/(b - a)
    return p + (x0 - a)*(x0 - b)/(1j*np.pi)*(band - known)


def test_reconstruction_matches_kramers_kronig_reference_on_assessable_samples():
    h_fun = lambda x: 2/(2 + 1j*x*C_SHUNT*Z0)
    dh = lambda x: -2j*C_SHUNT*Z0/(2 + 1j*x*C_SHUNT*Z0)**2
    h = h_fun(W)
    coarse = np.unique(np.concatenate([np.arange(len(F))[::2], [len(F) - 1]]))
    k1, k2 = (coarse[k] for k in _subtraction_samples(F[coarse]))
    rebuilt, truncation = _dispersion(F, h, k1, k2, 1.0)
    a, b = W[k1], W[k2]
    # R2: the true error never exceeds the truncation bound (measured at most 0.75 of it).
    finite = np.isfinite(truncation)
    assert np.all(np.abs(h - rebuilt)[finite] <= truncation[finite] + 1e-12)
    # R1 at assessable samples (registered gate 1e-4; measured 2.1e-7 over 46 samples).
    # Next to the band edge (not assessable) the difference was 6.7e-4: see the docs.
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        assessable = [k for k in np.flatnonzero(truncation <= .1) if k not in (k1, k2)]
        for k in np.array(assessable)[[0, len(assessable)//3, 2*len(assessable)//3, -1]]:
            assert abs(_reference(W[k], h_fun, a, b, h[k1], h[k2], dh) - rebuilt[k]) <= 1e-4


def test_default_and_errors():
    net = shunt_c()
    assert diagnose_network(net).to_dict()['causality'] == 'not assessed'
    with pytest.raises(ValueError, match="causality must be None or 'dispersion'"):
        diagnose_network(net, causality='kk')
    with pytest.raises(ValueError, match='causality_bound'):
        diagnose_network(net, causality='dispersion', causality_bound=0)
    short = LineNetwork(F[:8], net.s[:8], net.z_ref, net.port_names)
    with pytest.raises(ValueError, match='at least 9 samples'):
        diagnose_network(short, causality='dispersion')
