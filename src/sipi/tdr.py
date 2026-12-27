# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""TDR/TDT step responses and impedance profiles from S-parameters.

A matched source launches a step with a Gaussian 20-80 % rise into one port.
TDR is the band-limited step response of S[port, port]: the reflection
coefficient rho(t) and the impedance profile Z(t) = Zref (1 + rho)/(1 - rho).
TDT is the step response of S[output, input]. Mixed-mode entries (Sdd11,
Sdd21, ...) use LineNetwork.mixed_mode, so a differential profile refers to
2 Zref.

The time-domain path is the eye engine's: resample_transfer (DC 'given' or
'extrapolate', band edge taper, wraparound notes), gaussian_limit,
impulse_response and causality_report; the step is the trapezoidal running
sum of the impulse weights. Time zero is the 50 % point of the incident step at the
port. Distance is shown only from a velocity or effective permittivity the
caller gives; nothing is estimated.

Z(t) is the first-order (single-reflection) reading of rho(t): multiple
reflections, the loss of the path to a discontinuity and the transmission
through earlier discontinuities are not corrected, so it is exact only up to
the first discontinuity and approximate after it. With ``peel_until`` (s), ``tdr``
also returns a layer-peeled profile, which assumes a lossless line of uniform
layers (PEELING_NOTE).
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

from .constants import SPEED_OF_LIGHT
from .eye_engine import (TimeGrid, WINDOW_TAIL_WARNING, causality_report, gaussian_limit,
                         impulse_response, network_diagnostics, resample_transfer)
from .network import LineNetwork, _scalar

__all__ = ['StepResponse', 'tdr', 'tdt', 'FIRST_ORDER_NOTE', 'PEELING_NOTE', 'MAX_PEEL_LAYERS']

FIRST_ORDER_NOTE = ('Z(t) is a first-order reflection reading: multiple reflections, path loss and '
                    'transmission through earlier discontinuities are not corrected; it is exact up '
                    'to the first discontinuity only.')


PEELING_NOTE = ('the layer-peeled profile assumes a lossless line of uniform layers dt/2 long; '
                'loss is read as impedance change, and features shorter than the edge are smoothed.')
# The recursion costs O(layers^2); 16384 layers took 0.39 s in one Linux measurement.
MAX_PEEL_LAYERS = 16384


def _peel(h, reference, count):
    """Layer peeling (Schur recursion) of discrete reflection weights h.

    Layer j has one-way delay dt/2; k_j = b_j[0]/a_j[0] is its interface
    reflection, the waves cross it with the lossless power-wave relations
    a' = (a - k b)/sqrt(1 - k^2), b' = (b - k a)/sqrt(1 - k^2), and b is
    advanced one sample to the next interface. Z_{j+1} = Z_j (1 + k)/(1 - k).
    Returns impedances (NaN after a |k| >= 1 stop) and the stop index or None.
    """
    a = np.zeros(count)
    a[0] = 1.
    b = np.array(h[:count], dtype=float)
    out = np.full(count, np.nan)
    z = reference
    for j in range(count):
        k = b[0]/a[0]
        if not abs(k) < 1:
            return out, j
        z *= (1 + k)/(1 - k)
        out[j] = z
        scale = math.sqrt(1 - k*k)
        a, b = (a - k*b)/scale, (b - k*a)/scale
        a, b = a[:-1], b[1:]
    return out, None


@dataclass(frozen=True)
class StepResponse:
    """Band-limited step response on a uniform time axis (t = 0 at the incident 50 % point).

    ``values`` is rho(t) for TDR or the transmitted step for TDT (V/V of the
    incident step). ``impedance`` (TDR only) is Zref (1 + rho)/(1 - rho), NaN
    where rho >= 1. ``distance`` [m] is v t/2 (TDR) or v t (TDT) when a
    velocity was given, else None.

    ``kind`` is 'tdr' or 'tdt'; ``entry`` names the S entry (the port, or the
    output and input ports); ``basis`` is 'single-ended' or 'mixed-mode';
    ``reference_ohms`` is Zref [ohm]; ``t20_80`` [s] the incident rise;
    ``time`` [s] the axis; ``velocity`` [m/s] the one used for ``distance``;
    ``data_band`` [Hz] the highest data frequency; ``notes`` the plain-language
    notes; ``peeled_impedance`` [ohm] the layer-peeled profile when
    ``peel_until`` was given, else None. ``to_dict`` gives the JSON result.

    Example: docs/packages/sipi/tdr.md runs tdr, which returns it.
    """
    kind: str
    entry: tuple[str, ...]
    basis: str
    reference_ohms: float
    t20_80: float
    time: np.ndarray
    values: np.ndarray
    impedance: np.ndarray | None
    distance: np.ndarray | None
    velocity: float | None
    data_band: float
    notes: tuple[str, ...]
    peeled_impedance: np.ndarray | None = None

    def to_dict(self):
        def listed(a):
            return None if a is None else [None if not np.isfinite(x) else float(x) for x in a]
        return dict(kind=self.kind, entry=list(self.entry), basis=self.basis,
                    reference_ohms=self.reference_ohms, t20_80_s=self.t20_80, time_s=listed(self.time),
                    values=listed(self.values), impedance_ohms=listed(self.impedance),
                    distance_m=listed(self.distance), velocity_m_per_s=self.velocity,
                    data_band_hz=self.data_band, notes=list(self.notes),
                    **({} if self.peeled_impedance is None else
                       {'peeled_impedance_ohms': listed(self.peeled_impedance)}))


