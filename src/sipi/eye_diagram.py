# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Experimental NRZ bit and statistical eyes from sampled pulse responses.

Stage 1 of eye analysis on top of ``sipi.eye_engine``: PRBS and user patterns,
a block-processed bit eye, peak distortion analysis, a statistical eye with
Gaussian noise and dual-Dirac/sinusoidal timing jitter, transmitter FFE, a
CTLE transfer function, an ideal DFE and synchronous crosstalk; later stages
add PAM4, eye masks, free-running crosstalk, the equalization search and
transmitted-edge jitter on a periodic symbol waveform (below).

Conventions: symbols are +-``amplitude`` (V of source EMF) times a pulse
response in V per V (``eye_engine.pulse_response``). Phases cover two unit
intervals, -spui..spui-1 samples around the main cursor sample (the pulse
maximum); the window is labelled by the bit whose main cursor it contains.
Patterns repeat periodically, so every bit sees steady-state ISI.

The API is experimental and not exported from the ``sipi`` namespace.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from numbers import Integral, Real
import time as _time

import numpy as np
from scipy.special import ndtr

from .eye_engine import TimeGrid, TimeResponse, _readonly
from .network import _real, _scalar

__all__ = ['prbs', 'Cursors', 'cursors', 'Aggressor', 'tx_ffe', 'ctle_spectrum',
           'EyeMetrics', 'BitEye', 'bit_eye', 'PeakDistortion', 'peak_distortion',
           'StatisticalEye', 'statistical_eye', 'EyeCancelled', 'pam4_symbols', 'pam4_levels',
           'Pam4BitEye', 'pam4_bit_eye', 'Pam4PeakDistortion', 'pam4_peak_distortion',
           'EyeOpening', 'Pam4StatisticalEye', 'pam4_statistical_eye', 'AsyncAggressor',
           'EyeMask', 'MaskResult', 'CtleSetting', 'EqualizationCandidate', 'EqualizationSearch',
           'search_equalization', 'MAX_SEARCH_CANDIDATES',
           'edge_jitter_waveform', 'waveform_eye', 'MAX_EXACT_TERMS',
           'MAX_SAMPLES_PER_UI', 'MAX_BITS', 'MAX_POST_CURSORS', 'MAX_VOLTAGE_BINS',
           'DEFAULT_MAX_SECONDS']

MAX_SAMPLES_PER_UI = 64
MAX_BITS = 2**20
MAX_POST_CURSORS = 1000
MAX_VOLTAGE_BINS = 1024
DEFAULT_MAX_SECONDS = 30.
MAX_SEARCH_CANDIDATES = 256
# The statistical_eye keywords search_equalization passes through ``statistical``.
_STATISTICAL_KEYS = frozenset({'noise_sigma', 'rj', 'dj', 'sj', 'voltage_bins', 'isi_oversample',
                               'target_ber'})

# ITU-T O.150 generators x^p + x^q + 1: out[n] = out[n-p] xor out[n-q].
_PRBS = {7: 6, 9: 5, 11: 9, 15: 14, 20: 3, 23: 18, 31: 28}


class EyeCancelled(RuntimeError):
    """The time budget ran out or ``should_stop`` returned True.

    Example: docs/packages/sipi/eye_diagram.md describes when EyeCancelled is
    raised (the budget is checked between bit blocks and statistical phases).
    """


def _integer(name, value, low, high=None):
    if isinstance(value, bool) or not isinstance(value, Integral) or value < low \
            or (high is not None and value > high):
        raise ValueError(f'{name} must be an integer in [{low}, {high if high is not None else "inf"}]')
    return int(value)


def prbs(order, bits=None):
    """ITU-T O.150 PRBS bits (0/1, uint8), all-ones seed, period 2**order-1.

    ``order`` is 7, 9, 11, 15, 20, 23 or 31; ``bits`` defaults to one period
    and is at most MAX_BITS.

    Returns:
        uint8 array of 0/1 bits.

    Raises ValueError for another order or a ``bits`` count outside 1..MAX_BITS.
    """
    if order not in _PRBS or isinstance(order, bool):
        raise ValueError(f'order must be one of {sorted(_PRBS)}')
    p, q = order, _PRBS[order]
    n = 2**p-1 if bits is None else _integer('bits', bits, 1)
    if n > MAX_BITS:
        raise ValueError(f'bits exceeds MAX_BITS = {MAX_BITS}')
    out = np.ones(n+p, dtype=np.uint8)
    i = p
    while i < n+p:              # a block of q never reads its own output
        j = min(i+q, n+p)
        out[i:j] = out[i-p:j-p] ^ out[i-q:j-q]
        i = j
    return out[p:].copy()


def _bits(name, value):
    raw = np.asarray(value)
    if raw.ndim != 1 or not len(raw) or raw.dtype.kind not in 'biu' \
            or not np.all((raw == 0) | (raw == 1)):
        raise ValueError(f'{name} must be a nonempty 1D array of 0/1 bits')
    if len(raw) > MAX_BITS:
        raise ValueError(f'{name} exceeds MAX_BITS = {MAX_BITS}')
    return raw.astype(np.int8)


def _pulse(pulse):
    if not isinstance(pulse, TimeResponse) or pulse.kind != 'pulse':
        raise TypeError('pulse must be a TimeResponse of kind "pulse"')
    grid = pulse.grid
    if grid.samples_per_ui > MAX_SAMPLES_PER_UI:
        raise ValueError(f'samples_per_ui exceeds MAX_SAMPLES_PER_UI = {MAX_SAMPLES_PER_UI}')
    values = np.asarray(pulse.values, dtype=float)
    if values.shape != (grid.count,) or not np.all(np.isfinite(values)):
        raise ValueError('pulse values must be finite, one per grid sample')
    return grid, values


@dataclass(frozen=True)
class Cursors:
    """Pulse samples ``values[phase, j]`` at lag j bits (j > 0 post-cursors).

    ``phase`` is in UI (-1..1-1/spui); ``lags`` lists j; ``main`` is the
    column of j = 0; ``peak`` is the main cursor sample index in the pulse.

    ``values`` are in V per V of symbol amplitude (the pulse's units).

    Example: docs/packages/sipi/eye_diagram.md runs cursors, which returns it.
    """
    phase: np.ndarray
    lags: np.ndarray
    values: np.ndarray
    peak: int

    @property
    def main(self):
        return int(np.flatnonzero(self.lags == 0)[0])


def _cursor_matrix(values, spui, peak, offset=0):
    count = len(values)
    phase = np.arange(-spui, spui)
    low = -((peak+spui-offset)//spui)-1
    high = (count-peak+spui+offset)//spui+1
    lags = np.arange(low, high+1)
    index = peak+phase[:, None]+lags[None, :]*spui-offset
    valid = (index >= 0) & (index < count)
    matrix = np.where(valid, values[np.clip(index, 0, count-1)], 0.)
    keep = np.any(valid, axis=0) | (lags == 0)
    return lags[keep], matrix[:, keep]


def cursors(pulse: TimeResponse, *, peak=None, post_cursors=None) -> Cursors:
    """Two-UI cursor table of a pulse; ``peak`` defaults to its maximum sample.

    Samples outside the pulse window are zero; the pulse window itself is one
    period of a circular transform, so its tail must have decayed. All
    post-cursors in the window are used unless ``post_cursors`` truncates
    them; more than MAX_POST_CURSORS is an error.

    Returns:
        Cursors with ``values[phase, lag]`` in the pulse's units.

    Raises TypeError when ``pulse`` is not a pulse TimeResponse and ValueError
    for a ``peak`` outside the window, a nonpositive main cursor, or
    ``post_cursors`` outside 0..MAX_POST_CURSORS.
    """
    grid, values = _pulse(pulse)
    spui = grid.samples_per_ui
    peak = int(np.argmax(values)) if peak is None else _integer('peak', peak, 0, grid.count-1)
    if values[peak] <= 0:
        raise ValueError('the main cursor must be positive')
    lags, matrix = _cursor_matrix(values, spui, peak)
    if post_cursors is not None:
        keep = lags <= _integer('post_cursors', post_cursors, 0, MAX_POST_CURSORS)
        lags, matrix = lags[keep], matrix[:, keep]
    if lags.max() > MAX_POST_CURSORS:
        raise ValueError(f'{lags.max()} post-cursors exceed MAX_POST_CURSORS = '
                         f'{MAX_POST_CURSORS}; pass post_cursors to truncate')
    return Cursors(_readonly(np.arange(-spui, spui)/spui), _readonly(lags, int),
                   _readonly(matrix), peak)


@dataclass(frozen=True)
class Aggressor:
    """A synchronous aggressor: its pulse at the victim's observation (same
    grid), its bits (repeated periodically), a whole-sample ``offset`` of its
    data edges relative to the victim and its symbol ``amplitude`` [V].

    ``timing_jitter`` is None or ``(rj, dj, sj)`` [UI]: the lane's timing
    relative to the victim's sampling clock, constant over one pulse span and
    independent of the victim's jitter and of every other lane's. Only
    statistical eyes use it: at every victim phase the lane's ISI distribution
    is the mixture, over the same kernel as the victim's ``rj``/``dj``/``sj``
    (integer sample shifts), of the distributions with ``offset + shift``.
    """
    pulse: TimeResponse
    bits: object
    offset: int = 0
    amplitude: float = 1.
    modulation: str = 'nrz'
    inner_level: float = 1/3
    timing_jitter: tuple | None = None


# IEEE 802.3 PAM4 Gray coding of (first, second) bit to level index 0..3.
_GRAY = np.array([[0, 1], [3, 2]])


def pam4_levels(inner_level=1/3):
    """Normalized PAM4 levels (-1, -e, e, 1); e = 1/3 is equally spaced.

    For these symmetric levels the IEEE 802.3 level separation mismatch ratio
    is RLM = min(3e, 2-3e)/1, i.e. RLM = 3e for e <= 1/3.
    """
    e = _scalar('inner_level', inner_level)
    if not e < 1:
        raise ValueError('inner_level must be in (0, 1)')
    return np.array([-1., -e, e, 1.])


def pam4_symbols(bits):
    """Gray-coded PAM4 level indices 0..3 from bit pairs (first bit is the MSB).

    An odd-length pattern is used twice so that the symbol sequence repeats
    with the bit pattern.
    """
    pattern = _bits('bits', bits)
    if len(pattern) % 2:
        pattern = np.concatenate([pattern, pattern])
    if len(pattern)//2 > MAX_BITS:
        raise ValueError(f'symbol count exceeds MAX_BITS = {MAX_BITS}')
    return _GRAY[pattern[0::2], pattern[1::2]].astype(np.int8)


def _symbol_source(modulation, bits, inner_level):
    """Level index sequence and normalized levels of a pattern."""
    if modulation == 'nrz':
        return _bits('bits', bits), np.array([-1., 1.])
    if modulation == 'pam4':
        return pam4_symbols(bits), pam4_levels(inner_level)
    raise ValueError('modulation must be nrz or pam4')


@dataclass(frozen=True)
class AsyncAggressor:
    """An aggressor at its own bit rate, unrelated to the victim's clock.

    ``pulse`` is the aggressor's pulse at the victim's observation on the
    aggressor's own TimeGrid (its unit interval and samples per UI).
    Statistical eyes treat its phase as uniform over its UI: the ISI
    distribution is the average over its samples per UI, independent of the
    victim phase. Bit eyes run its ``bits`` freely from ``start`` seconds
    (its first edge, victim symbol 0 starting at 0) and interpolate its
    waveform linearly at the victim sample times.

    ``timing_jitter`` (None or ``(rj, dj, sj)`` [UI]) is accepted for symmetry
    with ``Aggressor`` and has no effect: the phase is already uniform, and a
    uniform phase moved by an independent amount stays uniform.
    """
    pulse: TimeResponse
    bits: object
    start: float = 0.
    amplitude: float = 1.
    modulation: str = 'nrz'
    inner_level: float = 1/3
    timing_jitter: tuple | None = None


def _split(aggressors):
    if isinstance(aggressors, (Aggressor, AsyncAggressor, str, bytes)) \
            or not isinstance(aggressors, Sequence):
        raise ValueError('aggressors must be a sequence of Aggressor or AsyncAggressor')
    if any(not isinstance(a, (Aggressor, AsyncAggressor)) for a in aggressors):
        raise ValueError('aggressors must be a sequence of Aggressor or AsyncAggressor')
    return ([a for a in aggressors if isinstance(a, Aggressor)],
            [a for a in aggressors if isinstance(a, AsyncAggressor)])


def _timing_jitter(item):
    """``(rj, dj, sj)`` [UI] of an aggressor's ``timing_jitter``; None when absent or all zero."""
    value = item.timing_jitter
    if value is None:
        return None
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence) or len(value) != 3:
        raise ValueError('aggressor timing_jitter must be None or (rj, dj, sj) in UI')
    rj, dj, sj = (_scalar(f'aggressor timing_jitter {n}', v, zero=True)
                  for n, v in zip(('rj', 'dj', 'sj'), value))
    return (rj, dj, sj) if (rj or dj or sj) else None


