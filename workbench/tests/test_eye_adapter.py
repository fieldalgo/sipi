"""Eye analysis (sipi.eye/1) through the workbench adapter.

No field solve (RLGC and Touchstone channels), about 5 s. The adapter adds no
numerics: an eye run is the `sipi run` receipt of the same document, a channel
passed as the engine's own Touchstone text gives the same eye as the network it
was written from, and the engine's time budget stops a run with EyeCancelled.
"""
import json
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import execute  # noqa: E402
from sipi import cli, rlgc_network  # noqa: E402
from sipi.eye_document import EyeDocument  # noqa: E402

F = (np.arange(0, 401)*50e6).tolist()   # 0 Hz to 20 GHz
LINE = dict(R=[[8.]], L=[[300e-9]], G=[[1e-3]], C=[[110e-12]])


def rlgc():
    return dict(kind='rlgc', frequency_hz=F, length_m=.1, reference_ohms=50., names=['s'], **LINE)


def document(network=None, **changes):
    doc = dict(schema='sipi.eye/1', network=network or rlgc(),
               signal=dict(bit_rate_bps=10e9, modulation='nrz', samples_per_ui=16, pattern=dict(kind='prbs', order=7, bits=None), swing_v=.8),
               link=dict(drive={'near:s': 1.}, observe={'far:s': 1.}, terminations_ohms={'near:s': 50., 'far:s': 50.}, aggressors=[]),
               tx=dict(model='builtin', rise=dict(kind='gaussian', t20_80_s=30e-12), ffe=None),
               rx=dict(ctle=None, dfe=dict(taps=2, phase='main-cursor')),
               time_domain=dict(window_ui=64, pre_ui=4, post_cursors=50, dc='given', band_taper=.1, causality='report', passivity='report'),
               analysis=dict(bit_eye=dict(voltage_bins=64, block_bits=4096),
                             statistical_eye=dict(target_ber=1e-12, noise_sigma_v=1e-3, rj_ui=.01, dj_ui=.05, sj_ui=0., voltage_bins=128, isi_oversample=16)),
               budgets=dict(max_waveform_samples=2**20, max_seconds=30.))
    doc.update(changes)
    return doc


def run(doc):
    text = execute(dict(action='eye-document', document=doc))['document_text']
    return text, execute(dict(action='eye-run', text=text))


def test_an_eye_run_is_the_cli_receipt_of_the_same_document(tmp_path):
    built = execute(dict(action='eye-document', document=document()))
    assert built['document_text'] == EyeDocument.from_dict(document()).dumps()
    assert built['controls'] == dict(max_input_bytes=262144, max_evaluations=128, diagnostics=[])
    reply = execute(dict(action='eye-run', text=built['document_text']))
    assert reply['receipt']['execution']['status'] == 'complete'
    source, out = tmp_path / 'eye.json', tmp_path / 'r.json'
    source.write_text(built['document_text'], encoding='utf-8')
    assert cli.main(['run', str(source), '--output', str(out)]) == 0
    assert out.read_text(encoding='utf-8') == reply['receipt_text']
    result = reply['receipt']['execution']['result']
    assert {'pulse', 'peak_distortion', 'bit_eye', 'statistical_eye', 'diagnostics'} <= result.keys()
    assert np.shape(result['statistical_eye']['ber']) == (32, 128) and np.shape(result['bit_eye']['histogram']) == (32, 64)


def test_a_channel_as_engine_touchstone_text_gives_the_same_eye():
    # Module 3 receives lines and cascades as the engine's own Touchstone text.
    net = rlgc_network(F, length=.1, names=['s'], **LINE)
    view = execute(dict(action='network-view', source={'network': dict(frequency_hz=net.frequency.tolist(), port_names=list(net.port_names),
                        reference_ohms=net.z_ref.tolist(), s=dict(real=net.s.real.tolist(), imag=net.s.imag.tolist()))}))
    touchstone = dict(kind='touchstone', text=view['touchstone'], ports=2, port_names=['near:s', 'far:s'])
    _, from_rlgc = run(document())
    _, from_text = run(document(touchstone))
    a, b = from_rlgc['receipt']['execution']['result'], from_text['receipt']['execution']['result']
    for key in ('peak_distortion', 'bit_eye', 'statistical_eye'):
        assert a[key]['height_v'] == b[key]['height_v'] and a[key]['width_ui'] == b[key]['width_ui'], key
    assert a['statistical_eye']['ber'] == b['statistical_eye']['ber']


