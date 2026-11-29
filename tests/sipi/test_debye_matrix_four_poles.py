# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Three and four Debye poles in the coupled and multiconductor ladder engines.

The four primary matrix engines take 1..4 pole matrices, as the scalar engine takes 1..4
poles; their saved documents and the derived capacitive, reactive, Norton and mixed engines
keep 1..2. Checked here: extra zero-strength poles leave the response bit-identical, four
active poles keep the power balances, and with uncoupled (diagonal) matrices every line equals
the scalar engine with the same four poles.
"""
import numpy as np
import pytest

from sipi import (coupled_debye_rlgc_ladder_response, debye_rlgc_ladder_response,
                  multiconductor_debye_rlgc_ladder_response,
                  psd_coupled_debye_rlgc_ladder_response,
                  psd_multiconductor_debye_rlgc_ladder_response)
from sipi.coupled_debye_startup_document import CoupledDebyeRLGCLadderDocument
from sipi.multiconductor_debye_startup_document import MulticonductorDebyeRLGCLadderDocument

POLES = np.array([1e8, 1e9, 1e10, 3e10])
SCALE = np.array([150., 50., 30., 10.])*1e-12


def matrices(signals):
    """Coupled SPD matrices: diagonal 1, neighbours -0.15 (R, L, C, D) or +0.1 (G)."""
    shape = np.eye(signals) - .15*(np.eye(signals, k=1) + np.eye(signals, k=-1))
    return dict(R=20.*shape, L=500e-9*shape, G=.002*(np.eye(signals) + .1*(np.eye(signals, k=1)
                + np.eye(signals, k=-1))), C_inf=220e-12*shape,
                delta_C=np.array([s*shape for s in SCALE]), relaxation_hz=POLES)


ENGINES = {
    'coupled': (coupled_debye_rlgc_ladder_response, 2),
    'psd-coupled': (psd_coupled_debye_rlgc_ladder_response, 2),
    'multiconductor': (multiconductor_debye_rlgc_ladder_response, 3),
    'psd-multiconductor': (psd_multiconductor_debye_rlgc_ladder_response, 3),
}


def run(name, **changes):
    engine, signals = ENGINES[name]
    t = np.linspace(0, 6e-9, 121)
    drive = np.minimum(t/1e-9, 1.)[:, None]*np.array([1., -.4, .2])[:signals]
    arguments = dict(matrices(signals), length=.1, cells=12,
                     source_resistance=np.full(signals, 25.), load_resistance=np.full(signals, 100.))
    arguments.update(changes)
    if name.endswith('multiconductor'):
        arguments['signals'] = signals
    return engine(t, drive, **arguments), t, drive, signals


@pytest.mark.parametrize('name', ENGINES)
def test_zero_strength_third_and_fourth_poles_leave_a_two_pole_response_bit_identical(name):
    _, signals = ENGINES[name]
    two = matrices(signals)['delta_C'][:2]
    a, *_ = run(name, delta_C=two, relaxation_hz=POLES[:2])
    b, *_ = run(name, delta_C=np.concatenate([two, np.zeros_like(two)]), relaxation_hz=POLES)
    np.testing.assert_array_equal(a.voltage, b.voltage)
    np.testing.assert_array_equal(a.current, b.current)
    np.testing.assert_array_equal(a.total_energy, b.total_energy)
    # (time, node, declared pole, conductor): the declared zero poles keep zero columns.
    assert b.polarization_voltage.shape[2] == 4 and not np.any(b.polarization_voltage[:, :, 2:])


@pytest.mark.parametrize('name', ENGINES)
def test_four_active_pole_matrices_keep_the_power_balances(name):
    a, *_ = run(name)
    assert a.power_balance_relative_error <= 1e-10
    assert a.total_power_balance_relative_error <= 1e-10
    assert np.min(a.relaxation_loss) >= 0 and np.max(a.polarization_energy) > 0


@pytest.mark.parametrize('name', ENGINES)
def test_uncoupled_lines_equal_the_scalar_engine_with_the_same_four_poles(name):
    _, signals = ENGINES[name]
    coupled = matrices(signals)
    diagonal = {key: (np.array([np.diag(np.diag(m)) for m in value]) if key == 'delta_C'
                      else value if key == 'relaxation_hz' else np.diag(np.diag(value)))
                for key, value in coupled.items()}
    a, t, drive, signals = run(name, **diagonal)
    for line in range(signals):
        scalar = debye_rlgc_ladder_response(
            t, drive[:, line], R=diagonal['R'][line, line], L=diagonal['L'][line, line],
            G=diagonal['G'][line, line], C_inf=diagonal['C_inf'][line, line],
            delta_C=diagonal['delta_C'][:, line, line], relaxation_hz=POLES, length=.1, cells=12,
            source_resistance=25., load_resistance=100.)
        # Same circuit, separate state-space assembly: agreement to rounding.
        np.testing.assert_allclose(a.voltage[:, [line, line + signals]], scalar.voltage,
                                   rtol=0, atol=1e-10)
        np.testing.assert_allclose(a.current[:, [line, line + signals]], scalar.current,
                                   rtol=0, atol=1e-12)


@pytest.mark.parametrize('name', ENGINES)
def test_five_poles_are_refused(name):
    _, signals = ENGINES[name]
    five = np.concatenate([matrices(signals)['delta_C'], matrices(signals)['delta_C'][:1]])
    with pytest.raises(ValueError, match=r'1\.\.4'):
        run(name, delta_C=five, relaxation_hz=np.append(POLES, 5e10))


def test_saved_documents_keep_their_one_or_two_pole_schema():
    t = np.linspace(0, 6e-9, 121)
    coupled = matrices(2)
    with pytest.raises(ValueError, match=r'1\.\.2'):
        CoupledDebyeRLGCLadderDocument(
            t, np.minimum(t/1e-9, 1.)[:, None]*[1., -.4], **dict(coupled, delta_C=coupled['delta_C'][:3],
            relaxation_hz=POLES[:3]), length=.1, cells=12, source_resistance=[25., 25.],
            load_resistance=[100., 100.])
    many = matrices(3)
    with pytest.raises(ValueError, match=r'1\.\.2'):
        MulticonductorDebyeRLGCLadderDocument(
            t, np.minimum(t/1e-9, 1.)[:, None]*[1., -.4, .2], signals=3, **many, length=.1,
            cells=12, source_resistance=[25.]*3, load_resistance=[100.]*3)
