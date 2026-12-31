# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""sipi.eye/1: strict validation, canonical bytes, budgets and execution parity."""
import copy
import json

import numpy as np
import pytest

from sipi import CrossSection, cli
from sipi.execution import execute_saved, normalize_saved, saved_schemas
from sipi.execution_request import SavedExecutionRequest
from sipi.eye_document import EyeDocument
from sipi.eye_engine import (TimeGrid, terminated_transfer, resample_transfer, gaussian_limit,
                             pulse_response)
from sipi.eye_diagram import (Aggressor, bit_eye, ctle_spectrum, peak_distortion, prbs,
                              statistical_eye, tx_ffe)
from sipi.network import rlgc_network

PAIR = dict(R=[[8., 1.], [1., 8.]], L=[[300e-9, 60e-9], [60e-9, 320e-9]],
            G=[[1e-3, -1e-4], [-1e-4, 1e-3]], C=[[110e-12, -20e-12], [-20e-12, 100e-12]])
FREQUENCY = (np.arange(1, 401)*50e6).tolist()


def network():
    return dict(kind='rlgc', frequency_hz=FREQUENCY, length_m=.1, reference_ohms=50.,
                names=['p', 'n'], **PAIR)


def fields(**changes):
    data = dict(
        signal=dict(bit_rate_bps=10e9, modulation='nrz', samples_per_ui=16,
                    pattern=dict(kind='prbs', order=7, bits=None), swing_v=.8),
        link=dict(drive={'near:p': .5, 'near:n': -.5}, observe={'far:p': 1., 'far:n': -1.},
                  terminations_ohms={'near:p': 45., 'near:n': 55., 'far:p': 50., 'far:n': 50.},
                  aggressors=[]),
        tx=dict(model='builtin', rise=dict(kind='gaussian', t20_80_s=30e-12),
                ffe=dict(taps=[1., -.1], main=0)),
        rx=dict(ctle=dict(dc_gain_db=-3., fz_hz=2e9, fp1_hz=8e9, fp2_hz=20e9),
                dfe=dict(taps=2, phase='main-cursor')),
        time_domain=dict(window_ui=64, pre_ui=4, post_cursors=50, dc='extrapolate',
                         band_taper=.1, causality='report', passivity='report'),
        analysis=dict(bit_eye=dict(voltage_bins=128, block_bits=4096),
                      statistical_eye=dict(target_ber=1e-12, noise_sigma_v=1e-3, rj_ui=.01,
                                           dj_ui=.05, sj_ui=0., voltage_bins=256,
                                           isi_oversample=16)),
        budgets=dict(max_waveform_samples=2**20, max_seconds=30.))
    data.update(changes)
    return data


def document(**changes):
    return EyeDocument(network(), **fields(**changes))


def test_registered_canonical_and_byte_identical_round_trip():
    doc = document()
    text = doc.dumps()
    assert 'sipi.eye/1' in saved_schemas()
    assert normalize_saved(text) == text
    assert EyeDocument.loads(text).dumps() == text
    compact = json.dumps(json.loads(text), separators=(',', ':'))
    assert normalize_saved(compact) == text
    # Integers are canonical floats and stay so after a second pass.
    data = doc.to_dict()
    data['signal']['swing_v'] = 1
    once = EyeDocument.from_dict(data).dumps()
    assert '"swing_v": 1.0' in once and EyeDocument.loads(once).dumps() == once


def mutate(path, value):
    data = dict(schema='sipi.eye/1', network=network(), **fields())
    target = data
    for key in path[:-1]:
        target = target[key]
    if value is KeyError:
        del target[path[-1]]
    else:
        target[path[-1]] = value
    return data


@pytest.mark.parametrize('path,value', [
    (('extra',), 1), (('signal', 'extra'), 1), (('signal', 'swing_v'), KeyError),
    (('schema',), 'sipi.eye/2'), (('signal', 'modulation'), 'pam4'),
    (('signal', 'samples_per_ui'), 128), (('signal', 'samples_per_ui'), True),
    (('signal', 'bit_rate_bps'), 0.), (('signal', 'pattern'), dict(kind='prbs', order=31, bits=None)),
    (('signal', 'pattern'), dict(kind='bits', bits='0120')), (('signal', 'pattern'), dict(kind='prbs', order=8, bits=None)),
    (('link', 'drive'), {'near:x': 1.}), (('link', 'drive'), {'near:p': 0.}),
    (('link', 'observe'), {'far:p': True}),
    (('link', 'terminations_ohms'), {'near:p': 50., 'near:n': 50., 'far:p': 50.}),
    (('link', 'terminations_ohms'), {'near:p': -1., 'near:n': 50., 'far:p': 50., 'far:n': 50.}),
    (('link', 'aggressors'), [dict(name='x', drive={'near:n': 1.}, pattern=dict(kind='bits', bits='01'),
                                   offset_ui=.03, swing_v=.8)]),
    (('link', 'aggressors'), [dict(name='x', drive={'near:n': 1.}, pattern=dict(kind='bits', bits='01'),
                                   offset_ui=0., swing_v=.8)]*2),
    (('tx', 'model'), 'ibis'), (('tx', 'ffe'), dict(taps=[], main=0)),
    (('tx', 'ffe'), dict(taps=[1.], main=1)), (('tx', 'rise'), dict(kind='gaussian', t20_80_s=0.)),
    (('rx', 'dfe'), dict(taps=60, phase='main-cursor')), (('rx', 'dfe'), dict(taps=1, phase='best')),
    (('rx', 'ctle'), dict(dc_gain_db=-3., fz_hz=0., fp1_hz=8e9, fp2_hz=20e9)),
    (('time_domain', 'dc'), 'given'), (('time_domain', 'causality'), 'repair'),
    (('time_domain', 'pre_ui'), 64), (('time_domain', 'band_taper'), 1.),
    (('time_domain', 'post_cursors'), 1001),
    (('analysis', 'bit_eye'), dict(voltage_bins=2048, block_bits=10)),
    (('analysis', 'extra'), None),
    (('budgets', 'max_waveform_samples'), 127*16-1), (('budgets', 'max_seconds'), 0.),
], ids=lambda x: '-'.join(x) if isinstance(x, tuple) else None)
def test_strict_rejection_before_calculation(path, value, monkeypatch):
    monkeypatch.setattr(EyeDocument, 'analyze', lambda *a, **k: pytest.fail('ran'))
    with pytest.raises(ValueError):
        normalize_saved(json.dumps(mutate(path, value)))


@pytest.mark.parametrize('text', [
    '{"schema":"sipi.eye/1","schema":"sipi.eye/1"}',
    None])
def test_duplicate_keys_and_nonfinite_numbers(text):
    if text is None:
        text = document().dumps().replace('"swing_v": 0.8', '"swing_v": NaN')
        assert 'NaN' in text
    with pytest.raises(ValueError):
        normalize_saved(text)