def _async_terms(aggressors):
    """(grid, values*amplitude, level index, levels, start) per async aggressor."""
    result = []
    for item in aggressors:
        _timing_jitter(item)        # checked; no effect on a uniform phase
        grid, values = _pulse(item.pulse)
        start = _real('aggressor start', item.start)
        if start.ndim:
            raise ValueError('aggressor start must be a scalar [s]')
        start = float(start)
        index, levels = _symbol_source(item.modulation, item.bits, item.inner_level)
        result.append((grid, values*_scalar('aggressor amplitude', item.amplitude), index, levels,
                       start))
    return result


def _phase_sets(grid, values):
    """Cursor sets of an async pulse: row m holds samples m, m+spui, m+2 spui, ..."""
    spui = grid.samples_per_ui
    pad = (-len(values)) % spui
    return np.concatenate([values, np.zeros(pad)]).reshape(-1, spui).T


def _aggressors(victim_grid, peak, aggressors, max_lag):
    result = []
    for item in aggressors:
        grid, values = _pulse(item.pulse)
        if grid != victim_grid:
            raise ValueError('aggressor pulses must use the victim TimeGrid')
        offset = item.offset
        if isinstance(offset, bool) or not isinstance(offset, Integral):
            raise ValueError('aggressor offset must be an integer sample count')
        amplitude = _scalar('aggressor amplitude', item.amplitude)
        lags, matrix = _cursor_matrix(values, grid.samples_per_ui, peak, int(offset))
        keep = lags <= max_lag
        lags, matrix = lags[keep], matrix[:, keep]
        index, levels = _symbol_source(item.modulation, item.bits, item.inner_level)
        result.append((lags, matrix*amplitude, index, levels))
    return result


def tx_ffe(pulse: TimeResponse, taps, main) -> TimeResponse:
    """Transmitter FFE: sum_i taps[i]*p(t-(i-main)*UI) on the same grid.

    Shifts are circular in the pulse window (one transform period); taps are
    used as given (no normalization).

    Returns:
        TimeResponse of kind 'pulse' on the same grid.

    Raises TypeError when ``pulse`` is not a pulse TimeResponse and ValueError
    for empty or nonfinite ``taps`` or a ``main`` outside them.
    """
    grid, values = _pulse(pulse)
    weights = _real('taps', taps)
    if weights.ndim != 1 or not len(weights):
        raise ValueError('taps must be a nonempty 1D array')
    main = _integer('main', main, 0, len(weights)-1)
    spui = grid.samples_per_ui
    out = sum(w*np.roll(values, (i-main)*spui) for i, w in enumerate(weights))
    return TimeResponse(grid, pulse.time, _readonly(out), 'pulse')


def ctle_spectrum(frequency, *, dc_gain_db, fz, fp1, fp2, dc_gain2_db=None, f_lf=None):
    """CTLE H(f) = (g + j f/fz)/((1 + j f/fp1)(1 + j f/fp2)), g = 10**(dc_gain_db/20).

    The Annex 93A form of IEEE 802.3 with frequencies in Hz; multiply it into
    a transfer before ``pulse_response``. With ``dc_gain2_db`` and ``f_lf``
    (both or neither) the form gains a low-frequency pole-zero pair,
    (g2 + j f/f_lf)/(1 + j f/f_lf) with g2 = 10**(dc_gain2_db/20), so its DC
    gain is g*g2 and it approaches the 93A form well above f_lf.

    Returns:
        complex ndarray H(f) (V/V) at ``frequency``.

    Raises ValueError for a nonfinite or non-numeric frequency or gain, a
    nonpositive fz, fp1, fp2 or f_lf, or only one of dc_gain2_db and f_lf.
    """
    f = _real('frequency', frequency)
    gain = 10**(_gain_db('dc_gain_db', dc_gain_db)/20)
    zero, pole1, pole2 = (_scalar(n, v) for n, v in (('fz', fz), ('fp1', fp1), ('fp2', fp2)))
    jf = 1j*f
    out = (gain+jf/zero)/((1+jf/pole1)*(1+jf/pole2))
    if (dc_gain2_db is None) != (f_lf is None):
        raise ValueError('dc_gain2_db and f_lf go together')
    if dc_gain2_db is not None:
        gain2 = 10**(_gain_db('dc_gain2_db', dc_gain2_db)/20)
        low = _scalar('f_lf', f_lf)
        out = out*((gain2+jf/low)/(1+jf/low))
    return out


def _gain_db(name, value):
    """One real gain in dB; an array of several values raises ValueError, not TypeError."""
    try:
        return float(_real(name, value))
    except TypeError:
        raise ValueError(f'{name} must be one real number in dB') from None


@dataclass(frozen=True)
class CtleSetting:
    """One CTLE setting for ``search_equalization``: the ``ctle_spectrum``
    arguments (frequencies in Hz); ``dc_gain2_db`` and ``f_lf`` select the
    form with the low-frequency pole-zero pair."""
    dc_gain_db: float
    fz: float
    fp1: float
    fp2: float
    dc_gain2_db: float | None = None
    f_lf: float | None = None

    def spectrum(self, frequency):
        return ctle_spectrum(frequency, dc_gain_db=self.dc_gain_db, fz=self.fz, fp1=self.fp1,
                             fp2=self.fp2, dc_gain2_db=self.dc_gain2_db, f_lf=self.f_lf)


@dataclass(frozen=True)
class EyeMetrics:
    """Per-phase vertical opening [V] and the best phase, height [V] and
    contiguous width [UI] around it (zero when the eye is closed).

    ``phase`` is in UI and ``heights`` in V per phase; ``best_phase`` [UI] is where
    ``height`` is largest.

    Example: docs/packages/sipi/eye_diagram.md runs peak_distortion, which returns it
    as ``metrics``.
    """
    phase: np.ndarray
    heights: np.ndarray
    best_phase: float
    height: float
    width: float


def _interpolated_width(phase, margin, best, spui):
    """Width of the run of margin > 0 containing ``best``, with linear crossings."""
    if margin[best] <= 0:
        return 0.
    left = best
    while left > 0 and margin[left-1] > 0:
        left -= 1
    right = best
    while right < len(margin)-1 and margin[right+1] > 0:
        right += 1
    start = phase[left]-(1/spui if left == 0 else
                         margin[left]/(margin[left]-margin[left-1])/spui)
    stop = phase[right]+(1/spui if right == len(margin)-1 else
                         margin[right]/(margin[right]-margin[right+1])/spui)
    return float(stop-start)


def _metrics(phase, heights, spui):
    best = int(np.argmax(heights))
    return EyeMetrics(_readonly(phase), _readonly(heights), float(phase[best]),
                      float(max(heights[best], 0.)), _interpolated_width(phase, heights, best, spui))


