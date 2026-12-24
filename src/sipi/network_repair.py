# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Diagnostics and explicit, opt-in repairs for sampled (measured) S networks.

diagnose_network reports passivity (largest singular value per sample and the
frequency runs where it exceeds 1 + tolerance), reciprocity (max |S - S^T|),
whether a DC sample exists and how uniform the frequency grid is. It changes
nothing. With causality='dispersion' it also checks every S entry against the
generalized dispersion relations with two subtraction points (Triverio and
Grivet-Talocia, IEEE Trans. Adv. Packag. 29(1), 2006): the entry is rebuilt from
its own in-band samples, and a sample whose difference exceeds the truncation
bound (out-of-band |S_ij| <= causality_bound) plus a discretization estimate is
reported as a causality violation. Causality is never repaired.

repair_network applies only the repairs it is asked for, in a fixed order:
DC extrapolation (adds one sample), reciprocity symmetrization (S + S^T)/2,
then passivity clipping of singular values above a limit. Every repair records
what it changed: the modified frequencies, the largest entry change |dS| and
the spectral norm of dS, with the frequency where each is largest. The input
network is never modified; samples a repair does not need to touch are copied
bit for bit.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .network import LineNetwork

__all__ = ['NetworkDiagnosis', 'NetworkRepair', 'diagnose_network', 'repair_network']


def _runs(frequency, mask):
    """[[first, last], ...] sample frequencies of consecutive True runs."""
    edges = np.flatnonzero(np.diff(np.concatenate([[0], mask.astype(int), [0]])))
    return [[float(frequency[a]), float(frequency[b-1])] for a, b in zip(edges[::2], edges[1::2])]


# Causality check (diagnose_network(causality='dispersion')): a sample is not
# assessable when the truncation bound plus the discretization estimate exceeds
# this, and a difference must exceed the bounds by more than the absolute
# tolerance to count as a violation (both dimensionless, fixed before
# validation; see docs/packages/sipi/network_repair.md).
CAUSALITY_ASSESSABLE_LIMIT = 0.1
CAUSALITY_ATOL = 1e-6


def _log_abs(x):
    """ln|x| with ln|0| taken as 0 (the PV terms at a shared node cancel)."""
    a = np.abs(x)
    out = np.zeros_like(a)
    np.log(a, out=out, where=a > 0)
    return out


def _segment_weights(x0, x1, w):
    """Weights of the two end values of one linear segment [x0, x1] (arrays)."""
    h = x1 - x0
    ell = _log_abs(w[:, None] - x0[None]) - _log_abs(w[:, None] - x1[None])
    s = (w[:, None] - x0[None])/h[None]
    return (1 - s)*ell + 1, s*ell - 1


def _pv_band(nodes_list, w):
    """Dense weights for the band integral over a list of node arrays (each a
    contiguous band piece). Returns W of shape (len(w), sum(len(nodes)))."""
    blocks = []
    for x in nodes_list:
        W = np.zeros((len(w), len(x)))
        a, b = _segment_weights(x[:-1], x[1:], w)
        W[:, :-1] += a
        W[:, 1:] += b
        blocks.append(W)
    return np.hstack(blocks)


def _j(c, w, lo, hi):
    """integral_lo^hi dx / ((x - c)(w - x)) for c outside [lo, hi] and w not in (lo, hi);
    lo may be -inf and hi may be inf. Elementwise in w; inf where w is an endpoint."""
    with np.errstate(divide='ignore', invalid='ignore'):
        if np.isneginf(lo):
            value = np.log(np.abs((hi - c)/(w - hi)))
        elif np.isposinf(hi):
            value = np.log(np.abs((w - lo)/(lo - c)))
        else:
            value = np.log(np.abs((hi - c)*(w - lo)/((lo - c)*(w - hi))))
        return value/(w - c)


