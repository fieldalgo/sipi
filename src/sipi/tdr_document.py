# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Saved TDR/TDT step response, ``sipi.tdr/1``; no file, network or process I/O.

The document names a ``sipi.circuit/1`` network object (as ``sipi.eye/1``
does), the measurement (TDR at one port or TDT between two, single-ended or
mixed-mode), the Gaussian rise, the time grid and an optional velocity for a
distance axis. Parsing and validation never mesh or solve fields; budgets are
checked before any calculation. It calls the experimental ``sipi.tdr``
functions unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import math
import time as _time

import numpy as np

from ._validation import _keys, _unique_object, _json_copy, _integer, _reject_number, _float
from .circuit_document import _GATED, _network_input
from .model_dc import with_dc_sample, has_surface_conductor, SURFACE_DC_NOTE
from .eye_document import _real, _choice, MAX_SECONDS
from .network import LineNetwork
from .tdr import tdr, tdt, StepResponse, MAX_PEEL_LAYERS

__all__ = ['TdrDocument', 'TdrResult', 'TdrCancelled', 'MAX_TIME_SAMPLES']

SCHEMA = 'sipi.tdr/1'
MAX_TIME_SAMPLES = 2**22
_FIELD_KINDS = ('transmission-line', 'volume-line', 'network-transform', 'network-assembly')
_MIXED = ('d_near', 'd_far', 'c_near', 'c_far')


class TdrCancelled(RuntimeError):
    """The calculation exceeded budgets.max_seconds.

    Example: docs/packages/sipi/tdr.md describes when TdrCancelled is raised.
    """


