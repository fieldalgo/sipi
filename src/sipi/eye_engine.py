# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Experimental time-domain engine for eye analysis; exp(+j omega t), SI units.

Terminated transfer functions of single-ended power-wave networks, resampling
to a uniform time grid, Gaussian band limiting, spectral pulse responses and
diagnostics. Causality and passivity are *reported*, never repaired. The eyes,
equalization and crosstalk are in ``sipi.eye_diagram``, jitter in
``sipi.eye_edge_jitter``, and the saved document ``sipi.eye/1`` in
``sipi.eye_document``.

The saved eye document is the supported interface; the status of each function
is listed on docs/packages/sipi/eye_document.md (Status).
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from numbers import Integral
import warnings

import numpy as np

from .network import LineNetwork, _real, _scalar
from .termination import terminate_network

__all__ = ['TimeGrid', 'TerminatedTransfer', 'terminated_transfer', 'load_network', 'network_input',
           'NetworkDiagnostics', 'network_diagnostics', 'GaussianLimit', 'gaussian_limit',
           'ResampledTransfer', 'resample_transfer', 'TimeResponse', 'impulse_response',
           'pulse_response', 'CausalityReport', 'causality_report',
           'ModeConversion', 'mode_conversion',
           'PRECURSOR_AREA_WARNING', 'WINDOW_TAIL_WARNING', 'PASSIVITY_WARNING',
           'EXTRAPOLATED_BAND_WARNING', 'extrapolated_band_message', 'DC_SPREAD_NOTE']

# A Gaussian with 20-80 % rise t has sigma = t/(2*z80), z80 = Phi^-1(0.8).
_Z80 = 0.8416212335729143
# Warning thresholds, from measured cases (see the eye_engine documentation):
# precursor area |sum(h, t<0)|/|sum(h)| was 3e-16..6e-5 for causal models
# (on-grid or resampled from >= 20 MHz data) and 1.1e-3..2.9e-3 for constant
# tan(delta) and/or sqrt(f) resistance. The last 1/16 of the window held
# 4e-10 of a causal lossy line's energy in a long window and 1.1e-7 when a
# short window wrapped its tail into t < 0 (precursor area then 2.6e-4).
PRECURSOR_AREA_WARNING = 1e-4
WINDOW_TAIL_WARNING = 1e-8
# sigma_max(S) above 1 + this is reported as not passive.
PASSIVITY_WARNING = 1e-9
# Extrapolated data gap [0, f0] wider than this fraction of the symbol rate
# (f0 * unit interval); a random symbol stream has about 2 f0 T of its power
# below f0. Linear DC extrapolation changed the pulse of a mismatched lossy
# line (100 ohm ends, R 20 ohm/m) by 6.9e-4 of its peak at f0 T = 0.0125,
# 1.4e-3 at 0.02, 6.5e-3 at 0.03 and 2.7e-2 at 0.05 (a matched line: < 3e-7).
# Existing cases start at f0 T <= 0.0125 (field solves from 0.2 GHz at
# 16 Gb/s) except one field pair at 0.1; the bundled scikit-rf examples sit at
# 0.4 (1-10 GHz data, 2.5 Gb/s) and 1.5 (75-110 GHz waveguide, 50 Gb/s).
EXTRAPOLATED_BAND_WARNING = 2e-2
# DC extrapolation: Re H(f) of a real impulse is even, so a + b f^2 through
# the first two delay-removed samples gives DC. On lines (30-100 ohm, 0.5-2.5
# ns, with and without loss) and lumped L/C its error was 1e2..1e4 times below
# the earlier magnitude-linear rule for S11 and S21 alike. The DC from samples
# 2-3 differed from it by about 8 times the true error while the data resolve
# the reflection ripple; a spread above this is noted (true error about 1e-4
# or more). Much coarser data can alias the spread small: give 0 Hz.
DC_SPREAD_NOTE = 1e-3


def _readonly(value, dtype=float):
    array = np.array(value, dtype=dtype, copy=True)
    array.setflags(write=False)
    return array


def _count(name, value, minimum):
    if isinstance(value, bool) or not isinstance(value, Integral) or value < minimum:
        raise ValueError(f'{name} must be an integer >= {minimum}')
    return int(value)