def _dispersion(f, h, k1, k2, bound):
    """Rebuild h (one S entry on positive frequencies f) with two subtractions.

    Returns (rebuilt, truncation): the reconstruction at every sample from the
    in-band data and the bound on the unknown out-of-band part."""
    w = 2*np.pi*np.asarray(f, float)
    a, b = w[k1], w[k2]
    ha, hb = h[k1], h[k2]
    def poly(x):
        return ha*(x - b)/(a - b) + hb*(x - a)/(b - a)
    def pi(x):
        return (x - a)*(x - b)
    has_dc = w[0] == 0
    # Nodes: the mirrored negative band (H(-w) = conj H(w)) and the positive band.
    neg_w = -w[::-1][:-1] if has_dc else -w[::-1]
    neg_h = np.conj(h[::-1][:-1]) if has_dc else np.conj(h[::-1])
    with np.errstate(divide='ignore', invalid='ignore'):
        g_pos = (h - poly(w))/pi(w)
        g_neg = (neg_h - poly(neg_w))/pi(neg_w)
    for k in (k1, k2):  # 0/0 at a subtraction point: the mean of its neighbours
        g_pos[k] = (g_pos[k-1] + g_pos[k+1])/2
    if has_dc:
        nodes = [np.concatenate([neg_w, w])]
        values = np.concatenate([g_neg, g_pos])
        outside = [(-np.inf, -w[-1]), (w[-1], np.inf)]
    else:
        nodes = [neg_w, w]
        values = np.concatenate([g_neg, g_pos])
        outside = [(-np.inf, -w[-1]), (-w[0], w[0]), (w[-1], np.inf)]
    band = _pv_band(nodes, w) @ values
    known = np.zeros(len(w), complex)
    truncation = np.zeros(len(w))
    with np.errstate(divide='ignore', invalid='ignore'):
        for lo, hi in outside:
            ja, jb = _j(a, w, lo, hi), _j(b, w, lo, hi)
            known += ha/(a - b)*ja + hb/(b - a)*jb
            truncation += np.abs((ja - jb)/(a - b))
        p = pi(w)
        rebuilt = poly(w) + p/(1j*np.pi)*(band - known)
        truncation = np.abs(p)/np.pi*bound*truncation
    for k in (k1, k2):
        rebuilt[k], truncation[k] = h[k], 0.0
    return rebuilt, truncation


def _subtraction_samples(f):
    """Indices of the samples nearest 1/3 and 2/3 of the band (never the ends)."""
    n = len(f)
    picks = []
    for frac in (1/3, 2/3):
        k = int(np.argmin(np.abs(f - (f[0] + frac*(f[-1] - f[0])))))
        picks.append(min(max(k, 1), n - 2))
    if picks[0] == picks[1]:
        raise ValueError('the causality check needs two distinct interior subtraction samples')
    return picks


def _causality_record(f, s, bound):
    """JSON-ready causality record of a sampled S (positive frequencies)."""
    n = len(f)
    if n < 9:
        raise ValueError('the causality check needs at least 9 samples')
    fine = np.arange(n)
    coarse = np.unique(np.concatenate([fine[::2], [n - 1]]))
    k1, k2 = _subtraction_samples(f[coarse])
    k1c, k2c = coarse[k1], coarse[k2]
    ports = s.shape[1]
    elements, worst = [], np.zeros(n, bool)
    assessable_any = np.zeros(n, bool)
    for i in range(ports):
        for j in range(ports):
            h = s[:, i, j]
            rebuilt, trunc = _dispersion(f, h, k1c, k2c, bound)
            coarse_rebuilt, _ = _dispersion(f[coarse], h[coarse], k1, k2, bound)
            disc = np.full(n, np.nan)
            disc[coarse] = np.abs(rebuilt[coarse] - coarse_rebuilt)
            odd = np.setdiff1d(fine, coarse)
            disc[odd] = (disc[odd - 1] + disc[odd + 1])/2
            error = np.abs(h - rebuilt)
            margin = trunc + disc
            with np.errstate(invalid='ignore'):
                assessable = np.isfinite(margin) & (margin <= CAUSALITY_ASSESSABLE_LIMIT)
            violating = assessable & (error > margin + CAUSALITY_ATOL)
            worst |= violating
            assessable_any |= assessable
            sel = np.flatnonzero(assessable)
            m = int(sel[np.argmax(error[sel])]) if len(sel) else None
            elements.append(dict(
                entry=[i, j], assessable_samples=int(assessable.sum()),
                violating_samples=int(violating.sum()), violating_ranges_hz=_runs(f, violating),
                max_difference=None if m is None else float(error[m]),
                max_difference_frequency_hz=None if m is None else float(f[m]),
                max_difference_margin=None if m is None else float(margin[m]),
                truncation_bound_range=[float(np.nanmin(trunc[sel])), float(np.nanmax(trunc[sel]))] if len(sel) else None,
                discretization_estimate_range=[float(np.nanmin(disc[sel])), float(np.nanmax(disc[sel]))] if len(sel) else None))
    return dict(method='dispersion', subtraction_hz=[float(f[k1c]), float(f[k2c])],
                out_of_band_bound=bound, assessable_limit=CAUSALITY_ASSESSABLE_LIMIT,
                atol=CAUSALITY_ATOL, samples=n, assessable_samples=int(assessable_any.sum()),
                violating_samples=int(worst.sum()), violating_ranges_hz=_runs(f, worst),
                elements=elements)


