# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Eye time-domain engine against scikit-rf (BSD-3-Clause, test extra only).

Matched conditions: DC included, the same uniform frequency grid, no window,
low-pass transform, the same transform length. scikit-rf conventions that
differ from ``TimeGrid`` are compared by definition, not hidden:
``impulse_response`` returns fftshift(irfft(S, n)) on
linspace(-dt*(n//2), dt*(n//2), n) (exact for odd n; for even n the labels
are stretched by n/(n-1)); ``step_response`` integrates the impulse by the
trapezoid rule in sample units. Both tools use the NumPy FFT, so value
agreement checks grids, normalization and time origin, not the transform.

The measured files ship inside the installed scikit-rf distribution
(skrf/data, BSD-3-Clause) and are read from there, never copied.
"""
from importlib import metadata
import json
import os

import numpy as np
import pytest

from sipi import rlgc_network
from sipi.eye_engine import TimeGrid, impulse_response, resample_transfer
from sipi.execution import execute_saved
from crosscheck import Stopwatch, emit, make_record, observable, require_tool

# Measured 0.0 (same FFT); 1e-15 allows one rounding of a unit-order weight.
IMPULSE_GATE = 1e-15
# Trapezoid rule written out over the full period: measured 0.0; 1e-14 allows
# the rounding of a running sum of 1024 terms reaching about 1.
STEP_GATE = 1e-14
# Odd n labels measured 3.3e-14 dt (linspace rounding); gate 1e-11 dt.
TIME_GATE = 1e-11
# ntwk1 extended to DC by scikit-rf, fed unchanged: resample 1.6e-16, impulse 2.5e-17.
SAME_INPUT_GATE = 1e-14


def skrf_network(skrf, f, s, z0=50.):
    return skrf.Network(frequency=skrf.Frequency.from_f(f, unit='hz'), s=s, z0=z0)


def by_lag(grid, reference):
    """scikit-rf sample i has lag i - n//2; SIPI's lag l sits at index l + pre_samples."""
    lag = np.arange(grid.count)-grid.count//2
    index = lag+grid.pre_samples
    keep = (index >= 0) & (index < grid.count)
    return lag[keep], index[keep], reference[keep]


def record(case, discretization, tool_discretization, matched, not_matched, observables, clock):
    r = make_record(case=case, physics='sampled S-parameter impulse/step response',
                    api='sipi.eye_engine.resample_transfer / impulse_response',
                    discretization=discretization, tool='scikit-rf',
                    tool_discretization=tool_discretization, matched=matched,
                    not_matched=not_matched, observables=observables,
                    analytical_acceptance='closed forms in test_eye_engine.py (unchanged)',
                    stopwatch=clock)
    r['openphysics'].update(distribution='sipi', version=metadata.version('sipi'))
    return emit(r)


def lossy_line(f):
    return rlgc_network(f, R=[[5.]], L=[[250e-9]], G=[[1e-3]], C=[[100e-12]],
                        length=.15, z_ref=50.)


def coupled_pair(f):
    return rlgc_network(f, R=[[8., 1.], [1., 8.]], L=[[300e-9, 60e-9], [60e-9, 320e-9]],
                        G=[[1e-3, -1e-4], [-1e-4, 1e-3]],
                        C=[[110e-12, -20e-12], [-20e-12, 100e-12]],
                        length=.08, z_ref=50., names=['p', 'n'])


@pytest.mark.parametrize('grid', [TimeGrid(100e-12, 16, 64, 4), TimeGrid(10e-9/67, 3, 67, 4)],
                         ids=['even-1024', 'odd-201'])
def test_sipi_line_and_pair_impulse(grid):
    skrf = require_tool('scikit-rf')
    f = grid.frequency
    clock = Stopwatch()
    with clock('openphysics'):
        line, pair = lossy_line(f), coupled_pair(f)
        ours = {(n, i, j): impulse_response(grid, net.s[:, i, j]).values
                for n, net in (('line', line), ('pair', pair))
                for i in range(net.s.shape[1]) for j in range(net.s.shape[2])}
    with clock('reference'):
        refs = {}
        for name, net in (('line', line), ('pair', pair)):
            t, y = skrf_network(skrf, f, net.s).impulse_response(
                window=None, n=grid.count, bandpass=False, squeeze=False)
            refs[name] = (t, y)
    error = 0.
    for (name, i, j), values in ours.items():
        t, y = refs[name]
        _, index, ref = by_lag(grid, y[:, i, j])
        error = max(error, np.max(abs(ref-values[index])))
    t = refs['line'][0]
    lag = np.arange(grid.count)-grid.count//2
    if grid.count % 2:
        time_error = np.max(abs(t-lag*grid.dt))/grid.dt
        assert time_error <= TIME_GATE
    else:
        # scikit-rf's even-n convention: the n labels span +-(n/2) dt.
        spacing = np.diff(t).mean()/grid.dt
        assert abs(spacing-grid.count/(grid.count-1)) <= 1e-12
        time_error = abs(spacing-1)
    record(f'eye-impulse-line-pair-n{grid.count}',
           f'TimeGrid {grid.count} samples, DC included, no window or band limit',
           f'Network.impulse_response n={grid.count} window=None bandpass=False',
           ['same S on the same uniform grid with DC; transform length; no window',
            'compared by lag index (scikit-rf time origin at sample n//2)'],
           ['both tools use the NumPy FFT; the transform itself is not independent',
            'even n: scikit-rf time labels stretched by n/(n-1) (convention, reported)'],
           [observable('impulse, 1-port line and all 16 pair entries', '1',
                       'max absolute difference by lag', error, IMPULSE_GATE),
            observable('time label spacing or position', '1',
                       'relative to dt (even n: stretch, reported)', time_error,
                       TIME_GATE if grid.count % 2 else None)],
           clock)


def test_step_response_trapezoid_convention():
    skrf = require_tool('scikit-rf')
    grid = TimeGrid(100e-12, 16, 64, 4)
    f = grid.frequency
    clock = Stopwatch()
    with clock('openphysics'):
        h = impulse_response(grid, lossy_line(f).s[:, 1, 0]).values
    with clock('reference'):
        ts, ys = skrf_network(skrf, f, lossy_line(f).s).step_response(
            window=None, n=grid.count, squeeze=False)
    # Both transforms are circular: take every SIPI sample in scikit-rf's lag
    # order (modulo n) and integrate from scikit-rf's first sample, lag -n//2.
    ordered = h[(np.arange(grid.count)-grid.count//2+grid.pre_samples) % grid.count]
    ref = ys[:, 1, 0]
    expected = np.concatenate([[0.], np.cumsum((ordered[1:]+ordered[:-1])/2)])
    error = np.max(abs(ref-expected))
    record('eye-step-line', 'impulse values, cumulative trapezoid in sample units',
           'Network.step_response window=None n=1024',
           ['same impulse samples, ordered by lag; integration rule written out'],
           ['first sample is the -n/2 lag, not t = -inf; no dt factor (scikit-rf convention)'],
           [observable('step S21', '1', 'max absolute difference', error, STEP_GATE)], clock)


def skrf_data(skrf, name):
    path = os.path.join(os.path.dirname(skrf.__file__), 'data', name)
    if not os.path.isfile(path):
        pytest.fail(f'scikit-rf distribution lacks {name}')
    return path


def test_bundled_ntwk1_same_input_and_dc_handling():
    skrf = require_tool('scikit-rf')
    measured = skrf.Network(skrf_data(skrf, 'ntwk1.s2p'))
    assert measured.f[0] == pytest.approx(1e9) and len(measured.f) == 91
    extended = measured.extrapolate_to_dc(kind='linear')
    # 101 frequencies 0..10 GHz: the grid of 67 UI at 6.7 Gb/s with 3 samples/UI.
    grid = TimeGrid(10e-9/67, 3, 67, 4)
    assert np.max(abs(grid.frequency-extended.f)) <= 1e-3      # file rounding 2.9e-6 Hz
    clock = Stopwatch()
    with clock('openphysics'):
        same = resample_transfer(extended.f, extended.s[:, 1, 0], grid, dc='given', band_taper=0)
        ours = impulse_response(grid, same.transfer).values
        own_dc = resample_transfer(measured.f, measured.s[:, 1, 0], grid, dc='extrapolate',
                                   band_taper=0)
        own = impulse_response(grid, own_dc.transfer).values
    with clock('reference'):
        t, y = extended.impulse_response(window=None, n=grid.count, bandpass=False,
                                         squeeze=False)
    resample_error = np.max(abs(same.transfer-extended.s[:, 1, 0]))
    _, index, ref = by_lag(grid, y[:, 1, 0])
    impulse_error = np.max(abs(ref-ours[index]))
    dc_difference = abs(own_dc.dc_value-extended.s[0, 1, 0].real)
    dc_effect = np.max(abs(own-ours))
    record('eye-impulse-ntwk1', 'scikit-rf DC point given; TimeGrid 201 samples; no taper',
           'extrapolate_to_dc(kind=linear); impulse_response n=201 window=None',
           ['identical input including the DC point; same 101-point grid; no window'],
           ['file spacing rounded at 2.9e-6 Hz (grid match checked to 1e-3 Hz)',
            "SIPI's own DC extrapolation differs from scikit-rf's (reported, not gated)"],
           [observable('resampled S21 at data points', '1', 'max absolute difference',
                       resample_error, SAME_INPUT_GATE),
            observable('impulse S21', '1', 'max absolute difference by lag', impulse_error,
                       SAME_INPUT_GATE),
            observable('DC value, own vs scikit-rf extrapolation (different rules)', '1',
                       'absolute difference',
                       dc_difference),
            observable('impulse change from DC handling', '1', 'max absolute difference',
                       dc_effect)], clock)
    # The two tools extrapolate DC by different rules (SIPI: even fit of the real part,
    # 0.952118; scikit-rf: magnitude and phase linear, 0.963159), both from 1 GHz, where
    # neither is reliable. Only the same-input agreement above is gated; the extrapolation
    # difference is reported, with its value fixed here so a change is noticed.
    assert own_dc.dc_value == pytest.approx(.952118, abs=1e-6)
    assert dc_difference == pytest.approx(.011041, abs=1e-5)
    assert dc_effect == pytest.approx(5.80e-4, rel=.01)


def eye_document(text, bit_rate, rise, window):
    names = ['near:1', 'far:1']
    return dict(
        schema='sipi.eye/1',
        network=dict(kind='touchstone', text=text, ports=2, port_names=names),
        signal=dict(bit_rate_bps=bit_rate, modulation='nrz', samples_per_ui=32,
                    pattern=dict(kind='prbs', order=9, bits=None), swing_v=.8),
        link=dict(drive={'near:1': 1.}, observe={'far:1': 1.},
                  terminations_ohms={p: 50. for p in names}, aggressors=[]),
        tx=dict(model='builtin', rise=dict(kind='gaussian', t20_80_s=rise), ffe=None),
        rx=dict(ctle=None, dfe=None),
        time_domain=dict(window_ui=window, pre_ui=4, post_cursors=min(window-8, 200),
                         dc='extrapolate', band_taper=.1, causality='report',
                         passivity='report'),
        analysis=dict(bit_eye=dict(voltage_bins=256, block_bits=4096),
                      statistical_eye=dict(target_ber=1e-12, noise_sigma_v=1e-3, rj_ui=0.,
                                           dj_ui=0., sj_ui=0., voltage_bins=256,
                                           isi_oversample=16)),
        budgets=dict(max_waveform_samples=2**22, max_seconds=60.))


# Bundled two-ports usable as a through channel; warnings and their causes are
# tabulated in docs/packages/sipi/eye_engine.md (Independent comparison).
EYE_FILES = [
    ('ntwk1.s2p', 2.5e9, 100e-12, {'precursor area', 'band edge rings', 'data start at 1e+09 hz'}),
    ('line.s2p', 50e9, 10e-12, {'precursor area', 'window tail energy', 'band edge rings',
                                'data start at 7.5e+10 hz'}),
]


@pytest.mark.parametrize('name,bit_rate,rise,expected', EYE_FILES, ids=[e[0] for e in EYE_FILES])
def test_eye_document_on_bundled_files(name, bit_rate, rise, expected):
    skrf = require_tool('scikit-rf')
    with open(skrf_data(skrf, name), encoding='utf-8') as handle:
        text = handle.read()
    out = execute_saved(json.dumps(eye_document(text, bit_rate, rise, 64)))
    assert out['status'] == 'complete'
    diagnostics = out['result']['diagnostics']
    warnings = ' '.join(diagnostics['warnings']).lower()
    for word in expected:
        assert word in warnings, (word, diagnostics['warnings'])
    # No other warning kinds (ntwk1's window tail was 5.6e-9, below 1e-8).
    assert len(diagnostics['warnings']) == len(expected)
    assert diagnostics['passivity_max_sigma'] < 1+1e-6
    assert out['result']['bit_eye']['height_v'] > 0
