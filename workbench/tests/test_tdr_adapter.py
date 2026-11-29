"""TDR/TDT (sipi.tdr/1) through the workbench adapter.

No field solve (RLGC lines), about 3 s. The adapter adds no numerics: a run is the
`sipi run` receipt of the same document, reopening checks the receipt against its
input, and the window rule of the engine documentation holds through the adapter.
"""
import json
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import execute  # noqa: E402
from sipi import cli  # noqa: E402
from sipi.tdr_document import TdrDocument  # noqa: E402

V = 1.5e8


def line(z0=60., df=0.1e9, n=401):
    return dict(kind='rlgc', frequency_hz=(np.arange(0, n)*df).tolist(), length_m=.15, reference_ohms=50., names=['s'],
                R=[[0.]], L=[[z0/V]], G=[[0.]], C=[[1/(z0*V)]])


def document(**changes):
    doc = dict(schema='sipi.tdr/1', network=line(), measurement=dict(kind='tdr', basis='single-ended', port='near:s'),
               rise=dict(kind='gaussian', t20_80_s=30e-12),
               time_domain=dict(dt_s=2e-12, duration_s=10e-9, pre_time_s=.2e-9, dc='given', band_taper=.1),
               distance=dict(velocity_m_per_s=V), budgets=dict(max_waveform_samples=2**16, max_seconds=30.))
    doc.update(changes)
    return doc


def run(doc):
    built = execute(dict(action='tdr-document', document=doc))
    return built, execute(dict(action='tdr-run', text=built['document_text']))


def test_a_tdr_run_is_the_cli_receipt_and_reads_the_line_impedance(tmp_path):
    built, reply = run(document())
    assert built['document_text'] == TdrDocument.from_dict(document()).dumps()
    result = reply['receipt']['execution']['result']
    assert result['model'] == 'first-order-reflection'
    assert abs(result['impedance_ohms'][300] - 60.) < 1e-6          # t = 0.4 ns, inside the 60 ohm line
    assert np.allclose(result['distance_m'], np.asarray(result['time_s'])*V/2)
    assert any(n.startswith('Z(t) is a first-order') for n in result['notes'])
    source, out = tmp_path / 'tdr.json', tmp_path / 'r.json'
    source.write_text(built['document_text'], encoding='utf-8')
    assert cli.main(['run', str(source), '--output', str(out)]) == 0
    assert out.read_text(encoding='utf-8') == reply['receipt_text']


def test_tdt_and_layer_peeling_and_reopening():
    _, tdt = run(document(measurement=dict(kind='tdt', basis='single-ended', input_port='near:s', output_port='far:s'), distance=None))
    r = tdt['receipt']['execution']['result']
    assert r['model'] == 'transmitted-step' and r['distance_m'] is None and abs(r['values'][-1] - 1) < 1e-3
    built, peeled = run(document(layer_peeling=dict(peel_until_s=2e-9)))
    p = peeled['receipt']['execution']['result']
    assert len(p['peeled_impedance_ohms']) == len(p['time_s'])
    assert any('layer-peeled' in n for n in p['notes'])
    opened = execute(dict(action='tdr-open', text=peeled['receipt_text']))
    assert opened['kind'] == 'receipt' and opened['consistent'] is True and opened['document_text'] == built['document_text']
    assert execute(dict(action='tdr-open', text=built['document_text']))['kind'] == 'document'
    edited = json.loads(peeled['receipt_text']); edited['request']['input']['rise']['t20_80_s'] = 40e-12
    assert execute(dict(action='tdr-open', text=json.dumps(edited)))['consistent'] is False


def test_the_window_rule_through_the_adapter():
    # 100 MHz data: 1/df = 10 ns. A 4 ns window wraps the response (about 1.09 ohm low);
    # 10 ns reads the line within 5e-6 ohm, as the engine documentation measured.
    def reading(duration):
        _, reply = run(document(time_domain=dict(dt_s=2e-12, duration_s=duration, pre_time_s=.2e-9, dc='given', band_taper=.1)))
        r = reply['receipt']['execution']['result']
        return r['impedance_ohms'][300], r['notes']
    short, notes = reading(4e-9)
    full, _ = reading(10e-9)
    assert abs(full - 60.) < 5e-6 and abs(short - 60.) > .5
    assert any('wrap' in n for n in notes)


@pytest.mark.parametrize('change,message', [
    (dict(measurement=dict(kind='tdr', basis='mixed-mode', port='d_near')), 'four'),
    (dict(time_domain=dict(dt_s=2e-12, duration_s=10e-9, pre_time_s=.2e-9, dc='extrapolate', band_taper=.1)), 'dc|0 Hz'),
    (dict(measurement=dict(kind='tdt', basis='single-ended', input_port='near:s', output_port='far:s'), layer_peeling=dict(peel_until_s=1e-9)), 'tdr'),
])
def test_the_engine_refuses_inconsistent_tdr_inputs_before_calculation(change, message):
    with pytest.raises(ValueError, match=message):
        execute(dict(action='tdr-document', document=document(**change)))
