"""Group delay and measured-versus-model comparison through the workbench adapter.

No field solve (RLGC and Touchstone networks), so these run wherever SIPI imports
(about 1 s). The adapter adds no numerics: group delay is `sipi.group_delay` and a
comparison run is the `sipi run` receipt of the same document, byte for byte.
"""
import json
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import execute, COMPARISON_DEFAULT_BYTES, COMPARISON_MAX_BYTES  # noqa: E402
from sipi import cli, group_delay, rlgc_network  # noqa: E402
from sipi.touchstone import loads_touchstone  # noqa: E402

F = np.linspace(1e8, 2e9, 25).tolist()
LINE = dict(L=[[400e-9]], C=[[160e-12]], R=[[2.0]], G=[[0.0]])  # 50 ohm, 8 ns/m


def touchstone(length, names=('P1', 'P2')):
    return dict(kind='touchstone', text=rlgc_network(F, length=length, names=['sig'], **LINE).touchstone(),
                ports=2, port_names=list(names))


def document(**changes):
    doc = dict(schema='sipi.network-comparison/1',
               measured=dict(network=touchstone(.12), provenance=dict(label='coupon A, synthetic')),
               model=dict(kind='rlgc', frequency_hz=F, length_m=.10, reference_ohms=50.0, names=['sig'], **LINE),
               ports=[dict(measured='P1', model='near:sig'), dict(measured='P2', model='far:sig')],
               reference=dict(kind='require-equal'), port_delay_s=dict(measured_s=[8e-9*.02/2]*2, model_s=[0., 0.]),
               frequency=dict(grid='model', interpolation='none', outside='reject'), basis='single-ended',
               quantities=[dict(name='S21 dB', kind='magnitude_db', output_port='far:sig', input_port='near:sig', limit=.05),
                           dict(name='S21 delay', kind='group_delay_s', output_port='far:sig', input_port='near:sig',
                                limit=2e-12, magnitude_floor=0.0)],
               bands=[dict(name='to 1 GHz', frequency_hz=[0, 1e9])])
    doc.update(changes)
    return doc


def test_group_delay_is_the_engine_function_with_undefined_samples_as_null():
    text = touchstone(.25, names=('in', 'out'))['text']
    reply = execute(dict(action='network-group-delay', source={'touchstone': dict(text=text, ports=2, port_names=['in', 'out'])},
                         entries=[['out', 'in'], ['in', 'in']], magnitude_floor=0))
    net = loads_touchstone(text, ports=2, port_names=['in', 'out'])
    for got, (o, i) in zip(reply['group_delay'], [('out', 'in'), ('in', 'in')]):
        want = group_delay(net, o, i).group_delay_s
        assert got['frequency_hz'] == net.frequency.tolist()
        assert [v is None for v in got['group_delay_s']] == list(~np.isfinite(want))
        assert np.array_equal(np.array([v for v in got['group_delay_s'] if v is not None]), want[np.isfinite(want)])
    assert np.allclose(reply['group_delay'][0]['group_delay_s'], .25*8e-9, rtol=1e-6)
    # A floor above |S11| leaves every reflection sample undefined.
    high = execute(dict(action='network-group-delay', source={'touchstone': dict(text=text, ports=2, port_names=['in', 'out'])},
                        entries=[['in', 'in']], magnitude_floor=.5))
    assert all(v is None for v in high['group_delay'][0]['group_delay_s'])


def test_group_delay_of_mixed_mode_entries_needs_an_explicit_port_order():
    rng = np.random.default_rng(4)
    s = (rng.normal(size=(6, 4, 4)) + 1j*rng.normal(size=(6, 4, 4))) * .1 + np.eye(4)*.0
    src = {'network': dict(frequency_hz=list(np.linspace(1e9, 2e9, 6)), port_names=['a', 'b', 'c', 'd'], reference_ohms=[50]*4,
                           s=dict(real=s.real.tolist(), imag=s.imag.tolist()))}
    with pytest.raises(ValueError, match='not an entry'):
        execute(dict(action='network-group-delay', source=src, entries=[['d_far', 'd_near']], magnitude_floor=0))
    reply = execute(dict(action='network-group-delay', source=src, port_map=['a', 'b', 'c', 'd'], entries=[['d_far', 'd_near']], magnitude_floor=0))
    assert reply['group_delay'][0]['basis'] == 'mixed-mode'
    for bad in (-1, float('nan'), True):
        with pytest.raises(ValueError):
            execute(dict(action='network-group-delay', source=src, entries=[['a', 'b']], magnitude_floor=bad))