def test_field_network_validates_without_meshing_and_budget_precedes_fields(monkeypatch):
    from test_execution import line
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('meshed'))
    field = line().to_dict()
    field['frequency_hz'] = [1e3, 2e3, 3e3]
    data = dict(schema='sipi.eye/1', network=dict(kind='transmission-line', document=field),
                **fields(link=dict(drive={'near:signal': 1.}, observe={'far:signal': 1.},
                                   terminations_ohms={'near:signal': 50., 'far:signal': 50.},
                                   aggressors=[]), rx=dict(ctle=None, dfe=None)))
    text = json.dumps(data)
    canonical = normalize_saved(text)
    assert EyeDocument.loads(canonical).port_names == ('near:signal', 'far:signal')
    with pytest.raises(ValueError, match='max_evaluations'):
        execute_saved(canonical, max_evaluations=2)      # 3 frequencies, before any mesh


def direct(doc):
    """The same calculation written against the experimental functions."""
    d = doc.to_dict()
    s, k, td = d['signal'], d['link'], d['time_domain']
    net = rlgc_network(np.array(FREQUENCY), length=.1, z_ref=50., names=['p', 'n'], **PAIR)
    grid = TimeGrid(1/s['bit_rate_bps'], s['samples_per_ui'], td['window_ui'], td['pre_ui'])
    f = grid.frequency
    shape = gaussian_limit(f, 30e-12).spectrum*ctle_spectrum(f, dc_gain_db=-3., fz=2e9, fp1=8e9, fp2=20e9)

    def pulse(drive):
        h = terminated_transfer(net, drive=drive, observe=k['observe'], terminations=k['terminations_ohms'])
        r = resample_transfer(net.frequency, h.transfer, grid, dc='extrapolate', band_taper=.1)
        return tx_ffe(pulse_response(grid, r.transfer*shape), [1., -.1], 0)
    aggressors = [Aggressor(pulse(a['drive']), np.array([int(c) for c in a['pattern']['bits']]),
                            offset=round(a['offset_ui']*16), amplitude=a['swing_v']/2)
                  for a in k['aggressors']]
    common = dict(amplitude=s['swing_v']/2, dfe_taps=2, aggressors=aggressors, post_cursors=50)
    p = pulse(k['drive'])
    return (peak_distortion(p, **common), bit_eye(p, prbs(7), voltage_bins=128, **common),
            statistical_eye(p, noise_sigma=1e-3, rj=.01, dj=.05, voltage_bins=256, target_ber=1e-12,
                            **common))


@pytest.mark.parametrize('aggressor', [False, True], ids=['victim', 'next-aggressor'])
def test_execution_matches_direct_functions(aggressor):
    link = fields()['link']
    if aggressor:
        link = dict(drive={'near:p': 1.}, observe={'far:p': 1.},
                    terminations_ohms=link['terminations_ohms'],
                    aggressors=[dict(name='n-lane', drive={'near:n': 1.},
                                     pattern=dict(kind='bits', bits='0110100111'),
                                     offset_ui=.5, swing_v=.6)])
    doc = document(link=link)
    out = execute_saved(doc.dumps())
    assert out['status'] == 'complete' and out['input'] == doc.to_dict()
    r = out['result']
    pda, bit, stat = direct(doc)
    assert r['peak_distortion']['heights_v'] == pda.metrics.heights.tolist()
    assert r['bit_eye']['heights_v'] == bit.metrics.heights.tolist()
    assert r['bit_eye']['histogram'] == bit.histogram.tolist()
    assert r['statistical_eye']['ber'] == stat.ber.tolist()
    assert r['statistical_eye']['height_v'] == stat.height and r['bit_eye']['width_ui'] == bit.metrics.width
    assert r['bit_eye']['dfe_weights_v'] == bit.dfe_weights.tolist()
    assert r['aggressors'] == (['n-lane'] if aggressor else [])
    diag = r['diagnostics']
    assert diag['dc_method'] == 'extrapolate' and diag['corrections_applied'] == []
    assert diag['passivity_max_sigma'] < 1 and diag['reciprocity_max'] < 1e-12
    assert diag['notes'][0].startswith('DC extrapolated')
    assert diag['max_abs_scd21'] > 1e-3      # asymmetric pair converts modes


def test_two_port_has_no_mode_conversion_and_ber_shapes():
    net = dict(kind='rlgc', frequency_hz=FREQUENCY, R=[[5.]], L=[[250e-9]], G=[[1e-3]],
               C=[[100e-12]], length_m=.1, reference_ohms=50., names=['s'])
    doc = EyeDocument(net, **fields(link=dict(drive={'near:s': 1.}, observe={'far:s': 1.},
        terminations_ohms={'near:s': 50., 'far:s': 50.}, aggressors=[]),
        analysis=dict(bit_eye=None, statistical_eye=dict(target_ber=1e-9, noise_sigma_v=0.,
            rj_ui=0., dj_ui=0., sj_ui=.05, voltage_bins=65, isi_oversample=4))))
    r = execute_saved(doc.dumps())['result']
    assert r['diagnostics']['max_abs_scd21'] is None and r['bit_eye'] is None
    assert np.shape(r['statistical_eye']['ber']) == (32, 65)
    assert len(r['pulse']['response_v_per_v']) == 64*16
    assert r['grid'] == dict(unit_interval_s=1e-10, dt_s=1e-10/16, samples_per_ui=16, window_ui=64,
                             pre_ui=4, nyquist_hz=8e10)


def test_request_receipt_cli_and_time_budget(tmp_path, capsys):
    doc = document()
    text = doc.dumps()
    receipt = SavedExecutionRequest(text).run()
    assert receipt['execution']['status'] == 'complete'
    source = tmp_path / 'eye.json'
    source.write_text(text, encoding='utf-8')
    assert cli.main(['run', str(source)]) == 0
    assert json.loads(capsys.readouterr().out) == receipt
    assert cli.main(['validate', str(source)]) == 0
    assert capsys.readouterr().out == text+'\n'
    slow = doc.to_dict()
    slow['budgets']['max_seconds'] = 1e-9
    out = execute_saved(json.dumps(slow))
    assert out['status'] == 'failed' and out['result'] is None
    assert out['error']['type'] == 'EyeCancelled'
    source2 = tmp_path / 'slow.json'
    source2.write_text(json.dumps(slow), encoding='utf-8')
    assert cli.main(['run', str(source2)]) == 1
    capsys.readouterr()


