# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Experimental: propagation constant from lines of different length (multiline).

Two-port measurements of uniform lines that differ only in length and share the
same launches give gamma(f) = alpha + j beta without knowing the launches or the
line impedance. For lines i < j with cascade matrices M_i = A T(L_i) B, the
matrix M_j M_i^-1 = A T(L_j - L_i) A^-1 is similar to diag(exp(-gamma dL),
exp(+gamma dL)), so its eigenvalues give gamma (the "line" step of TRL,
Engen and Hoer 1979). With three or more lines every pair is solved and the
pair estimates are combined with inverse-variance weights dL^2 |sinh(gamma dL)|^2
(first-order eigenvalue sensitivity for equal, independent S noise; after the
weighting idea of Marks 1991, not his full Gauss-Markov estimator). The weighted
scatter of the pair estimates is reported as a consistency indicator.

Conventions follow ``sipi.network``: exp(+j omega t), forward transmission has
negative phase, so the forward eigenvalue is exp(-gamma dL) with beta > 0.
This module does not estimate the line impedance, de-embed launches, or check
that the inputs really are the same line with identical launches.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .network import LineNetwork

__all__ = ['MultilineExtraction', 'extract_multiline']

C0 = 299_792_458.0
NP_TO_DB = 20/np.log(10)


@dataclass(frozen=True)
class MultilineExtraction:
    """Propagation constant extracted from lines of different length.

    ``gamma`` is in 1/m (alpha in Np/m, beta in rad/m). ``pair_gamma`` has one
    row per pair in ``pairs`` (indices into the sorted ``lengths``) and
    ``weights`` the matching nonnegative combination weights. ``separation`` is
    the largest |sinh(gamma dL)| over the pairs at each frequency: values near
    zero mean every pair is close to a multiple of a half wavelength and the
    result is ill-conditioned there. ``residual_beta`` and ``residual_alpha``
    are the weighted RMS scatter of the pair estimates about ``gamma`` and are
    NaN with only two lines (one pair). ``branch_consistent`` is False where a
    pair's beta differs from the combined beta by more than a quarter of its
    2 pi / dL branch spacing (None with only two lines); do not use the result
    at frequencies where it is False.
    """
    frequency: np.ndarray
    lengths: np.ndarray
    gamma: np.ndarray
    pairs: tuple[tuple[int, int], ...]
    pair_gamma: np.ndarray
    weights: np.ndarray
    separation: np.ndarray
    residual_alpha: np.ndarray
    residual_beta: np.ndarray
    branch_consistent: np.ndarray | None

    @property
    def alpha(self):
        """Attenuation in Np/m."""
        return self.gamma.real

    @property
    def alpha_db_per_m(self):
        """Attenuation in dB/m."""
        return NP_TO_DB*self.gamma.real

    @property
    def beta(self):
        """Phase constant in rad/m."""
        return self.gamma.imag

    @property
    def eps_eff(self):
        """Effective permittivity (beta c / omega)^2; NaN at DC."""
        omega = 2*np.pi*self.frequency
        with np.errstate(divide='ignore', invalid='ignore'):
            return np.where(omega > 0, (self.gamma.imag*C0/np.where(omega > 0, omega, 1))**2, np.nan)


def _transfer(s):
    """Cascade (T) matrices with [b1, a1] = T [a2, b2]; T_total = T_1 T_2."""
    s11, s12, s21, s22 = s[:, 0, 0], s[:, 0, 1], s[:, 1, 0], s[:, 1, 1]
    if np.any(np.abs(s21) < 1e-12):
        raise ValueError('S21 is zero (or below 1e-12) at some frequency; T matrix undefined')
    t = np.empty_like(s)
    t[:, 0, 0] = -(s11*s22-s12*s21)/s21
    t[:, 0, 1] = s11/s21
    t[:, 1, 0] = -s22/s21
    t[:, 1, 1] = 1/s21
    return t


def _first(a, b, dl, beta_first):
    """gamma of one pair at the first frequency."""
    if beta_first is not None:
        # Eigenvalue and 2 pi branch whose beta is closest to the hint.
        best = None
        for lam in (a, b):
            g = -np.log(lam)/dl
            g += 2j*np.pi*np.round((beta_first-g.imag)*dl/(2*np.pi))/dl
            if best is None or abs(g.imag-beta_first) < abs(best.imag-beta_first):
                best = g
        return best
    # exp(-gamma dL): negative phase for 0 < beta dL < pi; at equal phase
    # (DC or a half-wave multiple) the smaller magnitude (attenuating) one.
    if abs(a.imag - b.imag) > 1e-12*max(abs(a), abs(b)):
        lam = a if a.imag < b.imag else b
    else:
        lam = a if abs(a) <= abs(b) else b
    g = -np.log(lam)/dl
    if g.imag < 0:
        g += 2j*np.pi/dl
    return g


def _follow(a, b, dl, gp):
    """gamma of one pair: the eigenvalue assignment (forward, backward) closest to
    (exp(-gp dL), exp(+gp dL)) and the 2 pi branch closest to the prediction gp."""
    lp = np.exp(-gp*dl)
    lam = a if abs(a-lp)+abs(b-1/lp) <= abs(b-lp)+abs(a-1/lp) else b
    g = -np.log(lam)/dl
    return g + 2j*np.pi*np.round((gp.imag-g.imag)*dl/(2*np.pi))/dl


