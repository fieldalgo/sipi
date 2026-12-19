# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Group delay -d(phase)/d(omega) of one sampled S entry, on its own grid.

The phase is unwrapped along the stored samples, so adjacent samples must
differ by less than pi in phase after the optional reference delay is
removed. Derivatives use second-order finite differences on the possibly
nonuniform angular-frequency grid: three-point central differences inside and
three-point one-sided differences at the ends of each valid run (two points
give the plain difference). Samples whose |S| is at or below magnitude_floor
have no defined phase; they are NaN and split the valid runs, and a run of a
single sample is NaN too. No smoothing, interpolation or causality claim.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .network import LineNetwork

__all__ = ['GroupDelay', 'group_delay']


@dataclass(frozen=True)
class GroupDelay:
    """Group delay in seconds at the network frequencies; NaN where undefined.

    unwrapped_phase_rad is the phase after the reference delay was removed.

    Fields: frequency [Hz]; group_delay_s [s]; valid is True where |S| exceeds
    magnitude_floor; output_port and input_port name the S entry; magnitude_floor and
    reference_delay_s [s] are the inputs.

    Example: docs/packages/sipi/group_delay.md runs group_delay, which returns it.
    """
    frequency: np.ndarray
    group_delay_s: np.ndarray
    valid: np.ndarray
    unwrapped_phase_rad: np.ndarray
    output_port: str
    input_port: str
    magnitude_floor: float
    reference_delay_s: float


def _derivative(x, y):
    n = len(x)
    out = np.empty(n)
    if n == 2:
        out[:] = (y[1]-y[0])/(x[1]-x[0])
        return out
    h1, h2 = x[1:-1]-x[:-2], x[2:]-x[1:-1]
    out[1:-1] = (h1**2*y[2:] - h2**2*y[:-2] + (h2**2-h1**2)*y[1:-1])/(h1*h2*(h1+h2))
    a, b = x[1]-x[0], x[2]-x[1]
    out[0] = (-(2*a+b)/(a*(a+b))*y[0] + (a+b)/(a*b)*y[1] - a/(b*(a+b))*y[2])
    a, b = x[-2]-x[-3], x[-1]-x[-2]
    out[-1] = (b/(a*(a+b))*y[-3] - (a+b)/(a*b)*y[-2] + (2*b+a)/(b*(a+b))*y[-1])
    return out


def group_delay(network, output_port, input_port, *, magnitude_floor=0.0, reference_delay_s=0.0):
    """Return GroupDelay of S[output_port, input_port] of a LineNetwork.

    Ports are names in the network's own basis, so a mixed-mode network gives
    Sdd/Scc/Sdc/Scd entries. magnitude_floor (>= 0, default 0: only exact
    zeros) marks samples whose phase is undefined. reference_delay_s (s) is
    removed before unwrapping, as S*exp(j*omega*reference), and added back to
    the result: it changes only how sparse samples are unwrapped, so a good
    estimate of the delay lets the grid be coarser than pi of phase per step.

    Returns: a GroupDelay.

    Errors: a network that is not a LineNetwork raises TypeError; a negative or
    nonfinite magnitude_floor, a nonfinite reference_delay_s or fewer than two
    frequency samples raise ValueError.
    """
    if not isinstance(network, LineNetwork):
        raise TypeError('group_delay requires a LineNetwork')
    names = network.port_names
    if output_port not in names or input_port not in names:
        raise ValueError(f'ports must be among {", ".join(names)}')
    floor = float(magnitude_floor)
    reference = float(reference_delay_s)
    if not np.isfinite(floor) or floor < 0:
        raise ValueError('magnitude_floor must be a finite value >= 0')
    if not np.isfinite(reference):
        raise ValueError('reference_delay_s must be finite')
    if len(network.frequency) < 2:
        raise ValueError('group delay needs at least two frequency samples')
    omega = 2*np.pi*network.frequency
    s = network.s[:, names.index(output_port), names.index(input_port)]
    valid = np.abs(s) > floor
    shifted = s*np.exp(1j*omega*reference)
    phase = np.full(len(s), np.nan)
    delay = np.full(len(s), np.nan)
    # Unwrap and differentiate each run of consecutive defined samples.
    edges = np.flatnonzero(np.diff(np.concatenate([[0], valid.astype(int), [0]])))
    for start, stop in zip(edges[::2], edges[1::2]):
        run = slice(start, stop)
        phase[run] = np.unwrap(np.angle(shifted[run]))
        if stop - start >= 2:
            delay[run] = reference - _derivative(omega[run], phase[run])
    valid = valid & np.isfinite(delay)
    for value in (phase, delay, valid):
        value.setflags(write=False)
    frequency = np.array(network.frequency); frequency.setflags(write=False)
    return GroupDelay(frequency, delay, valid, phase, output_port, input_port, floor, reference)
