# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Causal broadband dielectric models from datasheet Dk/Df points.

The relaxation spectrum is piecewise constant in log frequency between the band edges
``low_hz``, the datasheet frequencies and ``high_hz``: on each segment [a, b] it gives
s*log((b+j*f)/(a+j*f)), the finite-band (Djordjevic-Sarkar) law, and with one datasheet
point the whole band is one segment, the same law as ``WidebandDielectric``. Each segment is
realized by Debye poles at the log midpoints of equal sub-intervals, weighted by their width in
ln(f), so the fitted model is an ordinary ``DebyeDielectric``: nonnegative strengths and
eps_inf >= 1 make it passive and causal (it satisfies the Kramers-Kronig relations) by
construction, and it can be used wherever a Debye material is accepted. The time-domain
Debye ladder engines take at most 4 poles; ``max_poles`` and ``band_hz`` give such a model.
exp(+j*omega*t): eps = Dk*(1 - j*Df).
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
from scipy.optimize import minimize, nnls

from .dielectric import ConstantDielectric, DebyeDielectric, WidebandDielectric
from .network import _real, _scalar

__all__ = ['DatasheetDielectricFit', 'fit_datasheet_dielectric', 'causal_replacement']


def _readonly(value, dtype=float):
    array = np.array(value, dtype=dtype, copy=True)
    array.setflags(write=False)
    return array


@dataclass(frozen=True)
class DatasheetDielectricFit:
    """A causal model fitted to datasheet points, with its errors at those points.

    ``dk_error`` and ``df_error`` are relative: model/datasheet - 1. ``accepted`` compares
    their largest magnitude, and for a reduced model also ``reduction_error``, with
    ``error_limit``; it is not a material validation outside the points or outside
    [low_hz, high_hz]. With ``max_poles``, ``model`` is the reduced model, ``full_model`` the
    segment model it replaces and ``reduction_error`` the largest relative Dk or Df
    difference between them over ``band_hz``.
    """
    model: DebyeDielectric
    frequency: np.ndarray
    dk: np.ndarray
    df: np.ndarray
    edges_hz: tuple
    segment_strengths: tuple
    predicted_dk: np.ndarray
    predicted_df: np.ndarray
    dk_error: np.ndarray
    df_error: np.ndarray
    condition: float
    error_limit: float
    full_model: DebyeDielectric | None = None
    band_hz: tuple | None = None
    reduction_error: float | None = None

    @property
    def maximum_error(self):
        return float(max(np.max(np.abs(self.dk_error)), np.max(np.abs(self.df_error))))

    @property
    def accepted(self):
        reduced = self.reduction_error is None or self.reduction_error <= self.error_limit
        return self.maximum_error <= self.error_limit and reduced


def _points(frequency_hz, dk, df):
    f, k, d = (_real(name, value) for name, value in
               (('frequency_hz', frequency_hz), ('dk', dk), ('df', df)))
    if f.ndim != 1 or not 1 <= len(f) <= 32 or k.shape != f.shape or d.shape != f.shape:
        raise ValueError('give 1..32 datasheet points as equal-length 1D frequency_hz, dk and df')
    if not (np.all(np.isfinite(f)) and np.all(np.isfinite(k)) and np.all(np.isfinite(d))):
        raise ValueError('datasheet values must be finite')
    if np.any(f <= 0) or np.any(np.diff(f) <= 0):
        raise ValueError('datasheet frequencies must be positive and strictly increasing')
    if np.any(k < 1) or np.any(d <= 0) or np.any(d >= 1):
        raise ValueError('datasheet points need dk >= 1 and 0 < df < 1; use ConstantDielectric '
                         'for a lossless material')
    return f, k, d


def _poles(edges, poles_per_decade):
    """Log-midpoint poles and their ln-width weights, segment by segment."""
    poles, weights, segment = [], [], []
    for index, (a, b) in enumerate(zip(edges[:-1], edges[1:])):
        count = max(1, math.ceil(poles_per_decade*math.log10(b/a) - 1e-9))
        step = math.log(b/a)/count
        for j in range(count):
            poles.append(a*math.exp((j + .5)*step))
            weights.append(step)
            segment.append(index)
    return np.array(poles), np.array(weights), np.array(segment)