@dataclass(frozen=True)
class NetworkDiagnosis:
    """Raw diagnostic values; booleans compare exactly against the stated limits.

    Units: frequency in Hz. max_singular_value (the largest singular value of S at each
    sample), reciprocity_residual (max |S - S^T| at each sample) and passivity_tolerance
    are dimensionless. record is the JSON-ready summary that to_dict() returns.

    Example: docs/packages/sipi/network_repair.md runs diagnose_network, which returns
    it.
    """
    frequency: np.ndarray
    max_singular_value: np.ndarray
    reciprocity_residual: np.ndarray
    passivity_tolerance: float
    record: dict = field(repr=False)

    @property
    def passive(self):
        return self.record['passivity']['violating_samples'] == 0

    def to_dict(self):
        return dict(self.record)


def diagnose_network(network, *, passivity_tolerance=0.0, causality=None, causality_bound=1.0):
    """Return NetworkDiagnosis for a single-ended or mixed-mode LineNetwork.

    A sample violates passivity when its largest singular value exceeds
    1 + passivity_tolerance (default 0: any value above one). The grid record
    gives the smallest and largest step and their relative spread
    (max - min)/max; no uniformity threshold is applied.

    causality=None (default) records causality as 'not assessed'.
    causality='dispersion' checks every entry with the generalized dispersion
    relations (two subtraction samples near 1/3 and 2/3 of the band); the
    out-of-band entries are assumed bounded by causality_bound (default 1, a
    passive S). The record gives, per entry, the samples that can be assessed,
    the violating samples and their frequency ranges and the largest difference
    with its margin (truncation bound + discretization estimate). Nothing is
    repaired.

    Arguments: network is the LineNetwork; passivity_tolerance and causality_bound
    are dimensionless.

    Returns: a NetworkDiagnosis.

    Errors: a network that is not a LineNetwork raises TypeError; a negative or
    nonfinite passivity_tolerance, a causality other than None or 'dispersion',
    a causality_bound that is not finite and positive, or fewer than 9 samples
    for the causality check raise ValueError.
    """
    if not isinstance(network, LineNetwork):
        raise TypeError('diagnose_network requires a LineNetwork')
    tolerance = float(passivity_tolerance)
    if not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError('passivity_tolerance must be a finite value >= 0')
    f, s = network.frequency, network.s
    sigma = np.linalg.svd(s, compute_uv=False)[:, 0]
    reciprocity = np.max(np.abs(s - s.swapaxes(1, 2)), axis=(1, 2))
    violating = sigma > 1 + tolerance
    i, j = int(np.argmax(sigma)), int(np.argmax(reciprocity))
    steps = np.diff(f)
    grid = dict(samples=len(f), first_hz=float(f[0]), last_hz=float(f[-1]), has_dc=bool(f[0] == 0))
    if len(steps):
        grid.update(min_step_hz=float(steps.min()), max_step_hz=float(steps.max()),
                    step_relative_spread=float((steps.max()-steps.min())/steps.max()))
    record = dict(basis=network.basis, port_names=list(network.port_names),
        passivity=dict(max_singular_value=float(sigma[i]), frequency_hz=float(f[i]),
                       tolerance=tolerance, violating_samples=int(violating.sum()),
                       violating_ranges_hz=_runs(f, violating)),
        reciprocity=dict(max_abs_s_minus_transpose=float(reciprocity[j]), frequency_hz=float(f[j])),
        grid=grid, causality='not assessed')
    if causality == 'dispersion':
        bound = float(causality_bound)
        if not np.isfinite(bound) or bound <= 0:
            raise ValueError('causality_bound must be a finite positive value')
        record['causality'] = _causality_record(f, s, bound)
    elif causality is not None:
        raise ValueError("causality must be None or 'dispersion'")
    for value in (sigma, reciprocity):
        value.setflags(write=False)
    return NetworkDiagnosis(f, sigma, reciprocity, tolerance, record)


def _change(name, frequency, before, after, **extra):
    delta = after - before
    entry = np.max(np.abs(delta), axis=(1, 2))
    norm = np.linalg.norm(delta, ord=2, axis=(1, 2))
    changed = entry > 0
    i, j = int(np.argmax(entry)), int(np.argmax(norm))
    return dict(repair=name, changed_samples=int(changed.sum()),
                changed_frequency_hz=frequency[changed].tolist(),
                max_abs_entry_change=float(entry[i]), max_abs_entry_change_frequency_hz=float(frequency[i]),
                max_spectral_norm_change=float(norm[j]), max_spectral_norm_change_frequency_hz=float(frequency[j]),
                **extra)