# A reflection often has (near) zero net area (no DC reflection), where the
# engine's precursor-area fraction divides by ~0. Below this fraction of
# sum|h| only the energy fractions are reported.
ZERO_AREA_FRACTION = 1e-6


def _causality_notes(impulse):
    h, pre = impulse.values, impulse.pre_samples
    if abs(h.sum()) > ZERO_AREA_FRACTION*np.abs(h).sum():
        return list(causality_report(impulse).warnings)
    energy = float(h @ h)
    if energy == 0:
        return ['the response is identically zero']
    notes = [f'net area of the response is (near) zero, so the precursor area check is skipped; '
             f'precursor energy fraction {float(h[:pre] @ h[:pre])/energy:.3g}']
    tail = h[-max(1, len(h)//16):]
    fraction = float(tail @ tail)/energy
    if fraction > WINDOW_TAIL_WARNING:
        notes.append(f'window tail energy fraction {fraction:.3g} exceeds {WINDOW_TAIL_WARNING:g}: '
                     'the response may wrap around; lengthen the duration.')
    return notes


def _velocity(velocity, eps_eff):
    if velocity is not None and eps_eff is not None:
        raise ValueError('give velocity or eps_eff, not both')
    if velocity is not None:
        return float(_scalar('velocity', velocity))
    if eps_eff is not None:
        eps = float(_scalar('eps_eff', eps_eff))
        if eps < 1:
            raise ValueError('eps_eff must be >= 1')
        return SPEED_OF_LIGHT/math.sqrt(eps)
    return None


def _grid(dt, duration, pre_time):
    step = float(_scalar('dt', dt))
    span = float(_scalar('duration', duration))
    pre = float(_scalar('pre_time', pre_time, zero=True))
    ui = 2*step     # two samples per grid unit; the grid unit has no physical meaning here
    window = max(2, math.ceil(span/ui - 1e-9))
    early = math.ceil(pre/ui - 1e-9)
    if early >= window:
        raise ValueError('pre_time must be shorter than duration')
    return TimeGrid(ui, 2, window, early)


def _step(network, output, input_, *, kind, mixed_mode, t20_80, dt, duration, pre_time, dc,
          band_taper, velocity, eps_eff, peel_until=None):
    if not isinstance(network, LineNetwork):
        raise TypeError('network must be a LineNetwork')
    notes = [w for w in network_diagnostics(network).warnings]
    if mixed_mode:
        network = network.mixed_mode()
    names = network.port_names
    for port in (output, input_):
        if port not in names:
            raise ValueError(f'port {port!r} is not one of {", ".join(names)}')
    o, i = names.index(output), names.index(input_)
    grid = _grid(dt, duration, pre_time)
    resampled = resample_transfer(network.frequency, network.s[:, o, i], grid, dc=dc, band_taper=band_taper)
    notes.extend(resampled.notes)
    limit = gaussian_limit(grid.frequency, t20_80)
    impulse = impulse_response(grid, resampled.transfer*limit.spectrum)
    notes.extend(_causality_notes(impulse))
    if grid.nyquist < 3/(2*math.pi*limit.sigma):
        notes.append(f'grid Nyquist {grid.nyquist:.6g} Hz is below 3/(2 pi sigma) of the rise; '
                     'reduce dt so the Gaussian edge is resolved')
    # Trapezoidal running sum: the step at t_n integrates the impulse up to t_n,
    # so half of sample n's weight belongs after it. A plain cumsum is dt/2 early.
    values = np.cumsum(impulse.values) - impulse.values/2
    time = grid.time - limit.delay
    reference = float(network.z_ref[i])
    impedance = None
    if kind == 'tdr':
        with np.errstate(divide='ignore', invalid='ignore'):
            impedance = np.where(values < 1, reference*(1 + values)/(1 - values), np.nan)
        if np.any(values >= 1):
            notes.append('rho reaches 1 (open or overshoot); Z(t) is NaN there')
        notes.append(FIRST_ORDER_NOTE)
    peeled = None
    if peel_until is not None:
        limit = float(_scalar('peel_until', peel_until))
        count = int(np.searchsorted(time, limit, side='right'))
        if not 2 <= count <= MAX_PEEL_LAYERS:
            raise ValueError(f'layer peeling up to {limit!r} s covers {count} samples; '
                             f'it needs 2..{MAX_PEEL_LAYERS} (shorten peel_until or enlarge dt)')
        layers, stop = _peel(impulse.values, reference, count)
        peeled = np.full(len(time), np.nan)
        peeled[:count] = layers
        notes.append(PEELING_NOTE)
        if stop is not None:
            notes.append(f'layer peeling stopped at t = {time[stop]:.6g} s where |k| reached 1')
    v = _velocity(velocity, eps_eff)
    distance = None if v is None else v*time/(2 if kind == 'tdr' else 1)
    for array in (time, values, impedance, distance, peeled):
        if array is not None:
            array.setflags(write=False)
    return StepResponse(kind, (output, input_), network.basis, reference, float(t20_80), time, values,
                        impedance, distance, v, resampled.data_band, tuple(notes), peeled)


def tdr(network, port, *, t20_80, dt, duration, pre_time=0.0, dc='given', mixed_mode=False,
        band_taper=0.1, velocity=None, eps_eff=None, peel_until=None):
    """Reflection step response rho(t) and impedance profile Z(t) at ``port``.

    ``t20_80`` is the incident Gaussian 20-80 % rise [s]; ``dt`` [s] and
    ``duration`` [s] set the uniform time grid, and ``pre_time`` [s] of it lies
    before t = 0. ``dc`` is passed to resample_transfer. With mixed_mode=True
    a four-port near+, near-, far+, far- network is converted first and
    ``port`` is 'd_near', 'c_near', ...; Zref is then 2 Zref or Zref/2.
    ``velocity`` [m/s] or ``eps_eff`` converts time to distance v t/2.
    ``peel_until`` [s] adds ``peeled_impedance``: the layer-peeled profile
    (lossless assumption, multiple reflections removed) from the first
    sample up to that time, at most MAX_PEEL_LAYERS samples. ``band_taper``
    is the raised-cosine fraction of the data band (resample_transfer).

    Returns:
        StepResponse of kind 'tdr' with rho(t) and Z(t) [ohm].

    Raises TypeError when ``network`` is not a LineNetwork and ValueError for
    an unknown port, nonpositive ``t20_80``, ``dt`` or ``duration``, a negative
    ``pre_time`` or one not shorter than ``duration``, both ``velocity`` and
    ``eps_eff``, ``eps_eff`` below 1, a ``peel_until`` covering fewer than 2 or
    more than MAX_PEEL_LAYERS samples, a ``dc`` or ``band_taper`` that
    resample_transfer refuses, or a non-four-port network with
    ``mixed_mode``.
    """
    return _step(network, port, port, kind='tdr', mixed_mode=mixed_mode, t20_80=t20_80, dt=dt,
                 duration=duration, pre_time=pre_time, dc=dc, band_taper=band_taper,
                 velocity=velocity, eps_eff=eps_eff, peel_until=peel_until)


def tdt(network, input_port, output_port, *, t20_80, dt, duration, pre_time=0.0, dc='given',
        mixed_mode=False, band_taper=0.1, velocity=None, eps_eff=None):
    """Transmitted step response of S[output_port, input_port]; distance v t.

    ``network`` is a LineNetwork; ``t20_80`` is the incident Gaussian 20-80 %
    rise [s]; ``dt`` [s] and ``duration`` [s] set the uniform time grid, and
    ``pre_time`` [s] of it lies before t = 0. ``dc`` and ``band_taper`` are
    passed to resample_transfer. With ``mixed_mode=True`` a four-port near+,
    near-, far+, far- network is converted first and the ports are 'd_near',
    'd_far', 'c_near' or 'c_far'. ``velocity`` [m/s] or ``eps_eff`` converts
    time to distance v t.

    Returns:
        StepResponse of kind 'tdt' with the transmitted step (V/V).

    Raises TypeError when ``network`` is not a LineNetwork and ValueError for
    an unknown port, nonpositive ``t20_80``, ``dt`` or ``duration``, a negative
    ``pre_time`` or one not shorter than ``duration``, both ``velocity`` and
    ``eps_eff``, ``eps_eff`` below 1, a ``dc`` or ``band_taper`` that
    resample_transfer refuses, or a non-four-port network with
    ``mixed_mode``.
    """
    return _step(network, output_port, input_port, kind='tdt', mixed_mode=mixed_mode, t20_80=t20_80,
                 dt=dt, duration=duration, pre_time=pre_time, dc=dc, band_taper=band_taper,
                 velocity=velocity, eps_eff=eps_eff)