def test_time_budget_does_not_depend_on_the_coarse_monotonic_clock(monkeypatch):
    # Windows' time.monotonic() advances in ticks of about 15.6 ms: a run that ends inside one
    # tick read 0 s elapsed and was not stopped. A monotonic clock that never ticks must not
    # hide the budget.
    import time
    import types
    from sipi import eye_diagram, eye_document
    coarse = types.SimpleNamespace(monotonic=lambda: 0., perf_counter=time.perf_counter)
    monkeypatch.setattr(eye_document, '_time', coarse)
    monkeypatch.setattr(eye_diagram, '_time', coarse)
    slow = document().to_dict()
    slow['budgets']['max_seconds'] = 1e-9
    out = execute_saved(json.dumps(slow))
    assert out['status'] == 'failed' and out['error']['type'] == 'EyeCancelled'


def test_band_edge_ringing_is_reported():
    # The test pair's data stop at 20 GHz, where the 30 ps Gaussian and the
    # CTLE leave 0.162 of the shaped maximum and the cut rings through the
    # window (for a symmetric pair the tail energy was 1.5e-8 against 5e-25
    # on the grid). Data to 50 GHz measured 8.8e-7, below the 1e-3 warning.
    narrow = execute_saved(document().dumps())['result']['diagnostics']
    assert abs(narrow['band_edge_fraction']-.1617) < 1e-3
    assert any('band edge rings' in w for w in narrow['warnings'])
    wide = dict(network(), frequency_hz=(np.arange(1, 1001)*50e6).tolist())
    result = execute_saved(EyeDocument(wide, **fields()).dumps())['result']['diagnostics']
    assert result['band_edge_fraction'] < 1e-3
    assert not any('band edge' in w for w in result['warnings'])


def test_extrapolated_band_is_a_warning_with_unchanged_values():
    # Data from 50 MHz at 10 Gb/s: f0 T = 0.005, no warning. The same pair from
    # 2 GHz (f0 T = 0.2): one added warning; with the threshold made infinite
    # the result is otherwise identical, value for value.
    import sipi.eye_engine as engine
    base = execute_saved(document().dumps())['result']['diagnostics']
    assert not any('data start at' in w for w in base['warnings'] + base['notes'])
    late = EyeDocument(dict(network(), frequency_hz=FREQUENCY[39:]), **fields()).dumps()
    warned = execute_saved(late)['result']
    original = engine.EXTRAPOLATED_BAND_WARNING
    try:
        engine.EXTRAPOLATED_BAND_WARNING = np.inf
        plain = execute_saved(late)['result']
    finally:
        engine.EXTRAPOLATED_BAND_WARNING = original
    added = [w for w in warned['diagnostics']['warnings'] if w.startswith('data start at 2e+09 Hz')]
    assert len(added) == 1 and 'bandpass data cannot represent a baseband channel' in added[0]
    for key in ('warnings', 'notes'):
        rest = [w for w in warned['diagnostics'][key] if not w.startswith('data start at')]
        assert rest == plain['diagnostics'][key]
    warned['diagnostics'].pop('warnings'), warned['diagnostics'].pop('notes')
    plain['diagnostics'].pop('warnings'), plain['diagnostics'].pop('notes')
    assert json.dumps(warned, sort_keys=True) == json.dumps(plain, sort_keys=True)


def pam4_fields(inner=1/3, **changes):
    data = fields(**changes)
    data['signal'] = dict(data['signal'], modulation='pam4', pam4=dict(inner_level=inner))
    return data


def test_nrz_bytes_unchanged_and_pam4_block_rules():
    # SHA-256 of this NRZ document's canonical bytes before PAM4 existed.
    import hashlib
    assert hashlib.sha256(document().dumps().encode()).hexdigest() == \
        'e1068124e8f8d1b4c49c1794bd451b15515ff2b6aaa8ad90bde6ceee9bd9b8bf'
    pam4 = EyeDocument(network(), **pam4_fields())
    assert normalize_saved(pam4.dumps()) == pam4.dumps()
    bad = [dict(fields()['signal'], pam4=dict(inner_level=.3)),          # pam4 block on NRZ
           dict(pam4_fields()['signal'], pam4=dict(inner_level=1.)),
           dict(pam4_fields()['signal'], pam4=dict(inner_level=.3, rlm=.9))]
    missing = dict(pam4_fields()['signal'])
    del missing['pam4']
    for signal in bad+[missing]:
        with pytest.raises(ValueError):
            EyeDocument(network(), **dict(fields(), signal=signal))
    # PRBS7 (127 bits, odd) is used twice: 127 symbols of 16 samples.
    data = pam4_fields(budgets=dict(max_waveform_samples=127*16-1, max_seconds=30.))
    with pytest.raises(ValueError, match='waveform samples'):
        EyeDocument(network(), **data)


@pytest.mark.parametrize('inner', [1/3, .3])
def test_pam4_execution_matches_direct_functions(inner):
    from sipi.eye_diagram import pam4_bit_eye, pam4_peak_distortion, pam4_statistical_eye
    doc = EyeDocument(network(), **pam4_fields(inner))
    r = execute_saved(doc.dumps())['result']
    net = rlgc_network(np.array(FREQUENCY), length=.1, z_ref=50., names=['p', 'n'], **PAIR)
    grid = TimeGrid(1e-10, 16, 64, 4)
    f = grid.frequency
    k = doc.to_dict()['link']
    h = terminated_transfer(net, drive=k['drive'], observe=k['observe'],
                            terminations=k['terminations_ohms'])
    rs = resample_transfer(net.frequency, h.transfer, grid, dc='extrapolate', band_taper=.1)
    shape = gaussian_limit(f, 30e-12).spectrum*ctle_spectrum(f, dc_gain_db=-3., fz=2e9, fp1=8e9,
                                                              fp2=20e9)
    pulse = tx_ffe(pulse_response(grid, rs.transfer*shape), [1., -.1], 0)
    common = dict(amplitude=.4, inner_level=inner, dfe_taps=2, post_cursors=50)
    worst = pam4_peak_distortion(pulse, **common)
    bit = pam4_bit_eye(pulse, prbs(7), voltage_bins=128, **common)
    stat = pam4_statistical_eye(pulse, noise_sigma=1e-3, rj=.01, dj=.05, voltage_bins=256,
                                target_ber=1e-12, **common)
    for i in range(3):
        assert r['peak_distortion']['eyes'][i]['heights_v'] == worst.eyes[i].heights.tolist()
        assert r['bit_eye']['eyes'][i]['heights_v'] == bit.eyes[i].heights.tolist()
        assert r['statistical_eye']['eyes'][i]['height_v'] == stat.eyes[i].height
    assert r['statistical_eye']['ber'] == stat.ber.tolist()
    assert r['bit_eye']['symbols'] == 127 and r['bit_eye']['levels_v'] == (.4*np.array(
        [-1, -inner, inner, 1])).tolist()