def _relaxation(f, poles):
    """Re and -Im of 1/(1 + j*f/pole), without overflow for large ratios."""
    scale = np.maximum(f[:, None], poles[None, :])
    a, b = poles[None, :]/scale, f[:, None]/scale
    denominator = a*a + b*b
    return a*a/denominator, a*b/denominator


def fit_datasheet_dielectric(frequency_hz, dk, df, *, low_hz=1e3, high_hz=1e12,
                             poles_per_decade=4, max_error=.01, max_poles=None, band_hz=None):
    """Fit a causal Debye-realized broadband model to datasheet Dk/Df points.

    ``frequency_hz``, ``dk`` and ``df`` are 1..32 points (Hz, relative permittivity, loss
    tangent), strictly increasing in frequency, with ``low_hz`` below the first and
    ``high_hz`` above the last. The unknowns are eps_inf - 1 and one nonnegative spectrum
    level per segment; the objective is the sum of squared relative Dk and Df errors
    (nonnegative least squares). With N >= 2 points there are N + 2 unknowns for 2N values,
    so two points are matched exactly when a causal model with a nonnegative spectrum can
    match them; otherwise the closest such model is returned with its errors and
    ``accepted`` False. One point gives the single-band law of ``WidebandDielectric`` with
    the same rolloffs (an exact match unless eps_inf would fall below 1).

    ``low_hz`` and ``high_hz`` are relaxation rolloffs, not a measured validity interval:
    outside the datasheet frequencies the model is an extrapolation chosen for causality.

    Optional ``max_poles`` (1..4, with ``band_hz=(f_low, f_high)`` inside [low_hz, high_hz])
    replaces the model by one with at most that many poles, for the time-domain Debye
    engines (1..4 poles; the default realization has about 4 per decade, 36 for the default
    band). For each count from one up, the pole frequencies are optimized (Nelder-Mead on
    their logarithms from three fixed starts) and the strengths solved by NNLS, minimizing
    the larger of two errors: the largest relative Dk or Df difference from the full model
    at 20 samples per decade over ``band_hz``, and the largest relative error at the
    datasheet points. The first count whose difference and whose datasheet-point errors are
    both within ``max_error`` is kept, otherwise the best with ``max_poles`` (``accepted``
    False). Outside ``band_hz`` the reduced model is not fitted.
    """
    f, k, d = _points(frequency_hz, dk, df)
    low, high = _scalar('low_hz', low_hz), _scalar('high_hz', high_hz)
    if not (np.isfinite(low) and np.isfinite(high) and low < f[0] and f[-1] < high):
        raise ValueError('require finite low_hz < first datasheet frequency and last < high_hz')
    if isinstance(poles_per_decade, bool) or not isinstance(poles_per_decade, int) \
            or not 1 <= poles_per_decade <= 20:
        raise ValueError('poles_per_decade must be an integer from 1 to 20')
    limit = _scalar('max_error', max_error)
    if not np.isfinite(limit):
        raise ValueError('max_error is not representable')
    edges = (low, high) if len(f) == 1 else (low, *map(float, f), high)
    poles, weights, segment = _poles(edges, poles_per_decade)
    real, loss = _relaxation(f, poles)
    segments = len(edges) - 1
    columns_real = np.zeros((len(f), segments))
    columns_loss = np.zeros((len(f), segments))
    for index in range(segments):
        chosen = segment == index
        columns_real[:, index] = real[:, chosen]@weights[chosen]
        columns_loss[:, index] = loss[:, chosen]@weights[chosen]
    # Rows: relative Dk error (eps_inf - 1 + sum s*Re) / dk and relative loss error
    # (sum s*(-Im)) / (dk*df); unknowns eps_inf - 1 and the segment levels.
    matrix = np.vstack([np.column_stack([np.ones(len(f)), columns_real])/k[:, None],
                        np.column_stack([np.zeros(len(f)), columns_loss])/(k*d)[:, None]])
    rhs = np.concatenate([(k - 1)/k, np.ones(len(f))])
    singular = np.linalg.svd(matrix, compute_uv=False)
    if len(singular) < segments + 1 or singular[-1] <= 0 or singular[0] > 1e10*singular[-1]:
        raise ValueError('datasheet design must have full rank and condition <= 1e10; '
                         'check for points too close together')
    condition = float(singular[0]/singular[-1])
    solution, _ = nnls(matrix, rhs, maxiter=50*(segments + 1))
    if not np.all(np.isfinite(solution)) or np.any(solution < 0):
        raise RuntimeError('NNLS returned invalid nonnegative coefficients')
    levels = solution[1:]
    model = DebyeDielectric(1. + solution[0], tuple(levels[segment]*weights), tuple(poles))
    full, band, reduction = None, None, None
    if max_poles is not None or band_hz is not None:
        if isinstance(max_poles, bool) or not isinstance(max_poles, int) or not 1 <= max_poles <= 4:
            raise ValueError('max_poles must be an integer from 1 to 4, given with band_hz')
        band = tuple(float(_scalar('band_hz', value)) for value in (band_hz or ()))
        if len(band) != 2 or not low <= band[0] < band[1] <= high:
            raise ValueError('band_hz must be (f_low, f_high) with low_hz <= f_low < f_high <= high_hz')
        full = model
        model, reduction = _reduce(full, max_poles, band, limit, f, k, d)
    eps = model.permittivity(f)
    predicted_dk, predicted_df = eps.real, -eps.imag/eps.real
    return DatasheetDielectricFit(
        model, _readonly(f), _readonly(k), _readonly(d), tuple(map(float, edges)),
        tuple(map(float, levels)), _readonly(predicted_dk), _readonly(predicted_df),
        _readonly(predicted_dk/k - 1), _readonly(predicted_df/d - 1), condition, limit,
        full, band, reduction)