@dataclass(frozen=True)
class TimeGrid:
    """Uniform periodic time grid in unit intervals.

    ``unit_interval`` [s], ``samples_per_ui`` and ``window_ui`` (the period of
    the circular transform, in UI) give ``count = window_ui*samples_per_ui``
    samples at ``dt = unit_interval/samples_per_ui``. ``pre_ui`` UI of the
    window are placed before t = 0 so energy arriving early is visible instead
    of wrapping onto the end. ``frequency`` is the real-FFT grid [Hz].

    Raises ValueError for a nonpositive ``unit_interval``, ``samples_per_ui`` or
    ``window_ui`` below 2, a negative ``pre_ui`` or one not smaller than
    ``window_ui``.

    Example: docs/packages/sipi/eye_engine.md runs TimeGrid.from_bit_rate, which returns it.
    """
    unit_interval: float
    samples_per_ui: int
    window_ui: int
    pre_ui: int = 4

    def __post_init__(self):
        object.__setattr__(self, 'unit_interval', _scalar('unit_interval', self.unit_interval))
        object.__setattr__(self, 'samples_per_ui', _count('samples_per_ui', self.samples_per_ui, 2))
        object.__setattr__(self, 'window_ui', _count('window_ui', self.window_ui, 2))
        object.__setattr__(self, 'pre_ui', _count('pre_ui', self.pre_ui, 0))
        if self.pre_ui >= self.window_ui:
            raise ValueError('pre_ui must be smaller than window_ui')

    @classmethod
    def from_bit_rate(cls, bit_rate, samples_per_ui, window_ui, pre_ui=4):
        """Grid whose unit interval is 1/bit_rate [bit/s] (one bit per UI)."""
        return cls(1/_scalar('bit_rate', bit_rate), samples_per_ui, window_ui, pre_ui)

    @property
    def dt(self):
        return self.unit_interval/self.samples_per_ui

    @property
    def nyquist(self):
        """Highest grid frequency, samples_per_ui/(2*unit_interval) [Hz]."""
        return self.frequency[-1]

    @property
    def count(self):
        return self.window_ui*self.samples_per_ui

    @property
    def period(self):
        return self.window_ui*self.unit_interval

    @property
    def pre_samples(self):
        return self.pre_ui*self.samples_per_ui

    @property
    def frequency(self):
        return np.arange(self.count//2+1)/self.period

    @property
    def time(self):
        return (np.arange(self.count)-self.pre_samples)*self.dt


def load_network(data):
    """Return the LineNetwork of one saved ``sipi.circuit/1`` network object.

    Accepts the same ``kind`` objects as the circuit document (RLGC,
    Touchstone, lumped, line extraction, transforms, assemblies). Line
    extraction documents are analyzed here, which may mesh and solve fields.
    """
    from .circuit_document import _network_input
    source = _network_input(data)[0]
    if isinstance(source, LineNetwork):
        return source
    result = source.analyze()
    return result if isinstance(result, LineNetwork) else result.network


def network_input(data):
    """Deprecated name of ``load_network``; warns and returns its result.

    Kept for one release: it goes away in the release after next to ship.
    """
    warnings.warn('sipi.eye_engine.network_input is deprecated; use load_network '
                  '(the old name goes away in the release after next to ship)',
                  DeprecationWarning, stacklevel=2)
    return load_network(data)


@dataclass(frozen=True)
class TerminatedTransfer:
    """Observed voltage per volt of source EMF, ``transfer[f]`` (V/V).

    ``drive`` holds the Thevenin EMF weights [V/V] and ``observe`` the terminal
    voltage weights; both and ``terminations`` [ohm] use ``port_names`` order.
    ``condition_number`` comes from the existing terminal solve.

    ``frequency`` [Hz] is the network's frequency grid.

    Example: docs/packages/sipi/eye_engine.md runs terminated_transfer, which returns it.
    """
    frequency: np.ndarray
    transfer: np.ndarray
    drive: np.ndarray
    observe: np.ndarray
    terminations: np.ndarray
    port_names: tuple[str, ...]
    condition_number: np.ndarray


def _weights(network, values, name):
    if not isinstance(values, Mapping) or not values:
        raise ValueError(f'{name} must be a nonempty mapping from port names to weights')
    result = np.zeros(len(network.port_names))
    for port, value in values.items():
        if not isinstance(port, str) or port not in network.port_names:
            raise ValueError(f'{name} contains an unknown port: {port!r}')
        weight = _real(f'{name}[{port!r}]', value)
        if weight.ndim:
            raise ValueError(f'{name}[{port!r}] must be a real scalar')
        result[network.port_names.index(port)] = weight
    if not np.any(result):
        raise ValueError(f'{name} needs at least one nonzero weight')
    return result


def terminated_transfer(network: LineNetwork, *, drive, observe,
                        terminations=None) -> TerminatedTransfer:
    """Transfer from weighted Thevenin EMFs to a weighted sum of terminal voltages.

    ``network`` must be single-ended: every terminal is terminated by its own
    finite passive impedance (``terminations``, default each port reference),
    which is also the series impedance of that port's source. ``drive`` and
    ``observe`` are real weights keyed by port name; omitted ports weigh zero.
    For a differential pair use drive {p: +1/2, n: -1/2} and observe
    {p: 1, n: -1}; a common observation uses {p: 1/2, n: 1/2}. Next/far-end
    crosstalk is a drive on the aggressor and an observation on the victim.

    The terminal circuit is solved directly at each frequency, so mode
    conversion and terminations that differ from mixed-mode references are
    included; Sdd21 alone is only correct when terminations equal the mode
    references and there is no mode conversion. Existing terminate_network
    condition (1e12) and residual (1e-10) gates apply.

    Returns:
        TerminatedTransfer with ``transfer`` [V/V] on the network's frequencies.

    Raises TypeError when ``network`` is not a LineNetwork and ValueError for a
    mixed-mode network, an unknown port name, a nonfinite or active termination
    or a terminal solve beyond the condition or residual gates.
    """
    if not isinstance(network, LineNetwork):
        raise TypeError('network must be a LineNetwork')
    if network.basis != 'single-ended':
        raise ValueError('terminated_transfer needs single-ended ports; terminate every terminal')
    emf = _weights(network, drive, 'drive')
    weights = _weights(network, observe, 'observe')
    solved = terminate_network(network,
        source_voltages={p: w for p, w in zip(network.port_names, emf) if w},
        terminations=terminations)
    with np.errstate(over='ignore', invalid='ignore'):
        transfer = solved.voltage @ weights
    if not np.all(np.isfinite(transfer)):
        raise ValueError('nonfinite terminated transfer')
    return TerminatedTransfer(_readonly(network.frequency), _readonly(transfer, complex),
        _readonly(emf), _readonly(weights), _readonly(solved.terminations, complex),
        network.port_names, _readonly(solved.condition_number))


@dataclass(frozen=True)
class NetworkDiagnostics:
    """Per-frequency largest singular value of S and max |S - S^T|.

    For power waves with positive real references, a passive network has
    sigma_max <= 1 and a reciprocal one has S = S^T. These are reports only.

    ``frequency`` is in Hz; ``sigma_max`` and ``reciprocity_error`` (max |S - S^T|)
    are dimensionless. ``warnings`` names the frequency of the largest sigma_max when
    the network is not passive; ``passive(tolerance)`` raises ValueError for a
    negative tolerance.

    Example: docs/packages/sipi/eye_engine.md runs network_diagnostics, which returns it.
    """
    frequency: np.ndarray
    sigma_max: np.ndarray
    reciprocity_error: np.ndarray

    @property
    def passivity_max_sigma(self):
        return float(np.max(self.sigma_max))

    @property
    def reciprocity_max(self):
        return float(np.max(self.reciprocity_error))

    def passive(self, tolerance=PASSIVITY_WARNING):
        """True when every sigma_max <= 1 + tolerance."""
        return bool(self.passivity_max_sigma <= 1+_scalar('tolerance', tolerance, zero=True))

    @property
    def warnings(self):
        if self.passive():
            return ()
        k = int(np.argmax(self.sigma_max))
        return (f'sigma_max(S) {self.sigma_max[k]:.12g} exceeds 1 at {self.frequency[k]:.6g} Hz: '
                'the sampled network is not passive; nothing is repaired.',)


def network_diagnostics(network: LineNetwork) -> NetworkDiagnostics:
    """Report passivity (sigma_max) and reciprocity of sampled S; no repair.

    ``network`` is a single-ended LineNetwork.

    Returns:
        NetworkDiagnostics per frequency [Hz].

    Raises TypeError when ``network`` is not a LineNetwork.
    """
    if not isinstance(network, LineNetwork):
        raise TypeError('network must be a LineNetwork')
    sigma = np.linalg.svd(network.s, compute_uv=False)[:, 0]
    error = np.max(np.abs(network.s-network.s.swapaxes(-1, -2)), axis=(1, 2))
    return NetworkDiagnostics(network.frequency, _readonly(sigma), _readonly(error))


@dataclass(frozen=True)
class GaussianLimit:
    """Gaussian band limit spectrum with time standard deviation ``sigma`` [s]
    and pure ``delay`` [s]; unit DC gain.

    ``frequency`` [Hz] is where ``spectrum`` (dimensionless) is sampled.

    Example: docs/packages/sipi/eye_engine.md runs gaussian_limit, which returns it.
    """
    frequency: np.ndarray
    spectrum: np.ndarray
    sigma: float
    delay: float


def gaussian_limit(frequency, t20_80, *, delay=None) -> GaussianLimit:
    """Gaussian filter with 20-80 % step rise ``t20_80`` [s].

    sigma = t20_80/(2*Phi^-1(0.8)) = t20_80/1.6832. The default delay of
    5*sigma leaves Phi(-5) = 2.9e-7 of the impulse before t = 0, so the filter
    is effectively causal; it is not exactly causal at any finite delay.

    ``frequency`` [Hz] is where the filter is evaluated, for example
    ``grid.frequency``; ``delay`` [s] defaults to 5*sigma.

    Returns:
        GaussianLimit whose ``spectrum`` multiplies a transfer.

    Raises ValueError for a nonpositive ``t20_80`` or a negative ``delay``.
    """
    f = _real('frequency', frequency)
    if f.ndim != 1 or np.any(f < 0):
        raise ValueError('frequency must be a 1D array of nonnegative Hz')
    rise = _scalar('t20_80', t20_80)
    sigma = rise/(2*_Z80)
    shift = 5*sigma if delay is None else _scalar('delay', delay, zero=True)
    spectrum = np.exp(-.5*(2*np.pi*f*sigma)**2-2j*np.pi*f*shift)
    return GaussianLimit(_readonly(f), _readonly(spectrum, complex), sigma, shift)


@dataclass(frozen=True)
class ResampledTransfer:
    """Transfer on ``grid.frequency``, fitted linear-phase delay [s], highest
    data frequency ``data_band`` [Hz], grid ``nyquist`` [Hz], the DC value and
    ``dc_method`` ('given' or 'extrapolate'), and plain-language notes.

    ``transfer`` is dimensionless (V/V); ``fitted_delay`` [s] is the removed linear
    phase; ``dc_value`` is the DC transfer used (V/V).

    Example: docs/packages/sipi/eye_engine.md runs resample_transfer, which returns it.
    """
    frequency: np.ndarray
    transfer: np.ndarray
    fitted_delay: float
    data_band: float
    nyquist: float
    dc_value: float
    dc_method: str
    notes: tuple[str, ...]


def _even_dc(fa, fb, xa, xb):
    """DC of Re H = a + b f^2 through (fa, xa) and (fb, xb)."""
    return float((fb*fb*xa-fa*fa*xb)/(fb*fb-fa*fa))


def extrapolated_band_message(first_frequency, unit_interval):
    """The note for data starting at ``first_frequency`` [Hz] above
    ``EXTRAPOLATED_BAND_WARNING`` of the symbol rate, else None."""
    f0 = float(first_frequency)
    if f0*unit_interval <= EXTRAPOLATED_BAND_WARNING:
        return None
    return (f'data start at {f0:.6g} Hz ({f0*unit_interval:.3g} of the symbol rate): '
            f'[0, {f0:.6g}] Hz is extrapolated, not measured; bandpass data cannot '
            'represent a baseband channel')


def resample_transfer(frequency, transfer, grid: TimeGrid, *, dc,
                      band_taper=0.1) -> ResampledTransfer:
    """Move sampled H(f) onto a time grid's FFT frequencies.

    1. Fit a linear phase -2*pi*f*delay to the unwrapped phase of samples whose
       magnitude exceeds 1e-6 of the maximum, and remove it. Unwrapping needs
       less than half a turn of residual phase between neighbouring samples.
    2. DC: ``dc='given'`` requires a 0 Hz sample and uses its real part (a
       nonzero imaginary part is dropped with a note). ``dc='extrapolate'``
       requires no 0 Hz sample. A real impulse has an even real part, so the
       real part of the first two delay-removed samples is fitted by
       a + b f^2 and DC is a = (f1^2 x0 - f0^2 x1)/(f1^2 - f0^2); the value
       is noted. A note says when samples 2-3 give a DC more than
       ``DC_SPREAD_NOTE`` away (the data start too high for the reflection
       ripple), and a DC beyond max(1, max |H|) in magnitude is clipped
       with a note.
    3. Interpolate real and imaginary parts linearly, multiply by a raised
       cosine over the top ``band_taper`` fraction of the data band (0 disables
       it), set zero above the data band, and re-apply the delay.

    The data band cannot be extended; out-of-band energy is not invented.
    A note also says when the grid period is shorter than 1/(data spacing),
    where slowly decaying tails can wrap around the window, and when
    extrapolated data start above ``EXTRAPOLATED_BAND_WARNING`` of the symbol
    rate (bandpass data cannot represent a baseband channel).

    ``frequency`` [Hz] and ``transfer`` (V/V, complex) are the sampled data, for
    example ``TerminatedTransfer.frequency`` and ``.transfer``.

    Returns:
        ResampledTransfer on ``grid.frequency``.

    Raises TypeError when ``grid`` is not a TimeGrid and ValueError for
    nonincreasing or nonfinite data, a ``dc`` that disagrees with a 0 Hz
    sample, an unknown ``dc`` or a ``band_taper`` outside [0, 1).
    """
    f = _real('frequency', frequency)
    if f.ndim != 1 or len(f) < 2 or np.any(f < 0) or np.any(np.diff(f) <= 0):
        raise ValueError('frequency must be an increasing 1D array of >= 2 nonnegative Hz')
    h = np.asarray(transfer)
    if (h.shape != f.shape or h.dtype.kind not in 'iufc' or not np.all(np.isfinite(h))):
        raise ValueError('transfer must be finite numbers, one per frequency')
    h = h.astype(complex)
    if not isinstance(grid, TimeGrid):
        raise TypeError('grid must be a TimeGrid')
    if dc not in ('given', 'extrapolate'):
        raise ValueError("dc must be 'given' or 'extrapolate'")
    taper = float(_scalar('band_taper', band_taper, zero=True))
    if taper >= 1:
        raise ValueError('band_taper must be in [0, 1)')
    notes = []
    omega = 2*np.pi*f
    magnitude = np.abs(h)
    if not np.any(magnitude):
        raise ValueError('transfer is identically zero')
    keep = magnitude > 1e-6*magnitude.max()
    if np.count_nonzero(keep) >= 2:
        delay = -np.polyfit(omega[keep], np.unwrap(np.angle(h[keep])), 1)[0]
    else:
        delay = 0.
    removed = h*np.exp(1j*omega*delay)
    if dc == 'given':
        if f[0] != 0:
            raise ValueError("dc='given' needs a 0 Hz sample")
        value = removed[0]
        if abs(value.imag) > 1e-9*max(abs(value), np.finfo(float).tiny):
            notes.append(f'DC sample is not real (imag {value.imag:.3g}); imaginary part dropped')
        dc_value = float(value.real)
        fx, rx = f, removed.copy()
        rx[0] = dc_value
    else:
        if f[0] == 0:
            raise ValueError("dc='extrapolate' needs data without a 0 Hz sample; use dc='given'")
        x = removed.real
        dc_value = _even_dc(f[0], f[1], x[0], x[1])
        notes.append(f'DC extrapolated to {dc_value:.6g} from the first samples at '
                     f'{f[0]:.6g} and {f[1]:.6g} Hz')
        if len(f) > 2:
            spread = abs(dc_value-_even_dc(f[1], f[2], x[1], x[2]))
            if spread > DC_SPREAD_NOTE:
                notes.append(f'DC extrapolation is unreliable: samples 1-2 and 2-3 give DC values '
                             f'{spread:.3g} apart (the data start too high to resolve the response near DC); '
                             'provide a 0 Hz sample')
        bound = max(1., float(np.max(np.abs(h))))
        if abs(dc_value) > bound:
            clipped = float(np.copysign(bound, dc_value))
            notes.append(f'extrapolated DC {dc_value:.6g} exceeds {bound:.6g} in magnitude; '
                         f'clipped to {clipped:.6g}')
            dc_value = clipped
        if extrapolated_band_message(f[0], grid.unit_interval):
            notes.append(extrapolated_band_message(f[0], grid.unit_interval))
        fx, rx = np.concatenate(([0.], f)), np.concatenate(([dc_value], removed))
    target = grid.frequency
    out = (np.interp(target, fx, rx.real, right=0)
           + 1j*np.interp(target, fx, rx.imag, right=0))
    top = fx[-1]
    if taper:
        start = top*(1-taper)
        x = np.clip((target-start)/(top-start), 0, 1)
        out *= .5*(1+np.cos(np.pi*x))
    out[target > top] = 0
    out *= np.exp(-2j*np.pi*target*delay)
    if target[-1] > top:
        notes.append(f'grid Nyquist {target[-1]:.6g} Hz exceeds the data band {top:.6g} Hz; '
                     'transfer is zero above the data band')
    elif target[-1] < top:
        notes.append(f'data above grid Nyquist {target[-1]:.6g} Hz is not used')
    spacing = float(np.max(np.diff(f)))
    if delay > 0 and spacing > 1/(8*delay):
        notes.append(f'data spacing {spacing:.6g} Hz gives fewer than 4 samples per reflection '
                     f'ripple period 1/(2 delay) = {1/(2*delay):.6g} Hz; interpolation can raise '
                     'precursor and window-tail energy; use finer data')
    spacing = float(np.min(np.diff(f)))
    if grid.period < 1/spacing*(1-1e-12):
        notes.append(f'window {grid.period:.6g} s is shorter than 1/(data spacing) '
                     f'{1/spacing:.6g} s; slowly decaying tails may wrap around')
    if not np.all(np.isfinite(out)):
        raise ValueError('nonfinite resampled transfer')
    return ResampledTransfer(_readonly(target), _readonly(out, complex), float(delay),
                             float(top), float(target[-1]), dc_value, dc, tuple(notes))


@dataclass(frozen=True)
class TimeResponse:
    """Real samples on ``grid.time``; the first ``pre_samples`` are at t < 0.

    ``kind`` is 'impulse' (dimensionless discrete weights per sample, which
    sum to the DC transfer) or 'pulse' (V per V of a one-UI rectangular EMF).

    ``values`` are on ``time`` [s]: dimensionless weights for an impulse, V/V
    for a pulse.

    Example: docs/packages/sipi/eye_engine.md runs pulse_response, which returns it.
    """
    grid: TimeGrid
    time: np.ndarray
    values: np.ndarray
    kind: str

    @property
    def pre_samples(self):
        return self.grid.pre_samples


def _spectrum(grid, spectrum):
    if not isinstance(grid, TimeGrid):
        raise TypeError('grid must be a TimeGrid')
    s = np.asarray(spectrum)
    if s.shape != (grid.count//2+1,) or s.dtype.kind not in 'iufc' or not np.all(np.isfinite(s)):
        raise ValueError('spectrum must be finite with one value per grid frequency')
    return s.astype(complex)


def _time(grid, spectrum, kind):
    with np.errstate(over='ignore', invalid='ignore'):
        values = np.roll(np.fft.irfft(spectrum, n=grid.count), grid.pre_samples)
        if kind == 'pulse':
            values = values/grid.dt
    if not np.all(np.isfinite(values)):
        raise ValueError('nonfinite time response')
    return TimeResponse(grid, _readonly(grid.time), _readonly(values), kind)


def impulse_response(grid: TimeGrid, spectrum) -> TimeResponse:
    """Discrete circular impulse weights of ``spectrum`` on ``grid.frequency``.

    For an even count the Nyquist bin's imaginary part is discarded by the
    real inverse transform; band limit the spectrum so that bin is negligible.

    Returns:
        TimeResponse of kind 'impulse' (dimensionless weights) on ``grid.time`` [s].

    Raises TypeError when ``grid`` is not a TimeGrid and ValueError when
    ``spectrum`` is not a finite array of ``len(grid.frequency)`` values.
    """
    return _time(grid, _spectrum(grid, spectrum), 'impulse')


def pulse_response(grid: TimeGrid, spectrum) -> TimeResponse:
    """Samples of the continuous response to a one-UI rectangular EMF.

    The rectangle's spectrum T*sinc(f*T)*exp(-j*pi*f*T) multiplies ``spectrum``
    analytically, so samples are exact when the product is band limited below
    the grid Nyquist frequency and the response fits in one window.

    Returns:
        TimeResponse of kind 'pulse' (V per V of EMF) on ``grid.time`` [s].

    Raises TypeError when ``grid`` is not a TimeGrid and ValueError when
    ``spectrum`` is not a finite array of ``len(grid.frequency)`` values.
    """
    s = _spectrum(grid, spectrum)
    f, ui = grid.frequency, grid.unit_interval
    return _time(grid, s*ui*np.sinc(f*ui)*np.exp(-1j*np.pi*f*ui), 'pulse')


@dataclass(frozen=True)
class CausalityReport:
    """Early-arrival and window-tail fractions of a time response, and warnings.

    precursor_energy_fraction = sum(h^2, t<0)/sum(h^2);
    precursor_area_fraction = |sum(h, t<0)|/|sum(h)|;
    window_tail_energy_fraction = energy in the last 1/16 of the window.

    All fractions are dimensionless.

    Example: docs/packages/sipi/eye_engine.md runs causality_report, which returns it.
    """
    precursor_energy_fraction: float
    precursor_area_fraction: float
    window_tail_energy_fraction: float
    warnings: tuple[str, ...]


def causality_report(response: TimeResponse) -> CausalityReport:
    """Report energy before t = 0 and at the window end; nothing is repaired.

    A precursor area fraction above PRECURSOR_AREA_WARNING warns of a
    noncausal model: for example a frequency-independent loss tangent with a
    constant capacitance, or sqrt(f) resistance without its matching internal
    inductance. Delay-free data, a too-short ``pre_ui`` or aliasing can also
    produce it. A tail above WINDOW_TAIL_WARNING warns of wraparound.

    ``response`` is an impulse or pulse TimeResponse.

    Returns:
        CausalityReport with the fractions and warnings.

    Raises TypeError when ``response`` is not a TimeResponse.
    """
    if not isinstance(response, TimeResponse):
        raise TypeError('response must be a TimeResponse')
    h, pre = response.values, response.pre_samples
    energy = float(np.sum(h**2))
    area = float(abs(np.sum(h)))
    if energy == 0 or area == 0:
        raise ValueError('response has zero energy or zero area')
    pre_energy = float(np.sum(h[:pre]**2))/energy
    pre_area = float(abs(np.sum(h[:pre])))/area
    tail = float(np.sum(h[-max(1, len(h)//16):]**2))/energy
    warnings = []
    if pre_area > PRECURSOR_AREA_WARNING:
        warnings.append(f'precursor area fraction {pre_area:.3g} exceeds {PRECURSOR_AREA_WARNING:g}: '
                        'response arrives before t = 0. Check for a noncausal model such as a '
                        'constant loss tangent or sqrt(f) resistance without matching '
                        'dispersion, a tail wrapped by a short window_ui, data without '
                        'delay, or a short pre_ui.')
    if tail > WINDOW_TAIL_WARNING:
        warnings.append(f'window tail energy fraction {tail:.3g} exceeds {WINDOW_TAIL_WARNING:g}: '
                        'the response may wrap around; lengthen window_ui.')
    return CausalityReport(pre_energy, pre_area, tail, tuple(warnings))


@dataclass(frozen=True)
class ModeConversion:
    """Mode conversion of a single-ended 4-port pair at the mixed-mode
    references: ``scd21`` (differential in, common out) and ``sdc21``.

    ``frequency`` is in Hz; ``scd21`` and ``sdc21`` are dimensionless complex S.

    Example: docs/packages/sipi/eye_engine.md runs mode_conversion, which returns it.
    """
    frequency: np.ndarray
    scd21: np.ndarray
    sdc21: np.ndarray

    @property
    def max_abs_scd21(self):
        return float(np.max(np.abs(self.scd21)))

    @property
    def max_abs_sdc21(self):
        return float(np.max(np.abs(self.sdc21)))


def mode_conversion(network: LineNetwork) -> ModeConversion:
    """Report Scd21 and Sdc21 from ``LineNetwork.mixed_mode`` ordering.

    Requires four equal-reference single-ended ports near+, near-, far+, far-.
    These are referenced to 2*Zref/Zref/2 modes; terminated_transfer gives the
    actual terminated conversion for other terminations.

    ``network`` is a single-ended four-port LineNetwork.

    Returns:
        ModeConversion per frequency [Hz].

    Raises TypeError when ``network`` is not a LineNetwork; LineNetwork.mixed_mode
    raises ValueError when it is not a four-port pair.
    """
    if not isinstance(network, LineNetwork):
        raise TypeError('network must be a LineNetwork')
    mixed = network.mixed_mode().s      # d_near, d_far, c_near, c_far
    return ModeConversion(network.frequency, _readonly(mixed[:, 3, 0], complex),
                          _readonly(mixed[:, 1, 2], complex))
