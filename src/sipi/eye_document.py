# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Saved NRZ eye analysis, ``sipi.eye/1``; no file, network or process I/O.

The document names a ``sipi.circuit/1`` network object, terminal drive,
observation and terminations, the transmitter rise and FFE, receiver CTLE and
ideal DFE, the time grid and the requested eyes. Parsing and validation never
mesh or solve fields; budgets are checked before any calculation.

JSON names carry units (``_s``, ``_hz``, ``_ohms``, ``_v``, ``_ui``); they map
to the SI arguments of the experimental ``eye_engine`` and ``eye_diagram``
functions, which this document calls unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass
import copy
import itertools
import json
import math
import time as _time

import numpy as np

from ._validation import _keys, _unique_object, _json_copy, _integer, _reject_number, _float
from .circuit_document import _GATED, _network_input
from .model_dc import with_dc_sample, has_surface_conductor, SURFACE_DC_NOTE
from .network import LineNetwork
from .eye_engine import (TimeGrid, terminated_transfer, resample_transfer, gaussian_limit,
                         impulse_response, pulse_response, network_diagnostics,
                         causality_report, mode_conversion, extrapolated_band_message)
from .eye_engine import TimeResponse
from .eye_engine import (TerminatedTransfer, ResampledTransfer, NetworkDiagnostics, CausalityReport,
                         ModeConversion)
from .eye_diagram import (Cursors, PeakDistortion, Pam4PeakDistortion, BitEye, Pam4BitEye,
                          StatisticalEye, Pam4StatisticalEye, EqualizationSearch)
from .eye_diagram import _async_terms, _async_wave, _async_jittered_wave
from .eye_diagram import (pam4_symbols, prbs, tx_ffe, ctle_spectrum, bit_eye, peak_distortion,
                          statistical_eye, cursors, Aggressor, AsyncAggressor, EyeCancelled, EyeMask,
                          search_equalization, CtleSetting, MAX_SEARCH_CANDIDATES, pam4_bit_eye,
                          pam4_peak_distortion, pam4_statistical_eye, pam4_levels,
                          MAX_SAMPLES_PER_UI, MAX_BITS, MAX_POST_CURSORS, MAX_VOLTAGE_BINS,
                          edge_jitter_waveform, waveform_eye, MAX_EXACT_TERMS)

__all__ = ['EyeDocument', 'EyeResult', 'MAX_WAVEFORM_SAMPLES', 'MAX_SECONDS', 'BAND_EDGE_WARNING']

SCHEMA = 'sipi.eye/1'
MAX_WAVEFORM_SAMPLES = MAX_BITS*32
MAX_SECONDS = 3600.
# Optional equalization_search lists, in their loop order after ctle_dc_gain_db (slowest first).
SEARCH_LISTS = ('ctle_dc_gain2_db', 'ctle_fz_hz', 'ctle_fp1_hz', 'ctle_fp2_hz', 'dfe_taps')
_CTLE_SEARCH = {'ctle_dc_gain2_db': 'dc_gain2_db', 'ctle_fz_hz': 'fz_hz', 'ctle_fp1_hz': 'fp1_hz',
                'ctle_fp2_hz': 'fp2_hz'}
_PRBS_ORDERS = (7, 9, 11, 15, 20, 23, 31)
_FIELD_KINDS = ('transmission-line', 'volume-line')


def _engine_dc(mode):
    """'model' feeds the engine the model's own 0 Hz sample, as given."""
    return 'given' if mode == 'model' else mode


def _needs_fields(value):
    """True when a network object, or any network nested in an assembly or
    transformation, is a line extraction that meshes and solves fields."""
    if isinstance(value, dict):
        return value.get('kind') in _FIELD_KINDS or any(_needs_fields(v) for v in value.values())
    if isinstance(value, list):
        return any(_needs_fields(v) for v in value)
    return False
# |shaped transfer| where the band taper starts, relative to its maximum.
# Measured: a 30 ps Gaussian cut at 20 GHz (8e-2 of DC) rang with 1.5e-8 of
# the energy in the window tail; extending the data to 80 GHz gave 3e-10.
BAND_EDGE_WARNING = 1e-3
# Exact edge jitter evaluates (edges) x (frequencies) exponentials; 2^30 terms
# took about 15 s (measured 1.3e8 terms in 2 s).
_EDGE_TERMS = 2**30


def _real(value, where, *, low=None, high=None, low_open=False, high_open=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f'{where} must be a finite real number')
    value = float(value)
    if low is not None and (value < low or (low_open and value == low)):
        raise ValueError(f'{where} must be {">" if low_open else ">="} {low:g}')
    if high is not None and (value > high or (high_open and value == high)):
        raise ValueError(f'{where} must be {"<" if high_open else "<="} {high:g}')
    return value


def _choice(value, options, where):
    if value not in options or not isinstance(value, str):
        raise ValueError(f'{where} must be one of {", ".join(options)}')
    return value


def _weights(value, ports, where):
    if not isinstance(value, dict) or not value:
        raise ValueError(f'{where} must be a nonempty object keyed by port name')
    out = {}
    for port, weight in value.items():
        if port not in ports:
            raise ValueError(f'{where} names an unknown port: {port!r}')
        out[port] = _real(weight, f'{where}[{port!r}]')
    if not any(out.values()):
        raise ValueError(f'{where} needs at least one nonzero weight')
    return out


def _pattern(value, where):
    if not isinstance(value, dict):
        raise ValueError(f'{where} must be an object')
    kind = value.get('kind')
    if kind == 'prbs':
        _keys(value, ('kind', 'order', 'bits'), where=where)
        if value['order'] not in _PRBS_ORDERS or isinstance(value['order'], bool):
            raise ValueError(f'{where} order must be one of {_PRBS_ORDERS}')
        count = 2**value['order']-1 if value['bits'] is None else \
            _integer(f'{where} bits', value['bits'], 1, MAX_BITS)
        if count > MAX_BITS:
            raise ValueError(f'{where} needs explicit bits <= {MAX_BITS} for this order')
        return dict(kind=kind, order=value['order'], bits=value['bits']), count
    if kind == 'bits':
        _keys(value, ('kind', 'bits'), where=where)
        bits = value['bits']
        if not isinstance(bits, str) or not bits or len(bits) > MAX_BITS or set(bits) - {'0', '1'}:
            raise ValueError(f'{where} bits must be a nonempty string of 0 and 1')
        return dict(kind=kind, bits=bits), len(bits)
    raise ValueError(f'{where} kind must be prbs or bits')


def _edge_jitter(e, where):
    """Checked ``{rj_ui, dj_ui, sj_ui, sj_frequency_hz, seed}`` of one lane."""
    _keys(e, ('rj_ui', 'dj_ui', 'sj_ui', 'sj_frequency_hz', 'seed'), where=where)
    prefix = '' if where == 'tx edge_jitter' else where[:-len('edge_jitter')]
    return dict(rj_ui=_real(e['rj_ui'], f'{prefix}edge_jitter rj_ui', low=0, high=.5),
                dj_ui=_real(e['dj_ui'], f'{prefix}edge_jitter dj_ui', low=0, high=1),
                sj_ui=_real(e['sj_ui'], f'{prefix}edge_jitter sj_ui', low=0, high=1),
                sj_frequency_hz=_real(e['sj_frequency_hz'], f'{prefix}sj_frequency_hz', low=0),
                seed=_integer(f'{prefix}edge_jitter seed', e['seed'], 0, 2**32-1))


