# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""TDR/TDT step responses against scikit-rf's independent time-domain transform.

Matched conditions: uniform data from 0 Hz, a window of 1/(data spacing) so the
grid frequencies are the data samples, no band taper, the same Gaussian rise
multiplied into the data given to scikit-rf (its window off), its n equal to
our sample count and pre_time = half the window so both start at -n/2 dt.
Samples are compared by index: scikit-rf labels even-n time samples with a
spacing n/(n-1) times dt. Its step is cumulative_trapezoid in sample units,
which subtracts half of the first sample; ours does not, so ours equals
scikit-rf's step plus y[0]/2.
"""
import importlib.metadata as metadata
import warnings

import numpy as np
import pytest

from crosscheck import Stopwatch, emit, make_record, observable, require_tool
from sipi import LineNetwork, rlgc_network
from sipi.connection import cascade_networks
from sipi.eye_engine import gaussian_limit
from sipi.tdr import tdr, tdt
from test_tdr import V, line

F = np.arange(0, 200)*.1e9           # 0 .. 19.9 GHz in 100 MHz steps


def cases():
    section = cascade_networks(cascade_networks(line(50., .5e-9, F), line(75., .2e-9, F),
                                                port_names=('a', 'b')),
                               line(50., .5e-9, F), port_names=('near', 'far'))
    Lo, Co, Le, Ce = 45/V, 1/(45*V), 60/V, 1/(60*V)
    L = [[(Lo+Le)/2, (Le-Lo)/2], [(Le-Lo)/2, (Lo+Le)/2]]
    C = [[(Co+Ce)/2, (Ce-Co)/2], [(Ce-Co)/2, (Co+Ce)/2]]
    pair = rlgc_network(F, R=np.zeros((2, 2)), L=L, G=np.zeros((2, 2)), C=C, length=1e-9*V,
                        names=['p', 'n'])
    return [('matched 50 ohm line S11', line(50., .5e-9, F), 'near:s', 'near:s', 'tdr', False),
            ('60 ohm line S11', line(60., 1e-9, F), 'near:s', 'near:s', 'tdr', False),
            ('50-75-50 section S11', section, 'near', 'near', 'tdr', False),
            ('60 ohm line S21', line(60., 1e-9, F), 'far:s', 'near:s', 'tdt', False),
            ('coupled pair Sdd11', pair, 'd_near', 'd_near', 'tdr', True)]


def compare(skrf, net, out, inp, kind, mixed, rise, clock=None):
    duration = 1/(F[1] - F[0])
    timed = clock or (lambda name: __import__('contextlib').nullcontext())
    with timed('openphysics'):
        ours = _ours(net, out, inp, kind, mixed, rise, duration)
    with timed('reference'):
        step, impulse, t = _reference(skrf, net, out, inp, mixed, rise, len(ours.values))
    return ours, step, impulse, t


def _ours(net, out, inp, kind, mixed, rise, duration):
    if kind == 'tdr':
        ours = tdr(net, inp, t20_80=rise, dt=1e-12, duration=duration, pre_time=duration/2,
                   band_taper=0., mixed_mode=mixed)
    else:
        ours = tdt(net, inp, out, t20_80=rise, dt=1e-12, duration=duration, pre_time=duration/2,
                   band_taper=0., mixed_mode=mixed)
    return ours


def _reference(skrf, net, out, inp, mixed, rise, n):
    source = net.mixed_mode() if mixed else net
    o, i = source.port_names.index(out), source.port_names.index(inp)
    shaped = source.s[:, o, i]*gaussian_limit(source.frequency, rise).spectrum
    reference = skrf.Network(frequency=skrf.Frequency.from_f(source.frequency, unit='hz'),
                             s=shaped[:, None, None], z0=float(source.z_ref[i]))
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        t, step = reference.step_response(window=None, n=n)
        _, impulse = reference.impulse_response(window=None, n=n)
    return np.real(step), np.real(impulse), t


def test_step_responses_match_scikit_rf_under_matched_conditions():
    skrf = require_tool('scikit-rf')
    clock = Stopwatch()
    raw, after = [], []
    for rise in (20e-12, 60e-12):
        for name, net, out, inp, kind, mixed in cases():
            ours, step, impulse, t = compare(skrf, net, out, inp, kind, mixed, rise, clock)
            difference = np.max(np.abs(ours.values - step))
            # The whole raw difference is the start convention, y[0]/2 (measured up to 1.2e-5
            # with a 20 ps edge on 20 GHz data, where the band edge rings to the window start).
            assert difference == pytest.approx(abs(impulse[0])/2, rel=1e-6, abs=1e-14), name
            remaining = np.max(np.abs(ours.values - (step + impulse[0]/2)))
            # Measured at most 4.0e-15 (TDT, final value 1): round-off of two FFT paths.
            assert remaining < 1e-13, name
            assert (t[1] - t[0])/1e-12 == pytest.approx(len(t)/(len(t) - 1), rel=1e-12)
            raw.append(difference)
            after.append(remaining)
    maximum = max(after)
    record = make_record(case='sipi-tdr-step', physics='time-domain reflectometry',
        api='sipi.tdr.tdr/tdt', discretization='resampled S, Gaussian rise, irfft, trapezoidal step',
        tool='scikit-rf', tool_discretization='Network.step_response (irfft, cumulative_trapezoid)',
        matched=['uniform data from 0 Hz, window = 1/(data spacing), same n, no window or taper',
                 'the same Gaussian 20/60 ps rise multiplied into the S data on both sides',
                 'lines, a 50-75-50 ohm section, TDT S21 and a coupled pair Sdd11'],
        not_matched=['scikit-rf subtracts y[0]/2 (start convention; raw difference up to '
                     f'{max(raw):.2g})', 'scikit-rf even-n time labels are spaced n/(n-1) dt',
                     'DC extrapolation differs when 0 Hz is missing (not compared here)'],
        observables=[observable('step response', '1', 'maximum absolute difference', maximum, 1e-13)],
        analytical_acceptance='tests/sipi/test_tdr.py: closed-form steps, L/C discontinuities, pairs',
        stopwatch=clock)
    record['openphysics']['distribution'] = 'sipi'
    record['openphysics']['version'] = metadata.version('sipi')
    emit(record)


def test_mixed_mode_conversion_matches_scikit_rf_se2gmm():
    skrf = require_tool('scikit-rf')
    pair = cases()[-1][1]
    assert pair.port_names == ('near:p', 'near:n', 'far:p', 'far:n')
    reference = skrf.Network(frequency=skrf.Frequency.from_f(pair.frequency, unit='hz'), s=pair.s, z0=50)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        reference.se2gmm(p=2)     # scikit-rf 2.2.0 pairs ports (1, 2) and (3, 4)
    assert np.max(np.abs(reference.s - pair.mixed_mode().s)) < 1e-14        # measured 4.4e-16
    np.testing.assert_array_equal(reference.z0[0].real, [100., 100., 25., 25.])


def test_missing_dc_extrapolation_is_noted_and_differs_from_scikit_rf():
    skrf = require_tool('scikit-rf')
    net = line(60., 1e-9, F)
    without = LineNetwork(F[1:], net.s[1:], net.z_ref, net.port_names)
    ours = tdr(without, 'near:s', t20_80=20e-12, dt=1e-12, duration=10e-9, pre_time=5e-9,
               band_taper=0., dc='extrapolate')
    true = tdr(net, 'near:s', t20_80=20e-12, dt=1e-12, duration=10e-9, pre_time=5e-9, band_taper=0.)
    # The eye engine fits Re S = a + b f^2 through the first two delay-removed samples
    # (0.1 and 0.2 GHz): 0.0303 here (the earlier magnitude-linear rule gave 0.0425), while
    # the true DC reflection of this lossless line into 50 ohm is 0; scikit-rf's linear
    # extrapolate_to_dc gives 4.6e-4. The data start at a fifth of the 0.5 GHz reflection
    # ripple, where no two-sample rule recovers DC; samples 2-3 give a DC 0.133 away, so the
    # unreliable-DC note asks for a 0 Hz sample. The step shifts by that DC error.
    assert any('DC extrapolated to 0.030318' in note for note in ours.notes)
    assert any(note.startswith('DC extrapolation is unreliable') and '0.133 apart' in note
               for note in ours.notes)
    assert np.max(np.abs(ours.values - true.values)) == pytest.approx(.0303, rel=.01)
    reference = skrf.Network(frequency=skrf.Frequency.from_f(without.frequency, unit='hz'),
                             s=without.s[:, :1, :1], z0=50).extrapolate_to_dc(kind='linear')
    assert abs(reference.s[0, 0, 0]) < 1e-3
