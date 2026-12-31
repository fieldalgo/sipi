# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Transmitted-edge jitter: exact spectral edge shifts and the linear approximation."""
import numpy as np
import pytest
from scipy.special import ndtr

from sipi.eye_engine import TimeGrid, gaussian_limit, pulse_response
from sipi.eye_diagram import bit_eye, cursors, pam4_bit_eye, pam4_symbols, pam4_levels, prbs
from sipi.eye_diagram import edge_jitter_waveform, waveform_eye

UI = 100e-12
DELAY = .5e-9


def setup(spui=32, symbols=127):
    # The independent prototype's case: PRBS7 period on a 127-UI grid,
    # H = Gaussian(30 ps) exp(-j w 0.5 ns)/2.
    g = TimeGrid(UI, spui, symbols, 0)
    gauss = gaussian_limit(g.frequency, 30e-12)
    return g, gauss, .5*gauss.spectrum*np.exp(-2j*np.pi*g.frequency*DELAY)


def test_without_jitter_both_methods_are_the_pulse_superposition():
    # Measured 2.4e-15; the waveform eye equals the cursor bit eye to 2.8e-15.
    g, _, h = setup()
    bits = prbs(7)
    a = 2.*bits-1
    pulse = pulse_response(g, h)
    expected = sum(ak*np.roll(pulse.values, k*32) for k, ak in enumerate(a))
    for method in ('exact', 'linear'):
        y = edge_jitter_waveform(g, h, a, method=method).values
        assert np.max(abs(y-expected)) < 1e-13
    eye = waveform_eye(edge_jitter_waveform(g, h, a), bits, cursors(pulse).peak)[0]
    assert np.max(abs(eye.heights-bit_eye(pulse, bits).metrics.heights)) < 1e-13


def test_exact_edges_match_closed_form_gaussian_steps():
    # Each edge is a Gaussian step 0.5*Phi((t - kT - j_k T - delays)/sigma),
    # folded over periods; RJ 0.02 UI. Measured 3.3e-14. A constant 2-sample
    # jitter equals a 2-sample shift (2.4e-15).
    g, gauss, h = setup()
    a = 2.*prbs(7)-1
    j = np.random.default_rng(1).normal(0, .02, 127)
    y = edge_jitter_waveform(g, h, a, j).values
    step = a-np.roll(a, 1)
    t = g.time
    raw = sum(step[k]*sum(.5*ndtr((t-(k+j[k])*UI-DELAY-gauss.delay-m*g.period)/gauss.sigma)
                          for m in range(-2, 3)) for k in np.flatnonzero(step))
    mean = .5*UI*(a.sum()-np.sum(step*j))/g.period
    assert np.max(abs(y-(raw-raw.mean()+mean))) < 1e-12
    shifted = edge_jitter_waveform(g, h, a, np.full(127, 2/32)).values
    assert np.max(abs(shifted-np.roll(edge_jitter_waveform(g, h, a).values, 2))) < 1e-13


@pytest.mark.parametrize('rj,low,high', [(.005, .012, .022), (.01, .025, .045),
                                         (.02, .05, .09), (.05, .12, .22)])
def test_linearized_edge_jitter_error(rj, low, high):
    # rms(linear - exact)/rms(exact - no jitter), RJ seed 1: measured 1.68 %,
    # 3.36 %, 6.71 %, 16.6 % (prototype 3-16 %), growing linearly with RJ.
    g, _, h = setup()
    a = 2.*prbs(7)-1
    j = np.random.default_rng(1).normal(0, rj, 127)
    base = edge_jitter_waveform(g, h, a).values
    exact = edge_jitter_waveform(g, h, a, j).values
    linear = edge_jitter_waveform(g, h, a, j, method='linear').values
    ratio = np.sqrt(np.mean((linear-exact)**2))/np.sqrt(np.mean((exact-base)**2))
    assert low < ratio < high


def test_jitter_closes_pam4_waveform_eyes_and_inputs():
    g, _, h = setup(16, 128)
    bits = prbs(7, 256)
    index = pam4_symbols(bits)
    a = pam4_levels()[index]
    pulse = pulse_response(g, h)
    clean = waveform_eye(edge_jitter_waveform(g, h, a), index, cursors(pulse).peak)
    noisy = waveform_eye(edge_jitter_waveform(g, h, a, np.random.default_rng(2).normal(0, .03, 128)),
                         index, cursors(pulse).peak)
    reference = pam4_bit_eye(pulse, bits)
    for i in range(3):
        assert np.max(abs(clean[i].heights-reference.eyes[i].heights)) < 1e-13
        assert noisy[i].width < clean[i].width
    with pytest.raises(ValueError, match='window_ui'):
        edge_jitter_waveform(g, h, a[:-1])
    with pytest.raises(ValueError, match='method'):
        edge_jitter_waveform(g, h, a, method='taylor')
    with pytest.raises(ValueError, match='jitter'):
        edge_jitter_waveform(g, h, a, np.zeros(3))