class TdrDocument:
    """``sipi.tdr/1``: a saved TDR or TDT of one network. All fields are explicit.

    ``network`` is the saved network input (a ``sipi.network/1`` document, a
    Touchstone or model document, or a field extraction); ``measurement``
    (kind, basis and ports), ``rise`` (Gaussian 20-80 % rise time in s),
    ``time_domain`` (time step, duration and pre-time in s, DC handling, band
    taper),
    ``distance`` (velocity in m/s or effective permittivity, or none) and
    ``budgets`` (time samples, time in seconds) are the JSON blocks of
    docs/packages/sipi/tdr.md, which gives every field, unit and limit.

    Raises ValueError for a field that fails validation, for example
    "unsupported tdr schema" or "mixed-mode needs a four-port network"; a JSON
    value of the wrong type raises TypeError. ``analyze`` raises TdrCancelled
    when ``budgets.max_seconds`` has run out.
    """

    def __init__(self, network, *, measurement, rise, time_domain, distance, budgets):
        self._assign(dict(schema=SCHEMA, network=network, measurement=measurement, rise=rise,
                          time_domain=time_domain, distance=distance, budgets=budgets))

    def _assign(self, data):
        data = _json_copy(data)
        # layer_peeling is optional: documents without it keep their bytes.
        _keys(data, ('schema', 'network', 'measurement', 'rise', 'time_domain', 'distance', 'budgets'),
              ('layer_peeling',), where='tdr document')
        if data['schema'] != SCHEMA:
            raise ValueError('unsupported tdr schema')
        source, network, frequency, ports = _network_input(data['network'], admit=_GATED)
        ports = tuple(ports)
        frequency = np.asarray(frequency, dtype=float)

        m = data['measurement']
        kind = m.get('kind') if isinstance(m, dict) else None
        _keys(m, ('kind', 'basis') + (('port',) if kind == 'tdr' else ('input_port', 'output_port')),
              where='measurement')
        kind = _choice(kind, ('tdr', 'tdt'), 'measurement kind')
        basis = _choice(m['basis'], ('single-ended', 'mixed-mode'), 'measurement basis')
        if basis == 'mixed-mode':
            if len(ports) != 4:
                raise ValueError('mixed-mode needs a four-port network ordered near+, near-, far+, far-')
            names = _MIXED
        else:
            names = ports
        chosen = (m['port'],) if kind == 'tdr' else (m['input_port'], m['output_port'])
        for port in chosen:
            if not isinstance(port, str) or port not in names:
                raise ValueError(f'measurement port must be one of {", ".join(names)}')
        measurement = dict(kind=kind, basis=basis)
        if kind == 'tdr':
            measurement['port'] = m['port']
        else:
            measurement.update(input_port=m['input_port'], output_port=m['output_port'])

        r = data['rise']
        _keys(r, ('kind', 't20_80_s'), where='rise')
        rise = dict(kind=_choice(r['kind'], ('gaussian',), 'rise kind'),
                    t20_80_s=_real(r['t20_80_s'], 't20_80_s', low=0, low_open=True))

        t = data['time_domain']
        _keys(t, ('dt_s', 'duration_s', 'pre_time_s', 'dc', 'band_taper'), where='time_domain')
        time_domain = dict(dt_s=_real(t['dt_s'], 'dt_s', low=0, low_open=True),
                           duration_s=_real(t['duration_s'], 'duration_s', low=0, low_open=True),
                           pre_time_s=_real(t['pre_time_s'], 'pre_time_s', low=0),
                           dc=_choice(t['dc'], ('given', 'extrapolate', 'model'), 'dc'),
                           band_taper=_real(t['band_taper'], 'band_taper', low=0, high=1, high_open=True))
        if time_domain['pre_time_s'] >= time_domain['duration_s']:
            raise ValueError('pre_time_s must be shorter than duration_s')
        model_network = None
        if time_domain['dc'] == 'model':
            # The nested model is evaluated at 0 Hz too; refused here when it has no DC.
            model_network, decoded = with_dc_sample(network, admit=_GATED)
            frequency = np.asarray(decoded[2], dtype=float)
        elif (time_domain['dc'] == 'given') != (len(frequency) > 0 and frequency[0] == 0):
            raise ValueError("dc 'given' needs a 0 Hz sample and 'extrapolate' needs data without one")

        d = data['distance']
        if d is None:
            distance = None
        else:
            if not isinstance(d, dict) or len(d) != 1 or set(d) - {'velocity_m_per_s', 'eps_eff'}:
                raise ValueError('distance must be null or one of velocity_m_per_s or eps_eff')
            (key, value), = d.items()
            distance = {key: _real(value, key, low=1 if key == 'eps_eff' else 0,
                                   low_open=key != 'eps_eff')}

        b = data['budgets']
        _keys(b, ('max_waveform_samples', 'max_seconds'), where='budgets')
        budgets = dict(max_waveform_samples=_integer('max_waveform_samples', b['max_waveform_samples'],
                                                     1, MAX_TIME_SAMPLES),
                       max_seconds=_real(b['max_seconds'], 'max_seconds', low=0, high=MAX_SECONDS,
                                         low_open=True))
        unit = 2*time_domain['dt_s']
        samples = 2*max(2, math.ceil(time_domain['duration_s']/unit - 1e-9))
        if samples > budgets['max_waveform_samples']:
            raise ValueError(f'{samples} time samples exceed max_waveform_samples = '
                             f'{budgets["max_waveform_samples"]}')
        self._data = dict(schema=SCHEMA, network=network, measurement=measurement, rise=rise,
                          time_domain=time_domain, distance=distance, budgets=budgets)
        if 'layer_peeling' in data:
            p = data['layer_peeling']
            _keys(p, ('peel_until_s',), where='layer_peeling')
            if kind != 'tdr':
                raise ValueError('layer_peeling applies to tdr measurements only')
            until = _real(p['peel_until_s'], 'peel_until_s', low=0, low_open=True)
            if until > time_domain['duration_s'] - time_domain['pre_time_s']:
                raise ValueError('peel_until_s must lie inside the time window')
            # Samples from the window start (pre-time and the 5-sigma Gaussian delay) to peel_until.
            sigma = rise['t20_80_s']/(2*0.8416212335729143)
            layers = math.ceil((until + time_domain['pre_time_s'] + 5*sigma)/time_domain['dt_s']) + 1
            if layers > MAX_PEEL_LAYERS:
                raise ValueError(f'layer peeling needs about {layers} layers; at most {MAX_PEEL_LAYERS}')
            self._data['layer_peeling'] = dict(peel_until_s=until)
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

    def analyze(self, *, max_evaluations=128):
        """Run the step response; field extraction frequencies count against max_evaluations.

        Raises TdrCancelled when budgets.max_seconds has run out after the
        network is available or after the transform.
        """
        budget = _integer('max_evaluations', max_evaluations, 2, 10000)
        data = self._data
        if data['network'].get('kind') in _FIELD_KINDS and len(self._frequency) > budget:
            raise ValueError('tdr network frequency count exceeds max_evaluations before any field solve')
        # perf_counter, not monotonic: 15.6 ms ticks on Windows hide a budget shorter than one tick
        start, limit = _time.perf_counter(), data['budgets']['max_seconds']

        def check():
            if _time.perf_counter() - start > limit:
                raise TdrCancelled(f'tdr calculation exceeded max_seconds = {limit:g}')

        source = _network_input(self._model_network if self._model_network is not None
                                else data['network'], admit=_GATED)[0]
        if isinstance(source, LineNetwork):
            network, extraction = source, None
        else:
            extraction = source.analyze()
            network = extraction if isinstance(extraction, LineNetwork) else extraction.network
        if network.port_names != self._ports or not np.array_equal(network.frequency, self._frequency):
            raise ValueError('network extraction changed the saved frequencies or ports')
        check()
        m, t = data['measurement'], data['time_domain']
        options = dict(t20_80=data['rise']['t20_80_s'], dt=t['dt_s'], duration=t['duration_s'],
                       pre_time=t['pre_time_s'], dc='given' if t['dc'] == 'model' else t['dc'], band_taper=t['band_taper'],
                       mixed_mode=m['basis'] == 'mixed-mode',
                       velocity=(data['distance'] or {}).get('velocity_m_per_s'),
                       eps_eff=(data['distance'] or {}).get('eps_eff'))
        if m['kind'] == 'tdr':
            peel = data.get('layer_peeling')
            step = tdr(network, m['port'], peel_until=None if peel is None else peel['peel_until_s'],
                       **options)
        else:
            step = tdt(network, m['input_port'], m['output_port'], **options)
        check()
        return TdrResult(self.dumps(), network, extraction, step)


@dataclass(frozen=True)
class TdrResult:
    """Retained input, the evaluated network and the step response.

    ``input_json`` is the canonical saved document, ``network`` the evaluated
    LineNetwork, ``extraction`` the field-extraction result it came from (None
    for a saved network) and ``step`` the StepResponse (time in s, reflection
    or transmission dimensionless, impedance in ohms). ``to_dict`` gives the
    JSON result recorded by common execution.

    Example: docs/packages/sipi/tdr.md runs TdrDocument.analyze, which returns it.
    """
    input_json: str
    network: LineNetwork
    extraction: object | None
    step: StepResponse

    def to_dict(self):
        out = self.step.to_dict()
        saved = json.loads(self.input_json)
        if saved['time_domain']['dc'] == 'model':
            out['notes'].insert(0, 'DC from the network model evaluated at 0 Hz')
        elif saved['time_domain']['dc'] == 'extrapolate' and has_surface_conductor(saved['network']):
            out['notes'].append(SURFACE_DC_NOTE)
        out['model'] = 'first-order-reflection' if self.step.kind == 'tdr' else 'transmitted-step'
        return out