def _finite_aggressor_jitter(data):
    """Name the aggressor of a nonfinite jitter value before the whole-document finiteness check."""
    link = data.get('link') if isinstance(data, dict) else None
    lanes = link.get('aggressors') if isinstance(link, dict) else None
    for i, item in enumerate(lanes if isinstance(lanes, list) else ()):
        for field in ('edge_jitter', 'timing_jitter'):
            block = item.get(field) if isinstance(item, dict) else None
            for key, value in (block.items() if isinstance(block, dict) else ()):
                if isinstance(value, float) and not np.isfinite(value):
                    raise ValueError(f'aggressor {i} {field} {key} must be finite')


def _jitter_draws(e, k, bit_rate):
    """Edge shifts [UI] of one lane at symbol numbers ``k`` (count len(k)), drawn in order."""
    rng = np.random.default_rng(e['seed'])
    n = len(k)
    return (e['rj_ui']*rng.standard_normal(n)
            + e['dj_ui']/2*(2*rng.integers(0, 2, n)-1)
            + e['sj_ui']*np.sin(2*np.pi*e['sj_frequency_hz']*k/bit_rate))


def _pattern_bits(pattern):
    if pattern['kind'] == 'prbs':
        return prbs(pattern['order'], pattern['bits'])
    return np.frombuffer(pattern['bits'].encode('ascii'), dtype=np.uint8)-48


def _nullable(value, check):
    return None if value is None else check(value)


