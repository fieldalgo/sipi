# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Explicit PSD Debye circuit with a separate passive external capacitive load."""
from dataclasses import dataclass
import numpy as np
from .coupled_startup import _passive_matrix
from .coupled_debye_startup import _propagate_coupled_debye
from .psd_debye_startup import PSDCoupledDebyeRLGCLadderResponse, _psd_debye_input

__all__ = ['DebyeCapacitiveLadderResponse', 'psd_coupled_debye_capacitive_ladder_response']


@dataclass(frozen=True)
class DebyeCapacitiveLadderResponse:
    """Separate line polarization and external load storage/current.

    line_energy/rate includes instantaneous and polarization storage only;
    total_energy/rate also includes the external capacitor. Four currents enter
    the line; far-port current includes both resistor and capacitor flow.
    This independent class does not implicitly enter existing wave/saved APIs.

    Units of the fields, as written by to_dict(): time in s; source_voltages,
    node_voltage, voltage and polarization_voltage in V; segment_current, current,
    polarization_current and load_capacitor_current in A; energy, polarization_energy
    and load_capacitor_energy in J; energy_rate, series_loss, shunt_loss, line_power,
    source_power, source_resistor_loss, load_resistor_loss, polarization_energy_rate,
    relaxation_loss and load_capacitor_power in W; polarization_charge in C;
    power_balance_relative_error and total_power_balance_relative_error are
    dimensionless.

    Input: input_json is the JSON text of the validated inputs; inputs parses it.
    """
    input_json: str
    time: np.ndarray
    source_voltages: np.ndarray
    node_voltage: np.ndarray
    segment_current: np.ndarray
    voltage: np.ndarray
    current: np.ndarray
    energy: np.ndarray
    energy_rate: np.ndarray
    series_loss: np.ndarray
    shunt_loss: np.ndarray
    line_power: np.ndarray
    source_power: np.ndarray
    source_resistor_loss: np.ndarray
    load_resistor_loss: np.ndarray
    polarization_voltage: np.ndarray
    polarization_charge: np.ndarray
    polarization_current: np.ndarray
    polarization_energy: np.ndarray
    polarization_energy_rate: np.ndarray
    relaxation_loss: np.ndarray
    power_balance_relative_error: float
    total_power_balance_relative_error: float

    load_capacitor_current: np.ndarray
    load_capacitor_energy: np.ndarray
    load_capacitor_power: np.ndarray

    __post_init__ = PSDCoupledDebyeRLGCLadderResponse.__post_init__
    inputs = PSDCoupledDebyeRLGCLadderResponse.inputs
    line_energy = PSDCoupledDebyeRLGCLadderResponse.total_energy
    line_energy_rate = PSDCoupledDebyeRLGCLadderResponse.total_energy_rate
    port_names = PSDCoupledDebyeRLGCLadderResponse.port_names

    @property
    def total_energy(self):
        with np.errstate(over='ignore', invalid='ignore'):
            value = self.line_energy+self.load_capacitor_energy
        value.setflags(write=False)
        return value

    @property
    def total_energy_rate(self):
        with np.errstate(over='ignore', invalid='ignore'):
            value = self.line_energy_rate+self.load_capacitor_power
        value.setflags(write=False)
        return value

    def to_dict(self, *, include_states=False):
        out = PSDCoupledDebyeRLGCLadderResponse.to_dict(self, include_states=include_states)
        out.update(scope='finite-passive-two-signal-psd-debye-capacitive-startup',
            line_energy_j=self.line_energy.tolist(), line_energy_rate_w=self.line_energy_rate.tolist(),
            load_capacitor_current_a=self.load_capacitor_current.tolist(),
            load_capacitor_energy_j=self.load_capacitor_energy.tolist(),
            load_capacitor_power_w=self.load_capacitor_power.tolist())
        return out


def _debye_capacitive_input(time, source_voltages, *, R, L, G, C_inf, delta_C,
        relaxation_hz, length, cells, source_resistance, load_resistance, load_capacitance):
    data = _psd_debye_input(time, source_voltages, R=R, L=L, G=G, C_inf=C_inf,
        delta_C=delta_C, relaxation_hz=relaxation_hz, length=length, cells=cells,
        source_resistance=source_resistance, load_resistance=load_resistance)
    cap = _passive_matrix('load_capacitance', load_capacitance)
    return data, cap


def psd_coupled_debye_capacitive_ladder_response(time, source_voltages, *, R, L, G,
        C_inf, delta_C, relaxation_hz, length, cells, source_resistance,
        load_resistance, load_capacitance):
    """Zero-state PSD Debye line with an explicit parallel load capacitor.

    Cload[F] is real exactly symmetric2x2 PSD, including zero/rank-one matrices;
    negative eigenvalues are rejected without repair. Original PSD Debye matrix,
    pole and PWL contracts hold: R/G PSD,L/Cinf SPD,1..2 PSD strengths/positiveHz,
    1..128cells,uniform2..10000times starting0,zero-first voltage(times,2).
    Source/load resistances each remain two finite positive ohm values.

    Add Cload to the far-node mass; I_into_far=-Vfar/Rload-Cload*dVfar/dt.
    Resistor loss is Vfar**2/Rload, not Rload*total_terminal_current**2.
    External .5*Vfar.T*Cload*Vfar storage is separate from internal instantaneous
    and polarization energy. Both line and full source power balances require
    relative1e-10, with finite nonnegative storage/loss and no clipping.
    Zero external capacitance recovers the original PSD circuit; zero strengths
    recover the constant coupled capacitive circuit at the same boundaries.

    Counts are resource bounds,not accuracy/runtime guarantees. No automatic
    horizon,ideal/open/short/current source,inductive branch,field extraction,
    saved/wave integration or measured-board accuracy is inferred.

    Arguments: time [s] holds the uniform samples starting at 0; source_voltages [V]
    the drive, shaped (times, 2) with a zero first row; R [ohm/m], L [H/m], G [S/m]
    and C_inf [F/m] are the 2x2 per-length matrices; delta_C is the sequence of 2x2
    Debye strengths [F/m] and relaxation_hz their poles [Hz]; length [m] is the line
    length and cells the number of cells; source_resistance and load_resistance [ohm]
    give two finite positive values; load_capacitance [F] is the 2x2 far-end
    capacitor.

    Returns: a DebyeCapacitiveLadderResponse.

    Errors: the functions it calls raise ValueError, for example "time needs 2..10000
    samples starting at zero", "source/load resistance each need two finite positive
    values" or "delta_C needs 1..… real 2x2 matrices and matching positive
    relaxation_hz".
    """
    from scipy.signal import lsim
    data, cap = _debye_capacitive_input(time, source_voltages, R=R, L=L, G=G,
        C_inf=C_inf, delta_C=delta_C, relaxation_hz=relaxation_hz, length=length,
        cells=cells, source_resistance=source_resistance, load_resistance=load_resistance,
        load_capacitance=load_capacitance)
    return _propagate_coupled_debye(data, psd_strength=True,
        result_type=DebyeCapacitiveLadderResponse, propagator=lsim, load_capacitance=cap)