def jitter_fields(modulation='nrz', jitter=None, **changes):
    data = pam4_fields(**changes) if modulation == 'pam4' else fields(**changes)
    data['time_domain'] = dict(data['time_domain'], window_ui=127, post_cursors=120)
    data['tx'] = dict(data['tx'], edge_jitter=jitter or dict(rj_ui=0., dj_ui=0., sj_ui=0.,
                                                             sj_frequency_hz=0., seed=0))
    return data


@pytest.mark.parametrize('modulation', ['nrz', 'pam4'])
def test_edge_jitter_without_jitter_reproduces_bit_eye(modulation):
    # Window = pattern period (PRBS7, 127 UI), so the exact-edge waveform eye
    # and the cursor bit eye see the same circular pulse; DFE and FFE apply to
    # both. Measured agreement 1e-15 level.
    r = execute_saved(EyeDocument(network(), **jitter_fields(modulation)).dumps())['result']
    jit, bit = r['edge_jitter_eye'], r['bit_eye']
    eyes = bit['eyes'] if modulation == 'pam4' else [bit]
    assert jit['symbols'] == 127 and jit['rms_jitter_ui'] == 0 and jit['method'] == 'exact-edge-phase'
    for got, expected in zip(jit['eyes'], eyes):
        assert np.max(abs(np.array(got['heights_v'])-expected['heights_v'])) < 1e-12


def test_edge_jitter_document_matches_engine_and_is_deterministic():
    from sipi.eye_diagram import edge_jitter_waveform, waveform_eye
    from sipi.eye_diagram import peak_distortion
    spec = dict(rj_ui=.02, dj_ui=.04, sj_ui=.01, sj_frequency_hz=1e8, seed=7)
    doc = EyeDocument(network(), **jitter_fields(jitter=spec))
    text = doc.dumps()
    assert '"edge_jitter"' in text and normalize_saved(text) == text
    first = execute_saved(text)['result']['edge_jitter_eye']
    assert execute_saved(text)['result']['edge_jitter_eye'] == first
    # Same calculation with the engine functions and the documented jitter law.
    net = rlgc_network(np.array(FREQUENCY), length=.1, z_ref=50., names=['p', 'n'], **PAIR)
    k = doc.to_dict()['link']
    h = terminated_transfer(net, drive=k['drive'], observe=k['observe'],
                            terminations=k['terminations_ohms'])
    g = TimeGrid(1e-10, 16, 127, 0)
    f = g.frequency
    shape = gaussian_limit(f, 30e-12).spectrum*ctle_spectrum(f, dc_gain_db=-3., fz=2e9, fp1=8e9,
                                                              fp2=20e9)
    spectrum = resample_transfer(net.frequency, h.transfer, g, dc='extrapolate',
                                 band_taper=.1).transfer*shape
    bits = prbs(7)
    a = .4*(2.*bits-1)
    a = a-.1*np.roll(a, 1)
    rng = np.random.default_rng(7)
    n = np.arange(127)
    jitter = .02*rng.standard_normal(127)+.02*(2*rng.integers(0, 2, 127)-1)+.01*np.sin(2*np.pi*1e8*n/1e10)
    wave = edge_jitter_waveform(g, spectrum, a, jitter)
    pulse = tx_ffe(pulse_response(g, spectrum), [1., -.1], 0)
    grid64 = TimeGrid(1e-10, 16, 127, 4)
    weights = peak_distortion(tx_ffe(pulse_response(grid64, resample_transfer(
        net.frequency, h.transfer, grid64, dc='extrapolate', band_taper=.1).transfer*_shape(grid64)),
        [1., -.1], 0), amplitude=.4, dfe_taps=2, post_cursors=120).dfe_weights
    eye = waveform_eye(wave, bits, int(np.argmax(pulse.values)), dfe=(weights, np.array([-1., 1.])))[0]
    assert first['eyes'][0]['heights_v'] == eye.heights.tolist()
    assert abs(first['rms_jitter_ui']-np.sqrt(np.mean(jitter**2))) < 1e-15
    clean = execute_saved(EyeDocument(network(), **jitter_fields()).dumps())['result']['edge_jitter_eye']
    assert first['eyes'][0]['width_ui'] < clean['eyes'][0]['width_ui']


def _shape(g):
    f = g.frequency
    return gaussian_limit(f, 30e-12).spectrum*ctle_spectrum(f, dc_gain_db=-3., fz=2e9, fp1=8e9, fp2=20e9)


def test_edge_jitter_limits():
    # Same input as before; synchronous aggressors are now allowed when their
    # symbol count divides the victim's, so this one fails for that reason.
    with pytest.raises(ValueError, match='its 2 symbols must divide the victim pattern'):
        data = jitter_fields()
        data['link'] = dict(data['link'], aggressors=[dict(name='x', drive={'near:n': 1.},
            pattern=dict(kind='bits', bits='01'), offset_ui=0., swing_v=.8)])
        EyeDocument(network(), **data)
    with pytest.raises(ValueError, match='edge-frequency terms'):
        data = jitter_fields()
        data['signal'] = dict(data['signal'], pattern=dict(kind='prbs', order=15, bits=None))
        data['budgets'] = dict(max_waveform_samples=2**25, max_seconds=30.)
        EyeDocument(network(), **data)
    with pytest.raises(ValueError):
        EyeDocument(network(), **jitter_fields(jitter=dict(rj_ui=.6, dj_ui=0., sj_ui=0.,
                                                            sj_frequency_hz=0., seed=0)))


def test_async_aggressor_document_matches_engine():
    from sipi.eye_diagram import AsyncAggressor
    link = dict(drive={'near:p': 1.}, observe={'far:p': 1.},
                terminations_ohms=fields()['link']['terminations_ohms'],
                aggressors=[dict(name='other-rate', drive={'near:n': 1.},
                                 pattern=dict(kind='bits', bits='0110100111'),
                                 offset_ui=.37, swing_v=.6, bit_rate_bps=7.7e9)])
    doc = EyeDocument(network(), **fields(link=link))
    text = doc.dumps()
    assert normalize_saved(text) == text and '"bit_rate_bps": 7700000000.0' in text
    r = execute_saved(text)['result']
    net = rlgc_network(np.array(FREQUENCY), length=.1, z_ref=50., names=['p', 'n'], **PAIR)

    def pulse(drive, grid):
        h = terminated_transfer(net, drive=drive, observe=link['observe'],
                                terminations=link['terminations_ohms'])
        rs = resample_transfer(net.frequency, h.transfer, grid, dc='extrapolate', band_taper=.1)
        return tx_ffe(pulse_response(grid, rs.transfer*_shape(grid)), [1., -.1], 0)
    victim = pulse(link['drive'], TimeGrid(1e-10, 16, 64, 4))
    other = pulse({'near:n': 1.}, TimeGrid(1/7.7e9, 16, 50, 4))      # ceil(64*0.77), ceil(4*0.77)
    agg = AsyncAggressor(other, np.array([0, 1, 1, 0, 1, 0, 0, 1, 1, 1]), start=.37e-10, amplitude=.3)
    common = dict(amplitude=.4, dfe_taps=2, aggressors=[agg], post_cursors=50)
    assert r['bit_eye']['heights_v'] == bit_eye(victim, prbs(7), voltage_bins=128,
                                                **common).metrics.heights.tolist()
    assert r['peak_distortion']['heights_v'] == peak_distortion(victim, **common).metrics.heights.tolist()
    with pytest.raises(ValueError):
        bad = copy.deepcopy(link)
        bad['aggressors'][0]['bit_rate_bps'] = 0.
        EyeDocument(network(), **fields(link=bad))