def test_jittered_victim_with_free_running_aggressor_matches_closed_form():
    # Victim: Gaussian channel with RJ 0.03 UI on its edges (exact). Crosstalk:
    # a free-running aggressor of Gaussian boxes at 0.77x the UI evaluated at
    # the victim sample times. Reference: both written with closed-form
    # Gaussian steps/boxes. Measured height differences 1.4e-4 V with the
    # 0.3 V aggressor (its linear interpolation at 32 samples/UI) and 5.6e-14
    # for the jittered victim alone.
    from sipi.eye_diagram import AsyncAggressor, _async_terms, _async_wave
    from sipi.eye_engine import TimeResponse
    g, gauss, h = setup()
    bits = prbs(7)
    a = 2.*bits-1
    j = np.random.default_rng(4).normal(0, .03, 127)
    wave = edge_jitter_waveform(g, h, a, j)
    peak = cursors(pulse_response(g, h)).peak
    sigma, delay = gauss.sigma, gauss.delay
    period_a = .77*UI
    ga = TimeGrid(period_a, 32, 16, 2)
    box = lambda t, w: .5*(ndtr((t-DELAY-delay)/sigma)-ndtr((t-DELAY-delay-w)/sigma))
    agg = AsyncAggressor(TimeResponse(ga, ga.time, .3*box(ga.time, period_a), 'pulse'), prbs(9),
                         start=.2*UI)
    times = np.arange(127)[None, :]*UI+(peak+np.arange(-32, 32))[:, None]*g.dt
    crosstalk = _async_wave(_async_terms([agg])[0], times)
    eye = waveform_eye(wave, bits, peak, crosstalk=crosstalk)[0]
    step = a-np.roll(a, 1)
    victim = sum(step[k]*sum(.5*ndtr((times-(k+j[k])*UI-DELAY-delay-m*g.period)/sigma)
                             for m in range(-2, 3)) for k in np.flatnonzero(step))
    victim = victim-np.mean(sum(step[k]*sum(.5*ndtr((g.time-(k+j[k])*UI-DELAY-delay-m*g.period)/sigma)
                                            for m in range(-2, 3)) for k in np.flatnonzero(step)))
    victim = victim+.5*UI*(a.sum()-np.sum(step*j))/g.period
    b = 2.*prbs(9)-1
    exact_agg = sum(b[i % 511]*.3*box(times-.2*UI-i*period_a, period_a)
                    for i in range(-20, int(times.max()/period_a)+20))
    total = victim+exact_agg
    one = bits == 1
    reference = total[:, one].min(axis=1)-total[:, ~one].max(axis=1)
    assert np.max(abs(eye.heights-reference)) < 5e-4
    no_agg = waveform_eye(wave, bits, peak)[0]
    ref_victim = victim[:, one].min(axis=1)-victim[:, ~one].max(axis=1)
    assert np.max(abs(no_agg.heights-ref_victim)) < 1e-12


def test_old_module_path_still_imports_warns_and_reexports():
    # 1D-3: the functions moved to sipi.eye_diagram; sipi.eye_edge_jitter only re-exports
    # them for one release and warns on first import. A fresh interpreter sees the
    # first import; `import sipi` and the eye document must not touch the old module.
    import json
    import os
    from pathlib import Path
    import subprocess
    import sys
    import sipi
    source = str(Path(sipi.__file__).resolve().parents[1])
    env = {**os.environ, 'PYTHONPATH': os.pathsep.join(filter(None, [source, os.environ.get('PYTHONPATH')]))}
    code = ('import json, sys, warnings\n'
            'with warnings.catch_warnings():\n'
            '    warnings.simplefilter("error")\n'
            '    import sipi, sipi.eye_document, sipi.eye_diagram\n'
            'clean = "sipi.eye_edge_jitter" not in sys.modules\n'
            'with warnings.catch_warnings(record=True) as caught:\n'
            '    warnings.simplefilter("always")\n'
            '    import sipi.eye_edge_jitter as old\n'
            'import sipi.eye_diagram as new\n'
            'same = [getattr(old, n) is getattr(new, n) for n in old.__all__]\n'
            'print(json.dumps(dict(clean=clean, same=same, names=old.__all__,\n'
            '    warnings=[(w.category.__name__, str(w.message)) for w in caught])))')
    out = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True, check=True)
    report = json.loads(out.stdout)
    assert report['clean']
    assert report['names'] == ['edge_jitter_waveform', 'waveform_eye', 'MAX_EXACT_TERMS']
    assert report['same'] == [True, True, True]
    assert [w[0] for w in report['warnings']] == ['DeprecationWarning']
    assert 'sipi.eye_diagram' in report['warnings'][0][1]