@dataclass(frozen=True)
class NetworkRepair:
    """The untouched original, the repaired network and one record per repair.

    Fields: changes holds one JSON-ready record per repair applied ('dc',
    'symmetrize', 'passivity', in that order); before and after are the
    NetworkDiagnosis of the original and repaired networks.

    Example: docs/packages/sipi/network_repair.md runs repair_network, which returns
    it.
    """
    original: LineNetwork
    repaired: LineNetwork
    changes: tuple
    before: NetworkDiagnosis
    after: NetworkDiagnosis

    def to_dict(self):
        return dict(changes=[dict(c) for c in self.changes], before=self.before.to_dict(),
                    after=self.after.to_dict())


def _dc_sample(network, method, value):
    f, s = network.frequency, network.s
    n = len(network.port_names)
    if method == 'given':
        dc = np.asarray(value, dtype=complex)
        if dc.shape != (n, n) or not np.all(np.isfinite(dc)):
            raise ValueError('given DC S must be a finite (ports, ports) matrix')
        if np.any(dc.imag != 0):
            raise ValueError('S at DC of a real network is real; give real values')
        return dc
    if value is not None:
        raise ValueError('dc_value is used only with dc_method given')
    if len(f) < 2:
        raise ValueError('DC extrapolation needs at least two samples')
    f1, f2 = f[0], f[1]
    r1, r2 = s[0].real, s[1].real
    if method == 'real-linear':
        real = r1 - f1*(r2 - r1)/(f2 - f1)
    elif method == 'real-even-quadratic':
        # Re S is even in f: fit a + b*f**2 through the first two samples.
        real = (f2**2*r1 - f1**2*r2)/(f2**2 - f1**2)
    else:
        raise ValueError("dc_method must be None, 'real-linear', 'real-even-quadratic' or 'given'")
    return real.astype(complex)  # Im S is odd in f, so it is zero at DC.


def repair_network(network, *, dc_method=None, dc_value=None, symmetrize=False,
                   passivity_limit=None):
    """Return NetworkRepair; with no options the repaired network equals the input.

    dc_method (only for a network without a DC sample): 'real-linear'
    extrapolates Re S linearly from the first two samples, 'real-even-quadratic'
    fits Re S = a + b*f**2 through them (Re S is even in f), 'given' uses
    dc_value; Im S at DC is set to zero. symmetrize=True replaces S by
    (S + S^T)/2, which never increases the largest singular value.
    passivity_limit (for example 1.0) replaces singular values above the limit
    by the limit, S = U min(Sigma, limit) V^H, only at samples that exceed it;
    a symmetric S stays symmetric. Order: DC, symmetrize, passivity.

    Returns: a NetworkRepair.

    Errors: a network that is not a LineNetwork raises TypeError; inconsistent options
    (dc_method with a DC sample present, dc_value without dc_method, a non-boolean
    symmetrize) raise ValueError.
    """
    if not isinstance(network, LineNetwork):
        raise TypeError('repair_network requires a LineNetwork')
    before = diagnose_network(network)
    f, s, changes = network.frequency, np.array(network.s), []
    if dc_method is not None:
        if f[0] == 0:
            raise ValueError('the network already has a DC sample; nothing to extrapolate')
        dc = _dc_sample(network, dc_method, dc_value)
        f, s = np.concatenate([[0.], f]), np.concatenate([dc[None], s])
        changes.append(dict(repair='dc', method=dc_method, added_frequency_hz=[0.],
                            dc_s=dict(real=dc.real.tolist(), imag=dc.imag.tolist()),
                            dc_max_singular_value=float(np.linalg.svd(dc, compute_uv=False)[0])))
    elif dc_value is not None:
        raise ValueError('dc_value needs dc_method given')
    if not isinstance(symmetrize, bool):
        raise ValueError('symmetrize must be True or False')
    if symmetrize:
        new = (s + s.swapaxes(1, 2))/2
        changes.append(_change('symmetrize', f, s, new))
        s = new
    if passivity_limit is not None:
        limit = float(passivity_limit)
        if not np.isfinite(limit) or limit <= 0:
            raise ValueError('passivity_limit must be a finite positive value')
        u, sigma, vh = np.linalg.svd(s)
        over = sigma[:, 0] > limit
        new = s.copy()
        if over.any():
            clipped = np.minimum(sigma[over], limit)
            new[over] = (u[over]*clipped[:, None, :]) @ vh[over]
        changes.append(_change('passivity', f, s, new, limit=limit,
                               clipped_samples=int(over.sum()),
                               max_singular_value_before=float(sigma[:, 0].max())))
        s = new
    repaired = LineNetwork(f, s, network.z_ref, network.port_names, network.basis)
    return NetworkRepair(network, repaired, tuple(changes), before, diagnose_network(repaired))