def test_eye_files_and_receipts_reopen_and_edits_are_reported():
    text, reply = run(document())
    opened = execute(dict(action='eye-open', text=text))
    assert opened['kind'] == 'document' and opened['document_text'] == text
    opened = execute(dict(action='eye-open', text=reply['receipt_text']))
    assert opened['kind'] == 'receipt' and opened['consistent'] is True and opened['document_text'] == text
    edited = json.loads(reply['receipt_text']); edited['request']['input']['signal']['swing_v'] = 1.0
    assert execute(dict(action='eye-open', text=json.dumps(edited)))['consistent'] is False
    with pytest.raises(ValueError, match='sipi.eye/1'):
        execute(dict(action='eye-open', text=json.dumps({'schema': 'sipi.network-comparison/1'})))


def test_the_time_budget_stops_a_run_as_eye_cancelled():
    doc = document(budgets=dict(max_waveform_samples=2**20, max_seconds=1e-9))
    _, reply = run(doc)
    execution = reply['receipt']['execution']
    assert execution['status'] == 'failed' and execution['error']['type'] == 'EyeCancelled'


@pytest.mark.parametrize('change,message', [
    (dict(link=dict(drive={'near:x': 1.}, observe={'far:s': 1.}, terminations_ohms={'near:s': 50., 'far:s': 50.}, aggressors=[])), 'port'),
    (dict(time_domain=dict(window_ui=64, pre_ui=4, post_cursors=50, dc='extrapolate', band_taper=.1, causality='report', passivity='report')), 'dc'),
    (dict(budgets=dict(max_waveform_samples=2**26, max_seconds=30.)), 'max_waveform_samples'),
])
def test_the_engine_refuses_inconsistent_eye_inputs_before_any_calculation(change, message):
    with pytest.raises(ValueError, match=message):
        execute(dict(action='eye-document', document=document(**change)))


def test_pam4_has_three_eyes_and_the_same_receipt_as_the_cli(tmp_path):
    doc = document()
    doc['signal'] = dict(doc['signal'], modulation='pam4', pam4=dict(inner_level=1/3))
    text, reply = run(doc)
    result = reply['receipt']['execution']['result']
    assert reply['receipt']['execution']['status'] == 'complete'
    assert len(result['bit_eye']['eyes']) == 3 and len(result['peak_distortion']['eyes']) == 3
    stat = result['statistical_eye']
    assert len(stat['eyes']) == 3 and np.shape(stat['ber']) == (3, 32, 128) and len(stat['levels_v']) == 4
    source, out = tmp_path / 'pam4.json', tmp_path / 'r.json'
    source.write_text(text, encoding='utf-8')
    assert cli.main(['run', str(source), '--output', str(out)]) == 0
    assert out.read_text(encoding='utf-8') == reply['receipt_text']
    # NRZ documents carry no pam4 block.
    assert 'pam4' not in json.loads(run(document())[0])['signal']


def test_mask_search_and_edge_jitter_run_like_the_cli_and_report_their_results(tmp_path):
    doc = document()
    doc['rx'] = dict(ctle=dict(dc_gain_db=-3., fz_hz=2e9, fp1_hz=8e9, fp2_hz=20e9), dfe=None)
    doc['tx'] = dict(doc['tx'], edge_jitter=dict(rj_ui=.01, dj_ui=0., sj_ui=0., sj_frequency_hz=0., seed=1))
    doc['analysis'] = dict(doc['analysis'], mask=dict(shape=dict(kind='hexagon', width_ui=.3, height_v=.05, flat_ui=.1), centre_ui=0.),
                           equalization_search=dict(ctle_dc_gain_db=[-6., -3., 0.], ffe=[dict(taps=[0., 1.], main=1), dict(taps=[-.1, .9], main=1)],
                                                    objective='peak-distortion'))
    text, reply = run(doc)
    execution = reply['receipt']['execution']
    assert execution['status'] == 'complete', execution.get('error')
    r = execution['result']
    search = r['equalization_search']
    assert len(search['candidates']) == 6 and 0 <= search['best'] < 6
    best = search['candidates'][search['best']]
    assert best['height_v'] == max(c['height_v'] for c in search['candidates'])
    assert {'centre_phase_ui', 'centre_v', 'violations', 'margin_v', 'passed'} <= r['bit_eye']['mask'].keys()
    assert r['statistical_eye']['mask']['violations'] is None
    assert r['edge_jitter_eye']['method'] == 'exact-edge-phase' and len(r['edge_jitter_eye']['eyes']) == 1
    # The saved input keeps its own CTLE gain; the search result says which one the eyes used.
    assert json.loads(text)['rx']['ctle']['dc_gain_db'] == -3.
    source, out = tmp_path / 'eye.json', tmp_path / 'r.json'
    source.write_text(text, encoding='utf-8')
    assert cli.main(['run', str(source), '--output', str(out)]) == 0
    assert out.read_text(encoding='utf-8') == reply['receipt_text']
    assert execute(dict(action='eye-open', text=reply['receipt_text']))['consistent'] is True