def _dfe_limits(limit, taps):
    """None, or the per-tap limits relative to the main cursor (one number for all taps,
    or one per tap), each finite and >= 0."""
    if limit is None:
        return None
    values = _real('dfe_limit', limit)
    if values.ndim == 0:
        values = np.full(taps, float(values))
    elif values.ndim != 1 or len(values) != taps:
        raise ValueError(f'dfe_limit must be one number or {taps} numbers, one per DFE tap')
    if np.any(values < 0):
        raise ValueError('dfe_limit must be >= 0')
    return values


def _dfe(table, taps, limit=None):
    lags, matrix = table
    taps = _integer('dfe_taps', taps, 0, MAX_POST_CURSORS)
    limits = _dfe_limits(limit, taps)
    weights = np.zeros(taps)
    if taps:
        if lags.max() < taps:
            raise ValueError('dfe_taps exceeds the available post-cursors')
        spui = matrix.shape[0]//2
        columns = [int(np.flatnonzero(lags == j)[0]) for j in range(1, taps+1)]
        weights = matrix[spui, columns].copy()      # cursors at phase 0
        if limits is not None:
            # b_max: each weight within +-limit times the main cursor at the same phase; the
            # rest of the cursor stays as ISI.
            main = matrix[spui, int(np.flatnonzero(lags == 0)[0])]
            weights = np.clip(weights, -limits*main, limits*main)
        matrix = matrix.copy()
        matrix[:, columns] -= weights[None, :]
    return (lags, matrix), weights


def _clock(max_seconds, should_stop):
    limit = _scalar('max_seconds', max_seconds)
    if should_stop is not None and not callable(should_stop):
        raise ValueError('should_stop must be callable or None')
    # perf_counter, not monotonic: on Windows monotonic advances in ticks of about 15.6 ms, so a
    # calculation that ends inside one tick reads 0 s elapsed and a small budget is never exceeded
    start = _time.perf_counter()

    def check():
        if _time.perf_counter()-start > limit:
            raise EyeCancelled(f'eye calculation exceeded max_seconds = {limit:g}')
        if should_stop is not None and should_stop():
            raise EyeCancelled('eye calculation stopped by should_stop')
    return check


def _prepare(pulse, aggressors, dfe_taps, post_cursors, *, with_async=False, dfe_limit=None):
    grid, values = _pulse(pulse)
    table = cursors(pulse, post_cursors=post_cursors)
    (lags, matrix), weights = _dfe((table.lags, table.values), dfe_taps, dfe_limit)
    sync, unsync = _split(aggressors)
    others = _aggressors(grid, table.peak, sync, int(table.lags.max()))
    if with_async:
        return grid, table, lags, matrix, weights, others, _async_terms(unsync)
    if unsync:
        raise ValueError('this function does not take AsyncAggressor')
    return grid, table, lags, matrix, weights, others