@pytest.mark.parametrize('modulation', ['nrz', 'pam4'])
def test_mask_document_matches_engine(modulation):
    from sipi.eye_diagram import EyeMask, pam4_bit_eye, pam4_statistical_eye
    data = pam4_fields() if modulation == 'pam4' else fields()
    data['analysis'] = dict(data['analysis'], mask=dict(
        shape=dict(kind='hexagon', width_ui=.3, height_v=.02, flat_ui=.1), centre_ui=-.25))
    doc = EyeDocument(network(), **data)
    assert normalize_saved(doc.dumps()) == doc.dumps()
    r = execute_saved(doc.dumps())['result']
    key = 'masks' if modulation == 'pam4' else 'mask'
    got = r['bit_eye'][key] if modulation == 'pam4' else [r['bit_eye'][key]]
    stat = r['statistical_eye'][key] if modulation == 'pam4' else [r['statistical_eye'][key]]
    assert all(m['centre_phase_ui'] == -.25 for m in got+stat)
    assert all(m['violations'] is None for m in stat)
    assert all((m['violations'] == 0) == m['passed'] == (m['margin_v'] >= 0) for m in got)
    polygon = copy.deepcopy(data)
    polygon['analysis']['mask']['shape'] = dict(kind='polygon', points=[[-.15, 0.], [-.05, -.01],
        [.05, -.01], [.15, 0.], [.05, .01], [-.05, .01]])
    same = execute_saved(EyeDocument(network(), **polygon).dumps())['result']
    assert same['bit_eye'][key] == r['bit_eye'][key]        # the same hexagon as points
    for bad in (dict(kind='polygon', points=[[0, 0], [1, 0], [0, 1]]),
                dict(kind='circle', radius=.1)):
        broken = copy.deepcopy(data)
        broken['analysis']['mask']['shape'] = bad
        with pytest.raises(ValueError):
            EyeDocument(network(), **broken)


def test_equalization_search_document_applies_the_best_setting():
    data = fields()
    data['analysis'] = dict(data['analysis'], equalization_search=dict(
        ctle_dc_gain_db=[-6., -3., 0.], ffe=[dict(taps=[1.], main=0), dict(taps=[1., -.1], main=0),
                                            dict(taps=[1., -.2], main=0)],
        objective='peak-distortion'))
    doc = EyeDocument(network(), **data)
    assert normalize_saved(doc.dumps()) == doc.dumps()
    r = execute_saved(doc.dumps())['result']
    q = r['equalization_search']
    heights = [c['height_v'] for c in q['candidates']]
    assert len(heights) == 9 and q['best'] == int(np.argmax(heights))
    best = q['candidates'][q['best']]
    assert r['peak_distortion']['height_v'] == best['height_v']
    # The final eyes equal a document with the chosen setting written in.
    fixed = fields(tx=dict(fields()['tx'], ffe=dict(taps=best['ffe_taps'], main=best['ffe_main'])),
                   rx=dict(fields()['rx'], ctle=dict(fields()['rx']['ctle'],
                                                     dc_gain_db=best['ctle_dc_gain_db'])))
    direct = execute_saved(EyeDocument(network(), **fixed).dumps())['result']
    assert direct['bit_eye']['heights_v'] == r['bit_eye']['heights_v']
    assert direct['statistical_eye']['ber'] == r['statistical_eye']['ber']
    assert 'equalization_search' not in direct
    for change in (dict(objective='best'), dict(ctle_dc_gain_db=[]),
                   dict(ffe=[dict(taps=[1.], main=0)]*300)):
        broken = copy.deepcopy(data)
        broken['analysis']['equalization_search'].update(change)
        with pytest.raises(ValueError):
            EyeDocument(network(), **broken)


def test_touchstone_and_assembly_networks_run_end_to_end():
    # A SIPI-written .s4p of the test pair (17 significant digits) gives the
    # same eyes as the RLGC object; two cascaded 5 cm halves match the 10 cm
    # line (cascade roundoff only).
    from sipi.assembly_document import NetworkAssemblyDocument
    rlgc = network()
    net = rlgc_network(np.array(FREQUENCY), length=.1, z_ref=50., names=['p', 'n'], **PAIR)
    touchstone = dict(kind='touchstone', text=net.touchstone(), ports=4,
                      port_names=list(net.port_names))
    base = execute_saved(document().dumps())['result']
    text = EyeDocument(touchstone, **fields()).dumps()
    assert len(text.encode()) > 262144                       # real files need a larger limit
    with pytest.raises(ValueError, match='max_input_bytes'):
        execute_saved(text)
    via_file = execute_saved(text, max_input_bytes=2**22)['result']
    assert via_file['bit_eye']['heights_v'] == base['bit_eye']['heights_v']
    assert via_file['statistical_eye']['ber'] == base['statistical_eye']['ber']
    half = dict(rlgc, length_m=.05)
    second = dict(half, names=['p2', 'n2'])
    assembly = NetworkAssemblyDocument(half, connections=[dict(network=second,
        ports=[['far:p', 'near:p2'], ['far:n', 'near:n2']])])
    link = dict(drive={'near:p': .5, 'near:n': -.5}, observe={'far:p2': 1., 'far:n2': -1.},
                terminations_ohms={'near:p': 45., 'near:n': 55., 'far:p2': 50., 'far:n2': 50.},
                aggressors=[])
    cascade = execute_saved(EyeDocument(dict(kind='network-assembly', document=assembly.to_dict()),
                                        **fields(link=link)).dumps())['result']
    assert np.max(abs(np.array(cascade['bit_eye']['heights_v'])-base['bit_eye']['heights_v'])) < 1e-9
    assert cascade['diagnostics']['max_abs_scd21'] is None        # far ports renamed p2/n2


