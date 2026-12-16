# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Strict saved inputs for an explicit three/four-signal PSD Debye startup with external capacitance."""
from dataclasses import fields
import json

import numpy as np

from ._validation import _json_loads
from .document import _keys, _unique_object
from .sampling import _copy, _integer
from .multiconductor_debye_capacitive_startup import MulticonductorDebyeCapacitiveLadderResponse, _multiconductor_debye_capacitive_input, psd_multiconductor_debye_capacitive_ladder_response

__all__ = ['MulticonductorDebyeCapacitiveLadderDocument']

_SCHEMA = 'sipi.multiconductor-debye-capacitive-startup/1'
_NAMES = dict(time_s='time', source_voltages_v='source_voltages', signals='signals',
    R_ohm_per_m='R', L_h_per_m='L', G_s_per_m='G', C_inf_f_per_m='C_inf',
    length_m='length', cells='cells', source_resistance_ohm='source_resistance',
    load_resistance_ohm='load_resistance', delta_C_f_per_m='delta_C',
    relaxation_hz='relaxation_hz', load_capacitance_f='load_capacitance')


class MulticonductorDebyeCapacitiveLadderDocument:
    """Preserve declared poles and PWL samples; validate without propagation.

    Preserve PSD loss/strength matrices and canonical null-direction meaning.
    External load capacitance is in F; line and total storage remain separate.
    max_evaluations counts actual time rows, separately from the physical
    1..64 cell and 1..2 pole limits. It is not a convergence/runtime guarantee.

    Arguments, as in the matching ladder response function: time [s] holds the uniform
    samples starting at 0; source_voltages [V] the drive, shaped (times, signals) with
    a zero first row; signals is the signal count, 3 or 4; R [ohm/m], L [H/m], G [S/m]
    and C_inf [F/m] are the signals-by-signals per-length matrices; delta_C is the
    sequence of signals-by-signals Debye strengths [F/m] and relaxation_hz their poles
    [Hz]; length [m] is the line length and cells the number of cells;
    source_resistance and load_resistance [ohm] give one finite positive value per
    signal; load_capacitance [F] is the signals-by-signals far-end capacitor.

    Errors: its own checks raise ValueError, for example "unsupported
    multiconductor-debye-capacitive-startup schema", "nonfinite JSON number: …" or
    "Debye time samples exceed max_evaluations before state propagation".
    """
    def __init__(self, time, source_voltages, *, signals, R, L, G, C_inf, delta_C,
                 relaxation_hz, length, cells, source_resistance, load_resistance, load_capacitance):
        self._assign_inputs(dict(time=time, source_voltages=source_voltages, signals=signals,
            R=R, L=L, G=G, C_inf=C_inf, delta_C=delta_C, relaxation_hz=relaxation_hz,
            length=length, cells=cells, source_resistance=source_resistance,
            load_resistance=load_resistance, load_capacitance=load_capacitance))

    def _assign_inputs(self, arguments):
        data, cap, signals = _multiconductor_debye_capacitive_input(**arguments)
        values = (*data[:2], signals, *data[2:], cap)
        self._data = dict(schema=_SCHEMA, **{saved:(value.tolist() if isinstance(value, np.ndarray)
            else value) for saved, value in zip(_NAMES, values)})

    @classmethod
    def from_dict(cls, data):
        data = _copy(data)
        _keys(data, ('schema', *_NAMES), where='PSD multiconductor Debye startup')
        if data['schema'] != _SCHEMA:
            raise ValueError('unsupported multiconductor-debye-capacitive-startup schema')
        out = cls.__new__(cls)
        out._assign_inputs({api:data[saved] for saved, api in _NAMES.items()})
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
    def samples(self):
        return len(self._data['time_s'])

    def analyze(self, *, max_evaluations=128):
        budget = _integer(max_evaluations, 2, 10000)
        if self.samples > budget:
            raise ValueError('Debye time samples exceed max_evaluations before state propagation')
        data = self.to_dict()
        result = psd_multiconductor_debye_capacitive_ladder_response(**{api:data[saved] for saved, api in _NAMES.items()})
        expected = {k:v for k,v in data.items() if k != 'schema'}
        n = data['cells']; samples = self.samples; poles = len(data['delta_C_f_per_m']); signals = data['signals']
        if (type(result) is not MulticonductorDebyeCapacitiveLadderResponse or result.inputs != expected
                or not np.array_equal(result.time, data['time_s'])
                or not np.array_equal(result.source_voltages, data['source_voltages_v'])):
            raise ValueError('Debye solve changed saved inputs, time or source')
        shapes = dict(load_capacitor_current=(samples, signals), source_voltages=(samples, signals), node_voltage=(samples, n+1, signals), segment_current=(samples, n, signals),
            voltage=(samples, 2*signals), current=(samples, 2*signals),
            polarization_voltage=(samples, n+1, poles, signals),
            polarization_charge=(samples, n+1, poles, signals),
            polarization_current=(samples, n+1, poles, signals))
        for field in fields(result):
            if field.type is np.ndarray and getattr(result, field.name).shape != shapes.get(field.name, (samples,)):
                raise ValueError('Debye solve changed saved state or diagnostic shape')
        return result