def _combine(pg, dl):
    """Weighted mean of pair estimates, weights dL^2 |sinh(gamma dL)|^2."""
    w = dl**2*np.abs(np.sinh(pg*dl))**2
    total = w.sum()
    return ((w*pg).sum()/total if total > 0 else pg.mean()), w


def extract_multiline(networks, lengths, *, eps_eff_hint=None):
    """Extract gamma(f) from two or more two-port lines that differ only in length.

    networks: LineNetwork two-ports (port 1 near, port 2 far) with identical
        frequencies and reference impedances, measured with the same launches.
    lengths: physical line lengths in metres, all distinct; only differences matter.
    eps_eff_hint: optional positive effective permittivity at the lowest
        frequency, used only to select the eigenvalue and 2 pi branch of the
        first sample; it must be within half a branch, pi / dL in beta, of the
        truth for the longest difference. Without it the lowest frequency must
        satisfy 0 < beta * dL < pi for every pair; give a hint (or a lower
        start frequency) for long length differences. Later samples follow
        a linear prediction of the combined gamma in frequency (every pair
        takes the eigenvalue and branch closest to it), so the sampling must
        resolve beta: a step changing beta * dL by less than about pi / 2.

    Returns MultilineExtraction. Raises ValueError for inconsistent inputs.
    """
    nets = list(networks)
    ls = np.asarray(lengths, dtype=float)
    if len(nets) < 2 or ls.shape != (len(nets),):
        raise ValueError('need at least two networks and one length per network')
    if not np.all(np.isfinite(ls)) or np.any(ls < 0):
        raise ValueError('lengths must be finite and nonnegative')
    if len(np.unique(ls)) != len(ls):
        raise ValueError('lengths must be distinct')
    for net in nets:
        if not isinstance(net, LineNetwork):
            raise TypeError('networks must be LineNetwork instances')
        if net.s.shape[1] != 2 or net.basis != 'single-ended':
            raise ValueError('every network must be a single-ended two-port')
    f = nets[0].frequency
    for net in nets[1:]:
        if net.frequency.shape != f.shape or not np.array_equal(net.frequency, f):
            raise ValueError('all networks must have identical frequencies')
        if not np.array_equal(net.z_ref, nets[0].z_ref):
            raise ValueError('all networks must have identical reference impedances')
    if eps_eff_hint is not None and (not np.isfinite(eps_eff_hint) or eps_eff_hint <= 0):
        raise ValueError('eps_eff_hint must be a positive finite number')
    order = np.argsort(ls)
    ls = ls[order]
    t = [_transfer(nets[i].s) for i in order]
    beta_first = (None if eps_eff_hint is None else
                  2*np.pi*f[0]*np.sqrt(eps_eff_hint)/C0)
    pairs = tuple((i, j) for i in range(len(ls)) for j in range(i+1, len(ls)))
    dl = np.array([ls[j]-ls[i] for i, j in pairs])
    ev = np.array([np.linalg.eigvals(t[j] @ np.linalg.inv(t[i])) for i, j in pairs])
    pg = np.empty((len(pairs), len(f)), complex)
    w = np.empty((len(pairs), len(f)))
    gamma = np.empty(len(f), complex)
    for k in range(len(f)):
        if k == 0:
            pg[:, k] = [_first(e[0], e[1], x, beta_first) for e, x in zip(ev[:, k], dl)]
        else:
            # Every pair follows the prediction from the COMBINED gamma, linear in
            # frequency, so one pair passing a half-wave degeneracy (where its two
            # eigenvalues meet) cannot carry a wrong assignment forward.
            if k >= 2 and f[k-1] != f[k-2]:
                gp = gamma[k-1] + (gamma[k-1]-gamma[k-2])*(f[k]-f[k-1])/(f[k-1]-f[k-2])
            else:
                gp = gamma[k-1]*(f[k]/f[k-1] if f[k-1] > 0 else 1)
            pg[:, k] = [_follow(e[0], e[1], x, gp) for e, x in zip(ev[:, k], dl)]
        gamma[k], w[:, k] = _combine(pg[:, k], dl)
    dl = dl[:, None]
    sep = np.abs(np.sinh(pg*dl))
    total = w.sum(axis=0)
    if len(pairs) > 1:
        wn = np.where(total > 0, w/np.where(total > 0, total, 1), 1/len(pairs))
        res_a = np.sqrt((wn*(pg.real-gamma.real)**2).sum(axis=0))
        res_b = np.sqrt((wn*(pg.imag-gamma.imag)**2).sum(axis=0))
        consistent = np.all(np.abs(pg.imag-gamma.imag) < np.pi/(2*dl), axis=0)
    else:
        res_a = res_b = np.full(len(f), np.nan)
        consistent = None
    out = dict(frequency=f, lengths=ls, gamma=gamma, pairs=pairs, pair_gamma=pg,
               weights=w, separation=sep.max(axis=0), residual_alpha=res_a,
               residual_beta=res_b, branch_consistent=consistent)
    for key, value in out.items():
        if isinstance(value, np.ndarray):
            value = np.array(value, copy=True)
            value.setflags(write=False)
            out[key] = value
    return MultilineExtraction(**out)