def _reduced(full, poles, f, dk, df):
    """NNLS strengths at fixed poles and the largest relative Dk/Df difference from full."""
    real, loss = _relaxation(f, poles)
    matrix = np.vstack([np.column_stack([np.ones(len(f)), real])/dk[:, None],
                        np.column_stack([np.zeros(len(f)), loss])/(dk*df)[:, None]])
    solution, _ = nnls(matrix, np.concatenate([(dk - 1)/dk, np.ones(len(f))]), maxiter=500)
    model = DebyeDielectric(1. + solution[0], tuple(solution[1:]), tuple(poles))
    eps = model.permittivity(f)
    error = max(float(np.max(np.abs(eps.real/dk - 1))),
                float(np.max(np.abs(-eps.imag/eps.real/df - 1))))
    return error, model


def _point_error(model, f, k, d):
    eps = model.permittivity(f)
    return max(float(np.max(np.abs(eps.real/k - 1))), float(np.max(np.abs(-eps.imag/eps.real/d - 1))))


def _reduce(full, max_poles, band, limit, points, k, d):
    f = np.geomspace(band[0], band[1], max(2, math.ceil(20*math.log10(band[1]/band[0])) + 1))
    eps = full.permittivity(f)
    dk, df = eps.real, -eps.imag/eps.real
    if np.any(df <= 0):
        raise ValueError('the full model has no loss somewhere in band_hz; narrow the band')
    best = None
    for count in range(1, max_poles + 1):
        for spread in (1., 2., 5.):
            start = np.log(np.geomspace(band[0]/spread, band[1]*spread, count))
            def objective(u):
                error, model = _reduced(full, np.exp(np.sort(u)), f, dk, df)
                return max(error, _point_error(model, points, k, d))
            result = minimize(objective, start,
                              method='Nelder-Mead', options=dict(maxiter=400*count, xatol=1e-4,
                                                                 fatol=1e-8))
            error, model = _reduced(full, np.exp(np.sort(result.x)), f, dk, df)
            score = max(error, _point_error(model, points, k, d))
            if best is None or score < best[0]:
                best = (score, error, model)
        if best[0] <= limit:
            break
    return best[2], best[1]


def causal_replacement(material, reference_hz, *, low_hz=1e3, high_hz=1e12):
    """The causal ``WidebandDielectric`` with the same Dk and Df at ``reference_hz``.

    ``material`` is a ``ConstantDielectric`` (constant loss tangent, which is not causal).
    The replacement equals it at the reference frequency; elsewhere Dk falls slowly and
    Df stays nearly flat with frequency, as Kramers-Kronig requires. A lossless constant
    material is already causal and is returned unchanged.
    """
    if not isinstance(material, ConstantDielectric):
        raise TypeError('material must be a ConstantDielectric')
    if material.tan_delta == 0:
        return material
    return WidebandDielectric(material.eps_r, material.tan_delta, reference_hz, low_hz, high_hz)
