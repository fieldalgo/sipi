# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Strict saved periodic Norton circuits with explicit source/load tables."""
from __future__ import annotations

from dataclasses import dataclass
import json

import numpy as np

from ._validation import _json_loads
from .band import _metadata
from .circuit_document import _json_copy, _complex_value
from .document import _keys, _unique_object
from .network import LineNetwork, _real
from .periodic import _grid, _time_grid
from .periodic_document import _ports, _extract
from .periodic_norton import PeriodicNortonResponse, periodic_norton_response
from .sampling import _integer

__all__ = ['PeriodicNortonCircuitDocument', 'PeriodicNortonCircuitResult']


@dataclass(frozen=True)
class PeriodicNortonCircuitResult:
    input_json: str
    source_network: LineNetwork
    network: LineNetwork
    extraction: object | None
    solution: PeriodicNortonResponse


class PeriodicNortonCircuitDocument:
    """sipi.periodic-norton-circuit/1; every final-basis source and load is explicit.

    Real source currents [A] are DC constants or N time samples. Complex finite
    passive shunt admittances [S] are constants or F samples, with real DC.
    Zero admittance is an open or an ideal current source; all ports are explicit.
    Source validation never meshes fields; existing small network algebra is
    allowed. N time samples count against the pre-field/FFT evaluation budget.
    """
    def __init__(self, network, *, source_currents, termination_admittances, basis='single-ended'):
        self._assign(dict(schema='sipi.periodic-norton-circuit/1', network=network,
            source_currents=source_currents, termination_admittances=termination_admittances, basis=basis))

    def _assign(self, data):
        data = _json_copy(data)
        _keys(data, ('schema', 'network', 'basis', 'source_currents', 'termination_admittances'),
              where='periodic Norton circuit')
        if data['schema'] != 'sipi.periodic-norton-circuit/1':
            raise ValueError('unsupported periodic-norton-circuit schema')
        source, canonical, frequency, ports, refs = _metadata(data['network'])
        count, _, _, _ = _time_grid(frequency)
        if isinstance(source, LineNetwork):
            _grid(source)
        output_ports = _ports(data['basis'], ports, refs)
        for name in ('source_currents', 'termination_admittances'):
            if not isinstance(data[name], dict) or set(data[name]) != set(output_ports):
                raise ValueError(name+' must explicitly name every output-basis port exactly once')
        sources, loads = {}, {}
        for name in output_ports:
            values = _real('source_currents '+name, data['source_currents'][name])
            if values.ndim and values.shape != (count,):
                raise ValueError('source_currents needs a real constant or 2*frequencies-1 samples per port')
            sources[name] = values.tolist()
            value, encoded = _complex_value(data['termination_admittances'][name], len(frequency))
            if np.any(value.real < 0):
                raise ValueError('termination_admittances must be passive: real part >= 0')
            if (value.item() if value.ndim == 0 else value[0]).imag != 0:
                raise ValueError('DC termination_admittances must be exactly real')
            loads[name] = encoded
        self._data = dict(schema=data['schema'], network=canonical, basis=data['basis'],
                          source_currents=sources, termination_admittances=loads)
        self._sample_count = count

    @property
    def sample_count(self):
        return self._sample_count

    @classmethod
    def from_dict(cls, data):
        out = cls.__new__(cls); out._assign(data); return out

    @classmethod
    def loads(cls, text):
        def reject(value):
            raise ValueError(f'nonfinite JSON number: {value}')
        return cls.from_dict(_json_loads(text, object_pairs_hook=_unique_object, parse_constant=reject))

    def dumps(self):
        return json.dumps(self._data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)

    def to_dict(self):
        return json.loads(self.dumps())

    def analyze(self, *, max_evaluations=128):
        budget = _integer(max_evaluations, 2, 10000)
        if self.sample_count > budget:
            raise ValueError('periodic time sample count exceeds max_evaluations before field/FFT work')
        data = self._data
        original, network, extraction = _extract(data)
        loads = {name:_complex_value(value, len(network.frequency))[0]
                 for name,value in data['termination_admittances'].items()}
        solution = periodic_norton_response(network,
            source_currents=data['source_currents'], termination_admittances=loads)
        return PeriodicNortonCircuitResult(self.dumps(), original, network, extraction, solution)
