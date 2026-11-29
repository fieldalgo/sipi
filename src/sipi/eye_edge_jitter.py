# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Experimental transmitted-edge jitter on a periodic symbol waveform.

The transmitter waveform is a sum of steps: the edge into symbol k moves by
``jitter[k]`` UI. The ``exact`` method shifts every edge by its own spectral
phase, exp(-j 2 pi f (k + j_k) T), so the received waveform is exact for the
sampled transfer (no Taylor expansion). The ``linear`` method keeps the first
order term, y0 - sum_k (a_k - a_(k-1)) j_k T h(t - k T), as a comparison.

One grid period holds the whole pattern (``window_ui`` = symbol count). Not
exported from the ``sipi`` namespace.
"""
from __future__ import annotations

from collections.abc import Callable

import numpy as np

from .eye_engine import TimeGrid, TimeResponse, _readonly
from .eye_diagram import (EyeMetrics, _metrics, _clock, _integer, MAX_SAMPLES_PER_UI,
                          DEFAULT_MAX_SECONDS)
from .network import _real

__all__ = ['edge_jitter_waveform', 'waveform_eye', 'MAX_EXACT_TERMS']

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