def test_a_comparison_run_is_the_cli_receipt_of_the_same_document(tmp_path):
    built = execute(dict(action='comparison-document', document=document()))
    assert built['controls'] == dict(max_input_bytes=COMPARISON_DEFAULT_BYTES, max_evaluations=128, diagnostics=[])
    run = execute(dict(action='comparison-run', text=built['document_text']))
    receipt = run['receipt']
    assert receipt['execution']['status'] == 'complete' and receipt['execution']['result']['passed'] is True
    source, out = tmp_path / 'c.json', tmp_path / 'r.json'
    source.write_text(built['document_text'], encoding='utf-8')
    assert cli.main(['run', str(source), '--output', str(out)]) == 0
    assert out.read_text(encoding='utf-8') == run['receipt_text'], 'same bytes as `sipi run FILE`'
    result = receipt['execution']['result']
    assert [q['name'] for q in result['quantities']] == ['S21 dB', 'S21 delay']
    assert result['quantities'][1]['bands'][0]['name'] == 'to 1 GHz'


def test_comparison_files_and_receipts_reopen_unchanged_and_edits_are_reported():
    text = execute(dict(action='comparison-document', document=document()))['document_text']
    opened = execute(dict(action='comparison-open', text=text))
    assert opened['kind'] == 'document' and opened['document_text'] == text
    receipt_text = execute(dict(action='comparison-run', text=text))['receipt_text']
    opened = execute(dict(action='comparison-open', text=receipt_text))
    assert opened['kind'] == 'receipt' and opened['consistent'] is True and opened['document_text'] == text
    assert opened['result']['passed'] is True
    edited = json.loads(receipt_text); edited['request']['input']['quantities'][0]['limit'] = 1.0
    assert execute(dict(action='comparison-open', text=json.dumps(edited)))['consistent'] is False
    with pytest.raises(ValueError, match='network-comparison'):
        execute(dict(action='comparison-open', text=json.dumps({'schema': 'sipi.project/1'})))


def test_large_comparisons_record_an_explicit_input_limit():
    dense = np.linspace(1e8, 2e9, 4000).tolist()
    text = rlgc_network(dense, length=.12, names=['sig'], **LINE).touchstone()
    assert len(text.encode()) > COMPARISON_DEFAULT_BYTES
    doc = document(frequency=dict(grid='model', interpolation='linear', outside='reject'))
    doc['measured']['network'] = dict(kind='touchstone', text=text, ports=2, port_names=['P1', 'P2'])
    built = execute(dict(action='comparison-document', document=doc))
    assert built['controls']['max_input_bytes'] == COMPARISON_MAX_BYTES
    receipt = execute(dict(action='comparison-run', text=built['document_text']))['receipt']
    assert receipt['request']['controls']['max_input_bytes'] == COMPARISON_MAX_BYTES
    assert receipt['execution']['status'] == 'complete'


@pytest.mark.parametrize('change,message', [
    (dict(reference=dict(kind='require-equal'), model=dict(kind='rlgc', frequency_hz=F, length_m=.1, reference_ohms=45.0, names=['sig'], **LINE)), 'reference'),
    (dict(ports=[dict(measured='P1', model='near:sig')]), 'pair every'),
    (dict(frequency=dict(grid='model', interpolation='linear', outside='extrapolate')), 'outside'),
])
def test_the_engine_refuses_implicit_comparisons(change, message):
    with pytest.raises(ValueError, match=message):
        execute(dict(action='comparison-document', document=document(**change)))