def test_field_solved_pair_runs_end_to_end():
    # A transmission-line/8 coupled microstrip (panel currents, rough copper,
    # constant tan(delta)) solved at 8 frequencies: complete, the pair's mode
    # conversion is reported, and the coarse 25 GHz/8 spacing is noted.
    from sipi import CrossSectionDocument
    from sipi.templates import coupled_microstrip
    from sipi.default_line import DefaultPanelTransmissionLineDocument
    section = coupled_microstrip(width=.12e-3, gap=.15e-3, substrate_height=.1e-3, eps_r=3.7,
                                 thickness=35e-6, tan_delta=.01)
    rough = dict(kind='surface', conductivity=58e6, ground_thickness=35e-6, relative_permeability=1.,
                 roughness=dict(kind='hammerstad', rms_m=.5e-6))
    line = DefaultPanelTransmissionLineDocument(
        CrossSectionDocument(section, mesh=dict(edge_size=2.5e-6, far_size=.1e-3, grade=.05)),
        list(np.linspace(1e9, 25e9, 8)), materials={}, conductor=rough, length=.02)
    ports = ['near:positive', 'near:negative', 'far:positive', 'far:negative']
    link = dict(drive={ports[0]: .5, ports[1]: -.5}, observe={ports[2]: 1., ports[3]: -1.},
                terminations_ohms={p: 50. for p in ports}, aggressors=[])
    data = fields(link=link, rx=dict(ctle=None, dfe=None),
                  budgets=dict(max_waveform_samples=2**20, max_seconds=300.))
    out = execute_saved(EyeDocument(dict(kind='transmission-line', document=line.to_dict()),
                                    **data).dumps())
    d = out['result']['diagnostics']
    assert out['status'] == 'complete' and d['max_abs_scd21'] is not None
    assert d['passivity_max_sigma'] <= 1 and any('data spacing' in n for n in d['notes'])
    assert out['result']['bit_eye']['height_v'] > 0
    # Surface-impedance copper has no DC: the extrapolation note names the alternatives.
    from sipi.model_dc import SURFACE_DC_NOTE
    assert d['dc_method'] == 'extrapolate' and SURFACE_DC_NOTE in d['notes']


def test_nested_field_line_still_counts_against_max_evaluations(monkeypatch):
    from test_execution import line
    from sipi.assembly_document import NetworkAssemblyDocument
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('meshed'))
    field = line().to_dict()
    field['frequency_hz'] = [1e3, 2e3, 3e3]
    rlgc = dict(kind='rlgc', frequency_hz=[1e3, 2e3, 3e3], R=[[0.]], L=[[250e-9]], G=[[0.]],
                C=[[100e-12]], length_m=.01, reference_ohms=50., names=['s2'])
    assembly = NetworkAssemblyDocument(dict(kind='transmission-line', document=field),
                                       connections=[dict(network=rlgc, ports=[['far:signal', 'near:s2']])])
    link = dict(drive={'near:signal': 1.}, observe={'far:s2': 1.},
                terminations_ohms={'near:signal': 50., 'far:s2': 50.}, aggressors=[])
    text = EyeDocument(dict(kind='network-assembly', document=assembly.to_dict()),
                       **fields(link=link, rx=dict(ctle=None, dfe=None))).dumps()
    with pytest.raises(ValueError, match='max_evaluations'):
        execute_saved(text, max_evaluations=2)


def jitter_aggressor_fields(asynchronous, jitter=None, modulation='nrz'):
    data = jitter_fields(modulation, jitter)
    victim = ''.join(str(b) for b in prbs(7))+'0'                  # 128 bits
    data['signal'] = dict(data['signal'], pattern=dict(kind='bits', bits=victim))
    data['time_domain'] = dict(data['time_domain'], window_ui=128 if modulation == 'nrz' else 64)
    aggressor = dict(name='n-lane', drive={'near:n': 1.}, pattern=dict(kind='bits', bits='0110100111010010'),
                     offset_ui=.25, swing_v=.6)
    if asynchronous:
        aggressor.update(offset_ui=.37, bit_rate_bps=7.7e9)
    data['link'] = dict(drive={'near:p': 1.}, observe={'far:p': 1.},
                        terminations_ohms=fields()['link']['terminations_ohms'], aggressors=[aggressor])
    return data


@pytest.mark.parametrize('asynchronous', [False, True], ids=['synchronous', 'free-running'])
@pytest.mark.parametrize('modulation', ['nrz', 'pam4'])
def test_edge_jitter_with_aggressors_reduces_to_the_bit_eye(asynchronous, modulation):
    # Zero jitter, window = pattern period: the exact edge waveform plus the
    # jitter-free aggressor equals the cursor bit eye with the same aggressor
    # (synchronous: superposed on the period grid; free-running: the same
    # interpolated waveform at the victim sample times). Measured 1e-15 level.
    r = execute_saved(EyeDocument(network(), **jitter_aggressor_fields(asynchronous,
                                                                       modulation=modulation)).dumps())['result']
    bit = r['bit_eye']['eyes'] if modulation == 'pam4' else [r['bit_eye']]
    for got, expected in zip(r['edge_jitter_eye']['eyes'], bit):
        assert np.max(abs(np.array(got['heights_v'])-expected['heights_v'])) < 1e-12


def test_edge_jitter_with_aggressor_rules():
    spec = dict(rj_ui=.03, dj_ui=0., sj_ui=0., sj_frequency_hz=0., seed=3)
    quiet = execute_saved(EyeDocument(network(), **jitter_aggressor_fields(False, spec)).dumps())['result']
    alone = jitter_fields(jitter=spec)
    alone['signal'] = dict(alone['signal'], pattern=dict(kind='bits', bits=''.join(str(b) for b in prbs(7))+'0'))
    alone['time_domain'] = dict(alone['time_domain'], window_ui=128)
    alone['link'] = dict(drive={'near:p': 1.}, observe={'far:p': 1.},
                         terminations_ohms=fields()['link']['terminations_ohms'], aggressors=[])
    clean = execute_saved(EyeDocument(network(), **alone).dumps())['result']
    assert quiet['edge_jitter_eye']['eyes'][0]['height_v'] < clean['edge_jitter_eye']['eyes'][0]['height_v']
    bad = jitter_aggressor_fields(False)
    bad['link']['aggressors'][0]['pattern'] = dict(kind='bits', bits='011')    # 3 does not divide 128
    with pytest.raises(ValueError, match='must divide the victim pattern'):
        EyeDocument(network(), **bad)


