# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Experimental COM estimate for one NRZ channel (IEEE 802.3 Clause 93, Annex 93A style).

A channel operating margin *estimate* for a single differential thru with no
crosstalk and no package model, using the 100GBASE-KR4 parameter table by
default. It is called an estimate because it is checked against one reference
implementation on a few channels, not against the standard's text; see
docs/packages/sipi/com_estimate.md for what was compared and the tolerances.

Chain: SDD21 is resampled onto a periodic time grid, multiplied by the
receiver filter H_r (4th-order Butterworth at f_r) and the Annex 93A CTLE,
and turned into a pulse response for amplitude A_v: the sampled impulse
response summed over M consecutive samples (a one-UI box on the sample grid,
as sample-based COM tools do; ``eye_engine.pulse_response`` instead uses the
continuous rectangle, half a sample later). For each CTLE DC gain and
each transmitter FFE (c(-1), c(0), c(1)) with c(0) = 1 - |c(-1)| - |c(1)| >=
c(0)_min, the sampling point t_s follows the modified Mueller-Muller rule
h(t_s - T) = h(t_s + T) - b(1) h(t_s); a DFE removes b(n) = clip(h(n)/h(0),
+-b_max(n)) of the first N_b post-cursors. The figure of merit

    FOM = 10 log10(A_s^2/(sigma_TX^2 + sigma_ISI^2 + sigma_J^2 + sigma_N^2))