def _segments_cross(p1, p2, q1, q2):
    def orient(a, b, c):
        return np.sign((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
    return (orient(p1, p2, q1)*orient(p1, p2, q2) < 0
            and orient(q1, q2, p1)*orient(q1, q2, p2) < 0)


def _crossings(points, t):
    """Sorted y of a simple polygon's edges crossing the vertical line x = t,
    with the half-open rule x1 <= t < x2 so vertices count once."""
    p, q = points, np.roll(points, -1, axis=0)
    ys = []
    for (x1, y1), (x2, y2) in zip(p, q):
        if (x1 <= t < x2) or (x2 <= t < x1):
            ys.append(y1+(t-x1)*(y2-y1)/(x2-x1))
    return sorted(ys)


@dataclass(frozen=True)
class EyeMask:
    """Simple polygon ``points[i] = (time [UI], voltage [V])`` relative to the
    eye centre, which it must strictly contain. Convex masks keep their
    closed boundary; a non-convex (simple, not self-intersecting) mask uses
    the even-odd rule, so a phase can cross it in several voltage intervals.
    ``EyeMask.hexagon(width_ui, height_v, flat_ui)`` is the usual hexagon
    (flat_ui = 0 gives a diamond).

    Raises ValueError for fewer than three points, nonfinite points, a
    self-intersecting polygon or one that does not contain the centre.

    Example: docs/packages/sipi/eye_diagram.md runs bit_eye with an EyeMask.hexagon mask.
    """
    points: object

    def __post_init__(self):
        pts = _real('mask points', self.points)
        if pts.ndim != 2 or pts.shape[1] != 2 or len(pts) < 3:
            raise ValueError('mask points need shape (n >= 3, 2)')
        edge = np.roll(pts, -1, axis=0)-pts
        turn = edge[:, 0]*np.roll(edge, -1, axis=0)[:, 1]-edge[:, 1]*np.roll(edge, -1, axis=0)[:, 0]
        side = edge[:, 0]*(-pts[:, 1])-edge[:, 1]*(-pts[:, 0])       # origin vs each edge
        convex = bool((np.all(turn > 0) or np.all(turn < 0)) and np.all(side*turn[0] > 0))
        if not convex:
            n = len(pts)
            area = .5*np.sum(pts[:, 0]*np.roll(pts[:, 1], -1)-np.roll(pts[:, 0], -1)*pts[:, 1])
            crossing = any(_segments_cross(pts[i], pts[(i+1) % n], pts[j], pts[(j+1) % n])
                           for i in range(n) for j in range(i+2, n) if (j+1) % n != i)
            ys = _crossings(pts, 0.)
            inside = sum(y > 0 for y in ys) % 2 == 1 and all(y != 0 for y in ys)
            on_edge = np.any(np.all(np.isclose(pts, 0.), axis=1)) or np.any(side == 0)
            if area == 0 or crossing or not inside or on_edge:
                raise ValueError('mask must be a simple polygon strictly containing its centre')
        object.__setattr__(self, 'points', _readonly(pts))
        object.__setattr__(self, 'convex', convex)

    def intervals(self, t):
        """Relative voltage intervals ``(low[k, i], high[k, i])`` of the mask at
        times ``t`` [UI]; unused slots are (+inf, -inf). One interval for a
        convex mask (as ``interval``), several for a non-convex one."""
        t = np.atleast_1d(np.asarray(t, dtype=float))
        if self.convex:
            low, high = self.interval(t)
            return low[None, :], high[None, :]
        pairs = [np.reshape(_crossings(self.points, x), (-1, 2)) for x in t]
        count = max(1, max(len(p) for p in pairs))
        low = np.full((count, len(t)), np.inf)
        high = np.full((count, len(t)), -np.inf)
        for i, p in enumerate(pairs):
            low[:len(p), i], high[:len(p), i] = p[:, 0], p[:, 1]
        return low, high

    @classmethod
    def hexagon(cls, width_ui, height_v, flat_ui=0.):
        w, h = _scalar('width_ui', width_ui), _scalar('height_v', height_v)
        f = _scalar('flat_ui', flat_ui, zero=True)
        if f >= w:
            raise ValueError('flat_ui must be smaller than width_ui')
        if f == 0:
            return cls([[-w/2, 0.], [0., -h/2], [w/2, 0.], [0., h/2]])
        return cls([[-w/2, 0.], [-f/2, -h/2], [f/2, -h/2], [w/2, 0.], [f/2, h/2], [-f/2, h/2]])

    def interval(self, t):
        """Relative (low, high) voltage of the mask at times ``t`` [UI];
        (+inf, -inf) where the mask does not reach."""
        t = np.asarray(t, dtype=float)
        p, q = self.points, np.roll(self.points, -1, axis=0)
        low = np.full(t.shape, np.inf)
        high = np.full(t.shape, -np.inf)
        for (x1, y1), (x2, y2) in zip(p, q):
            if x1 == x2:
                hit = t == x1
                low = np.where(hit, np.minimum(low, min(y1, y2)), low)
                high = np.where(hit, np.maximum(high, max(y1, y2)), high)
                continue
            u = (t-x1)/(x2-x1)
            hit = (u >= 0) & (u <= 1)
            y = y1+u*(y2-y1)
            low = np.where(hit, np.minimum(low, y), low)
            high = np.where(hit, np.maximum(high, y), high)
        return low, high


@dataclass(frozen=True)
class MaskResult:
    """Mask placed at ``centre_phase_ui`` and ``centre_v``: samples strictly
    inside (bit eyes; None for statistical eyes), the margin [V] and whether
    it passed. Bit eyes: the smallest signed vertical distance from any sample
    to the mask edge at its phase (negative: the deepest intrusion).
    Statistical eyes: the same signed distance to the threshold voltages whose
    BER exceeds the target (resolution one voltage bin).

    ``violations`` counts the bit-eye samples strictly inside the mask (None for a
    statistical eye) and ``margin_v`` is that margin in V.

    Example: docs/packages/sipi/eye_diagram.md runs bit_eye, which returns it as
    ``BitEye.mask``.
    """
    centre_phase_ui: float
    centre_v: float
    violations: int | None
    margin_v: float
    passed: bool


def _mask_bounds(mask, centre_ui, centre_v, spui):
    """Absolute mask intervals (low[k, phase], high[k, phase]) [V]."""
    if not isinstance(mask, EyeMask):
        raise TypeError('mask must be an EyeMask')
    phase = np.arange(-spui, spui)/spui
    low, high = mask.intervals(phase-centre_ui)
    if not np.any(np.isfinite(low)):
        raise ValueError('mask does not cover any sampled phase')
    return low+centre_v, high+centre_v


@dataclass(frozen=True)
class BitEye:
    """Block-processed bit eye of one pattern period.

    ``histogram[phase, bin]`` counts samples between ``voltage_edges`` [V];
    ``metrics`` uses min(v | bit 1) - max(v | bit 0) per phase. ``dfe_weights``
    are the ideal DFE taps [V per V of symbol amplitude] removed.

    ``bits`` is the number of bits evaluated (one period); ``mask`` is the
    MaskResult when a mask was given, else None.
    ``eyes`` is ``(metrics,)``, so NRZ and PAM4 results read alike.

    Example: docs/packages/sipi/eye_diagram.md runs bit_eye, which returns it.
    """
    metrics: EyeMetrics
    histogram: np.ndarray
    voltage_edges: np.ndarray
    dfe_weights: np.ndarray
    bits: int
    mask: MaskResult | None = None

    @property
    def eyes(self) -> tuple[EyeMetrics]:
        """``(metrics,)``: the one NRZ eye, read like ``Pam4BitEye.eyes``."""
        return (self.metrics,)


def _segment(symbols, start, stop):
    return symbols[np.arange(start, stop) % len(symbols)]


def _level_eye(pulse, index_seq, levels, amplitude, dfe_taps, aggressors, post_cursors,
               voltage_bins, block_bits, max_seconds, should_stop, mask=None, mask_centre_ui=0.,
               dfe_limit=None):
    """Per-level min and max of the sampled waveform, per phase, plus histogram
    and, with a mask, the samples strictly inside it for each eye."""
    # scipy.signal is imported here, not at module level: `import sipi` must not load it
    # (tests/sipi/test_import_footprint.py).
    from scipy.signal import oaconvolve
    check = _clock(max_seconds, should_stop)
    grid, table, lags, matrix, weights, others, unsync = _prepare(
        pulse, aggressors, dfe_taps, post_cursors, with_async=True, dfe_limit=dfe_limit)
    level = _scalar('amplitude', amplitude)
    symbols = level*levels[index_seq]
    nbins = _integer('voltage_bins', voltage_bins, 2, MAX_VOLTAGE_BINS)
    block = _integer('block_bits', block_bits, 1, MAX_BITS)
    spui = grid.samples_per_ui
    limit = level*np.max(np.abs(levels))*np.max(np.sum(np.abs(matrix), axis=1))
    for lags_a, matrix_a, index_a, levels_a in others:
        limit += np.max(np.abs(levels_a))*np.max(np.sum(np.abs(matrix_a), axis=1))
    for grid_a, values_a, index_a, levels_a, start_a in unsync:
        limit += np.max(np.abs(levels_a))*np.max(np.sum(np.abs(_phase_sets(grid_a, values_a)), axis=1))
    limit *= 1+1e-9
    sample_time = grid.time[table.peak]+np.arange(-spui, spui)*grid.dt   # of symbol 0
    edges = np.linspace(-limit, limit, nbins+1)
    histogram = np.zeros((2*spui, nbins), dtype=np.int64)
    low = np.full((len(levels), 2*spui), np.inf)
    high = np.full((len(levels), 2*spui), -np.inf)
    sources = [(lags, matrix, symbols)]+[(la, ma, va[ia]) for la, ma, ia, va in others]
    bounds, centres = [], []
    if mask is not None:
        centre_ui = float(_real('mask_centre_ui', mask_centre_ui))
        c0 = level*matrix[spui, lags == 0][0]           # main cursor at phase 0
        for i in range(len(levels)-1):
            centres.append(float(c0*(levels[i]+levels[i+1])/2))
            bounds.append(_mask_bounds(mask, centre_ui, centres[-1], spui))
    violations = np.zeros(len(bounds), dtype=np.int64)
    nearest = np.full(len(bounds), np.inf)
    for start in range(0, len(symbols), block):
        check()
        stop = min(start+block, len(symbols))
        wave = np.zeros((2*spui, stop-start))
        for lg, mat, sym in sources:
            seg = _segment(sym, start-lg[-1], stop-lg[0])
            wave += oaconvolve(seg[None, :], mat, mode='valid', axes=1)
        for term in unsync:
            times = np.arange(start, stop)[None, :]*grid.unit_interval+sample_time[:, None]
            wave += _async_wave(term, times)
        label = index_seq[np.arange(start, stop) % len(index_seq)]
        for m in range(len(levels)):
            chosen = label == m
            if np.any(chosen):
                low[m] = np.minimum(low[m], wave[:, chosen].min(axis=1))
                high[m] = np.maximum(high[m], wave[:, chosen].max(axis=1))
        index = np.clip(((wave-edges[0])/(edges[-1]-edges[0])*nbins).astype(np.int64), 0, nbins-1)
        histogram += np.stack([np.bincount(row, minlength=nbins) for row in index])
        for i, (lo, hi) in enumerate(bounds):
            inside = np.zeros(wave.shape, dtype=bool)
            for k in range(lo.shape[0]):
                inside |= (wave > lo[k][:, None]) & (wave < hi[k][:, None])
            violations[i] += np.count_nonzero(inside)
            reach = np.isfinite(lo[0])
            # Signed distance to the nearest mask interval: > 0 outside, < 0 inside.
            distance = np.full(wave[reach].shape, np.inf)
            for k in range(lo.shape[0]):
                part = np.maximum(lo[k][reach, None]-wave[reach], wave[reach]-hi[k][reach, None])
                distance = np.minimum(distance, np.where(np.isfinite(part), part, np.inf))
            nearest[i] = min(nearest[i], float(distance.min()))
    results = [MaskResult(float(_real('mask_centre_ui', mask_centre_ui)), centres[i],
                          int(violations[i]), float(nearest[i]), bool(violations[i] == 0))
               for i in range(len(bounds))]
    return grid, low, high, histogram, edges, weights*level, results


def _async_wave(term, times):
    """Free-running aggressor waveform at ``times`` [s], linear interpolation of
    its exactly superposed samples on its own grid."""
    # scipy.signal is imported here, not at module level: `import sipi` must not load it
    # (tests/sipi/test_import_footprint.py).
    from scipy.signal import oaconvolve
    grid, values, index, levels, start = term
    spui, dt, pre = grid.samples_per_ui, grid.dt, grid.pre_samples
    u = (times-start)/dt                              # aggressor sample coordinate
    lo, hi = int(np.floor(u.min())), int(np.floor(u.max()))+1
    first = (lo+pre-(len(values)-1))//spui
    last = -((-(hi+pre))//spui)
    symbols = levels[index[np.arange(first, last+1) % len(index)]]
    up = np.zeros((last-first)*spui+1)
    up[::spui] = symbols                              # symbol j at u = j*spui - pre
    wave = oaconvolve(up, values)                     # index 0 is u = first*spui - pre
    origin = first*spui-pre
    base = np.floor(u).astype(np.int64)
    frac = u-base
    i = base-origin
    return wave[i]*(1-frac)+wave[i+1]*frac


def _async_jittered_wave(term, times, jitter, bound):
    """Free-running aggressor waveform at ``times`` [s] with every edge moved.

    ``jitter(k)`` gives the shift [aggressor UI] of the edge into symbol k for an
    increasing integer array k (symbol 0 starts at ``start``); every shift must stay
    within ``bound`` [UI]. With S(tau) = sum_(i >= 0) p(tau - i T) the step response,
    y(t) = sum_k a_k [S(t - (k + j_k) T) - S(t - (k + 1 + j_(k+1)) T)], with S
    interpolated linearly between its samples on the aggressor grid.
    """
    grid, values, index, levels, start = term
    spui, dt, pre = grid.samples_per_ui, grid.dt, grid.pre_samples
    u = (times-start)/dt                              # aggressor sample coordinate
    lo, hi = float(u.min()), float(u.max())
    reach = int(np.ceil(bound))+2
    first = int(np.floor((lo+pre-(len(values)-1))/spui))-reach
    last = int(np.ceil((hi+pre)/spui))+reach
    k = np.arange(first, last+2)                      # edges into symbols first..last+1
    shift = np.asarray(jitter(k), dtype=float)
    if shift.shape != k.shape or not np.all(np.isfinite(shift)):
        raise ValueError('aggressor edge jitter must give one finite shift per edge')
    if np.any(np.abs(shift) > bound):
        raise ValueError('aggressor edge jitter exceeds its bound')
    edges = (k+shift)*spui                            # edge sample coordinates
    tau_low = -pre
    tau_high = int(np.ceil(hi-edges.min()))+2
    pulse = np.zeros(tau_high-tau_low+1)
    pulse[:len(values)] = values[:len(pulse)]         # p(tau) at tau = tau_low + i
    step = np.zeros_like(pulse)
    for r in range(spui):
        step[r::spui] = np.cumsum(pulse[r::spui])     # S(tau) = p(tau) + S(tau - T)

    def at(tau):
        x = tau-tau_low
        base = np.floor(x).astype(np.int64)
        frac = x-base
        inside = base >= 0
        b = np.clip(base, 0, len(step)-2)
        return np.where(inside, step[b]*(1-frac)+step[b+1]*frac,
                        np.where(base == -1, step[0]*frac, 0.))
    symbols = levels[index[np.arange(first, last+1) % len(index)]]
    wave = np.zeros(u.shape)
    for i, a in enumerate(symbols):
        if a:
            wave += a*(at(u-edges[i])-at(u-edges[i+1]))
    return wave


def _opening(low, high):
    heights = low-high
    return np.where(np.isfinite(heights), heights, 0.)


def bit_eye(pulse: TimeResponse, bits, *, amplitude=1., dfe_taps=0, aggressors=(),
            post_cursors=None, voltage_bins=256, block_bits=4096, max_seconds=DEFAULT_MAX_SECONDS,
            should_stop: Callable[[], bool] | None = None, mask: EyeMask | None = None,
            mask_centre_ui=0., dfe_limit=None) -> BitEye:
    """NRZ bit eye: y_k(phase) = sum_j a_(k-j) c_j(phase) + aggressor terms.

    Bits repeat periodically and every bit of one period is evaluated, in
    blocks of ``block_bits`` so memory is O(block_bits*samples_per_ui), not
    O(bits). Ideal DFE with ``dfe_taps`` taps subtracts the phase-0 post-cursors
    1..n times the decided bits over the whole two-UI window. ``dfe_limit``
    (None, one number or one per tap, each >= 0) caps each DFE weight at that
    multiple of the phase-0 main cursor, as b_max does; the rest of the cursor
    stays as ISI. Aggressor bit
    k is aligned with victim bit k. The budget is checked between blocks.

    A ``mask`` is placed ``mask_centre_ui`` from the main-cursor phase (the
    DFE phase) at the level midpoint (0 V for NRZ); every sample strictly
    inside counts as a violation, and the margin is the smallest signed
    vertical distance from a sample to the mask edge (see MaskResult).

    ``pulse`` is the received pulse TimeResponse and ``bits`` the 0/1 pattern;
    ``amplitude`` [V] scales the symbols +-1; ``aggressors`` are Aggressor or
    AsyncAggressor crosstalk lanes; ``post_cursors`` limits the cursor table;
    ``voltage_bins`` is the histogram resolution; ``max_seconds`` [s] and
    ``should_stop`` (a callable, or None) bound the time.

    Returns:
        BitEye with the histogram and metrics in V and UI.

    Raises TypeError when ``pulse`` is not a pulse TimeResponse or ``mask`` not an
    EyeMask, ValueError for invalid bits, counts, ``dfe_limit`` or aggressors, and EyeCancelled
    when the budget runs out.
    """
    index, levels = _symbol_source('nrz', bits, None)
    grid, low, high, histogram, edges, weights, masks = _level_eye(
        pulse, index, levels, amplitude, dfe_taps, aggressors, post_cursors, voltage_bins,
        block_bits, max_seconds, should_stop, mask, mask_centre_ui, dfe_limit)
    spui = grid.samples_per_ui
    metrics = _metrics(np.arange(-spui, spui)/spui, _opening(low[1], high[0]), spui)
    return BitEye(metrics, _readonly(histogram, np.int64), _readonly(edges),
                  _readonly(weights), len(index), masks[0] if masks else None)


@dataclass(frozen=True)
class Pam4BitEye:
    """PAM4 bit eye: ``eyes`` are the lower, middle and upper EyeMetrics,
    min(v | level i+1) - max(v | level i) per phase; one histogram."""
    eyes: tuple[EyeMetrics, EyeMetrics, EyeMetrics]
    histogram: np.ndarray
    voltage_edges: np.ndarray
    dfe_weights: np.ndarray
    symbols: int
    levels: np.ndarray
    masks: tuple[MaskResult, ...] | None = None


def pam4_bit_eye(pulse: TimeResponse, bits, *, amplitude=1., inner_level=1/3, dfe_taps=0,
                 aggressors=(), post_cursors=None, voltage_bins=256, block_bits=4096,
                 max_seconds=DEFAULT_MAX_SECONDS,
                 should_stop: Callable[[], bool] | None = None, mask: EyeMask | None = None,
                 mask_centre_ui=0., dfe_limit=None) -> Pam4BitEye:
    """PAM4 bit eye of Gray-coded bit pairs at levels amplitude*(-1, -e, e, 1).

    Same block processing, DFE and aggressor rules as ``bit_eye``; the DFE
    subtracts post-cursors times the decided level. ``block_bits`` counts
    symbols here.
    """
    index, levels = _symbol_source('pam4', bits, inner_level)
    grid, low, high, histogram, edges, weights, masks = _level_eye(
        pulse, index, levels, amplitude, dfe_taps, aggressors, post_cursors, voltage_bins,
        block_bits, max_seconds, should_stop, mask, mask_centre_ui, dfe_limit)
    spui = grid.samples_per_ui
    phase = np.arange(-spui, spui)/spui
    eyes = tuple(_metrics(phase, _opening(low[i+1], high[i]), spui) for i in range(3))
    return Pam4BitEye(eyes, _readonly(histogram, np.int64), _readonly(edges), _readonly(weights),
                      len(index), _readonly(levels*_scalar('amplitude', amplitude)),
                      tuple(masks) if masks else None)


@dataclass(frozen=True)
class PeakDistortion:
    """Worst-case (peak distortion) eye: per phase 2*(a*c0 - sum |other terms|).

    ``metrics`` is the EyeMetrics (heights in V, phases in UI) and
    ``dfe_weights`` the ideal DFE taps removed (V per V of symbol amplitude).
    ``eyes`` is ``(metrics,)``, so NRZ and PAM4 results read alike.

    Example: docs/packages/sipi/eye_diagram.md runs peak_distortion, which returns it.
    """
    metrics: EyeMetrics
    dfe_weights: np.ndarray

    @property
    def eyes(self) -> tuple[EyeMetrics]:
        """``(metrics,)``: the one NRZ eye, read like ``Pam4PeakDistortion.eyes``."""
        return (self.metrics,)


def peak_distortion(pulse: TimeResponse, *, amplitude=1., dfe_taps=0,
                    aggressors=(), post_cursors=None, dfe_limit=None) -> PeakDistortion:
    """Worst-case eye over all symbol sequences (BER-0 eye without noise).

    Equals the bit eye of a pattern that contains each cursor's worst
    combination; aggressor terms add their absolute cursor sums.

    ``pulse`` is the received pulse TimeResponse; ``amplitude`` [V] scales the
    symbols; ``dfe_taps`` ideal DFE taps subtract the phase-0 post-cursors, and
    ``dfe_limit`` (None, one number or one per tap, each >= 0) caps each weight
    at that multiple of the phase-0 main cursor (b_max);
    ``aggressors`` are Aggressor or AsyncAggressor lanes; ``post_cursors``
    limits the cursor table.

    Returns:
        PeakDistortion with heights in V and widths in UI.

    Raises TypeError when ``pulse`` is not a pulse TimeResponse and ValueError
    for counts out of range, a negative or wrongly sized ``dfe_limit`` or
    invalid aggressors.
    """
    grid, c0, distortion, weights = _distortion(pulse, amplitude, np.array([-1., 1.]),
                                                dfe_taps, aggressors, post_cursors, dfe_limit)
    spui = grid.samples_per_ui
    heights = 2*(c0-distortion)
    return PeakDistortion(_metrics(np.arange(-spui, spui)/spui, heights, spui), _readonly(weights))


def _distortion(pulse, amplitude, levels, dfe_taps, aggressors, post_cursors, dfe_limit=None):
    """amplitude*c0 per phase and the worst-case ISI+crosstalk magnitude."""
    grid, table, lags, matrix, weights, others, unsync = _prepare(
        pulse, aggressors, dfe_taps, post_cursors, with_async=True, dfe_limit=dfe_limit)
    level = _scalar('amplitude', amplitude)
    main = lags == 0
    distortion = level*np.max(np.abs(levels))*np.sum(np.abs(matrix[:, ~main]), axis=1)
    for lags_a, matrix_a, index_a, levels_a in others:
        distortion += np.max(np.abs(levels_a))*np.sum(np.abs(matrix_a), axis=1)
    for grid_a, values_a, index_a, levels_a, start_a in unsync:
        # Any relative phase can occur: the worst phase set at every victim phase.
        distortion = distortion+np.max(np.abs(levels_a))*np.max(
            np.sum(np.abs(_phase_sets(grid_a, values_a)), axis=1))
    return grid, level*matrix[:, main][:, 0], distortion, weights*level


@dataclass(frozen=True)
class Pam4PeakDistortion:
    """Worst-case PAM4 eyes (lower, middle, upper):
    (L(i+1) - L(i))*a*c0 - 2*sum |other terms| per phase."""
    eyes: tuple[EyeMetrics, EyeMetrics, EyeMetrics]
    dfe_weights: np.ndarray


def pam4_peak_distortion(pulse: TimeResponse, *, amplitude=1., inner_level=1/3, dfe_taps=0,
                         aggressors=(), post_cursors=None, dfe_limit=None) -> Pam4PeakDistortion:
    """Worst-case PAM4 eyes; other symbols reach the outer levels +-amplitude."""
    levels = pam4_levels(inner_level)
    grid, c0, distortion, weights = _distortion(pulse, amplitude, levels, dfe_taps,
                                                aggressors, post_cursors, dfe_limit)
    spui = grid.samples_per_ui
    phase = np.arange(-spui, spui)/spui
    eyes = tuple(_metrics(phase, (levels[i+1]-levels[i])*c0-2*distortion, spui) for i in range(3))
    return Pam4PeakDistortion(eyes, _readonly(weights))


@dataclass(frozen=True)
class StatisticalEye:
    """BER map ``ber[phase, voltage]`` at decision thresholds ``voltage`` [V].

    ``height`` [V] is the contiguous threshold range around 0 V with
    BER <= target at the best phase; ``width`` [UI] is the contiguous phase
    range around it with BER(0 V) <= target, resolved to 1/samples_per_ui.

    ``target_ber`` is the BER that sets ``height`` and ``width``; ``best_phase`` is
    in UI; ``dfe_weights`` are the ideal DFE taps removed (V per V of symbol
    amplitude); ``mask`` is the MaskResult when a mask was given, else None.
    ``eyes`` is ``(EyeOpening(best_phase, height, width),)``, so NRZ and PAM4
    results read alike.

    Example: docs/packages/sipi/eye_diagram.md runs statistical_eye, which returns it.
    """
    phase: np.ndarray
    voltage: np.ndarray
    ber: np.ndarray
    target_ber: float
    best_phase: float
    height: float
    width: float
    dfe_weights: np.ndarray
    mask: MaskResult | None = None

    @property
    def eyes(self) -> tuple[EyeOpening]:
        """``(EyeOpening(best_phase, height, width),)``: the one NRZ eye, read
        like ``Pam4StatisticalEye.eyes``."""
        return (EyeOpening(self.best_phase, self.height, self.width),)


def _isi_pmf(shift_sets, size):
    """PMF over ``size`` bins centred on 0 of a sum of independent terms, each
    taking one of its integer shifts (a row of ``shift_sets``) with equal
    probability; ``size`` must exceed 2*sum(max |shift|)."""
    pmf = np.zeros(size)
    pmf[size//2] = 1.
    for shifts in shift_sets:
        if not np.any(shifts):
            continue
        moved = np.zeros(size)
        for shift in shifts:
            if shift > 0:
                moved[shift:] += pmf[:-shift]
            elif shift < 0:
                moved[:shift] += pmf[-shift:]
            else:
                moved += pmf
        pmf = moved/len(shifts)
    return pmf


def _jitter_kernel(spui, rj, dj, sj):
    """Timing PMF over integer phase shifts: Gaussian RJ (rms UI) convolved with
    dual Dirac +-dj/2 and sinusoidal jitter of amplitude sj (UI)."""
    reach = int(np.ceil((7*rj+dj/2+sj)*spui))+1
    shifts = np.arange(-reach, reach+1)
    edges = (shifts[:, None]+np.array([-.5, .5]))/spui
    if rj > 0:
        # Upper-tail form on the positive side keeps the kernel symmetric.
        kernel = np.where(shifts > 0, ndtr(-edges[:, 0]/rj)-ndtr(-edges[:, 1]/rj),
                          ndtr(edges[:, 1]/rj)-ndtr(edges[:, 0]/rj))
    else:
        kernel = (shifts == 0).astype(float)
    if dj > 0:
        dirac = np.zeros(len(shifts))
        for centre in (-dj/2, dj/2):
            x = centre*spui+reach
            i = int(np.floor(x))
            dirac[i] += .5*(1-(x-i))
            dirac[min(i+1, len(shifts)-1)] += .5*(x-i)
        kernel = np.convolve(kernel, dirac)[reach:reach+len(shifts)]
    if sj > 0:
        clipped = np.clip(edges, -sj, sj)
        sine = (np.arcsin(clipped[:, 1]/sj)-np.arcsin(clipped[:, 0]/sj))/np.pi
        kernel = np.convolve(kernel, sine)[reach:reach+len(shifts)]
    return shifts, kernel/np.sum(kernel)


def _statistical_maps(pulse, levels, amplitude, noise_sigma, dfe_taps, aggressors, post_cursors,
                      rj, dj, sj, voltage_bins, isi_oversample, target_ber, max_seconds,
                      should_stop, dfe_limit=None):
    """Error-probability maps per decision threshold between adjacent levels.

    map_i(v) = [P(L_i c0 + X + N > v) + P(L_(i+1) c0 + X + N < v)]/M/log2(M):
    with Gray coding each threshold error flips one of log2(M) bits.
    """
    check = _clock(max_seconds, should_stop)
    grid, table, lags, matrix, weights, others, unsync = _prepare(
        pulse, aggressors, dfe_taps, post_cursors, with_async=True, dfe_limit=dfe_limit)
    level = _scalar('amplitude', amplitude)
    sigma = _scalar('noise_sigma', noise_sigma, zero=True)
    rj, dj, sj = (_scalar(n, v, zero=True) for n, v in (('rj', rj), ('dj', dj), ('sj', sj)))
    nbins = _integer('voltage_bins', voltage_bins, 3, MAX_VOLTAGE_BINS)
    target = float(_real('target_ber', target_ber))
    if not 0 < target < .5:
        raise ValueError('target_ber must be in (0, 0.5)')
    spui = grid.samples_per_ui
    main = lags == 0
    # Timing-jittered synchronous aggressors: one cursor table per kernel shift of the offset.
    sync = _split(aggressors)[0]
    jittered = {}
    for i, item in enumerate(sync):
        kernel = _timing_jitter(item)
        if kernel is not None:
            shifts_i, weights_i = _jitter_kernel(spui, *kernel)
            tables = [_aggressors(grid, table.peak, [replace(item, offset=int(item.offset)+int(o))],
                                  int(table.lags.max()))[0][1] for o in shifts_i]
            jittered[i] = (weights_i, tables, others[i][3])
    terms = [(level*matrix[:, ~main], levels)]+[(m, lv) for i, (_, m, _, lv) in enumerate(others)
                                                 if i not in jittered]
    isi = max(np.max(np.abs(lv))*np.max(np.sum(np.abs(t), axis=1))
              for t, lv in terms+[(t, lv) for _, ts, lv in jittered.values() for t in ts])
    sets = [(_phase_sets(g, v), lv) for g, v, _, lv, _ in unsync]
    isi += sum(np.max(np.abs(lv))*np.max(np.sum(np.abs(p), axis=1)) for p, lv in sets)
    signal = level*np.max(np.abs(levels))*np.max(np.abs(matrix[:, main]))
    reach = signal+isi+6*sigma
    voltage = np.linspace(-reach, reach, nbins)
    step = voltage[1]-voltage[0]
    fine = step/_integer('isi_oversample', isi_oversample, 1, 64)
    # shifts[row, term, level]
    shifts = np.concatenate([np.rint(lv[None, None, :]*(t/fine)[:, :, None]).astype(np.int64)
                             for t, lv in terms], axis=1)
    size = 2*int(np.max(np.sum(np.max(np.abs(shifts), axis=2), axis=1)))+3
    # Async aggressors: one phase-averaged PMF each, the same for every victim phase.
    mixtures = []
    for phases, lv in sets:
        steps = np.rint(lv[None, None, :]*(phases/fine)[:, :, None]).astype(np.int64)
        width = 2*int(np.max(np.sum(np.max(np.abs(steps), axis=2), axis=1)))+3
        mixtures.append(np.mean([_isi_pmf(row, width) for row in steps], axis=0))
        size += width-1
    # Jittered aggressors: per victim phase, the kernel-weighted mixture over offset shifts.
    lanes = []
    for weights_i, tables, lv in jittered.values():
        steps = [np.rint(lv[None, None, :]*(t/fine)[:, :, None]).astype(np.int64) for t in tables]
        width = 2*max(int(np.max(np.sum(np.max(np.abs(st), axis=2), axis=1))) for st in steps)+3
        lanes.append((weights_i, steps, width))
        size += width-1
    support = (np.arange(size)-size//2)*fine
    count = len(levels)
    norm = count*np.log2(count)
    maps = np.empty((count-1, 2*spui, nbins))
    for row in range(2*spui):
        check()
        pmf = _isi_pmf(shifts[row], size-sum(len(m)-1 for m in mixtures)
                       - sum(width-1 for _, _, width in lanes))
        for mixture in mixtures:
            pmf = np.convolve(pmf, mixture)
        for weights_i, steps, width in lanes:
            pmf = np.convolve(pmf, sum(w*_isi_pmf(st[row], width) for w, st in zip(weights_i, steps)))
        nonzero = pmf > 0
        x, w = support[nonzero], pmf[nonzero]
        c0 = level*matrix[row, main][0]
        for i in range(count-1):
            upper = voltage[:, None]-levels[i+1]*c0-x[None, :]   # error for L(i+1): below v
            lower = voltage[:, None]-levels[i]*c0-x[None, :]     # error for L(i): above v
            if sigma > 0:
                p_high = ndtr(upper/sigma) @ w
                p_low = ndtr(-lower/sigma) @ w
            else:
                p_high = (np.where(upper > 0, 1., np.where(upper == 0, .5, 0.))) @ w
                p_low = (np.where(lower < 0, 1., np.where(lower == 0, .5, 0.))) @ w
            maps[i, row] = (p_low+p_high)/norm
    if rj or dj or sj:
        offsets, kernel = _jitter_kernel(spui, rj, dj, sj)
        index = np.clip(np.arange(2*spui)[:, None]+offsets[None, :], 0, 2*spui-1)
        maps = np.stack([np.einsum('psv,s->pv', m[index], kernel) for m in maps])
    centres = level*matrix[:, main][:, 0][None, :]*(levels[:-1]+levels[1:])[:, None]/2
    openings = [_stat_opening(maps[i], voltage, centres[i], target, spui) for i in range(count-1)]
    return grid, voltage, maps, target, openings, weights*level, centres[:, spui]


def _stat_mask(ber, voltage, centre_v, mask, centre_ui, target, spui):
    """Signed distance between a mask and the voltages with BER > target."""
    centre_ui = float(_real('mask_centre_ui', centre_ui))
    lo, hi = _mask_bounds(mask, centre_ui, centre_v, spui)
    margins = []
    for row in np.flatnonzero(np.isfinite(lo[0])):
        bad = voltage[ber[row] > target]
        best = np.inf
        for k in np.flatnonzero(np.isfinite(lo[:, row])):
            a, b = lo[k, row], hi[k, row]
            inside = bad[(bad > a) & (bad < b)]
            if len(inside):
                best = min(best, -float(np.max(np.minimum(inside-a, b-inside))))
            else:
                above, below = bad[bad >= b], bad[bad <= a]
                best = min(best, above.min()-b if len(above) else np.inf,
                           a-below.max() if len(below) else np.inf)
        margins.append(best)
    margin = float(min(margins))
    return MaskResult(centre_ui, float(centre_v), None, margin, margin >= 0)


def _stat_opening(ber, voltage, centre_v, target, spui):
    nbins, rows = len(voltage), ber.shape[0]
    centre = np.argmin(np.abs(voltage[None, :]-centre_v[:, None]), axis=1)
    heights = np.zeros(rows)
    for row in range(rows):
        ok = ber[row] <= target
        c = centre[row]
        if ok[c]:
            a = b = c
            while a > 0 and ok[a-1]:
                a -= 1
            while b < nbins-1 and ok[b+1]:
                b += 1
            heights[row] = voltage[b]-voltage[a]
    best = int(np.argmax(heights))
    open_ = ber[np.arange(rows), centre] <= target
    width = 0.
    if open_[best]:
        a = b = best
        while a > 0 and open_[a-1]:
            a -= 1
        while b < rows-1 and open_[b+1]:
            b += 1
        width = (b-a+1)/spui
    phase = np.arange(-spui, spui)/spui
    return EyeOpening(float(phase[best]), float(heights[best]), float(width))


@dataclass(frozen=True)
class EyeOpening:
    """Best phase [UI], height [V] and width [UI] of one statistical eye."""
    best_phase: float
    height: float
    width: float


def statistical_eye(pulse: TimeResponse, *, amplitude=1., noise_sigma=0., dfe_taps=0,
                    aggressors=(), post_cursors=None, rj=0., dj=0., sj=0., voltage_bins=512,
                    isi_oversample=16, target_ber=1e-12, max_seconds=DEFAULT_MAX_SECONDS,
                    should_stop: Callable[[], bool] | None = None, mask: EyeMask | None = None,
                    mask_centre_ui=0., dfe_limit=None) -> StatisticalEye:
    """Statistical NRZ eye from cursors with independent equiprobable symbols.

    Per phase, the ISI (and aggressor) distribution is built by convolving
    two-point PMFs on a voltage grid with nearest-bin rounding: each term
    moves by at most half a bin, so the PMF support is exact to
    (number of terms)*step/2. Linear splitting between bins would spread
    mass and close eyes pessimistically, so it is not offered.
    BER(v) = 1/2 P(a c0 + X + N < v) + 1/2 P(-a c0 + X + N > v) with Gaussian
    noise N of rms ``noise_sigma`` [V] (0 gives the noiseless step).
    Timing jitter (rj rms, dj dual-Dirac peak-to-peak, sj sinusoidal amplitude,
    all in UI) averages BER over sampling-phase shifts; phases beyond the
    two-UI window repeat the edge value. This models sampling-clock jitter;
    transmitted-edge jitter is ``edge_jitter_waveform``. A ``mask`` placed as in
    ``bit_eye`` passes when no threshold voltage inside it has BER > target
    (voltage resolution one bin).

    ``pulse`` is the received pulse TimeResponse; ``amplitude`` [V] scales the
    symbols; ``dfe_taps`` ideal DFE taps subtract the phase-0 post-cursors, and
    ``dfe_limit`` (None, one number or one per tap, each >= 0) caps each weight
    at that multiple of the phase-0 main cursor (b_max);
    ``aggressors`` are Aggressor or AsyncAggressor lanes; ``post_cursors``
    limits the cursor table; ``voltage_bins`` and ``isi_oversample`` set the
    voltage resolution and the ISI grid refinement; ``target_ber`` is the BER of
    the reported opening; ``max_seconds`` [s] and ``should_stop`` (a callable,
    or None) bound the time; ``mask_centre_ui`` places the mask from the
    main-cursor phase.

    Returns:
        StatisticalEye with the BER map, height in V and width in UI.

    Raises TypeError when ``pulse`` is not a pulse TimeResponse or ``mask`` not an
    EyeMask, ValueError for counts, ``dfe_limit``, jitter or a target BER out of range, and
    EyeCancelled when the budget runs out.
    """
    grid, voltage, maps, target, openings, weights, centres = _statistical_maps(
        pulse, np.array([-1., 1.]), amplitude, noise_sigma, dfe_taps, aggressors, post_cursors,
        rj, dj, sj, voltage_bins, isi_oversample, target_ber, max_seconds, should_stop, dfe_limit)
    spui = grid.samples_per_ui
    o = openings[0]
    checked = None if mask is None else _stat_mask(maps[0], voltage, centres[0], mask,
                                                   mask_centre_ui, target, spui)
    return StatisticalEye(_readonly(np.arange(-spui, spui)/spui), _readonly(voltage),
                          _readonly(maps[0]), target, o.best_phase, o.height, o.width,
                          _readonly(weights), checked)


@dataclass(frozen=True)
class Pam4StatisticalEye:
    """PAM4 BER maps ``ber[eye, phase, voltage]`` for the lower, middle and
    upper thresholds (Gray coding: each map is that threshold's bit error
    rate; their sum at the three thresholds is the total BER) and the
    ``eyes`` opening at ``target_ber`` around each level midpoint."""
    phase: np.ndarray
    voltage: np.ndarray
    ber: np.ndarray
    target_ber: float
    eyes: tuple[EyeOpening, EyeOpening, EyeOpening]
    dfe_weights: np.ndarray
    levels: np.ndarray
    masks: tuple[MaskResult, ...] | None = None


def pam4_statistical_eye(pulse: TimeResponse, *, amplitude=1., inner_level=1/3, noise_sigma=0.,
                         dfe_taps=0, aggressors=(), post_cursors=None, rj=0., dj=0., sj=0.,
                         voltage_bins=512, isi_oversample=16, target_ber=1e-12,
                         max_seconds=DEFAULT_MAX_SECONDS,
                         should_stop: Callable[[], bool] | None = None,
                         mask: EyeMask | None = None, mask_centre_ui=0.,
                         dfe_limit=None) -> Pam4StatisticalEye:
    """Statistical PAM4 eye: four equiprobable levels amplitude*(-1, -e, e, 1).

    Each ISI term takes the four levels; map_i(v) = [P(L_i c0 + X + N > v) +
    P(L_(i+1) c0 + X + N < v)]/8. Without ISI and with equal spacing d at the
    midpoints this gives Q(d/2 sigma)/4 per threshold, symbol error rate
    1.5 Q(d/2 sigma) and bit error rate 0.75 Q(d/2 sigma). The same rounding,
    noise and jitter rules as ``statistical_eye`` apply.
    """
    levels = pam4_levels(inner_level)
    grid, voltage, maps, target, openings, weights, centres = _statistical_maps(
        pulse, levels, amplitude, noise_sigma, dfe_taps, aggressors, post_cursors,
        rj, dj, sj, voltage_bins, isi_oversample, target_ber, max_seconds, should_stop, dfe_limit)
    spui = grid.samples_per_ui
    checked = None if mask is None else tuple(
        _stat_mask(maps[i], voltage, centres[i], mask, mask_centre_ui, target, spui) for i in range(3))
    return Pam4StatisticalEye(_readonly(np.arange(-spui, spui)/spui), _readonly(voltage),
                              _readonly(maps), target, tuple(openings), _readonly(weights),
                              _readonly(levels*_scalar('amplitude', amplitude)), checked)


@dataclass(frozen=True)
class EqualizationCandidate:
    """One evaluated setting: CTLE DC gain [dB] (None when no CTLE is
    searched), FFE taps and main index, the objective height [V] and width
    [UI] (for PAM4 the smallest eye); with a ``ctle`` search the whole
    CtleSetting, with a ``dfe_tap_counts`` search the DFE tap count."""
    ctle_dc_gain_db: float | None
    ffe_taps: tuple[float, ...]
    ffe_main: int
    height: float
    width: float
    ctle: CtleSetting | None = None
    dfe_taps: int | None = None


@dataclass(frozen=True)
class EqualizationSearch:
    """All candidates in evaluation order and the index of the best one."""
    objective: str
    candidates: tuple[EqualizationCandidate, ...]
    best: int

    @property
    def best_candidate(self):
        return self.candidates[self.best]


def search_equalization(make_pulse: Callable[[float | None], TimeResponse], *,
                        ctle_dc_gains_db=(None,), ffe=(((1.,), 0),), objective='peak-distortion',
                        modulation='nrz', inner_level=1/3, amplitude=1., dfe_taps=0,
                        aggressors=(), post_cursors=None, statistical=None,
                        max_candidates=MAX_SEARCH_CANDIDATES, max_seconds=DEFAULT_MAX_SECONDS,
                        should_stop: Callable[[], bool] | None = None,
                        make_aggressors: Callable | None = None, ctle=None,
                        dfe_tap_counts=None, dfe_limit=None) -> EqualizationSearch:
    """Deterministic grid search for the equalization with the tallest eye.

    ``make_pulse(gain_db)`` returns the received pulse (before FFE) with the
    CTLE at ``gain_db`` (None: the caller's fixed receiver); every FFE
    candidate ``(taps, main)`` is applied with ``tx_ffe``. Instead of the
    gains, ``ctle`` may list CtleSetting values (zero, poles and either form),
    and ``make_pulse(setting)`` then receives each one. ``dfe_tap_counts``
    lists ideal DFE tap counts to search instead of the fixed ``dfe_taps``;
    ``dfe_limit`` (b_max, relative to the main cursor) applies to every
    candidate, and with ``dfe_tap_counts`` it must be one number.
    Candidates run the CTLE in the outer loop, FFE settings in the middle and
    DFE tap counts in the inner loop, each in the given order; the first of
    equal heights wins. ``objective`` is
    'peak-distortion' (worst-case height) or 'statistical' (height at the
    target BER, with ``statistical`` holding the statistical_eye keywords:
    noise_sigma, rj, dj, sj, voltage_bins, isi_oversample, target_ber).
    Width breaks no ties. Fixed ``aggressors`` are used as given;
    ``make_aggressors(gain_db, taps, main)`` instead returns each candidate's
    aggressors, re-equalized with the same setting, so crosstalk is part of
    the objective.
    """
    if objective not in ('peak-distortion', 'statistical'):
        raise ValueError("objective must be 'peak-distortion' or 'statistical'")
    if modulation not in ('nrz', 'pam4'):
        raise ValueError('modulation must be nrz or pam4')
    if ctle is not None:
        if list(ctle_dc_gains_db) != [None]:
            raise ValueError('give ctle_dc_gains_db or ctle, not both')
        gains = list(ctle)
        if not all(isinstance(c, CtleSetting) for c in gains):
            raise ValueError('ctle must list CtleSetting values')
    else:
        gains = list(ctle_dc_gains_db)
    settings = []
    for taps, main in ffe:
        weights = tuple(float(x) for x in _real('ffe taps', taps))
        settings.append((weights, _integer('ffe main', main, 0, max(len(weights)-1, 0))))
    for gain in gains:
        if gain is not None and not isinstance(gain, CtleSetting):
            _gain_db('ctle_dc_gains_db', gain)
    if statistical is not None:
        if not isinstance(statistical, dict):
            raise ValueError('statistical must be a dict of statistical_eye keywords')
        unknown = sorted(set(statistical) - _STATISTICAL_KEYS)
        if unknown:
            raise ValueError(f'statistical has unknown keywords {unknown}; it takes '
                             f'{sorted(_STATISTICAL_KEYS)}')
    counts = [None] if dfe_tap_counts is None else [
        _integer('dfe tap count', n, 0, MAX_POST_CURSORS) for n in dfe_tap_counts]
    if post_cursors is not None and dfe_tap_counts is not None:
        limit = _integer('post_cursors', post_cursors, 0, MAX_POST_CURSORS)
        if any(n > limit for n in counts):
            raise ValueError('dfe_tap_counts exceed post_cursors')
    count = len(gains)*len(settings)*len(counts)
    if not count or count > min(_integer('max_candidates', max_candidates, 1),
                                MAX_SEARCH_CANDIDATES):
        raise ValueError(f'the search needs 1..{min(max_candidates, MAX_SEARCH_CANDIDATES)} '
                         f'candidates, not {count}')
    if objective == 'statistical' and not isinstance(statistical, dict):
        raise ValueError('the statistical objective needs statistical keywords')
    check = _clock(max_seconds, should_stop)
    if dfe_limit is not None and dfe_tap_counts is not None and np.ndim(dfe_limit) != 0:
        raise ValueError('with dfe_tap_counts, dfe_limit must be one number for every tap')
    if dfe_limit is not None:
        _dfe_limits(dfe_limit, 0 if np.ndim(dfe_limit) == 0 else len(dfe_limit))
    common = dict(amplitude=amplitude, dfe_taps=dfe_taps, dfe_limit=dfe_limit,
                  aggressors=aggressors, post_cursors=post_cursors)
    if modulation == 'pam4':
        common['inner_level'] = inner_level
    rows = []
    for gain in gains:
        base = make_pulse(gain)
        setting = gain if isinstance(gain, CtleSetting) else None
        gain_db = setting.dc_gain_db if setting is not None else gain
        for taps, main in settings:
            pulse = None
            for taps_dfe in counts:
                check()
                if pulse is None:
                    pulse = tx_ffe(base, taps, main)
                    if make_aggressors is not None:
                        common['aggressors'] = make_aggressors(gain, taps, main)
                if taps_dfe is not None:
                    common['dfe_taps'] = taps_dfe
                if objective == 'peak-distortion':
                    if modulation == 'pam4':
                        worst = min(pam4_peak_distortion(pulse, **common).eyes,
                                    key=lambda m: m.height)
                    else:
                        worst = peak_distortion(pulse, **common).metrics
                    height, width = worst.height, worst.width
                else:
                    if modulation == 'pam4':
                        eye = min(pam4_statistical_eye(pulse, **statistical, **common).eyes,
                                  key=lambda o: o.height)
                    else:
                        eye = statistical_eye(pulse, **statistical, **common)
                    height, width = eye.height, eye.width
                rows.append(EqualizationCandidate(None if gain_db is None else float(gain_db), taps,
                                                  main, float(height), float(width), setting,
                                                  taps_dfe))
    best = max(range(len(rows)), key=lambda i: (rows[i].height, -i))
    return EqualizationSearch(objective, tuple(rows), best)

# Transmitted-edge jitter on a periodic symbol waveform (formerly sipi.eye_edge_jitter).
#
# The transmitter waveform is a sum of steps: the edge into symbol k moves by
# ``jitter[k]`` UI. The ``exact`` method shifts every edge by its own spectral
# phase, exp(-j 2 pi f (k + j_k) T), so the received waveform is exact for the
# sampled transfer (no Taylor expansion). The ``linear`` method keeps the first
# order term, y0 - sum_k (a_k - a_(k-1)) j_k T h(t - k T), as a comparison.
# One grid period holds the whole pattern (``window_ui`` = symbol count).

# Edge-frequency products evaluated by the exact method (time budget aside).
MAX_EXACT_TERMS = 2**31


def edge_jitter_waveform(grid: TimeGrid, spectrum, symbols, jitter=None, *, method='exact',
                         max_seconds=DEFAULT_MAX_SECONDS,
                         should_stop: Callable[[], bool] | None = None) -> TimeResponse:
    """Periodic received waveform of ``symbols`` [V] with jittered edges.

    ``grid.window_ui`` must equal the symbol count; ``spectrum`` is the
    transfer on ``grid.frequency`` (for example a resampled terminated
    transfer times a Gaussian limit); ``jitter[k]`` [UI] moves the edge into
    symbol k (None is no jitter). Symbol k nominally occupies [kT, (k+1)T),
    so with no jitter the waveform equals the circular sum of
    ``pulse_response`` shifted by k UI. Values follow ``grid.time``.

    The exact method costs (edges with a level change) x (frequencies)
    complex exponentials and checks the time budget between blocks; the
    linear method costs two FFTs. For an even sample count the Nyquist
    bin's imaginary part is dropped by the real inverse transform.
    """
    if not isinstance(grid, TimeGrid):
        raise TypeError('grid must be a TimeGrid')
    if grid.samples_per_ui > MAX_SAMPLES_PER_UI:
        raise ValueError(f'samples_per_ui exceeds MAX_SAMPLES_PER_UI = {MAX_SAMPLES_PER_UI}')
    a = _real('symbols', symbols)
    n = len(a) if a.ndim == 1 else 0
    if a.ndim != 1 or n != grid.window_ui:
        raise ValueError('symbols must be 1D with one value per grid UI (window_ui)')
    j = np.zeros(n) if jitter is None else _real('jitter', jitter)
    if j.shape != (n,):
        raise ValueError('jitter needs one value [UI] per symbol')
    h = np.asarray(spectrum)
    f = grid.frequency
    if h.shape != f.shape or h.dtype.kind not in 'iufc' or not np.all(np.isfinite(h)):
        raise ValueError('spectrum must be finite, one value per grid frequency')
    if method not in ('exact', 'linear'):
        raise ValueError("method must be 'exact' or 'linear'")
    check = _clock(max_seconds, should_stop)
    step = a-np.roll(a, 1)                      # level change at the edge into symbol k
    period = grid.period
    T = grid.unit_interval
    m = np.arange(len(f))
    x = np.empty(len(f), dtype=complex)
    # DC: area per period, each edge moved later by j_k T removes step_k j_k T.
    x[0] = T*np.sum(a)-T*np.sum(step*j)
    omega = 2j*np.pi*f[1:]
    if method == 'linear' or not np.any(j):
        # Uniform edge times: the DFT over symbols repeats every n frequency bins.
        edges = np.fft.fft(step)[m[1:] % n]
        x[1:] = edges/omega
        if method == 'linear' and np.any(j):
            x[1:] -= T*np.fft.fft(step*j)[m[1:] % n]
    else:
        active = np.flatnonzero(step)
        if len(active)*len(f) > MAX_EXACT_TERMS:
            raise ValueError(f'exact edge jitter needs more than MAX_EXACT_TERMS = {MAX_EXACT_TERMS}')
        k, dk, jk = active, step[active], j[active]
        block = max(1, (1 << 20)//max(len(active), 1))      # about 16 MB per complex block
        for start in range(1, len(f), block):
            check()
            stop = min(start+block, len(f))
            mm = m[start:stop, None]
            # exp(-j 2 pi m (k + j_k)/n), integer part reduced mod n for accuracy.
            turns = ((mm*k[None, :]) % n+mm*jk[None, :])/n
            x[start:stop] = (np.exp(-2j*np.pi*turns) @ dk)/omega[start-1:stop-1]
    with np.errstate(over='ignore', invalid='ignore'):
        values = np.roll(np.fft.irfft(h*x, n=grid.count), grid.pre_samples)/grid.dt
    if not np.all(np.isfinite(values)) or period <= 0:
        raise ValueError('nonfinite jittered waveform')
    return TimeResponse(grid, _readonly(grid.time), _readonly(values), 'waveform')


def waveform_eye(waveform: TimeResponse, levels, peak, *, dfe=None,
                 crosstalk=None) -> tuple[EyeMetrics, ...]:
    """Eyes of a periodic waveform: ``levels[k]`` is symbol k's level index
    (0..M-1, M >= 2) and ``peak`` the main-cursor sample of the symbol-0
    pulse on the same grid (``cursors(pulse).peak``). Returns M-1 EyeMetrics,
    min(v | level i+1) - max(v | level i) over two-UI phases.

    ``dfe=(weights_v, level_values)`` applies an ideal DFE as in ``bit_eye``:
    sum_j weights_v[j-1]*level_values[levels[k-j]] is removed over symbol k's
    window (weights in V per unit level, for example ``dfe_weights``).
    ``crosstalk[phase, k]`` [V] is added to symbol k's samples (shape
    (2*samples_per_ui, symbols)), for example a free-running aggressor
    evaluated at the victim sample times.
    """
    if not isinstance(waveform, TimeResponse) or waveform.kind != 'waveform':
        raise TypeError('waveform must be a TimeResponse of kind "waveform"')
    grid = waveform.grid
    index = np.asarray(levels)
    if index.shape != (grid.window_ui,) or index.dtype.kind not in 'iu' or index.min() < 0:
        raise ValueError('levels must be one nonnegative integer index per symbol')
    count = int(index.max())+1
    if count < 2:
        raise ValueError('levels must contain at least two level indices')
    peak = _integer('peak', peak, 0, grid.count-1)
    spui = grid.samples_per_ui
    phase = np.arange(-spui, spui)
    k = np.arange(grid.window_ui)
    samples = waveform.values[(peak+k[None, :]*spui+phase[:, None]) % grid.count]
    if crosstalk is not None:
        extra = np.asarray(crosstalk, dtype=float)
        if extra.shape != samples.shape or not np.all(np.isfinite(extra)):
            raise ValueError('crosstalk needs finite values of shape (2*samples_per_ui, symbols)')
        samples = samples+extra
    if dfe is not None:
        weights, values = (np.asarray(x, dtype=float) for x in dfe)
        if weights.ndim != 1 or values.shape != (count,) or not np.all(np.isfinite(weights)):
            raise ValueError('dfe needs 1D weights and one value per level index')
        decided = values[index]
        samples = samples-sum(w*np.roll(decided, j+1) for j, w in enumerate(weights))[None, :]
    low = np.array([samples[:, index == m].min(axis=1) if np.any(index == m)
                    else np.full(2*spui, np.inf) for m in range(count)])
    high = np.array([samples[:, index == m].max(axis=1) if np.any(index == m)
                     else np.full(2*spui, -np.inf) for m in range(count)])
    out = []
    for i in range(count-1):
        heights = low[i+1]-high[i]
        out.append(_metrics(phase/spui, np.where(np.isfinite(heights), heights, 0.), spui))
    return tuple(out)