class EyeDocument:
    """``sipi.eye/1``: a saved NRZ or PAM4 eye analysis of one terminated network.

    ``network`` is the saved network input (a ``sipi.network/1`` document, a
    Touchstone or model document, or a field extraction); ``signal`` (bit rate
    in Hz, samples per UI, pattern, swing in V, modulation), ``link`` (drive,
    observe, terminations in ohms, aggressors), ``tx`` (rise time in s, FFE),
    ``rx`` (CTLE in dB and Hz, DFE), ``time_domain`` (window and pre-cursor in
    UI, post-cursors, DC handling), ``analysis`` (bit eye, statistical eye,
    mask, equalization search) and ``budgets`` (waveform samples, time in
    seconds) are the JSON blocks of docs/packages/sipi/eye_document.md, which
    gives every field, unit and limit. All fields are explicit in the
    canonical form.

    Raises ValueError for a field that fails validation, for example
    "unsupported eye schema" or "rx dfe taps exceed post_cursors"; a JSON
    value of the wrong type (a list where a number belongs) raises TypeError.
    ``analyze`` raises EyeCancelled when ``budgets.max_seconds`` runs out.
    """

    def __init__(self, network, *, signal, link, tx, rx, time_domain, analysis, budgets):
        self._assign(dict(schema=SCHEMA, network=network, signal=signal, link=link, tx=tx,
                          rx=rx, time_domain=time_domain, analysis=analysis, budgets=budgets))

    # -- validation -------------------------------------------------------
    def _assign(self, data):
        _finite_aggressor_jitter(data)
        data = _json_copy(data)
        _keys(data, ('schema', 'network', 'signal', 'link', 'tx', 'rx', 'time_domain',
                     'analysis', 'budgets'), where='eye document')
        if data['schema'] != SCHEMA:
            raise ValueError('unsupported eye schema')
        source, network, frequency, ports = _network_input(data['network'], admit=_GATED)
        ports = tuple(ports)
        self._source_is_network = isinstance(source, LineNetwork)
        frequency = np.asarray(frequency, dtype=float)

        s = data['signal']
        modulation = s.get('modulation') if isinstance(s, dict) else None
        # The pam4 block exists only for PAM4, so NRZ documents keep their bytes.
        _keys(s, ('bit_rate_bps', 'modulation', 'samples_per_ui', 'pattern', 'swing_v')
              + (('pam4',) if modulation == 'pam4' else ()), where='signal')
        pattern, count = _pattern(s['pattern'], 'signal pattern')
        signal = dict(bit_rate_bps=_real(s['bit_rate_bps'], 'bit_rate_bps', low=0, low_open=True),
                      modulation=_choice(modulation, ('nrz', 'pam4'), 'modulation'),
                      samples_per_ui=_integer('samples_per_ui', s['samples_per_ui'], 2,
                                              MAX_SAMPLES_PER_UI),
                      pattern=pattern, swing_v=_real(s['swing_v'], 'swing_v', low=0, low_open=True))
        if modulation == 'pam4':
            _keys(s['pam4'], ('inner_level',), where='signal pam4')
            inner = _real(s['pam4']['inner_level'], 'inner_level', low=0, high=1,
                          low_open=True, high_open=True)
            signal['pam4'] = dict(inner_level=inner)
            count = (count+count % 2*count)//2      # bit pairs; odd patterns are used twice
        spui = signal['samples_per_ui']

        k = data['link']
        _keys(k, ('drive', 'observe', 'terminations_ohms', 'aggressors'), where='link')
        terminations = k['terminations_ohms']
        if not isinstance(terminations, dict) or set(terminations) != set(ports):
            raise ValueError('terminations_ohms must name every network port exactly once')
        aggressors, names = [], set()
        if not isinstance(k['aggressors'], list):
            raise ValueError('aggressors must be an array')
        for i, item in enumerate(k['aggressors']):
            where = f'aggressor {i}'
            _keys(item, ('name', 'drive', 'pattern', 'offset_ui', 'swing_v'),
                  ('bit_rate_bps', 'edge_jitter', 'timing_jitter'), where=where)
            if not isinstance(item['name'], str) or not item['name'].strip() or item['name'] in names:
                raise ValueError(f'{where} needs a unique nonempty name')
            names.add(item['name'])
            offset = _real(item['offset_ui'], f'{where} offset_ui')
            asynchronous = 'bit_rate_bps' in item     # optional: absent keeps the bytes
            if not asynchronous and abs(offset*spui-round(offset*spui)) > 1e-9:
                raise ValueError(f'{where} offset_ui must be a whole number of samples')
            agg_pattern, _ = _pattern(item['pattern'], f'{where} pattern')
            entry = dict(name=item['name'], drive=_weights(item['drive'], ports, f'{where} drive'),
                         pattern=agg_pattern, offset_ui=offset,
                         swing_v=_real(item['swing_v'], f'{where} swing_v', low=0, low_open=True))
            if asynchronous:
                entry['bit_rate_bps'] = _real(item['bit_rate_bps'], f'{where} bit_rate_bps',
                                              low=0, low_open=True)
            if 'edge_jitter' in item:   # optional: absent keeps the bytes
                entry['edge_jitter'] = _edge_jitter(item['edge_jitter'], f'{where} edge_jitter')
            if 'timing_jitter' in item:     # optional: absent keeps the bytes
                t = item['timing_jitter']
                _keys(t, ('rj_ui', 'dj_ui', 'sj_ui'), where=f'{where} timing_jitter')
                entry['timing_jitter'] = {key: _real(t[key], f'{where} timing_jitter {key}', low=0, high=1)
                                          for key in ('rj_ui', 'dj_ui', 'sj_ui')}
            aggressors.append(entry)
        link = dict(drive=_weights(k['drive'], ports, 'drive'),
                    observe=_weights(k['observe'], ports, 'observe'),
                    terminations_ohms={p: _real(terminations[p], f'terminations_ohms[{p!r}]', low=0)
                                       for p in ports},
                    aggressors=aggressors)

        t = data['tx']
        _keys(t, ('model', 'rise', 'ffe'), ('edge_jitter',), where='tx')
        _keys(t['rise'], ('kind', 't20_80_s'), where='tx rise')

        def ffe(value):
            _keys(value, ('taps', 'main'), where='tx ffe')
            taps = value['taps']
            if not isinstance(taps, list) or not taps or len(taps) > 64:
                raise ValueError('tx ffe taps must be an array of 1..64 numbers')
            return dict(taps=[_real(x, 'tx ffe tap') for x in taps],
                        main=_integer('tx ffe main', value['main'], 0, len(taps)-1))
        tx = dict(model=_choice(t['model'], ('builtin',), 'tx model'),
                  rise=dict(kind=_choice(t['rise']['kind'], ('gaussian',), 'tx rise kind'),
                            t20_80_s=_real(t['rise']['t20_80_s'], 't20_80_s', low=0, low_open=True)),
                  ffe=_nullable(t['ffe'], ffe))
        if 'edge_jitter' in t:      # optional: absent documents keep their bytes
            tx['edge_jitter'] = _edge_jitter(t['edge_jitter'], 'tx edge_jitter')

        r = data['rx']
        _keys(r, ('ctle', 'dfe'), where='rx')

        def ctle(value):
            _keys(value, ('dc_gain_db', 'fz_hz', 'fp1_hz', 'fp2_hz'), ('dc_gain2_db', 'f_lf_hz'),
                  where='rx ctle')
            out = dict(dc_gain_db=_real(value['dc_gain_db'], 'dc_gain_db', low=-60, high=60),
                       **{key: _real(value[key], key, low=0, low_open=True)
                          for key in ('fz_hz', 'fp1_hz', 'fp2_hz')})
            if ('dc_gain2_db' in value) != ('f_lf_hz' in value):
                raise ValueError('rx ctle dc_gain2_db and f_lf_hz go together')
            if 'dc_gain2_db' in value:  # optional second form: absent documents keep their bytes
                out['dc_gain2_db'] = _real(value['dc_gain2_db'], 'dc_gain2_db', low=-60, high=60)
                out['f_lf_hz'] = _real(value['f_lf_hz'], 'f_lf_hz', low=0, low_open=True)
            return out

        def dfe(value):
            _keys(value, ('taps', 'phase'), ('limit',), where='rx dfe')
            out = dict(taps=_integer('rx dfe taps', value['taps'], 1, MAX_POST_CURSORS),
                       phase=_choice(value['phase'], ('main-cursor',), 'rx dfe phase'))
            if 'limit' in value:        # optional b_max: absent documents keep their bytes
                limit = value['limit']
                if isinstance(limit, list):
                    if len(limit) != out['taps']:
                        raise ValueError('rx dfe limit must be one number or one per tap')
                    out['limit'] = [_real(x, 'rx dfe limit', low=0) for x in limit]
                else:
                    out['limit'] = _real(limit, 'rx dfe limit', low=0)
            return out
        rx = dict(ctle=_nullable(r['ctle'], ctle), dfe=_nullable(r['dfe'], dfe))

        d = data['time_domain']
        _keys(d, ('window_ui', 'pre_ui', 'post_cursors', 'dc', 'band_taper', 'causality',
                  'passivity'), where='time_domain')
        time_domain = dict(window_ui=_integer('window_ui', d['window_ui'], 2),
                           pre_ui=_integer('pre_ui', d['pre_ui'], 0),
                           post_cursors=_integer('post_cursors', d['post_cursors'], 0,
                                                 MAX_POST_CURSORS),
                           dc=_choice(d['dc'], ('given', 'extrapolate', 'model'), 'dc'),
                           band_taper=_real(d['band_taper'], 'band_taper', low=0, high=1,
                                            high_open=True),
                           causality=_choice(d['causality'], ('report',), 'causality'),
                           passivity=_choice(d['passivity'], ('report',), 'passivity'))
        if time_domain['pre_ui'] >= time_domain['window_ui']:
            raise ValueError('pre_ui must be smaller than window_ui')
        if rx['dfe'] is not None and rx['dfe']['taps'] > time_domain['post_cursors']:
            raise ValueError('rx dfe taps exceed post_cursors')
        model_network = None
        if time_domain['dc'] == 'model':
            # The nested model is evaluated at 0 Hz too; refused here when it has no DC.
            model_network, decoded = with_dc_sample(network, admit=_GATED)
            frequency = np.asarray(decoded[2], dtype=float)
        elif (time_domain['dc'] == 'given') != (frequency[0] == 0):
            raise ValueError("dc must be 'given' when the network has a 0 Hz sample and "
                             "'extrapolate' when it does not")
        if len(frequency) < 2:
            raise ValueError('the network needs at least two frequencies')

        a = data['analysis']
        _keys(a, ('bit_eye', 'statistical_eye'), ('mask', 'equalization_search'), where='analysis')

        def bit(value):
            _keys(value, ('voltage_bins', 'block_bits'), where='bit_eye')
            return dict(voltage_bins=_integer('bit_eye voltage_bins', value['voltage_bins'], 2,
                                              MAX_VOLTAGE_BINS),
                        block_bits=_integer('block_bits', value['block_bits'], 1, MAX_BITS))

        def stat(value):
            _keys(value, ('target_ber', 'noise_sigma_v', 'rj_ui', 'dj_ui', 'sj_ui', 'voltage_bins',
                          'isi_oversample'), where='statistical_eye')
            return dict(target_ber=_real(value['target_ber'], 'target_ber', low=0, high=.5,
                                         low_open=True, high_open=True),
                        noise_sigma_v=_real(value['noise_sigma_v'], 'noise_sigma_v', low=0),
                        **{key: _real(value[key], key, low=0, high=1) for key in ('rj_ui', 'dj_ui', 'sj_ui')},
                        voltage_bins=_integer('statistical voltage_bins', value['voltage_bins'], 3,
                                              MAX_VOLTAGE_BINS),
                        isi_oversample=_integer('isi_oversample', value['isi_oversample'], 1, 64))
        analysis = dict(bit_eye=_nullable(a['bit_eye'], bit),
                        statistical_eye=_nullable(a['statistical_eye'], stat))
        if 'mask' in a:             # optional: absent documents keep their bytes
            _keys(a['mask'], ('shape', 'centre_ui'), where='mask')
            shape = a['mask']['shape']
            kind = shape.get('kind') if isinstance(shape, dict) else None
            if kind == 'hexagon':
                _keys(shape, ('kind', 'width_ui', 'height_v', 'flat_ui'), where='mask hexagon')
                shape = dict(kind=kind, **{key: _real(shape[key], f'mask {key}', low=0)
                                           for key in ('width_ui', 'height_v', 'flat_ui')})
                EyeMask.hexagon(shape['width_ui'], shape['height_v'], shape['flat_ui'])
            elif kind == 'polygon':
                _keys(shape, ('kind', 'points'), where='mask polygon')
                points = shape['points']
                if not isinstance(points, list) or not 3 <= len(points) <= 64 or any(
                        not isinstance(p, list) or len(p) != 2 for p in points):
                    raise ValueError('mask polygon points must be 3..64 [time_ui, voltage_v] pairs')
                shape = dict(kind=kind, points=[[_real(x, 'mask point') for x in p] for p in points])
                EyeMask(shape['points'])
            else:
                raise ValueError('mask shape kind must be hexagon or polygon')
            centre = _real(a['mask']['centre_ui'], 'mask centre_ui', low=-1, high=1)
            if analysis['bit_eye'] is None and analysis['statistical_eye'] is None:
                raise ValueError('mask needs a bit_eye or statistical_eye')
            analysis['mask'] = dict(shape=shape, centre_ui=centre)
        if 'equalization_search' in a:     # optional: absent documents keep their bytes
            q = a['equalization_search']
            _keys(q, ('ctle_dc_gain_db', 'ffe', 'objective'), SEARCH_LISTS, where='equalization_search')
            gains = q['ctle_dc_gain_db']
            if gains is not None:
                if rx['ctle'] is None:
                    raise ValueError('searching ctle_dc_gain_db needs rx.ctle for fz/fp1/fp2')
                if not isinstance(gains, list) or not gains:
                    raise ValueError('ctle_dc_gain_db must be null or a nonempty array')
                gains = [_real(g, 'ctle_dc_gain_db', low=-60, high=60) for g in gains]
            candidates = q['ffe']
            if candidates is not None:
                if not isinstance(candidates, list) or not candidates:
                    raise ValueError('equalization_search ffe must be null or a nonempty array')
                candidates = [ffe(c) for c in candidates]
            objective = _choice(q['objective'], ('peak-distortion', 'statistical'), 'objective')
            if objective == 'statistical' and analysis['statistical_eye'] is None:
                raise ValueError('the statistical objective needs analysis.statistical_eye')
            lists = {}                  # optional lists: absent documents keep their bytes
            for key in SEARCH_LISTS:
                if key not in q:
                    continue
                values = q[key]
                if values is not None:
                    if not isinstance(values, list) or not values:
                        raise ValueError(f'{key} must be null or a nonempty array')
                    if key == 'dfe_taps':
                        values = [_integer('equalization_search dfe_taps', n, 0,
                                           time_domain['post_cursors']) for n in values]
                    else:
                        if rx['ctle'] is None:
                            raise ValueError(f'searching {key} needs rx.ctle')
                        if key == 'ctle_dc_gain2_db' and 'dc_gain2_db' not in rx['ctle']:
                            raise ValueError('searching ctle_dc_gain2_db needs rx.ctle '
                                             'dc_gain2_db and f_lf_hz')
                        values = ([_real(v, key, low=-60, high=60) for v in values]
                                  if key == 'ctle_dc_gain2_db' else
                                  [_real(v, key, low=0, low_open=True) for v in values])
                lists[key] = values
            total = len(gains or [None])*len(candidates or [None])
            for values in lists.values():
                total *= len(values or [None])
            if total > MAX_SEARCH_CANDIDATES:
                raise ValueError(f'{total} equalization candidates exceed {MAX_SEARCH_CANDIDATES}')
            if (lists.get('dfe_taps') is not None and rx['dfe'] is not None
                    and isinstance(rx['dfe'].get('limit'), list)):
                raise ValueError('searching dfe_taps needs rx dfe limit as one number, not one per tap')
            analysis['equalization_search'] = dict(ctle_dc_gain_db=gains, ffe=candidates,
                                                   objective=objective, **lists)

        b = data['budgets']
        _keys(b, ('max_waveform_samples', 'max_seconds'), where='budgets')
        budgets = dict(max_waveform_samples=_integer('max_waveform_samples', b['max_waveform_samples'],
                                                     1, MAX_WAVEFORM_SAMPLES),
                       max_seconds=_real(b['max_seconds'], 'max_seconds', low=0, high=MAX_SECONDS,
                                         low_open=True))
        seeds = {tx['edge_jitter']['seed']: 'tx'} if 'edge_jitter' in tx else {}
        for i, item in enumerate(link['aggressors']):
            if 'edge_jitter' in item:
                if 'edge_jitter' not in tx:
                    raise ValueError(f'aggressor {i} edge_jitter needs tx.edge_jitter: edge jitter is '
                                     'evaluated in the edge-jitter eye; give tx.edge_jitter (all zero '
                                     'for a jitter-free victim)')
                seed = item['edge_jitter']['seed']
                if seed in seeds:
                    raise ValueError(f'aggressor {i} edge_jitter seed {seed} equals that of '
                                     f'{seeds[seed]}: equal seeds draw identical jitter, so the lanes '
                                     'would not be independent; give each lane its own seed')
                seeds[seed] = f'aggressor {i}'
            if 'timing_jitter' in item and analysis['statistical_eye'] is None:
                raise ValueError(f'aggressor {i} timing_jitter needs analysis.statistical_eye: only '
                                 'the statistical eye uses it')
        window = time_domain['window_ui']*spui
        waveform = count*spui if analysis['bit_eye'] is not None else 0
        if 'edge_jitter' in tx:
            for i, item in enumerate(link['aggressors']):
                if 'bit_rate_bps' in item:
                    continue            # free-running: evaluated at the victim sample times
                _, agg_count = _pattern(item['pattern'], f'aggressor {i} pattern')
                if signal['modulation'] == 'pam4':
                    agg_count = (agg_count+agg_count % 2*agg_count)//2
                if count % agg_count:
                    raise ValueError(
                        f'edge_jitter with synchronous aggressor {i}: its {agg_count} symbols must '
                        f'divide the victim pattern\'s {count} so that one victim period is a '
                        'steady state; repeat or shorten its pattern, or give it bit_rate_bps')
            waveform = count*spui
            if count*(count*spui//2+1) > _EDGE_TERMS:
                raise ValueError(f'edge_jitter over {count} symbols needs more than '
                                 f'{_EDGE_TERMS} edge-frequency terms; use a shorter pattern')
        if max(window, waveform) > budgets['max_waveform_samples']:
            raise ValueError(f'{max(window, waveform)} waveform samples exceed '
                             f'max_waveform_samples = {budgets["max_waveform_samples"]}')

        self._data = dict(schema=SCHEMA, network=network, signal=signal, link=link, tx=tx, rx=rx,
                          time_domain=time_domain, analysis=analysis, budgets=budgets)
        self._frequency = frequency
        self._ports = ports
        self._model_network = model_network

    @property
    def frequency(self):
        return self._frequency.copy()

    @property
    def port_names(self):
        return self._ports

    @classmethod
    def from_dict(cls, data):
        out = cls.__new__(cls)
        out._assign(data)
        return out

    @classmethod
    def loads(cls, text):
        return cls.from_dict(json.loads(text, object_pairs_hook=_unique_object,
                                        parse_constant=_reject_number, parse_float=_float))

    def dumps(self):
        return json.dumps(self._data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)

    def to_dict(self):
        return json.loads(self.dumps())

    # -- calculation ------------------------------------------------------
    def analyze(self, *, max_evaluations=128, _lanes=None):
        """Run the eye; field extraction frequencies count against max_evaluations.

        Raises EyeCancelled when ``budgets.max_seconds`` runs out between
        bit blocks or statistical phases.
        """
        budget = _integer('max_evaluations', max_evaluations, 2, 10000)
        data = self._data
        if _needs_fields(data['network']) and len(self._frequency) > budget:
            raise ValueError('eye network frequency count exceeds max_evaluations before any field solve')
        start = _time.perf_counter()          # not monotonic: 15.6 ms ticks on Windows (see eye_diagram._clock)
        limit = data['budgets']['max_seconds']

        def remaining():
            left = limit-(_time.perf_counter()-start)
            if left <= 0:
                raise EyeCancelled(f'eye calculation exceeded max_seconds = {limit:g}')
            return left

        source = _network_input(self._model_network if self._model_network is not None
                                else data['network'], admit=_GATED)[0]
        if isinstance(source, LineNetwork):
            network, extraction = source, None
        else:
            extraction = source.analyze()
            network = extraction if isinstance(extraction, LineNetwork) else extraction.network
        if network.port_names != self._ports or not np.array_equal(network.frequency, self._frequency):
            raise ValueError('network extraction changed the saved frequencies or ports')
        if network.basis != 'single-ended':
            raise ValueError('the eye network must be single-ended')
        s, link, td = data['signal'], data['link'], data['time_domain']
        grid = TimeGrid.from_bit_rate(s['bit_rate_bps'], s['samples_per_ui'], td['window_ui'],
                                      td['pre_ui'])
        f = grid.frequency
        search = None
        if 'equalization_search' in data['analysis']:
            search, data = self._search(network, grid, data, remaining)
        shaping = _shaping(data, grid)
        ffe = data['tx']['ffe']
        if _lanes is not None:
            # Internal (sipi.ibis_ami_eye): every lane's impulse leaves with the transmitter
            # rise only; _lanes(grid, impulses) returns the final pulses, equalized there.
            if (search is not None or 'edge_jitter' in data['tx']
                    or any('bit_rate_bps' in item for item in link['aggressors'])):
                raise ValueError('external equalization needs no equalization_search, edge_jitter '
                                 'or free-running aggressor')
            shaping, ffe = gaussian_limit(f, data['tx']['rise']['t20_80_s']).spectrum, None

        def pulse_of(drive, grid=grid, shaping=shaping):
            f = grid.frequency
            transfer = terminated_transfer(network, drive=drive, observe=link['observe'],
                                           terminations=link['terminations_ohms'])
            resampled = resample_transfer(network.frequency, transfer.transfer, grid,
                                          dc=_engine_dc(td['dc']), band_taper=td['band_taper'])
            spectrum = resampled.transfer*shaping
            if resampled.data_band < grid.nyquist:
                edge = min(np.searchsorted(f, resampled.data_band*(1-td['band_taper'])), len(f)-1)
                band_edge = float(np.abs(spectrum[edge])/np.max(np.abs(spectrum)))
            else:
                band_edge = 0.
            pulse = pulse_response(grid, spectrum)
            if ffe is not None:
                pulse = tx_ffe(pulse, ffe['taps'], ffe['main'])
            return transfer, resampled, spectrum, pulse, band_edge

        transfer, resampled, spectrum, pulse, band_edge = pulse_of(link['drive'])
        causality = causality_report(impulse_response(grid, spectrum))
        pam4 = s['modulation'] == 'pam4'
        inner = s['pam4']['inner_level'] if pam4 else 1/3
        lanes = None
        if _lanes is not None:
            drives = [item['drive'] for item in link['aggressors']]
            lanes = list(_lanes(grid, [impulse_response(grid, spectrum)]
                                + [impulse_response(grid, pulse_of(d)[2]) for d in drives]))
            pulse = lanes.pop(0)
        aggressors = _build_aggressors(network, grid, data, pulses=lanes)
        diagnostics = network_diagnostics(network)
        names = network.port_names
        pair = (len(names) == 4 and names[0].startswith('near:') and names[1].startswith('near:')
                and names[2] == 'far:'+names[0][5:] and names[3] == 'far:'+names[1][5:]
                and np.all(network.z_ref == network.z_ref[0]))
        conversion = mode_conversion(network) if pair else None
        amplitude = s['swing_v']/2
        taps = 0 if data['rx']['dfe'] is None else data['rx']['dfe']['taps']
        common = dict(amplitude=amplitude, dfe_taps=taps, aggressors=aggressors,
                      post_cursors=td['post_cursors'], **_dfe_limit_of(data))
        table = cursors(pulse, post_cursors=td['post_cursors'])
        level_options = dict(inner_level=inner) if pam4 else {}
        mask_options = {}
        if 'mask' in data['analysis']:
            shape = data['analysis']['mask']['shape']
            mask_options = dict(mask=(EyeMask.hexagon(shape['width_ui'], shape['height_v'],
                                                      shape['flat_ui'])
                                      if shape['kind'] == 'hexagon' else EyeMask(shape['points'])),
                                mask_centre_ui=data['analysis']['mask']['centre_ui'])
        worst = (pam4_peak_distortion if pam4 else peak_distortion)(pulse, **level_options, **common)
        bit = stat = None
        options = data['analysis']
        if options['bit_eye'] is not None:
            bit = (pam4_bit_eye if pam4 else bit_eye)(
                pulse, _pattern_bits(s['pattern']), voltage_bins=options['bit_eye']['voltage_bins'],
                block_bits=options['bit_eye']['block_bits'], max_seconds=remaining(),
                **level_options, **mask_options, **common)
        if options['statistical_eye'] is not None:
            o = options['statistical_eye']
            stat = (pam4_statistical_eye if pam4 else statistical_eye)(
                pulse, noise_sigma=o['noise_sigma_v'], rj=o['rj_ui'], dj=o['dj_ui'],
                sj=o['sj_ui'], voltage_bins=o['voltage_bins'], isi_oversample=o['isi_oversample'],
                target_ber=o['target_ber'], max_seconds=remaining(), **level_options,
                **mask_options, **common)
        jitter_eye = None
        if 'edge_jitter' in data['tx']:
            jitter_eye = self._edge_jitter_eye(data, network, transfer,
                                               shaping_of=lambda g: _shaping(data, g),
                                               worst=worst, remaining=remaining,
                                               aggressors=aggressors)
        return EyeResult(self.dumps(), network, extraction, grid, transfer, resampled, pulse, table,
                         diagnostics, causality, conversion, worst, bit, stat,
                         tuple(item['name'] for item in link['aggressors']), band_edge, jitter_eye,
                         search)

    def _search(self, network, grid, data, remaining):
        """Run the equalization search; return it and the data with the best setting."""
        q, s, td, link = (data['analysis']['equalization_search'], data['signal'],
                          data['time_domain'], data['link'])
        transfer = terminated_transfer(network, drive=link['drive'], observe=link['observe'],
                                       terminations=link['terminations_ohms'])
        base = resample_transfer(network.frequency, transfer.transfer, grid, dc=_engine_dc(td['dc']),
                                 band_taper=td['band_taper']).transfer
        current = data['tx']['ffe'] or dict(taps=[1.], main=0)
        # With any zero, pole or second-form list the CTLE is searched as whole settings: the
        # Cartesian grid of the saved values and the lists, dc_gain_db slowest.
        settings = None
        if any(q.get(key) is not None for key in _CTLE_SEARCH):
            saved = data['rx']['ctle']
            axes = [('dc_gain_db', q['ctle_dc_gain_db'] or [saved['dc_gain_db']])]
            axes += [(field, q.get(key) or [saved[field]]) for key, field in _CTLE_SEARCH.items()
                     if field in saved]
            settings = []
            for values in itertools.product(*(v for _, v in axes)):
                ctle = dict(saved, **dict(zip((k for k, _ in axes), values)))
                settings.append(CtleSetting(ctle['dc_gain_db'], ctle['fz_hz'], ctle['fp1_hz'],
                                            ctle['fp2_hz'], ctle.get('dc_gain2_db'),
                                            ctle.get('f_lf_hz')))

        def trial_data(gain, taps=None, main=None):
            trial = copy.deepcopy(data)
            if isinstance(gain, CtleSetting):
                trial['rx']['ctle'].update(_ctle_fields(gain, trial['rx']['ctle']))
            elif gain is not None:
                trial['rx']['ctle']['dc_gain_db'] = gain
            if taps is not None:
                trial['tx']['ffe'] = dict(taps=list(taps), main=main)
            return trial

        def make_pulse(gain):
            return pulse_response(grid, base*_shaping(trial_data(gain), grid))

        def make_aggressors(gain, taps, main):
            # Every lane shares the receiver CTLE and the transmitter FFE.
            return _build_aggressors(network, grid, trial_data(gain, taps, main))
        pam4 = s['modulation'] == 'pam4'
        o = data['analysis']['statistical_eye']
        statistical = None if o is None else dict(
            noise_sigma=o['noise_sigma_v'], rj=o['rj_ui'], dj=o['dj_ui'], sj=o['sj_ui'],
            voltage_bins=o['voltage_bins'], isi_oversample=o['isi_oversample'],
            target_ber=o['target_ber'])
        result = search_equalization(
            make_pulse, ctle_dc_gains_db=[None] if settings else q['ctle_dc_gain_db'] or [None],
            ctle=settings, dfe_tap_counts=q.get('dfe_taps'),
            ffe=[(c['taps'], c['main']) for c in (q['ffe'] or [current])],
            objective=q['objective'], modulation=s['modulation'],
            inner_level=s['pam4']['inner_level'] if pam4 else 1/3, amplitude=s['swing_v']/2,
            dfe_taps=0 if data['rx']['dfe'] is None else data['rx']['dfe']['taps'],
            **_dfe_limit_of(data),
            post_cursors=td['post_cursors'], statistical=statistical, max_seconds=remaining(),
            make_aggressors=make_aggressors if link['aggressors'] else None)
        best = result.best_candidate
        chosen = copy.deepcopy(data)
        if best.ctle is not None:
            chosen['rx']['ctle'].update(_ctle_fields(best.ctle, chosen['rx']['ctle']))
        elif best.ctle_dc_gain_db is not None:
            chosen['rx']['ctle']['dc_gain_db'] = best.ctle_dc_gain_db
        if best.dfe_taps is not None:
            limit = {} if data['rx']['dfe'] is None or 'limit' not in data['rx']['dfe'] else {
                'limit': data['rx']['dfe']['limit']}
            chosen['rx']['dfe'] = (None if best.dfe_taps == 0 else
                                   dict(taps=best.dfe_taps, phase='main-cursor', **limit))
        if q['ffe'] is not None or data['tx']['ffe'] is not None:
            chosen['tx']['ffe'] = dict(taps=list(best.ffe_taps), main=best.ffe_main)
        return result, chosen

    def _edge_jitter_eye(self, data, network, transfer, *, shaping_of, worst, remaining,
                         aggressors=()):
        """Exact transmitted-edge jitter over one pattern period. Synchronous
        aggressors are superposed on the same period grid, free-running ones are
        evaluated at the victim sample times; an aggressor's own ``edge_jitter``
        moves its edges, drawn from its own generator."""
        s, td, e = data['signal'], data['time_domain'], data['tx']['edge_jitter']
        pam4 = s['modulation'] == 'pam4'
        bits = _pattern_bits(s['pattern'])
        if pam4:
            index = pam4_symbols(bits)
            levels = pam4_levels(s['pam4']['inner_level'])
        else:
            index, levels = bits.astype(np.int8), np.array([-1., 1.])
        n = len(index)
        grid = TimeGrid.from_bit_rate(s['bit_rate_bps'], s['samples_per_ui'], n, 0)
        spectrum = resample_transfer(network.frequency, transfer.transfer, grid, dc=_engine_dc(td['dc']),
                                     band_taper=td['band_taper']).transfer*shaping_of(grid)
        amplitude = s['swing_v']/2
        symbols = amplitude*levels[index]
        ffe = data['tx']['ffe']
        if ffe is not None:
            symbols = sum(w*np.roll(symbols, i-ffe['main']) for i, w in enumerate(ffe['taps']))
        jitter = _jitter_draws(e, np.arange(n), s['bit_rate_bps'])
        wave = edge_jitter_waveform(grid, spectrum, symbols, jitter, max_seconds=remaining())
        pulse = pulse_response(grid, spectrum)
        if ffe is not None:
            pulse = tx_ffe(pulse, ffe['taps'], ffe['main'])
        peak = int(np.argmax(pulse.values))
        spui = grid.samples_per_ui
        total = wave.values.copy()
        crosstalk = None
        link = data['link']
        for item, agg in zip(link['aggressors'], aggressors):
            moved = item.get('edge_jitter')
            if moved is not None and not (moved['rj_ui'] or moved['dj_ui'] or moved['sj_ui']):
                moved = None            # all zero: the unjittered path, bit for bit
            if isinstance(agg, AsyncAggressor):
                times = (np.arange(n)[None, :]*grid.unit_interval
                         + (peak+np.arange(-spui, spui))[:, None]*grid.dt)
                if moved is None:
                    term = _async_wave(_async_terms([agg])[0], times)
                else:
                    # Each edge moves by its own draw [aggressor UI], drawn in order from the
                    # earliest aggressor symbol that reaches the victim period.
                    term = _async_jittered_wave(
                        _async_terms([agg])[0], times,
                        lambda k, e=moved, rate=item['bit_rate_bps']: _jitter_draws(e, k, rate),
                        10*moved['rj_ui']+moved['dj_ui']/2+moved['sj_ui'])
                crosstalk = term if crosstalk is None else crosstalk+term
                continue
            h = terminated_transfer(network, drive=item['drive'], observe=link['observe'],
                                    terminations=link['terminations_ohms'])
            agg_spectrum = resample_transfer(network.frequency, h.transfer, grid, dc=_engine_dc(td['dc']),
                                             band_taper=td['band_taper']).transfer*shaping_of(grid)
            agg_bits = _pattern_bits(item['pattern'])
            agg_index = pam4_symbols(agg_bits) if pam4 else agg_bits.astype(np.int8)
            agg_symbols = item['swing_v']/2*levels[np.resize(agg_index, n)]
            if ffe is not None:
                agg_symbols = sum(w*np.roll(agg_symbols, i-ffe['main'])
                                  for i, w in enumerate(ffe['taps']))
            agg_jitter = None if moved is None else _jitter_draws(moved, np.arange(n),
                                                                  s['bit_rate_bps'])
            agg_wave = edge_jitter_waveform(grid, agg_spectrum, agg_symbols, agg_jitter,
                                            max_seconds=remaining())
            total += np.roll(agg_wave.values, agg.offset)
        wave = TimeResponse(grid, wave.time, total, 'waveform')
        weights = worst.dfe_weights
        eyes = waveform_eye(wave, index, peak, dfe=(weights, levels) if len(weights) else None,
                            crosstalk=crosstalk)
        return dict(eyes=eyes, jitter=jitter, symbols=n)


def _aggressor_pulse(network, data, drive, grid):
    """An aggressor's received pulse on ``grid`` with the document's shaping and FFE."""
    link, td, ffe = data['link'], data['time_domain'], data['tx']['ffe']
    h = terminated_transfer(network, drive=drive, observe=link['observe'],
                            terminations=link['terminations_ohms'])
    resampled = resample_transfer(network.frequency, h.transfer, grid, dc=_engine_dc(td['dc']),
                                  band_taper=td['band_taper'])
    pulse = pulse_response(grid, resampled.transfer*_shaping(data, grid))
    return pulse if ffe is None else tx_ffe(pulse, ffe['taps'], ffe['main'])


def _build_aggressors(network, grid, data, pulses=None):
    """Aggressor objects of a document (its CTLE and FFE apply to every lane); ``pulses``,
    when given, are the synchronous aggressors' final pulses in document order."""
    s, td = data['signal'], data['time_domain']
    pam4 = s['modulation'] == 'pam4'
    inner = s['pam4']['inner_level'] if pam4 else 1/3
    out = []
    for item in data['link']['aggressors']:
        if 'bit_rate_bps' in item:
            ratio = item['bit_rate_bps']/s['bit_rate_bps']
            window = max(2, int(np.ceil(td['window_ui']*ratio)))
            agg_grid = TimeGrid.from_bit_rate(item['bit_rate_bps'], s['samples_per_ui'], window,
                                              min(int(np.ceil(td['pre_ui']*ratio)), window-1))
            out.append(AsyncAggressor(_aggressor_pulse(network, data, item['drive'], agg_grid),
                                      _pattern_bits(item['pattern']),
                                      start=item['offset_ui']/s['bit_rate_bps'],
                                      amplitude=item['swing_v']/2, modulation=s['modulation'],
                                      inner_level=inner, **_timing_of(item)))
            continue
        out.append(Aggressor(_aggressor_pulse(network, data, item['drive'], grid) if pulses is None
                             else pulses[len(out)],
                             _pattern_bits(item['pattern']),
                             offset=int(round(item['offset_ui']*s['samples_per_ui'])),
                             amplitude=item['swing_v']/2, modulation=s['modulation'],
                             inner_level=inner, **_timing_of(item)))
    return out


def _aggressor_jitter_notes(aggressors):
    """One note per aggressor jitter field: which eye uses it, or that it has no effect.
    Empty when no aggressor has one, so such documents keep their results."""
    notes = []
    for item in aggressors:
        name = item['name']
        if 'edge_jitter' in item:
            notes.append(f'aggressor {name!r}: edge_jitter is used by the edge-jitter eye only')
        if 'timing_jitter' in item:
            notes.append(f'aggressor {name!r}: timing_jitter has no effect: a free-running '
                         'aggressor\'s phase is already uniform in the statistical eye'
                         if 'bit_rate_bps' in item else
                         f'aggressor {name!r}: timing_jitter is used by the statistical eye only')
    return notes


def _timing_of(item):
    """``timing_jitter`` keyword of an aggressor entry (empty when absent)."""
    t = item.get('timing_jitter')
    return {} if t is None else dict(timing_jitter=(t['rj_ui'], t['dj_ui'], t['sj_ui']))


def _dfe_limit_of(data):
    """The ``dfe_limit`` keyword of the saved rx.dfe: empty when there is no limit, so a
    document without one calls the eye functions exactly as before."""
    dfe = data['rx']['dfe']
    return {} if dfe is None or 'limit' not in dfe else {'dfe_limit': dfe['limit']}


def _ctle_fields(setting, saved):
    """The rx.ctle fields of a CtleSetting (the second-form ones only when the saved CTLE has them)."""
    out = dict(dc_gain_db=setting.dc_gain_db, fz_hz=setting.fz, fp1_hz=setting.fp1,
               fp2_hz=setting.fp2)
    if 'dc_gain2_db' in saved:
        out.update(dc_gain2_db=setting.dc_gain2_db, f_lf_hz=setting.f_lf)
    return out


def _shaping(data, grid):
    """Transmitter Gaussian rise times the optional CTLE on a grid's frequencies."""
    f = grid.frequency
    shaping = gaussian_limit(f, data['tx']['rise']['t20_80_s']).spectrum
    ctle = data['rx']['ctle']
    if ctle is not None:
        shaping = shaping*ctle_spectrum(f, dc_gain_db=ctle['dc_gain_db'], fz=ctle['fz_hz'],
                                        fp1=ctle['fp1_hz'], fp2=ctle['fp2_hz'],
                                        dc_gain2_db=ctle.get('dc_gain2_db'),
                                        f_lf=ctle.get('f_lf_hz'))
    return shaping


def _candidate(c):
    """One search candidate; the whole CTLE and the DFE tap count only when they were searched."""
    out = dict(ctle_dc_gain_db=c.ctle_dc_gain_db, ffe_taps=list(c.ffe_taps), ffe_main=c.ffe_main,
               height_v=c.height, width_ui=c.width)
    if c.ctle is not None:
        out['ctle'] = _ctle_fields(c.ctle, {} if c.ctle.dc_gain2_db is None else {'dc_gain2_db': 0})
    if c.dfe_taps is not None:
        out['dfe_taps'] = c.dfe_taps
    return out


def _mask(m):
    return dict(centre_phase_ui=m.centre_phase_ui, centre_v=m.centre_v, violations=m.violations,
                margin_v=m.margin_v, passed=m.passed)


def _list(value):
    data = np.asarray(value)
    if not np.all(np.isfinite(data)):
        raise ValueError('eye result contains nonfinite numbers')
    return data.tolist()


@dataclass(frozen=True)
class EyeResult:
    """Retained input and every stage of one eye calculation.

    ``input_json`` is the canonical saved document; ``network`` the evaluated
    LineNetwork and ``extraction`` the field-extraction result it came from
    (None for a saved network); ``grid`` the TimeGrid; ``transfer`` the
    terminated transfer and ``resampled`` it on the grid's frequencies;
    ``pulse`` the received pulse response (V, time in s) and ``cursors`` its
    cursor table; ``network_diagnostics``, ``causality`` and
    ``mode_conversion`` (None unless the network is a single pair) the checks
    of the network and impulse; ``peak_distortion``, ``bit_eye`` and
    ``statistical_eye`` the eyes (None when not asked for), heights in V and
    widths in UI; ``aggressor_names`` the crosstalk lanes;
    ``band_edge_fraction`` the dimensionless shaped-transfer magnitude at the
    band taper; ``edge_jitter_eye`` the exact edge-jitter eye and
    ``equalization_search`` the search, each None when not asked for.
    ``to_dict`` gives the JSON result recorded by common execution; arrays are
    lists and names carry units. It raises ValueError when a result holds a
    nonfinite number.

    Example: docs/packages/sipi/eye_document.md runs EyeDocument.analyze, which
    returns it.
    """
    input_json: str
    network: LineNetwork
    extraction: object | None
    grid: TimeGrid
    transfer: TerminatedTransfer
    resampled: ResampledTransfer
    pulse: TimeResponse
    cursors: Cursors
    network_diagnostics: NetworkDiagnostics
    causality: CausalityReport
    mode_conversion: ModeConversion | None
    peak_distortion: PeakDistortion | Pam4PeakDistortion
    bit_eye: BitEye | Pam4BitEye | None
    statistical_eye: StatisticalEye | Pam4StatisticalEye | None
    aggressor_names: tuple[str, ...]
    band_edge_fraction: float = 0.
    edge_jitter_eye: dict | None = None
    equalization_search: EqualizationSearch | None = None

    def to_dict(self):
        g, r, c, n = self.grid, self.resampled, self.causality, self.network_diagnostics
        warnings = list(n.warnings)+list(c.warnings)
        saved = json.loads(self.input_json)
        dc_method, notes = r.dc_method, list(r.notes)
        if saved['time_domain']['dc'] == 'model':
            dc_method = 'model'
            notes.insert(0, 'DC from the network model evaluated at 0 Hz')
        elif r.dc_method == 'extrapolate' and has_surface_conductor(saved['network']):
            notes.append(SURFACE_DC_NOTE)
        notes += _aggressor_jitter_notes(saved['link']['aggressors'])
        if self.band_edge_fraction > BAND_EDGE_WARNING:
            warnings.append(f'the shaped transfer is still {self.band_edge_fraction:.3g} of its '
                            f'maximum where the data band ends ({r.data_band:.6g} Hz): the band '
                            'edge rings through the window; extend the data band or slow the rise.')
        if r.dc_method == 'extrapolate':
            gap = extrapolated_band_message(self.network.frequency[0], g.unit_interval)
            if gap:
                warnings.append(gap+'.')
        diagnostics = dict(
            passivity_max_sigma=n.passivity_max_sigma, reciprocity_max=n.reciprocity_max,
            dc_value=r.dc_value, dc_method=dc_method, fitted_delay_s=r.fitted_delay,
            data_band_hz=r.data_band, nyquist_hz=r.nyquist,
            band_edge_fraction=self.band_edge_fraction,
            precursor_energy_fraction=c.precursor_energy_fraction,
            precursor_area_fraction=c.precursor_area_fraction,
            window_tail_energy_fraction=c.window_tail_energy_fraction,
            terminal_condition_max=float(np.max(self.transfer.condition_number)),
            max_abs_scd21=None if self.mode_conversion is None else self.mode_conversion.max_abs_scd21,
            max_abs_sdc21=None if self.mode_conversion is None else self.mode_conversion.max_abs_sdc21,
            corrections_applied=[], notes=notes, warnings=warnings)

        def metrics(m):
            return dict(phase_ui=_list(m.phase), heights_v=_list(m.heights),
                        best_phase_ui=m.best_phase, height_v=m.height, width_ui=m.width)
        table = self.cursors
        phase0 = g.samples_per_ui
        out = dict(
            model='nrz-terminated-pulse',
            grid=dict(unit_interval_s=g.unit_interval, dt_s=g.dt, samples_per_ui=g.samples_per_ui,
                      window_ui=g.window_ui, pre_ui=g.pre_ui, nyquist_hz=g.nyquist),
            diagnostics=diagnostics,
            pulse=dict(time_s=_list(self.pulse.time), response_v_per_v=_list(self.pulse.values),
                       main_cursor_index=table.peak,
                       cursors=dict(lags=_list(table.lags),
                                    response_v_per_v=_list(table.values[phase0]))),
            bit_eye=None, statistical_eye=None, aggressors=list(self.aggressor_names))
        w = self.peak_distortion
        if isinstance(w, Pam4PeakDistortion):     # lower, middle and upper eyes
            out['peak_distortion'] = dict(eyes=[metrics(m) for m in w.eyes],
                                          dfe_weights_v=_list(w.dfe_weights))
        else:
            out['peak_distortion'] = dict(metrics(w.metrics), dfe_weights_v=_list(w.dfe_weights))
        b = self.bit_eye
        if isinstance(b, Pam4BitEye):
            out['bit_eye'] = dict(eyes=[metrics(m) for m in b.eyes], symbols=b.symbols,
                                  levels_v=_list(b.levels), histogram=_list(b.histogram),
                                  voltage_edges_v=_list(b.voltage_edges),
                                  dfe_weights_v=_list(b.dfe_weights))
        elif b is not None:
            out['bit_eye'] = dict(metrics(b.metrics), bits=b.bits, histogram=_list(b.histogram),
                                  voltage_edges_v=_list(b.voltage_edges),
                                  dfe_weights_v=_list(b.dfe_weights))
        if self.edge_jitter_eye is not None:
            j = self.edge_jitter_eye
            eyes = [metrics(m) for m in j['eyes']]
            out['edge_jitter_eye'] = dict(eyes=eyes, symbols=j['symbols'],
                                          rms_jitter_ui=float(np.sqrt(np.mean(j['jitter']**2))),
                                          peak_jitter_ui=float(np.max(np.abs(j['jitter']))),
                                          method='exact-edge-phase')
        e = self.statistical_eye
        if isinstance(e, Pam4StatisticalEye):
            out['statistical_eye'] = dict(phase_ui=_list(e.phase), voltage_v=_list(e.voltage),
                                          ber=_list(e.ber), target_ber=e.target_ber,
                                          eyes=[dict(best_phase_ui=o.best_phase, height_v=o.height,
                                                     width_ui=o.width) for o in e.eyes],
                                          levels_v=_list(e.levels), dfe_weights_v=_list(e.dfe_weights))
        elif e is not None:
            out['statistical_eye'] = dict(phase_ui=_list(e.phase), voltage_v=_list(e.voltage),
                                          ber=_list(e.ber), target_ber=e.target_ber,
                                          best_phase_ui=e.best_phase, height_v=e.height,
                                          width_ui=e.width, dfe_weights_v=_list(e.dfe_weights))
        if self.equalization_search is not None:
            q = self.equalization_search
            out['equalization_search'] = dict(
                objective=q.objective, best=q.best,
                candidates=[_candidate(c) for c in q.candidates])
        for key, eye in (('bit_eye', self.bit_eye), ('statistical_eye', self.statistical_eye)):
            if eye is not None and getattr(eye, 'mask', None) is not None:
                out[key]['mask'] = _mask(eye.mask)
            if eye is not None and getattr(eye, 'masks', None) is not None:
                out[key]['masks'] = [_mask(m) for m in eye.masks]
        return json.loads(json.dumps(out, allow_nan=False))