@pytest.mark.parametrize('asynchronous', [False, True], ids=['synchronous', 'free-running'])
@pytest.mark.parametrize('objective', ['peak-distortion', 'statistical'])
def test_equalization_search_includes_reequalized_crosstalk(asynchronous, objective):
    # Every candidate's height, with the aggressor re-equalized by the same
    # CTLE gain and FFE, equals a document with that setting written in
    # (an independent path through the whole pipeline); exact equality.
    aggressor = dict(name='n-lane', drive={'near:n': 1.}, pattern=dict(kind='prbs', order=7, bits=None),
                     offset_ui=.25, swing_v=.6)
    if asynchronous:
        aggressor.update(offset_ui=.37, bit_rate_bps=7.7e9)
    link = dict(drive={'near:p': 1.}, observe={'far:p': 1.},
                terminations_ohms=fields()['link']['terminations_ohms'], aggressors=[aggressor])
    data = fields(link=link, analysis=dict(fields()['analysis'], bit_eye=None))
    data['analysis']['equalization_search'] = dict(
        ctle_dc_gain_db=[-6., 0.], ffe=[dict(taps=[1.], main=0), dict(taps=[1., -.15], main=0)],
        objective=objective)
    r = execute_saved(EyeDocument(network(), **data).dumps())['result']
    q = r['equalization_search']
    for row in q['candidates']:
        fixed = copy.deepcopy(data)
        del fixed['analysis']['equalization_search']
        fixed['tx']['ffe'] = dict(taps=row['ffe_taps'], main=row['ffe_main'])
        fixed['rx']['ctle']['dc_gain_db'] = row['ctle_dc_gain_db']
        direct = execute_saved(EyeDocument(network(), **fixed).dumps())['result']
        key = 'peak_distortion' if objective == 'peak-distortion' else 'statistical_eye'
        assert row['height_v'] == direct[key]['height_v']
    alone = copy.deepcopy(data)
    alone['link']['aggressors'] = []
    quiet = execute_saved(EyeDocument(network(), **alone).dumps())['result']['equalization_search']
    assert [c['height_v'] for c in q['candidates']] != [c['height_v'] for c in quiet['candidates']]


def test_equalization_search_over_ctle_zero_poles_second_form_and_dfe_taps():
    # Each candidate equals a document with that CTLE (second form included) and DFE tap count
    # written in (an independent path through the whole pipeline); exact equality.
    ctle = dict(fields()['rx']['ctle'], dc_gain2_db=-3., f_lf_hz=3e8)
    data = fields(rx=dict(fields()['rx'], ctle=ctle), analysis=dict(fields()['analysis'], bit_eye=None))
    data['analysis']['equalization_search'] = dict(
        ctle_dc_gain_db=[-6., -3.], ffe=None, objective='peak-distortion', ctle_dc_gain2_db=[-3., 0.],
        ctle_fz_hz=[ctle['fz_hz'], 2*ctle['fz_hz']], dfe_taps=[0, 2])
    doc = EyeDocument(network(), **data)
    assert normalize_saved(doc.dumps()) == doc.dumps()
    r = execute_saved(doc.dumps())['result']
    q = r['equalization_search']
    assert len(q['candidates']) == 16
    order = [(c['ctle']['dc_gain_db'], c['ctle']['dc_gain2_db'], c['ctle']['fz_hz'], c['dfe_taps'])
             for c in q['candidates']]
    assert order == [(g, g2, fz, n) for g in (-6., -3.) for g2 in (-3., 0.)
                     for fz in (ctle['fz_hz'], 2*ctle['fz_hz']) for n in (0, 2)]
    heights = [c['height_v'] for c in q['candidates']]
    assert q['best'] == heights.index(max(heights))
    for row in q['candidates']:
        fixed = copy.deepcopy(data)
        del fixed['analysis']['equalization_search']
        fixed['rx']['ctle'] = row['ctle']
        fixed['rx']['dfe'] = None if row['dfe_taps'] == 0 else dict(taps=row['dfe_taps'], phase='main-cursor')
        direct = execute_saved(EyeDocument(network(), **fixed).dumps())['result']
        assert row['height_v'] == direct['peak_distortion']['height_v']
    best = q['candidates'][q['best']]
    assert r['peak_distortion']['height_v'] == best['height_v']


def test_equalization_search_lists_are_checked_before_work():
    data = fields()
    data['analysis'] = dict(data['analysis'], equalization_search=dict(
        ctle_dc_gain_db=None, ffe=None, objective='peak-distortion'))
    for change, message in ((dict(ctle_dc_gain2_db=[0.]), 'dc_gain2_db and f_lf_hz'),
                            (dict(ctle_fp1_hz=[]), 'nonempty'), (dict(ctle_fp2_hz=[0.]), 'ctle_fp2_hz'),
                            (dict(dfe_taps=[10**6]), 'dfe_taps'),
                            (dict(ctle_fz_hz=[1e9]*16, ctle_fp1_hz=[2e10]*17), 'exceed 256')):
        broken = copy.deepcopy(data)
        broken['analysis']['equalization_search'].update(change)
        with pytest.raises(ValueError, match=message):
            EyeDocument(network(), **broken)
    no_ctle = copy.deepcopy(data)
    no_ctle['rx']['ctle'] = None
    no_ctle['analysis']['equalization_search']['ctle_fz_hz'] = [1e9]
    with pytest.raises(ValueError, match='needs rx.ctle'):
        EyeDocument(network(), **no_ctle)
    half = copy.deepcopy(data)
    half['rx']['ctle'] = dict(half['rx']['ctle'], dc_gain2_db=0.)
    with pytest.raises(ValueError, match='go together'):
        EyeDocument(network(), **half)


def test_rx_dfe_limit_runs_like_the_direct_call_and_is_checked():
    data = fields(analysis=dict(fields()['analysis'], bit_eye=None))
    data['rx'] = dict(data['rx'], dfe=dict(taps=2, phase='main-cursor', limit=.05))
    doc = EyeDocument(network(), **data)
    assert normalize_saved(doc.dumps()) == doc.dumps() and '"limit": 0.05' in doc.dumps()
    result = doc.analyze()
    direct = peak_distortion(result.pulse, amplitude=data['signal']['swing_v']/2, dfe_taps=2,
                             dfe_limit=.05, post_cursors=data['time_domain']['post_cursors'])
    assert result.peak_distortion.metrics.height == direct.metrics.height
    for limit, message in ((-.1, 'limit'), ([.1, .1, .1], 'one per tap')):
        broken = copy.deepcopy(data)
        broken['rx']['dfe']['limit'] = limit
        with pytest.raises(ValueError, match=message):
            EyeDocument(network(), **broken)
    search = copy.deepcopy(data)
    search['rx']['dfe']['limit'] = [.1, .05]
    search['analysis']['equalization_search'] = dict(ctle_dc_gain_db=None, ffe=None,
                                                     objective='peak-distortion', dfe_taps=[1, 2])
    with pytest.raises(ValueError, match='one number'):
        EyeDocument(network(), **search)


# Aggressor transmitter jitter (sipi-lab notes/aggressor-jitter-2026-12-31).

def _lane(**extra):
    return dict(dict(name='n-lane', drive={'near:n': 1.}, pattern=dict(kind='prbs', order=7, bits=None),
                     offset_ui=.5, swing_v=.3), **extra)


_ZERO_EDGE = dict(rj_ui=0., dj_ui=0., sj_ui=0., sj_frequency_hz=0., seed=11)
_ZERO_TIMING = dict(rj_ui=0., dj_ui=0., sj_ui=0.)
_STAT = dict(target_ber=1e-12, noise_sigma_v=.005, rj_ui=.01, dj_ui=0., sj_ui=0., voltage_bins=128,
             isi_oversample=4)