@pytest.mark.parametrize('analysis,message', [
    (dict(equalization_search=dict(ctle_dc_gain_db=[-3.], ffe=None, objective='peak-distortion')), 'ctle'),
    (dict(equalization_search=dict(ctle_dc_gain_db=None, ffe=[dict(taps=[1.], main=0)], objective='statistical'), statistical_eye=None), 'statistical'),
    (dict(mask=dict(shape=dict(kind='hexagon', width_ui=.3, height_v=.05, flat_ui=.4), centre_ui=0.)), 'flat_ui'),
])
def test_the_engine_refuses_inconsistent_masks_and_searches(analysis, message):
    doc = document()
    doc['rx'] = dict(ctle=None, dfe=None)
    doc['analysis'] = dict(doc['analysis'], **analysis)
    with pytest.raises(ValueError, match=message):
        execute(dict(action='eye-document', document=doc))


def test_synchronous_and_asynchronous_aggressors_run_like_the_cli(tmp_path):
    doc = document()
    doc['link'] = dict(doc['link'], aggressors=[
        dict(name='sync', drive={'near:s': .3}, pattern=dict(kind='prbs', order=9, bits=None), offset_ui=.5, swing_v=.4),
        dict(name='async', drive={'near:s': .2}, pattern=dict(kind='prbs', order=7, bits=None), offset_ui=.37, swing_v=.4, bit_rate_bps=12.5e9)])
    text, reply = run(doc)
    execution = reply['receipt']['execution']
    assert execution['status'] == 'complete', execution.get('error')
    assert execution['result']['aggressors'] == ['sync', 'async']
    source, out = tmp_path / 'eye.json', tmp_path / 'r.json'
    source.write_text(text, encoding='utf-8')
    assert cli.main(['run', str(source), '--output', str(out)]) == 0
    assert out.read_text(encoding='utf-8') == reply['receipt_text']


def test_aggressor_combinations_follow_the_engine(tmp_path):
    # A search and edge jitter now work with aggressors; a synchronous aggressor whose
    # symbol count does not divide the victim's is still refused, in the engine's words.
    aggressor = dict(name='a', drive={'near:s': .3}, pattern=dict(kind='prbs', order=7, bits=None), offset_ui=0., swing_v=.4)
    doc = document()
    doc['link'] = dict(doc['link'], aggressors=[aggressor])
    doc['analysis'] = dict(doc['analysis'], equalization_search=dict(ctle_dc_gain_db=None, ffe=[dict(taps=[1.], main=0), dict(taps=[-.1, .9], main=1)], objective='peak-distortion'))
    doc['tx'] = dict(doc['tx'], edge_jitter=dict(rj_ui=.01, dj_ui=0., sj_ui=0., sj_frequency_hz=0., seed=1))
    text, reply = run(doc)
    assert reply['receipt']['execution']['status'] == 'complete', reply['receipt']['execution'].get('error')
    source, out = tmp_path / 'eye.json', tmp_path / 'r.json'
    source.write_text(text, encoding='utf-8')
    assert cli.main(['run', str(source), '--output', str(out)]) == 0
    assert out.read_text(encoding='utf-8') == reply['receipt_text']
    longer = dict(aggressor, pattern=dict(kind='prbs', order=9, bits=None))
    refused = document()
    refused['link'] = dict(refused['link'], aggressors=[longer])
    refused['tx'] = dict(refused['tx'], edge_jitter=dict(rj_ui=.01, dj_ui=0., sj_ui=0., sj_frequency_hz=0., seed=1))
    with pytest.raises(ValueError, match='must divide the victim pattern'):
        execute(dict(action='eye-document', document=refused))


def test_a_non_convex_mask_is_accepted_and_judged():
    beam = [[-.2, -.03], [.2, -.03], [.2, -.02], [.05, -.02], [.05, .02], [.2, .02], [.2, .03], [-.2, .03], [-.2, .02], [-.05, .02], [-.05, -.02], [-.2, -.02]]
    doc = document()
    doc['analysis'] = dict(doc['analysis'], mask=dict(shape=dict(kind='polygon', points=beam), centre_ui=0.))
    _, reply = run(doc)
    mask = reply['receipt']['execution']['result']['bit_eye']['mask']
    assert mask['violations'] == 0 and mask['passed'] is True
    crossing = [[-.1, -.02], [.1, .02], [.1, -.02], [-.1, .02]]
    doc['analysis']['mask']['shape']['points'] = crossing
    with pytest.raises(ValueError, match='simple polygon'):
        execute(dict(action='eye-document', document=doc))
