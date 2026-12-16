# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Strict saved inputs for an explicit three/four-signal PSD Debye startup with external capacitance and series RL branch."""
from dataclasses import fields
import json

import numpy as np

from ._validation import _json_loads
from .document import _keys, _unique_object
from .sampling import _copy, _integer
from .multiconductor_debye_norton_startup import NortonMulticonductorDebyeReactiveLadderResponse, _multiconductor_debye_norton_input, psd_multiconductor_debye_norton_reactive_ladder_response

__all__ = ['NortonMulticonductorDebyeReactiveLadderDocument']

_SCHEMA = 'sipi.multiconductor-debye-norton-startup/1'
_NAMES = dict(time_s='time', source_currents_a='source_currents', signals='signals',
    R_ohm_per_m='R', L_h_per_m='L', G_s_per_m='G', C_inf_f_per_m='C_inf',
    length_m='length', cells='cells', source_shunt_conductance_s='source_shunt_conductance',
    load_resistance_ohm='load_resistance', delta_C_f_per_m='delta_C',
    relaxation_hz='relaxation_hz', load_capacitance_f='load_capacitance',
    load_branch_resistance_ohm='load_branch_resistance', load_branch_inductance_h='load_branch_inductance')


class NortonMulticonductorDebyeReactiveLadderDocument:
    """Preserve declared poles and PWL samples; validate without propagation.

    Preserve injected currents[A], finite nonnegative source conductance[S],
    PSD loss/strength matrices and canonical null-direction meaning. Zero
    conductance means an ideal current source, not a voltage-source short.
    External capacitance is in F, branch resistance in ohm and inductance in H.
    Line and total storage, parallel and branch resistor losses remain separate.
    max_evaluations counts actual time rows, separately from the physical
    1..64 cell and 1..2 pole limits. It is not a convergence/runtime guarantee.

    Arguments, as in the matching ladder response function: source_currents [A] is the
    injected drive, shaped (times, signals) with a zero first row;
    source_shunt_conductance [S] gives one finite nonnegative value per signal (0: an
    ideal current source); signals is the signal count, 3 or 4; R [ohm/m], L [H/m], G
    [S/m] and C_inf [F/m] are the signals-by-signals per-length matrices; delta_C is
    the sequence of signals-by-signals Debye strengths [F/m] and relaxation_hz their
    poles [Hz]; length [m] is the line length and cells the number of cells;
    load_resistance [ohm] gives one finite positive value per signal; load_capacitance
    [F] is the signals-by-signals far-end capacitor; load_branch_resistance [ohm] and
    load_branch_inductance [H] are the signals-by-signals matrices of the series RL
    branch.

    Errors: its own checks raise ValueError, for example "unsupported
    multiconductor-debye-norton-startup schema", "nonfinite JSON number: …" or "Debye
    time samples exceed max_evaluations before state propagation".
    """
    def __init__(self, time, source_currents, *, signals, R, L, G, C_inf, delta_C,
                 relaxation_hz, length, cells, source_shunt_conductance, load_resistance, load_capacitance,
                 load_branch_resistance, load_branch_inductance):
        self._assign_inputs(dict(time=time, source_currents=source_currents, signals=signals,
            R=R, L=L, G=G, C_inf=C_inf, delta_C=delta_C, relaxation_hz=relaxation_hz,
            length=length, cells=cells, source_shunt_conductance=source_shunt_conductance,
            load_resistance=load_resistance, load_capacitance=load_capacitance,
            load_branch_resistance=load_branch_resistance, load_branch_inductance=load_branch_inductance))

    def _assign_inputs(self, arguments):
        data, cap, rb, lb, signals, gs = _multiconductor_debye_norton_input(**arguments)
        # data[8] is a validation-only placeholder, not a source resistance.
        values = (*data[:2], signals, *data[2:8], gs, *data[9:], cap, rb, lb)
        self._data = dict(schema=_SCHEMA, **{saved:(value.tolist() if isinstance(value, np.ndarray)
            else value) for saved, value in zip(_NAMES, values)})

    @classmethod
    def from_dict(cls, data):
        data = _copy(data)
        _keys(data, ('schema', *_NAMES), where='PSD multiconductor Debye startup')
        if data['schema'] != _SCHEMA:
            raise ValueError('unsupported multiconductor-debye-norton-startup schema')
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
        result = psd_multiconductor_debye_norton_reactive_ladder_response(**{api:data[saved] for saved, api in _NAMES.items()})
        expected = {k:v for k,v in data.items() if k != 'schema'}
        n = data['cells']; samples = self.samples; poles = len(data['delta_C_f_per_m']); signals = data['signals']
        if (type(result) is not NortonMulticonductorDebyeReactiveLadderResponse or result.inputs != expected
                or not np.array_equal(result.time, data['time_s'])
                or not np.array_equal(result.source_currents, data['source_currents_a'])):
            raise ValueError('Debye solve changed saved inputs, time or source')
        shapes = dict(load_branch_current=(samples, signals), load_capacitor_current=(samples, signals), source_currents=(samples, signals), node_voltage=(samples, n+1, signals), segment_current=(samples, n, signals),
            voltage=(samples, 2*signals), current=(samples, 2*signals),
            polarization_voltage=(samples, n+1, poles, signals),
            polarization_charge=(samples, n+1, poles, signals),
            polarization_current=(samples, n+1, poles, signals))
        for field in fields(result):
            if field.type is np.ndarray and getattr(result, field.name).shape != shapes.get(field.name, (samples,)):
                raise ValueError('Debye solve changed saved state or diagnostic shape')
        return result
