# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""sipi.tdr/1: strict validation, canonical bytes, budgets and execution parity."""
import json

import numpy as np
import pytest

from sipi import CrossSection, cli
from sipi.execution import execute_saved, normalize_saved, saved_schemas
from sipi.execution_request import SavedExecutionRequest
from sipi.network import rlgc_network
from sipi.tdr import tdr, tdt
from sipi.tdr_document import TdrDocument

V = 1.5e8
FREQUENCY = (np.arange(0, 401)*.1e9).tolist()          # 0 .. 40 GHz with DC
PAIR = dict(R=[[0., 0.], [0., 0.]], L=[[52.5/V, 7.5/V], [7.5/V, 52.5/V]], G=[[0., 0.], [0., 0.]],
            C=[[1/(52.5*V)*1.0, 0.], [0., 1/(52.5*V)]])


def network():
    return dict(kind='rlgc', frequency_hz=FREQUENCY, length_m=.15, reference_ohms=50.,
                names=['p', 'n'], **PAIR)


def fields(**changes):
    data = dict(measurement=dict(kind='tdr', basis='mixed-mode', port='d_near'),
                rise=dict(kind='gaussian', t20_80_s=30e-12),
                time_domain=dict(dt_s=2e-12, duration_s=4e-9, pre_time_s=.2e-9, dc='given', band_taper=.1),
                distance=dict(eps_eff=4.),
                budgets=dict(max_waveform_samples=2**16, max_seconds=30.))
    data.update(changes)
    return data


def document(**changes):
    return TdrDocument(network(), **fields(**changes))


def test_registered_canonical_and_byte_identical_round_trip():
    doc = document()
    text = doc.dumps()
    assert 'sipi.tdr/1' in saved_schemas()
    assert normalize_saved(text) == text and TdrDocument.loads(text).dumps() == text
    compact = json.dumps(json.loads(text), separators=(',', ':'))
    assert normalize_saved(compact) == text
    data = doc.to_dict()
    data['rise']['t20_80_s'] = 1      # integers become canonical floats and stay so
    data['budgets']['max_seconds'] = 30
    once = TdrDocument.from_dict(data).dumps()
    assert '"max_seconds": 30.0' in once and TdrDocument.loads(once).dumps() == once


def mutate(path, value):
    data = dict(schema='sipi.tdr/1', network=network(), **fields())
    target = data
    for key in path[:-1]:
        target = target[key]
    if value is KeyError:
        del target[path[-1]]
    else:
        target[path[-1]] = value
    return data


@pytest.mark.parametrize('path,value', [
    (('extra',), 1), (('schema',), 'sipi.tdr/2'), (('measurement', 'extra'), 1),
    (('measurement', 'kind'), 'fdr'), (('measurement', 'basis'), 'modal'),
    (('measurement', 'port'), 'near:p'), (('measurement',), dict(kind='tdr', basis='single-ended', port='d_near')),
    (('measurement',), dict(kind='tdt', basis='mixed-mode', port='d_near')),
    (('measurement',), dict(kind='tdt', basis='mixed-mode', input_port='d_near', output_port='x')),
    (('rise', 'kind'), 'ramp'), (('rise', 't20_80_s'), 0.), (('rise', 't20_80_s'), True),
    (('time_domain', 'dt_s'), -1e-12), (('time_domain', 'pre_time_s'), 4e-9),
    (('time_domain', 'dc'), 'extrapolate'), (('time_domain', 'band_taper'), 1.),
    (('time_domain', 'duration_s'), KeyError),
    (('distance',), dict(velocity_m_per_s=1e8, eps_eff=4.)), (('distance',), dict(eps_eff=.5)),
    (('distance',), dict(speed=1e8)),
    (('budgets', 'max_waveform_samples'), 100), (('budgets', 'max_seconds'), 0.),
    (('budgets', 'max_seconds'), 1e6),
], ids=lambda x: '-'.join(map(str, x)) if isinstance(x, tuple) else None)
def test_strict_rejection_before_calculation(path, value, monkeypatch):
    monkeypatch.setattr(TdrDocument, 'analyze', lambda *a, **k: pytest.fail('ran'))
    with pytest.raises(ValueError):
        normalize_saved(json.dumps(mutate(path, value)))


@pytest.mark.parametrize('text', ['{"schema":"sipi.tdr/1","schema":"sipi.tdr/1"}', None])
def test_duplicate_keys_and_nonfinite_numbers(text):
    if text is None:
        text = document().dumps().replace('"t20_80_s": 3e-11', '"t20_80_s": NaN')
        assert 'NaN' in text
    with pytest.raises(ValueError):
        normalize_saved(text)


def test_field_network_validates_without_meshing_and_budget_precedes_fields(monkeypatch):
    from test_execution import line
    monkeypatch.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('meshed'))
    field = line().to_dict()
    field['frequency_hz'] = [0., 1e3, 2e3]
    doc = TdrDocument(dict(kind='transmission-line', document=field),
                      **fields(measurement=dict(kind='tdr', basis='single-ended', port='near:signal')))
    assert normalize_saved(doc.dumps()) == doc.dumps()
    with pytest.raises(ValueError, match='frequency count exceeds max_evaluations before any field solve'):
        doc.analyze(max_evaluations=2)


