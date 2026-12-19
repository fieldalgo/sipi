# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Diagnostics and explicit, opt-in repairs for sampled (measured) S networks.

diagnose_network reports passivity (largest singular value per sample and the
frequency runs where it exceeds 1 + tolerance), reciprocity (max |S - S^T|),
whether a DC sample exists and how uniform the frequency grid is. It changes
nothing and makes no causality claim; causality is neither assessed nor
repaired here.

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


def diagnose_network(network, *, passivity_tolerance=0.0):
    """Return NetworkDiagnosis for a single-ended or mixed-mode LineNetwork.

    A sample violates passivity when its largest singular value exceeds
    1 + passivity_tolerance (default 0: any value above one). The grid record
    gives the smallest and largest step and their relative spread
    (max - min)/max; no uniformity threshold is applied.

    Arguments: network is the LineNetwork; passivity_tolerance is dimensionless.

    Returns: a NetworkDiagnosis.

    Errors: a network that is not a LineNetwork raises TypeError; a negative or
    nonfinite passivity_tolerance raises ValueError.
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