picks the equalizer, with A_s = h(t_s), sigma_TX = A_s 10^(-SNR_TX/20),
sigma_J^2 = (sigma_RJ^2 + A_DD^2) sum h'(n)^2 (h' in V/UI) and
sigma_N^2 = eta_0 int_0^Nyquist |H_r H_CTLE|^2 df. COM = 20 log10(A_s/A_ni)
is then computed once for that equalizer: A_ni is the interference level whose
lower-tail probability is DER_0 for the residual ISI and dual-Dirac jitter
(+-A_DD h'(n) per cursor, each a two-point term, binned to ``voltage_step``)
plus Gaussian noise of variance sigma_TX^2 + sigma_N^2 + sigma_RJ^2 sum h'(n)^2.

The API is experimental and not exported from the ``sipi`` namespace.
"""
from __future__ import annotations

from dataclasses import dataclass
from numbers import Integral, Real

import numpy as np
from scipy.optimize import brentq
from scipy.special import ndtr

from .eye_diagram import EyeCancelled, _clock, _isi_pmf, ctle_spectrum, tx_ffe
from .eye_engine import TimeGrid, TimeResponse, impulse_response, resample_transfer
from .network import _real, _scalar

__all__ = ['ComParameters', 'ComEstimate', 'TxFfe', 'Package', 'com_estimate', 'rx_filter_spectrum',
           'package_gamma', 'package_transfer', 's_to_abcd', 'abcd_to_s',
           'tx_ffe_grid', 'rx_noise_sigma', 'dfe_weights', 'interference_pmf', 'interference_amplitude',
           'EyeCancelled', 'MAX_COM_CANDIDATES']

MAX_COM_CANDIDATES = 100_000


def _grid_values(start, stop, step):
    """start, start+step, ..., stop with values rounded to 12 decimals (no float drift)."""
    count = int(round((stop-start)/step))
    return tuple(float(np.round(start+i*step, 12)) for i in range(count+1))


def _pair(name, value, *, zero=True):
    values = _real(name, value).ravel()
    if values.shape not in ((1,), (2,)) or np.any(values < 0) or (not zero and np.any(values == 0)):
        raise ValueError(f'{name} must be one or two (TX, RX) {"nonnegative" if zero else "positive"} values')
    return tuple(float(v) for v in np.broadcast_to(values, (2,)))


@dataclass(frozen=True)
class Package:
    """Annex 93A transmitter and receiver package; defaults are the Clause 93 table.

    From each die outward: termination ``r_d`` [ohm] per single-ended pad, a
    shunt die capacitance ``c_d`` [F] per pad, a package line of length
    ``length_mm`` [mm] and differential characteristic impedance ``z_c``
    [ohm], and a shunt ball capacitance ``c_p`` [F] per pad. ``c_d``,
    ``c_p``, ``r_d`` and ``length_mm`` are (TX, RX) pairs or one value for
    both. The line propagates with gamma(f) [1/mm] of ``package_gamma``
    (``gamma0`` [1/mm], ``a1`` [1/(mm sqrt(GHz))], ``a2`` [1/(mm GHz)],
    ``tau`` [ns/mm], the table units). ``r_0`` [ohm] is the single-ended
    reference: the differential network reference is 2 r_0.
    """
    c_d: tuple = (2.5e-13, 2.5e-13)
    c_p: tuple = (1.8e-13, 1.8e-13)
    r_d: tuple = (55., 55.)
    length_mm: tuple = (12., 12.)
    z_c: float = 78.2
    r_0: float = 50.
    gamma0: float = 0.
    a1: float = 1.734e-3
    a2: float = 1.455e-4
    tau: float = 6.141e-3

    def __post_init__(self):
        object.__setattr__(self, 'c_d', _pair('c_d', self.c_d))
        object.__setattr__(self, 'c_p', _pair('c_p', self.c_p))
        object.__setattr__(self, 'r_d', _pair('r_d', self.r_d, zero=False))
        object.__setattr__(self, 'length_mm', _pair('length_mm', self.length_mm))
        object.__setattr__(self, 'z_c', float(_scalar('z_c', self.z_c)))
        object.__setattr__(self, 'r_0', float(_scalar('r_0', self.r_0)))
        for name in ('gamma0', 'a1', 'a2', 'tau'):
            object.__setattr__(self, name, float(_scalar(name, getattr(self, name), zero=True)))


def package_gamma(frequency, gamma0, a1, a2, tau):
    """Package line propagation gamma(f) [1/mm], f in Hz (table units, f_GHz = f/1e9):

    gamma0 + a1 (1 + j) sqrt(f_GHz) + a2 f_GHz (1 - j (2/pi) ln f_GHz) + j 2 pi f_GHz tau.
    The real part is gamma0 + a1 sqrt(f_GHz) + a2 f_GHz; the a2 f ln f term is 0 at 0 Hz.
    """
    f = _real('frequency', frequency)/1e9
    if np.any(f < 0):
        raise ValueError('frequency must be nonnegative')
    with np.errstate(divide='ignore', invalid='ignore'):
        log_term = np.where(f > 0, f*np.log(np.where(f > 0, f, 1.)), 0.)
    return (gamma0+a1*(1+1j)*np.sqrt(f)+a2*(f-1j*(2/np.pi)*log_term)+1j*2*np.pi*f*tau)


def s_to_abcd(s, z0):
    """ABCD matrices (..., 2, 2) of two-port S (..., 2, 2) with real reference ``z0`` [ohm]."""
    s = np.asarray(s, dtype=complex)
    s11, s12, s21, s22 = s[..., 0, 0], s[..., 0, 1], s[..., 1, 0], s[..., 1, 1]
    d = 2*s21
    out = np.empty(s.shape, dtype=complex)
    out[..., 0, 0] = ((1+s11)*(1-s22)+s12*s21)/d
    out[..., 0, 1] = z0*((1+s11)*(1+s22)-s12*s21)/d
    out[..., 1, 0] = ((1-s11)*(1-s22)-s12*s21)/(d*z0)
    out[..., 1, 1] = ((1-s11)*(1+s22)+s12*s21)/d
    return out


def abcd_to_s(abcd, z0):
    """Two-port S (..., 2, 2) with real reference ``z0`` [ohm] of ABCD matrices (..., 2, 2)."""
    m = np.asarray(abcd, dtype=complex)
    a, b, c, d = m[..., 0, 0], m[..., 0, 1], m[..., 1, 0], m[..., 1, 1]
    den = a+b/z0+c*z0+d
    out = np.empty(m.shape, dtype=complex)
    out[..., 0, 0] = (a+b/z0-c*z0-d)/den
    out[..., 0, 1] = 2*(a*d-b*c)/den
    out[..., 1, 0] = 2/den
    out[..., 1, 1] = (-a+b/z0-c*z0+d)/den
    return out


def _shunt(frequency, capacitance):
    """ABCD of a differential shunt of ``capacitance`` per pad (C/2 across the pair)."""
    out = np.zeros((len(frequency), 2, 2), dtype=complex)
    out[:, 0, 0] = out[:, 1, 1] = 1
    out[:, 1, 0] = 1j*2*np.pi*frequency*capacitance/2
    return out


def _line(frequency, package, length_mm):
    gl = package_gamma(frequency, package.gamma0, package.a1, package.a2, package.tau)*length_mm
    out = np.empty((len(frequency), 2, 2), dtype=complex)
    out[:, 0, 0] = out[:, 1, 1] = np.cosh(gl)
    out[:, 0, 1] = package.z_c*np.sinh(gl)
    out[:, 1, 0] = np.sinh(gl)/package.z_c
    return out


def package_transfer(frequency, s, package: Package):
    """Die-to-die voltage transfer of a differential channel with packages and die terminations.

    ``s`` is the channel's differential two-port S, shape (F, 2, 2) as
    [[SDD11, SDD12], [SDD21, SDD22]], with reference 2 r_0. The TX package
    (c_d, line, c_p) precedes and the mirrored RX package follows it; elements
    of zero value are left out, so a package of zeros leaves ``s`` unchanged.
    The die terminations give Gamma_i = (r_d,i - r_0)/(r_d,i + r_0) and

        H = S21 (1 - G1)(1 + G2) / ((1 - S11 G1)(1 - S22 G2) - S12 S21 G1 G2),

    twice the load voltage per source EMF; with r_d = r_0 it is S21.
    """
    f = _real('frequency', frequency)
    s = np.asarray(s)
    if f.ndim != 1 or s.shape != (len(f), 2, 2) or s.dtype.kind not in 'iufc' or not np.all(np.isfinite(s)):
        raise ValueError('s must be finite with shape (len(frequency), 2, 2)')
    if not isinstance(package, Package):
        raise TypeError('package must be a Package')
    z0 = 2*package.r_0
    tx = [m for m, keep in ((_shunt(f, package.c_d[0]), package.c_d[0]),
                            (_line(f, package, package.length_mm[0]), package.length_mm[0]),
                            (_shunt(f, package.c_p[0]), package.c_p[0])) if keep]
    rx = [m for m, keep in ((_shunt(f, package.c_p[1]), package.c_p[1]),
                            (_line(f, package, package.length_mm[1]), package.length_mm[1]),
                            (_shunt(f, package.c_d[1]), package.c_d[1])) if keep]
    total = s.astype(complex)
    if tx or rx:
        chain = s_to_abcd(total, z0)
        for m in reversed(tx):
            chain = m @ chain
        for m in rx:
            chain = chain @ m
        total = abcd_to_s(chain, z0)
    g1, g2 = ((r-package.r_0)/(r+package.r_0) for r in package.r_d)
    s11, s12, s21, s22 = total[:, 0, 0], total[:, 0, 1], total[:, 1, 0], total[:, 1, 1]
    if g1 == 0 and g2 == 0:
        return s21.copy()
    return s21*(1-g1)*(1+g2)/((1-s11*g1)*(1-s22*g2)-s12*s21*g1*g2)


@dataclass(frozen=True)
class ComParameters:
    """COM inputs; the defaults are the Clause 93 (100GBASE-KR4) table.

    Units are SI except where named: ``eta0`` is V^2/Hz (the table's
    5.2e-8 V^2/GHz is 5.2e-17 V^2/Hz), ``sigma_rj`` and ``a_dd`` are UI,
    ``snr_tx_db`` and ``ctle_dc_gains_db`` are dB. ``ctle_fz``/``ctle_fp1``/
    ``ctle_fp2`` default to f_b/4, f_b/4 and f_b. ``dfe_bmax`` has one limit
    per DFE tap (N_b = its length). ``window_ui``/``pre_ui`` set the periodic
    time grid, ``voltage_step`` [V] the bin of the ISI and jitter PMF and
    ``band_taper`` the raised-cosine taper of ``resample_transfer`` (0: the
    transfer stops at the last data frequency). ``package`` (a ``Package``)
    adds Annex 93A packages and die terminations; it needs the channel's full
    differential two-port S. None (the default) uses SDD21 alone.
    """
    bit_rate: float = 25.78125e9
    samples_per_ui: int = 32
    der0: float = 1e-5
    amplitude: float = 0.4
    snr_tx_db: float = 27.
    eta0: float = 5.2e-17
    sigma_rj: float = 0.01
    a_dd: float = 0.05
    rx_filter_ratio: float = 0.75
    ctle_dc_gains_db: tuple = _grid_values(-12., 0., 1.)
    ctle_fz: float | None = None
    ctle_fp1: float | None = None
    ctle_fp2: float | None = None
    tx_pre_values: tuple = _grid_values(-0.18, 0., 0.02)
    tx_post_values: tuple = _grid_values(-0.38, 0., 0.02)
    tx_main_min: float = 0.62
    dfe_bmax: tuple = (1.,)*14
    window_ui: int = 4096
    pre_ui: int = 64
    voltage_step: float = 1e-5
    band_taper: float = 0.
    package: Package | None = None

    def __post_init__(self):
        for name in ('bit_rate', 'amplitude', 'eta0', 'rx_filter_ratio', 'voltage_step'):
            zero = name == 'eta0'
            object.__setattr__(self, name, float(_scalar(name, getattr(self, name), zero=zero)))
        for name in ('sigma_rj', 'a_dd'):
            object.__setattr__(self, name, float(_scalar(name, getattr(self, name), zero=True)))
        der0 = _scalar('der0', self.der0)
        if not der0 < .5:
            raise ValueError('der0 must be in (0, 0.5)')
        object.__setattr__(self, 'der0', float(der0))
        snr = self.snr_tx_db
        if isinstance(snr, bool) or not isinstance(snr, Real) or not np.isfinite(snr):
            raise ValueError('snr_tx_db must be a finite number')
        object.__setattr__(self, 'snr_tx_db', float(snr))
        for name in ('samples_per_ui', 'window_ui', 'pre_ui'):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, Integral) or value < 0:
                raise ValueError(f'{name} must be a nonnegative integer')
        if self.samples_per_ui < 4:
            raise ValueError('samples_per_ui must be at least 4')
        if self.window_ui < len(self.dfe_bmax)+8 or self.pre_ui >= self.window_ui:
            raise ValueError('window_ui must exceed the DFE span and pre_ui')
        for name in ('ctle_dc_gains_db', 'tx_pre_values', 'tx_post_values', 'dfe_bmax'):
            values = _real(name, getattr(self, name))
            if values.ndim != 1 or (not len(values) and name != 'dfe_bmax'):
                raise ValueError(f'{name} must be a nonempty 1D sequence')
            object.__setattr__(self, name, tuple(float(v) for v in values))
        if any(v < 0 for v in self.dfe_bmax):
            raise ValueError('dfe_bmax must be nonnegative')
        if any(v > 0 for v in self.tx_pre_values+self.tx_post_values):
            raise ValueError('tx_pre_values and tx_post_values must be <= 0')
        main = _scalar('tx_main_min', self.tx_main_min)
        if main > 1:
            raise ValueError('tx_main_min must be in (0, 1]')
        object.__setattr__(self, 'tx_main_min', float(main))
        for name, default in (('ctle_fz', self.bit_rate/4), ('ctle_fp1', self.bit_rate/4),
                              ('ctle_fp2', self.bit_rate)):
            value = getattr(self, name)
            object.__setattr__(self, name, float(default if value is None else _scalar(name, value)))
        taper = float(_scalar('band_taper', self.band_taper, zero=True))
        if taper >= 1:
            raise ValueError('band_taper must be in [0, 1)')
        object.__setattr__(self, 'band_taper', taper)
        if self.package is not None and not isinstance(self.package, Package):
            raise TypeError('package must be a Package or None')

    @property
    def unit_interval(self):
        return 1/self.bit_rate

    @property
    def rx_filter_frequency(self):
        """f_r = rx_filter_ratio * f_b [Hz]."""
        return self.rx_filter_ratio*self.bit_rate


@dataclass(frozen=True)
class TxFfe:
    """Transmitter FFE taps c(-1), c(0), c(1)."""
    pre: float
    main: float
    post: float


@dataclass(frozen=True)
class ComEstimate:
    """COM estimate of the FOM-best equalizer.

    ``com_db`` = 20 log10(signal/interference); ``fom_db`` the figure of
    merit; ``signal`` A_s and ``interference`` A_ni [V]; ``sigma_*`` [V]
    (``sigma_jitter_rj``/``sigma_jitter_dd`` are sigma_RJ and A_DD times
    sqrt(sum h'^2)); ``sample_offset_ui`` is t_s minus the pulse peak time;
    ``pulse`` the equalized pulse response (CTLE and FFE, before DFE) for
    amplitude A_v; ``evaluated`` the number of equalizer settings searched.
    """
    com_db: float
    fom_db: float
    signal: float
    interference: float
    tx_ffe: TxFfe
    ctle_dc_gain_db: float
    dfe_weights: np.ndarray
    sample_offset_ui: float
    sigma_tx: float
    sigma_isi: float
    sigma_n: float
    sigma_jitter_rj: float
    sigma_jitter_dd: float
    evaluated: int
    pulse: TimeResponse
    sample_index: int
    notes: tuple[str, ...]


def rx_filter_spectrum(frequency, f_r):
    """Fourth-order Butterworth low pass at ``f_r`` [Hz] (receiver filter H_r).

    H_r = 1/(1 - (2+sqrt2) x^2 + x^4 + j sqrt(4+2 sqrt2)(x - x^3)), x = f/f_r,
    so |H_r(f_r)|^2 = 1/2 and |H_r|^2 = 1/(1 + x^8).
    """
    x = _real('frequency', frequency)/_scalar('f_r', f_r)
    a2 = 2+np.sqrt(2)
    a1 = np.sqrt(4+2*np.sqrt(2))
    return 1/(1-a2*x**2+x**4+1j*a1*(x-x**3))


def tx_ffe_grid(parameters: ComParameters):
    """All (c(-1), c(0), c(1)) with c(0) = 1 - |c(-1)| - |c(1)| >= c(0)_min, as an (n, 3) array."""
    out = [(pre, 1-abs(pre)-abs(post), post)
           for pre in parameters.tx_pre_values for post in parameters.tx_post_values
           if 1-abs(pre)-abs(post) >= parameters.tx_main_min-1e-12]
    return np.array(out, dtype=float).reshape(-1, 3)


def rx_noise_sigma(frequency, transfer, eta0):
    """sqrt(eta0 * trapezoid integral of |transfer|^2 over ``frequency``) [V]; eta0 in V^2/Hz."""
    f = _real('frequency', frequency)
    h = np.asarray(transfer)
    if f.ndim != 1 or h.shape != f.shape or len(f) < 2 or np.any(np.diff(f) <= 0):
        raise ValueError('frequency must be increasing and match transfer')
    return float(np.sqrt(_scalar('eta0', eta0, zero=True)*np.trapezoid(np.abs(h)**2, f)))


def dfe_weights(cursors, main, bmax):
    """DFE taps b(n) = clip(cursors[n-1]/main, -bmax[n-1], bmax[n-1]), n = 1..len(bmax)."""
    c = _real('cursors', cursors)
    limit = _real('bmax', bmax)
    if c.ndim != 1 or limit.ndim != 1 or len(c) < len(limit):
        raise ValueError('cursors must cover every DFE tap')
    return np.clip(c[:len(limit)]/_scalar('main', main), -limit, limit)


def interference_pmf(isi, jitter, voltage_step):
    """Distribution of X = sum of independent two-point terms +-v (probability
    1/2 each) for every v in ``isi`` and ``jitter``, each |v| rounded to a
    multiple of ``voltage_step`` [V]. Returns (levels [V], probabilities) with
    zero-probability levels removed; ``_isi_pmf`` of ``sipi.eye_diagram`` does
    the convolution.
    """
    step = _scalar('voltage_step', voltage_step)
    values = np.concatenate([_real('isi', isi).ravel(), _real('jitter', jitter).ravel()])
    shifts = np.round(np.abs(values)/step).astype(np.int64)
    shifts = shifts[shifts > 0]
    reach = int(shifts.sum())
    pmf = _isi_pmf([np.array([s, -s]) for s in shifts], 2*reach+3)
    level = (np.arange(len(pmf))-len(pmf)//2)*step
    keep = pmf > 0
    return level[keep], pmf[keep]


def interference_amplitude(isi, jitter, sigma, der0, voltage_step):
    """A_ni [V]: the a >= 0 with P(X + G < -a) = der0.

    X is the binned two-point sum of ``interference_pmf``; G is Gaussian with
    standard deviation ``sigma`` [V], so the tail is a finite mixture of normal
    tails solved by bracketing to roundoff. With sigma = 0 the result is the
    smallest binned level whose cumulative probability reaches der0.
    """
    sigma = float(_scalar('sigma', sigma, zero=True))
    der0 = float(_scalar('der0', der0))
    if not der0 < .5:
        raise ValueError('der0 must be in (0, 0.5)')
    level, pmf = interference_pmf(isi, jitter, voltage_step)
    if sigma == 0:
        cdf = np.cumsum(pmf)
        return float(max(0., -level[np.argmax(cdf >= der0*(1-1e-12))]))

    def tail(a):
        return float(np.dot(pmf, ndtr((-a-level)/sigma)))-der0
    high = float(np.max(np.abs(level)))+40*sigma
    return float(brentq(tail, -high, high, xtol=1e-15, rtol=4*np.finfo(float).eps))


def _box_spectrum(grid):
    """Spectrum of the sum of samples_per_ui consecutive impulse samples (k = 0..M-1)."""
    x = np.pi*grid.frequency*grid.dt
    m = grid.samples_per_ui
    with np.errstate(divide='ignore', invalid='ignore'):
        ratio = np.where(x == 0, m, np.sin(m*x)/np.sin(x))
    return ratio*np.exp(-1j*(m-1)*x)


def _sample_point(values, peak, spui, bmax1):
    """t_s by the modified Mueller-Muller rule: of the samples within one UI of
    the peak, the one where d(t) = h(t-T) - (h(t+T) - b(1) h(t)) is closest to
    zero, among those next to a sign change of d (the peak when none)."""
    n = len(values)
    t = np.arange(peak-spui, peak+spui)
    h0 = values[t % n]
    hp, hm = values[(t+spui) % n], values[(t-spui) % n]
    with np.errstate(divide='ignore', invalid='ignore'):
        b1 = np.clip(np.where(h0 > 0, hp/h0, 0.), -bmax1, bmax1)
    d = hm-(hp-b1*h0)
    d[h0 <= 0] = np.nan
    crossing = np.zeros(len(t), bool)
    change = (d[:-1] < 0) & (d[1:] >= 0)
    crossing[:-1] |= change
    crossing[1:] |= change
    if not np.any(crossing):
        return int(peak % n)
    best = np.where(crossing, np.abs(d), np.inf)
    return int(t[np.argmin(best)] % n)


def _evaluate(values, peak, spui, parameters, noise_sigma):
    """Per-candidate quantities at t_s: dict with fom, signal, sigmas and the
    cursor arrays needed for COM; None when the main cursor is not positive."""
    nb = len(parameters.dfe_bmax)
    bmax1 = parameters.dfe_bmax[0] if nb else 0.
    ts = _sample_point(values, peak, spui, bmax1)
    rolled = np.roll(values, -ts)
    main = rolled[0]
    if not main > 0:
        return None
    cur = rolled[::spui]
    slope = (np.roll(rolled, -1)-np.roll(rolled, 1))[::spui]*spui/2
    weights = dfe_weights(cur[1:], main, parameters.dfe_bmax) if nb else np.zeros(0)
    residual = cur.copy()
    residual[0] = 0.
    residual[1:nb+1] -= weights*main
    slope_rss = float(np.sqrt(np.sum(slope**2)))
    sigma_tx = main*10**(-parameters.snr_tx_db/20)
    sigma_isi = float(np.sqrt(np.sum(residual**2)))
    sigma_rj = parameters.sigma_rj*slope_rss
    sigma_dd = parameters.a_dd*slope_rss
    total = sigma_tx**2+sigma_isi**2+sigma_rj**2+sigma_dd**2+noise_sigma**2
    fom = 10*np.log10(main**2/total) if total > 0 else np.inf
    return dict(fom=float(fom), ts=ts, signal=float(main), weights=weights, residual=residual,
                slope=slope, sigma_tx=float(sigma_tx), sigma_isi=sigma_isi,
                sigma_rj=float(sigma_rj), sigma_dd=float(sigma_dd))


def com_estimate(frequency, transfer, parameters: ComParameters | None = None, *,
                 max_seconds=60., should_stop=None) -> ComEstimate:
    """COM estimate of a differential thru sampled at ``frequency`` [Hz].

    ``transfer`` is SDD21 (shape (F,)) or the full differential two-port S
    (shape (F, 2, 2), [[SDD11, SDD12], [SDD21, SDD22]]); a ``parameters.package``
    needs the full S and uses ``package_transfer``.

    ``frequency`` must start above 0 Hz (DC is extrapolated by
    ``resample_transfer``). The equalizer search evaluates every CTLE DC gain
    with every FFE of ``tx_ffe_grid`` and keeps the highest FOM (the first
    one on ties); COM is computed for that setting only. Raises EyeCancelled
    past ``max_seconds`` or when ``should_stop()`` returns True.
    """
    p = ComParameters() if parameters is None else parameters
    if not isinstance(p, ComParameters):
        raise TypeError('parameters must be ComParameters')
    check = _clock(max_seconds, should_stop)
    grid = TimeGrid(p.unit_interval, p.samples_per_ui, p.window_ui, p.pre_ui)
    channel = np.asarray(transfer)
    if channel.ndim == 3:
        if p.package is not None:
            channel = package_transfer(frequency, channel, p.package)
        else:
            channel = channel[:, 1, 0]
    elif p.package is not None:
        raise ValueError('a package needs the full differential S, shape (F, 2, 2)')
    resampled = resample_transfer(frequency, channel, grid, dc='extrapolate', band_taper=p.band_taper)
    f = grid.frequency
    receiver = rx_filter_spectrum(f, p.rx_filter_frequency)
    ffe = tx_ffe_grid(p)
    if not len(ffe):
        raise ValueError('no transmitter FFE satisfies c(0) >= tx_main_min')
    if len(ffe)*len(p.ctle_dc_gains_db) > MAX_COM_CANDIDATES:
        raise ValueError(f'the equalizer search exceeds MAX_COM_CANDIDATES = {MAX_COM_CANDIDATES}')
    spui = p.samples_per_ui
    box = _box_spectrum(grid)
    best = None
    evaluated = 0
    for gain in p.ctle_dc_gains_db:
        ctle = ctle_spectrum(f, dc_gain_db=gain, fz=p.ctle_fz, fp1=p.ctle_fp1, fp2=p.ctle_fp2)
        noise = rx_noise_sigma(f, receiver*ctle, p.eta0)
        impulse = impulse_response(grid, p.amplitude*resampled.transfer*receiver*ctle*box)
        base = TimeResponse(grid, impulse.time, impulse.values, 'pulse')
        for taps in ffe:
            check()
            pulse = tx_ffe(base, taps, 1)
            values = pulse.values
            result = _evaluate(values, int(np.argmax(values)), spui, p, noise)
            evaluated += 1
            if result is not None and (best is None or result['fom'] > best[0]['fom']):
                best = (result, float(gain), tuple(float(t) for t in taps), noise, pulse)
    if best is None:
        raise ValueError('no equalizer setting gives a positive main cursor')
    result, gain, taps, noise, pulse = best
    check()
    gaussian = float(np.sqrt(result['sigma_tx']**2+noise**2+result['sigma_rj']**2))
    interference = interference_amplitude(result['residual'], p.a_dd*result['slope'], gaussian,
                                          p.der0, p.voltage_step)
    signal = result['signal']
    com = 20*np.log10(signal/interference) if interference > 0 else np.inf
    peak = int(np.argmax(pulse.values))
    return ComEstimate(float(com), result['fom'], signal, float(interference), TxFfe(*taps), gain,
                       np.array(result['weights']), (result['ts']-peak)/spui,
                       result['sigma_tx'], result['sigma_isi'], float(noise), result['sigma_rj'],
                       result['sigma_dd'], evaluated, pulse, int(result['ts']), resampled.notes)