def test_execution_matches_direct_functions():
    doc = document()
    out = execute_saved(doc.dumps())
    assert out['status'] == 'complete' and out['result']['model'] == 'first-order-reflection'
    net = rlgc_network(FREQUENCY, length=.15, names=['p', 'n'], **PAIR)
    direct = tdr(net, 'd_near', t20_80=30e-12, dt=2e-12, duration=4e-9, pre_time=.2e-9, mixed_mode=True,
                 eps_eff=4.)
    assert out['result']['values'] == direct.values.tolist()
    assert out['result']['impedance_ohms'] == direct.impedance.tolist()
    assert out['result']['distance_m'] == direct.distance.tolist()
    assert any(note.startswith('Z(t) is a first-order') for note in out['result']['notes'])
    transmitted = TdrDocument(network(), **fields(
        measurement=dict(kind='tdt', basis='single-ended', input_port='near:p', output_port='far:p'),
        distance=None))
    result = execute_saved(transmitted.dumps())['result']
    reference = tdt(net, 'near:p', 'far:p', t20_80=30e-12, dt=2e-12, duration=4e-9, pre_time=.2e-9)
    assert result['values'] == reference.values.tolist() and result['impedance_ohms'] is None
    assert result['model'] == 'transmitted-step' and result['distance_m'] is None


def test_request_receipt_cli_and_time_budget(tmp_path, capsys):
    text = document().dumps()
    receipt = SavedExecutionRequest(text).run()
    assert receipt['execution']['status'] == 'complete'
    source = tmp_path / 'tdr.json'
    source.write_text(text, encoding='utf-8')
    assert cli.main(['run', str(source)]) == 0
    assert json.loads(capsys.readouterr().out) == receipt
    assert cli.main(['validate', str(source)]) == 0
    assert capsys.readouterr().out == text + '\n'
    slow = document().to_dict()
    slow['budgets']['max_seconds'] = 1e-12
    out = execute_saved(json.dumps(slow))
    assert out['status'] == 'failed' and out['result'] is None and out['error']['type'] == 'TdrCancelled'


def test_time_budget_does_not_depend_on_the_coarse_monotonic_clock(monkeypatch):
    # Windows' time.monotonic() advances in ticks of about 15.6 ms: a run that ends inside one
    # tick read 0 s elapsed and was not stopped. A monotonic clock that never ticks must not
    # hide the budget.
    import time
    import types
    from sipi import tdr_document
    monkeypatch.setattr(tdr_document, '_time',
                        types.SimpleNamespace(monotonic=lambda: 0., perf_counter=time.perf_counter))
    slow = document().to_dict()
    slow['budgets']['max_seconds'] = 1e-12
    out = execute_saved(json.dumps(slow))
    assert out['status'] == 'failed' and out['error']['type'] == 'TdrCancelled'


def test_optional_layer_peeling_field():
    plain = document().dumps()
    assert 'layer_peeling' not in plain                      # absent: bytes unchanged
    data = document().to_dict()
    data['layer_peeling'] = dict(peel_until_s=1e-9)
    peeled = TdrDocument.from_dict(data)
    assert TdrDocument.loads(peeled.dumps()).dumps() == peeled.dumps()
    result = execute_saved(peeled.dumps())['result']
    net = rlgc_network(FREQUENCY, length=.15, names=['p', 'n'], **PAIR)
    direct = tdr(net, 'd_near', t20_80=30e-12, dt=2e-12, duration=4e-9, pre_time=.2e-9, mixed_mode=True,
                 eps_eff=4., peel_until=1e-9)
    assert result['peeled_impedance_ohms'] == [None if np.isnan(x) else x for x in direct.peeled_impedance]
    assert 'peeled_impedance_ohms' not in execute_saved(plain)['result']
    for bad in (dict(peel_until_s=0.), dict(peel_until_s=10e-9), dict(until=1e-9)):
        with pytest.raises(ValueError):
            normalize_saved(json.dumps(dict(data, layer_peeling=bad)))
    tdt_doc = document(measurement=dict(kind='tdt', basis='single-ended', input_port='near:p',
                                        output_port='far:p')).to_dict()
    tdt_doc['layer_peeling'] = dict(peel_until_s=1e-9)
    with pytest.raises(ValueError, match='tdr measurements only'):
        normalize_saved(json.dumps(tdt_doc))
    fine = document(time_domain=dict(dt_s=.05e-12, duration_s=4e-9, pre_time_s=.2e-9, dc='given',
                                      band_taper=.1),
                    budgets=dict(max_waveform_samples=2**18, max_seconds=30.)).to_dict()
    fine['layer_peeling'] = dict(peel_until_s=3e-9)
    with pytest.raises(ValueError, match='layer peeling needs about'):
        normalize_saved(json.dumps(fine))
