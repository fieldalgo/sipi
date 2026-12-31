# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Saved COM estimate, ``sipi.com-estimate/1``; no file, network or process I/O.

The document names a differential thru, its FEXT and NEXT aggressors (saved
Touchstone or RLGC networks of four single-ended ports with a pair at each
end), the COM parameters, the optional Annex 93A packages and a time budget.
``analyze`` converts each network to its differential two-port S and calls the
experimental ``sipi.com_estimate.com_estimate`` unchanged. Every size limit is
checked when the document is loaded, before any calculation.

The result is an estimate in the style of IEEE 802.3 Clause 93 / Annex 93A
(NRZ, 100GBASE-KR4 defaults), checked against one reference implementation on
a few synthetic channels; it is not a compliance result. See
docs/packages/sipi/com_estimate.md for the method, the comparison and the
known limits.
"""
from __future__ import annotations

import json

import numpy as np

from ._validation import _keys, _unique_object, _json_copy, _integer, _number, _json_loads
from .circuit_document import _network_input
from .com_estimate import ComParameters, Package, com_estimate, tx_ffe_grid
from .network import LineNetwork

__all__ = ['ComEstimateDocument', 'SCHEMA', 'MAX_FREQUENCIES', 'MAX_AGGRESSORS', 'MAX_SETTINGS',
           'MAX_GRID_SAMPLES', 'MAX_WINDOW_UI', 'MAX_DFE_TAPS', 'MAX_SECONDS']

SCHEMA = 'sipi.com-estimate/1'
MAX_FREQUENCIES = 10000
MAX_AGGRESSORS = 8
MAX_SETTINGS = 4096          # CTLE DC gains x transmitter FFE settings searched
MAX_GRID_SAMPLES = 2**18     # window_ui x samples_per_ui
MAX_WINDOW_UI = 8192
MAX_DFE_TAPS = 32
MAX_LIST = 64                # entries of each CTLE gain and FFE value list
MAX_AMPLITUDE_V = 2.
MIN_VOLTAGE_STEP_V = 1e-5
MAX_VOLTAGE_STEP_V = 1e-2
MAX_SECONDS = 3600.
# The saved pulse: this many UI before the sampling point and DFE taps + this many after.
PULSE_PRE_UI = 8
PULSE_POST_UI = 16
_KINDS = ('touchstone', 'rlgc')
_PAIR_KEYS = ('tx', 'rx')

# JSON name -> ComParameters name, in ComParameters order.
_SCALARS = (('bit_rate_bps', 'bit_rate'), ('samples_per_ui', 'samples_per_ui'), ('der0', 'der0'),
            ('amplitude_v', 'amplitude'), ('snr_tx_db', 'snr_tx_db'), ('eta0_v2_per_hz', 'eta0'),
            ('sigma_rj_ui', 'sigma_rj'), ('a_dd_ui', 'a_dd'), ('rx_filter_ratio', 'rx_filter_ratio'))
_OPTIONAL = (('ctle_fz_hz', 'ctle_fz'), ('ctle_fp1_hz', 'ctle_fp1'), ('ctle_fp2_hz', 'ctle_fp2'))
_LISTS = (('ctle_dc_gains_db', 'ctle_dc_gains_db'), ('tx_pre_values', 'tx_pre_values'),
          ('tx_post_values', 'tx_post_values'), ('dfe_bmax', 'dfe_bmax'))
_TAIL = (('tx_main_min', 'tx_main_min'), ('window_ui', 'window_ui'), ('pre_ui', 'pre_ui'),
         ('voltage_step_v', 'voltage_step'), ('band_taper', 'band_taper'),
         ('fext_amplitude_v', 'fext_amplitude'), ('next_amplitude_v', 'next_amplitude'),
         ('icn_order', 'icn_order'))
_INTEGERS = ('samples_per_ui', 'window_ui', 'pre_ui', 'icn_order')
_PARAMETERS = tuple(k for k, _ in _SCALARS + _OPTIONAL + _LISTS + _TAIL)
# JSON name -> Package name; the pairs are [TX, RX].
_PACKAGE_PAIRS = (('c_d_f', 'c_d'), ('c_p_f', 'c_p'), ('r_d_ohms', 'r_d'), ('length_mm', 'length_mm'))
_PACKAGE_SCALARS = (('z_c_ohms', 'z_c'), ('gamma0_per_mm', 'gamma0'), ('a1_per_mm_sqrt_ghz', 'a1'),
                    ('a2_per_mm_ghz', 'a2'), ('tau_ns_per_mm', 'tau'))


def default_parameters() -> dict:
    """The ``parameters`` block of the Clause 93 defaults (``ComParameters()``)."""
    p = ComParameters()
    out = {}
    for key, name in _SCALARS + _TAIL:
        out[key] = getattr(p, name)
    for key, _ in _OPTIONAL:
        out[key] = None
    for key, name in _LISTS:
        out[key] = list(getattr(p, name))
    return {key: out[key] for key in _PARAMETERS}


def default_package() -> dict:
    """The ``package`` block of the Clause 93 package table (``Package()``)."""
    p = Package()
    return {**{key: list(getattr(p, name)) for key, name in _PACKAGE_PAIRS},
            **{key: getattr(p, name) for key, name in _PACKAGE_SCALARS}}


def _real(value, where, *, low=None, high=None, low_open=False):
    value = _number(value, where)
    if low is not None and (value < low or (low_open and value == low)):
        raise ValueError(f'{where} must be {">" if low_open else ">="} {low:g}')
    if high is not None and value > high:
        raise ValueError(f'{where} must be <= {high:g}')
    return value


def _differential(entry, where, reference):
    """Decode one saved network with its pair assignment; return (canonical, frequency, S)."""
    _keys(entry, ('network', 'pairs'), where=where)
    network = entry['network']
    kind = network.get('kind') if isinstance(network, dict) else None
    if kind not in _KINDS:
        raise ValueError(f'{where} network kind must be one of {", ".join(_KINDS)}')
    net, canonical, frequency, ports = _network_input(network)
    if not isinstance(net, LineNetwork) or net.basis != 'single-ended' or len(net.port_names) != 4:
        raise ValueError(f'{where} network must have four single-ended ports')
    if not np.all(net.z_ref == net.z_ref[0]):
        raise ValueError(f'{where} network ports must share one reference impedance')
    frequency = np.asarray(net.frequency, dtype=float)
    if not 2 <= len(frequency) <= MAX_FREQUENCIES:
        raise ValueError(f'{where} network must have 2..{MAX_FREQUENCIES} frequencies')
    if frequency[0] <= 0:
        raise ValueError(f'{where} network must start above 0 Hz (the 0 Hz value is extrapolated)')
    pairs = entry['pairs']
    _keys(pairs, _PAIR_KEYS, where=f'{where} pairs')
    order = []
    for side in _PAIR_KEYS:
        pair = pairs[side]
        if (not isinstance(pair, list) or len(pair) != 2
                or any(not isinstance(name, str) for name in pair)):
            raise ValueError(f'{where} pairs {side} must be [positive port, negative port]')
        for name in pair:
            if name not in net.port_names:
                raise ValueError(f'{where} pairs {side} names an unknown port: {name!r}')
            order.append(net.port_names.index(name))
    if len(set(order)) != 4:
        raise ValueError(f'{where} pairs must name four different ports')
    single = net.renormalized(reference)
    ordered = LineNetwork(frequency, single.s[:, order][:, :, order], single.z_ref[order],
                          tuple(single.port_names[i] for i in order), 'single-ended')
    s = ordered.mixed_mode().s[:, :2, :2]
    out = dict(network=canonical, pairs={side: list(pairs[side]) for side in _PAIR_KEYS})
    return out, frequency, s


def _parameters(data):
    _keys(data, _PARAMETERS, where='com-estimate parameters')
    values, canonical = {}, {}
    for key, name in _SCALARS + _TAIL:
        if key in _INTEGERS:
            value = data[key]
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f'parameters {key} must be an integer')
        else:
            value = _number(data[key], f'parameters {key}')
        values[name] = canonical[key] = value
    for key, name in _OPTIONAL:
        value = None if data[key] is None else _real(data[key], f'parameters {key}', low=0, low_open=True)
        values[name] = canonical[key] = value
    for key, name in _LISTS:
        items = data[key]
        if not isinstance(items, list) or len(items) > MAX_LIST or (not items and key != 'dfe_bmax'):
            raise ValueError(f'parameters {key} must be a list of 1..{MAX_LIST} numbers'
                             if key != 'dfe_bmax' else
                             f'parameters dfe_bmax must be a list of 0..{MAX_DFE_TAPS} numbers')
        numbers = [_number(x, f'parameters {key} entry') for x in items]
        values[name] = tuple(numbers)
        canonical[key] = numbers
    _integer('parameters samples_per_ui', values['samples_per_ui'], 4, 64)
    _integer('parameters window_ui', values['window_ui'], 1, MAX_WINDOW_UI)
    if values['window_ui']*values['samples_per_ui'] > MAX_GRID_SAMPLES:
        raise ValueError(f'parameters window_ui x samples_per_ui must be <= {MAX_GRID_SAMPLES}')
    if len(values['dfe_bmax']) > MAX_DFE_TAPS:
        raise ValueError(f'parameters dfe_bmax must be a list of 0..{MAX_DFE_TAPS} numbers')
    step = values['voltage_step']
    if not MIN_VOLTAGE_STEP_V <= step <= MAX_VOLTAGE_STEP_V:
        raise ValueError(f'parameters voltage_step_v must be in [{MIN_VOLTAGE_STEP_V:g}, {MAX_VOLTAGE_STEP_V:g}] V')
    for key, name in (('amplitude_v', 'amplitude'), ('fext_amplitude_v', 'fext_amplitude'),
                      ('next_amplitude_v', 'next_amplitude')):
        if values[name] > MAX_AMPLITUDE_V:
            raise ValueError(f'parameters {key} must be <= {MAX_AMPLITUDE_V:g} V')
    return values, canonical


def _package(data, reference):
    if data is None:
        return None, None
    _keys(data, tuple(k for k, _ in _PACKAGE_PAIRS + _PACKAGE_SCALARS), where='com-estimate package')
    values, canonical = {}, {}
    for key, name in _PACKAGE_PAIRS:
        pair = data[key]
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError(f'package {key} must be [TX, RX]')
        canonical[key] = [_number(x, f'package {key} entry') for x in pair]
        values[name] = tuple(canonical[key])
    for key, name in _PACKAGE_SCALARS:
        values[name] = canonical[key] = _number(data[key], f'package {key}')
    try:
        package = Package(**values, r_0=reference)
    except (ValueError, TypeError) as exc:
        raise ValueError(f'package: {exc}') from None
    return package, canonical


class ComEstimateDocument:
    """Strict ``sipi.com-estimate/1``: channel networks, COM parameters, package, budget.

    channel:    dict(reference_ohms, thru, fext, next). ``thru`` is dict(network, pairs);
                ``fext`` and ``next`` are lists of dict(name, network, pairs), together at
                most MAX_AGGRESSORS. ``network`` is a saved Touchstone or RLGC network of
                four single-ended ports with one reference impedance; ``pairs`` is
                dict(tx=[p, n], rx=[p, n]) by port name (for an aggressor, ``tx`` is the
                aggressor's transmitter pair and ``rx`` the victim's receiver pair). Every
                network is renormalized to ``reference_ohms`` (R_0) and converted to its
                differential two-port S [[SDD11, SDD12], [SDD21, SDD22]] (reference 2 R_0).
                All networks share the thru's frequencies, which start above 0 Hz.
    parameters: every ``ComParameters`` field under a JSON name with its unit
                (docs/packages/sipi/com_estimate.md lists them); ``ctle_f*_hz`` may be null.
    package:    null, or every ``Package`` field except r_0 (which is reference_ohms);
                the four die and ball values are [TX, RX].
    budgets:    dict(max_seconds), the time limit of the calculation.

    ``analyze`` returns the ``ComEstimate``; ``result_record`` the saved result.
    Example: docs/packages/sipi/com_estimate.md.
    """

    def __init__(self, thru, *, parameters=None, package=None, fext=(), next=(), reference_ohms=50.,
                 max_seconds=60.):
        self._assign(dict(schema=SCHEMA,
                          channel=dict(reference_ohms=reference_ohms, thru=thru, fext=list(fext),
                                       next=list(next)),
                          parameters=default_parameters() if parameters is None else parameters,
                          package=package, budgets=dict(max_seconds=max_seconds)))

    def _assign(self, data):
        data = _json_copy(data)
        _keys(data, ('schema', 'channel', 'parameters', 'package', 'budgets'), where='com-estimate')
        if data['schema'] != SCHEMA:
            raise ValueError('unsupported com-estimate schema')

        budgets = data['budgets']
        _keys(budgets, ('max_seconds',), where='com-estimate budgets')
        seconds = _real(budgets['max_seconds'], 'budgets max_seconds', low=0, high=MAX_SECONDS, low_open=True)

        values, parameters = _parameters(data['parameters'])

        channel = data['channel']
        _keys(channel, ('reference_ohms', 'thru', 'fext', 'next'), where='com-estimate channel')
        reference = _real(channel['reference_ohms'], 'channel reference_ohms', low=0, low_open=True)
        package, package_data = _package(data['package'], reference)
        for side in ('fext', 'next'):
            if not isinstance(channel[side], list):
                raise ValueError(f'channel {side} must be a list')
        if len(channel['fext'])+len(channel['next']) > MAX_AGGRESSORS:
            raise ValueError(f'channel fext and next hold at most {MAX_AGGRESSORS} aggressors together')
        try:
            options = ComParameters(**values, package=package)
        except (ValueError, TypeError) as exc:
            raise ValueError(f'parameters: {exc}') from None
        settings = len(options.ctle_dc_gains_db)*len(tx_ffe_grid(options))
        if settings > MAX_SETTINGS:
            raise ValueError(f'the equalizer search has {settings} settings; the limit is {MAX_SETTINGS}')
        if not settings:
            raise ValueError('no transmitter FFE satisfies c(0) >= tx_main_min')

        thru, frequency, s = _differential(channel['thru'], 'channel thru', reference)
        aggressors, names = {'fext': [], 'next': []}, set()
        for side in ('fext', 'next'):
            for k, item in enumerate(channel[side]):
                where = f'channel {side} {k}'
                _keys(item, ('name', 'network', 'pairs'), where=where)
                name = item['name']
                if not isinstance(name, str) or not name.strip() or len(name) > 64 or name in names:
                    raise ValueError(f'{where} needs a unique nonempty name of at most 64 characters')
                names.add(name)
                entry, f_k, s_k = _differential(dict(network=item['network'], pairs=item['pairs']),
                                                f'{side} {name!r}', reference)
                if f_k.shape != frequency.shape or not np.array_equal(f_k, frequency):
                    raise ValueError(f'{side} {name!r} network must have the thru frequencies')
                aggressors[side].append((dict(name=name, **entry), s_k))

        if aggressors['fext'] or aggressors['next']:
            # com_estimate reports ICN only on uniformly spaced samples (sipi.com_estimate.icn);
            # refuse here, before the equalizer search, with the same rule.
            step = np.diff(frequency)
            if np.ptp(step) > 1e-9*step.mean():
                raise ValueError('crosstalk needs evenly spaced frequencies (for the integrated crosstalk '
                                 f'noise): the steps vary by {np.ptp(step)/step.mean():.2g} of the mean step, above '
                                 'the limit of 1e-09 (largest minus smallest step over the mean); a thru without '
                                 'aggressors is not affected')
        self._frequency, self._thru = frequency, s
        self._fext = tuple(s_k for _, s_k in aggressors['fext'])
        self._next = tuple(s_k for _, s_k in aggressors['next'])
        self._parameters, self._seconds = options, seconds
        self._data = dict(schema=SCHEMA,
                          channel=dict(reference_ohms=reference, thru=thru,
                                       fext=[e for e, _ in aggressors['fext']],
                                       next=[e for e, _ in aggressors['next']]),
                          parameters=parameters, package=package_data,
                          budgets=dict(max_seconds=seconds))

    @classmethod
    def from_dict(cls, data):
        out = cls.__new__(cls)
        out._assign(data)
        return out

    @classmethod
    def loads(cls, text):
        def reject(value):
            raise ValueError(f'nonfinite JSON number: {value}')
        return cls.from_dict(_json_loads(text, object_pairs_hook=_unique_object, parse_constant=reject))

    def dumps(self):
        return json.dumps(self._data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)

    def to_dict(self):
        return json.loads(self.dumps())

    @property
    def frequency(self):
        """The thru frequencies (Hz)."""
        return self._frequency.copy()

    @property
    def parameters(self) -> ComParameters:
        """The ``ComParameters`` (with the package) this document runs."""
        return self._parameters

    @property
    def transfers(self):
        """(thru, fext, next): the differential two-port S arrays passed to com_estimate."""
        return self._thru.copy(), tuple(x.copy() for x in self._fext), tuple(x.copy() for x in self._next)

    def analyze(self, *, should_stop=None):
        """``com_estimate`` of this document; raises EyeCancelled past budgets.max_seconds."""
        return com_estimate(self._frequency, self._thru, self._parameters, fext=self._fext,
                            next=self._next, max_seconds=self._seconds, should_stop=should_stop)

    def result_record(self, result) -> dict:
        """The saved result: every ComEstimate number and the pulse around the sampling point.

        ``pulse`` holds the equalized pulse (CTLE and FFE, before DFE) from PULSE_PRE_UI
        UI before the sampling point to (DFE taps + PULSE_POST_UI) UI after it, one value
        per sample; ``first_sample`` is the first value's offset from the sampling point
        in samples. An infinite COM or FOM (no interference or noise) is null.
        """
        spui = self._parameters.samples_per_ui
        values = result.pulse.values
        start = max(0, result.sample_index-PULSE_PRE_UI*spui)
        stop = min(len(values), result.sample_index+(len(result.dfe_weights)+PULSE_POST_UI)*spui+1)

        def finite(x):
            return float(x) if np.isfinite(x) else None
        return dict(
            com_db=finite(result.com_db), fom_db=finite(result.fom_db),
            signal_v=float(result.signal), interference_v=float(result.interference),
            tx_ffe=dict(pre=result.tx_ffe.pre, main=result.tx_ffe.main, post=result.tx_ffe.post),
            ctle_dc_gain_db=result.ctle_dc_gain_db,
            dfe_weights=[float(x) for x in result.dfe_weights],
            sample_offset_ui=float(result.sample_offset_ui),
            sigma_tx_v=float(result.sigma_tx), sigma_isi_v=float(result.sigma_isi),
            sigma_n_v=float(result.sigma_n), sigma_jitter_rj_v=float(result.sigma_jitter_rj),
            sigma_jitter_dd_v=float(result.sigma_jitter_dd), sigma_xt_v=float(result.sigma_xt),
            icn_v=float(result.icn), evaluated=int(result.evaluated), notes=list(result.notes),
            pulse=dict(samples_per_ui=spui, first_sample=int(start-result.sample_index),
                       values_v=[float(x) for x in values[start:stop]]))