def _jittered(lanes, modulation='nrz'):
    data = jitter_fields(modulation)
    data['link'] = dict(data['link'], aggressors=lanes)
    data['analysis'] = dict(data['analysis'], statistical_eye=_STAT)
    return data


@pytest.mark.parametrize('modulation', ['nrz', 'pam4'])
@pytest.mark.parametrize('free', [False, True], ids=['synchronous', 'free-running'])
def test_zero_aggressor_jitter_is_today_with_a_note(modulation, free):
    rate = dict(bit_rate_bps=7.7e9) if free else {}
    base = EyeDocument(network(), **_jittered([_lane(**rate)], modulation)).analyze().to_dict()
    zero = EyeDocument(network(), **_jittered([_lane(**rate, edge_jitter=_ZERO_EDGE,
                                                     timing_jitter=_ZERO_TIMING)], modulation))
    assert '"timing_jitter"' in zero.dumps() and normalize_saved(zero.dumps()) == zero.dumps()
    zero = zero.analyze().to_dict()
    notes = zero['diagnostics'].pop('notes')
    assert notes[:-2] == base['diagnostics'].pop('notes')
    assert zero == base
    timing = ("timing_jitter has no effect: a free-running aggressor's phase is already uniform in "
              "the statistical eye" if free else 'timing_jitter is used by the statistical eye only')
    assert notes[-2:] == ["aggressor 'n-lane': edge_jitter is used by the edge-jitter eye only",
                          f"aggressor 'n-lane': {timing}"]


def test_aggressor_jitter_rejections():
    edge = dict(_ZERO_EDGE, rj_ui=.02)
    cases = [
        (dict(fields(), link=dict(fields()['link'], aggressors=[_lane(edge_jitter=edge)])),
         'needs tx.edge_jitter'),
        (dict(jitter_fields(), link=dict(jitter_fields()['link'],
                                         aggressors=[_lane(timing_jitter=_ZERO_TIMING)]),
              analysis=dict(jitter_fields()['analysis'], statistical_eye=None)),
         'needs analysis.statistical_eye'),
        (_jittered([_lane(edge_jitter=dict(edge, seed=0))]), 'equals that of tx'),
        (_jittered([_lane(edge_jitter=edge), _lane(name='m', edge_jitter=edge)]),
         'equals that of aggressor 0'),
        (_jittered([_lane(edge_jitter=dict(edge, rj_ui=.6))]), 'rj_ui'),
        (_jittered([_lane(timing_jitter=dict(_ZERO_TIMING, dj_ui=-.1))]), 'dj_ui'),
        (_jittered([_lane(timing_jitter=dict(_ZERO_TIMING, extra=1.))]), 'timing_jitter'),
        (_jittered([_lane(timing_jitter=dict(_ZERO_TIMING, rj_ui=float('nan')))]),
         'aggressor 0 timing_jitter rj_ui must be finite'),
        (_jittered([_lane(edge_jitter=dict(edge, sj_frequency_hz=float('inf')))]),
         'aggressor 0 edge_jitter sj_frequency_hz must be finite'),
    ]
    for data, message in cases:
        with pytest.raises(ValueError, match=message):
            EyeDocument(network(), **data)


def test_each_aggressor_jitter_field_touches_only_its_eye():
    edge = dict(_ZERO_EDGE, rj_ui=.03)
    timing = dict(rj_ui=.02, dj_ui=.04, sj_ui=0.)
    base = EyeDocument(network(), **_jittered([_lane()])).analyze().to_dict()
    moved = EyeDocument(network(), **_jittered([_lane(edge_jitter=edge)])).analyze().to_dict()
    shifted = EyeDocument(network(), **_jittered([_lane(timing_jitter=timing)])).analyze().to_dict()
    for key in ('peak_distortion', 'bit_eye', 'statistical_eye'):
        assert moved[key] == base[key]
    assert moved['edge_jitter_eye'] != base['edge_jitter_eye']
    for key in ('peak_distortion', 'bit_eye', 'edge_jitter_eye'):
        assert shifted[key] == base[key]
    assert shifted['statistical_eye']['ber'] != base['statistical_eye']['ber']


def test_aggressor_edge_jitter_equals_the_direct_composition():
    from sipi.eye_diagram import edge_jitter_waveform, waveform_eye
    victim_spec = dict(rj_ui=.02, dj_ui=0., sj_ui=0., sj_frequency_hz=0., seed=7)
    lane_spec = dict(rj_ui=.03, dj_ui=.02, sj_ui=.01, sj_frequency_hz=2e8, seed=8)
    data = jitter_fields(jitter=victim_spec)
    data['link'] = dict(data['link'], aggressors=[_lane(edge_jitter=lane_spec)])
    doc = EyeDocument(network(), **data)
    result = doc.analyze().to_dict()['edge_jitter_eye']
    net = rlgc_network(np.array(FREQUENCY), length=.1, z_ref=50., names=['p', 'n'], **PAIR)
    k = doc.to_dict()['link']
    g = TimeGrid(1e-10, 16, 127, 0)
    n = np.arange(127)

    def spectrum(drive):
        h = terminated_transfer(net, drive=drive, observe=k['observe'], terminations=k['terminations_ohms'])
        return resample_transfer(net.frequency, h.transfer, g, dc='extrapolate',
                                 band_taper=.1).transfer*_shape(g)

    def draws(e):
        rng = np.random.default_rng(e['seed'])
        return (e['rj_ui']*rng.standard_normal(127)+e['dj_ui']/2*(2*rng.integers(0, 2, 127)-1)
                + e['sj_ui']*np.sin(2*np.pi*e['sj_frequency_hz']*n/1e10))

    def symbols(bits, swing):
        a = swing/2*(2.*bits-1)
        return a-.1*np.roll(a, 1)
    bits = prbs(7)
    wave = edge_jitter_waveform(g, spectrum(k['drive']), symbols(bits, .8), draws(victim_spec))
    lane = edge_jitter_waveform(g, spectrum({'near:n': 1.}), symbols(bits, .3), draws(lane_spec))
    total = wave.values+np.roll(lane.values, 8)            # 0.5 UI at 16 samples per UI
    pulse = tx_ffe(pulse_response(g, spectrum(k['drive'])), [1., -.1], 0)
    weights = doc.analyze().peak_distortion.dfe_weights
    eye = waveform_eye(type(wave)(g, wave.time, total, 'waveform'), bits, int(np.argmax(pulse.values)),
                       dfe=(weights, np.array([-1., 1.])))[0]
    scale = abs(eye.height) or 1.
    assert np.max(np.abs(np.array(result['eyes'][0]['heights_v'])-eye.heights)) <= 1e-12*scale
