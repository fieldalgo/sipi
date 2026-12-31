# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""sipi.com-estimate/1: the saved COM estimate runs com_estimate unchanged.

The document's result equals a direct com_estimate call on networks converted
without the document module (read, renormalize, reorder, mixed_mode), the text
round-trips byte for byte, every size limit refuses before any calculation and
the time budget stops the run. Small search grids keep the tests fast; the
defaults are exercised by the lab comparison (sipi-lab notes/com-document-web-2026-12-31).
"""
import json

import numpy as np
import pytest

from sipi import rlgc_network
from sipi.com_document import (ComEstimateDocument, default_parameters, default_package, MAX_AGGRESSORS,
                               MAX_FREQUENCIES, MAX_SETTINGS, MAX_GRID_SAMPLES, PULSE_PRE_UI, PULSE_POST_UI)
from sipi.com_estimate import ComParameters, Package, com_estimate
from sipi.eye_diagram import EyeCancelled
from sipi.execution_request import SavedExecutionRequest
from sipi.network import LineNetwork
from sipi.touchstone import dumps_touchstone, loads_touchstone
import sipi.com_document as com_document

F = np.arange(1, 161)*2.5e8           # uniformly spaced: ICN needs it


def _pairs(length=.3, count=None):
    """Victim B between aggressors A and C: thru, FEXT A, NEXT A as 4-port networks."""
    f = F if count is None else np.arange(1, count+1)*(4e10/count)
    n = 6
    def k(i, j, own, inner, cross):
        return own if i == j else inner if i//2 == j//2 else cross[abs(i-j)]
    lx = {1: 8e-9, 2: 2.4e-9, 3: .8e-9, 4: .3e-9, 5: .12e-9}
    cx = {1: -3.2e-12, 2: -1e-12, 3: -.3e-12, 4: -.12e-12, 5: -.04e-12}
    L = np.array([[k(i, j, 300e-9, 30e-9, lx) for j in range(n)] for i in range(n)])
    C = np.array([[k(i, j, 120e-12, -10e-12, cx) for j in range(n)] for i in range(n)])
    r = np.hypot(5., 1.72e-3*np.sqrt(f))
    pair = np.kron(np.eye(3), np.array([[1., .1], [.1, 1.]]))
    net = rlgc_network(f, R=np.array([pair*x for x in r]), L=L, C=C,
                       G=np.array([2*np.pi*x*.015*C for x in f]), length=length,
                       names=['ap', 'an', 'bp', 'bn', 'cp', 'cn'])
    def four(idx):
        return LineNetwork(f, net.s[:, idx][:, :, idx], np.full(4, 50.), ['p1', 'p2', 'p3', 'p4'])
    return four([2, 3, 8, 9]), four([0, 1, 8, 9]), four([6, 7, 8, 9])


def _touchstone(net):
    return dict(kind='touchstone', text=dumps_touchstone(net, version='1', frequency_unit='Hz'),
                ports=4, port_names=['p1', 'p2', 'p3', 'p4'])


PAIRS = dict(tx=['p1', 'p2'], rx=['p3', 'p4'])


def _small(**changes):
    p = default_parameters()
    p.update(samples_per_ui=8, window_ui=256, pre_ui=16, ctle_dc_gains_db=[-6., -3., 0.],
             tx_pre_values=[-.1, 0.], tx_post_values=[-.2, -.1, 0.], dfe_bmax=[1.]*4)
    p.update(changes)
    return p


def _document(*, package=None, fext=(), next=(), reference=50., parameters=None, seconds=60.):
    thru, a, b = _pairs()
    agg = dict(fext=[dict(name=f'fext {k}', network=_touchstone(x), pairs=PAIRS) for k, x in enumerate(fext)],
               next=[dict(name=f'next {k}', network=_touchstone(x), pairs=PAIRS) for k, x in enumerate(next)])
    return ComEstimateDocument(dict(network=_touchstone(thru), pairs=PAIRS), parameters=parameters or _small(),
                               package=package, reference_ohms=reference, max_seconds=seconds, **agg)


def _direct(doc_data):
    """com_estimate on networks converted without the document module."""
    data = doc_data
    reference = data['channel']['reference_ohms']

    def s(entry):
        net = entry['network']
        loaded = loads_touchstone(net['text'], ports=4, port_names=net['port_names']).renormalized(reference)
        order = [loaded.port_names.index(x) for x in entry['pairs']['tx']+entry['pairs']['rx']]
        ordered = LineNetwork(loaded.frequency, loaded.s[:, order][:, :, order], loaded.z_ref[order],
                              [loaded.port_names[i] for i in order])
        return loaded.frequency, ordered.mixed_mode().s[:, :2, :2]
    names = dict(bit_rate_bps='bit_rate', amplitude_v='amplitude', eta0_v2_per_hz='eta0', sigma_rj_ui='sigma_rj',
                 a_dd_ui='a_dd', ctle_fz_hz='ctle_fz', ctle_fp1_hz='ctle_fp1', ctle_fp2_hz='ctle_fp2',
                 voltage_step_v='voltage_step', fext_amplitude_v='fext_amplitude', next_amplitude_v='next_amplitude')
    params = {names.get(k, k): (tuple(v) if isinstance(v, list) else v) for k, v in data['parameters'].items()}
    package = data['package']
    if package is not None:
        package = Package(c_d=tuple(package['c_d_f']), c_p=tuple(package['c_p_f']), r_d=tuple(package['r_d_ohms']),
                          length_mm=tuple(package['length_mm']), z_c=package['z_c_ohms'], r_0=reference,
                          gamma0=package['gamma0_per_mm'], a1=package['a1_per_mm_sqrt_ghz'],
                          a2=package['a2_per_mm_ghz'], tau=package['tau_ns_per_mm'])
    f, thru = s(data['channel']['thru'])
    return com_estimate(f, thru, ComParameters(**params, package=package),
                        fext=[s(x)[1] for x in data['channel']['fext']], next=[s(x)[1] for x in data['channel']['next']])


def _record_matches(record, direct):
    assert record['com_db'] == direct.com_db and record['fom_db'] == direct.fom_db
    assert record['signal_v'] == direct.signal and record['interference_v'] == direct.interference
    assert record['tx_ffe'] == dict(pre=direct.tx_ffe.pre, main=direct.tx_ffe.main, post=direct.tx_ffe.post)
    assert record['ctle_dc_gain_db'] == direct.ctle_dc_gain_db
    assert record['dfe_weights'] == [float(x) for x in direct.dfe_weights]
    assert record['sample_offset_ui'] == direct.sample_offset_ui
    for key, name in (('sigma_tx_v', 'sigma_tx'), ('sigma_isi_v', 'sigma_isi'), ('sigma_n_v', 'sigma_n'),
                      ('sigma_jitter_rj_v', 'sigma_jitter_rj'), ('sigma_jitter_dd_v', 'sigma_jitter_dd'),
                      ('sigma_xt_v', 'sigma_xt'), ('icn_v', 'icn')):
        assert record[key] == getattr(direct, name), key
    assert record['evaluated'] == direct.evaluated and record['notes'] == list(direct.notes)
    spui, i = record['pulse']['samples_per_ui'], direct.sample_index
    start = i+record['pulse']['first_sample']
    assert record['pulse']['first_sample'] == -PULSE_PRE_UI*spui
    assert len(record['pulse']['values_v']) == (PULSE_PRE_UI+len(direct.dfe_weights)+PULSE_POST_UI)*spui+1
    assert record['pulse']['values_v'] == [float(x) for x in direct.pulse.values[start:start+len(record['pulse']['values_v'])]]


@pytest.mark.parametrize('case', ['thru', 'package', 'crosstalk', 'renormalized'])
def test_sipi_run_result_equals_a_direct_call(case):
    _, a, b = _pairs()
    doc = {'thru': lambda: _document(),
           'package': lambda: _document(package=default_package()),
           'crosstalk': lambda: _document(fext=[a], next=[b], package=default_package()),
           'renormalized': lambda: _document(fext=[a], reference=42.5,
                                             package={**default_package(), 'length_mm': [12., 30.]},
                                             parameters=_small(ctle_fz_hz=6e9, eta0_v2_per_hz=1e-16))}[case]()
    text = doc.dumps()
    receipt = SavedExecutionRequest(text, max_input_bytes=8*1024*1024).run()
    assert receipt['execution']['status'] == 'complete'
    record = receipt['execution']['result']
    assert json.loads(json.dumps(record)) == record
    _record_matches(record, _direct(json.loads(text)))


def test_text_round_trips_and_reruns_byte_for_byte():
    _, a, b = _pairs()
    doc = _document(fext=[a], next=[b], package=default_package())
    text = doc.dumps()
    assert ComEstimateDocument.loads(text).dumps() == text
    assert ComEstimateDocument.from_dict(doc.to_dict()).dumps() == text
    run = [json.dumps(SavedExecutionRequest(text, max_input_bytes=8*1024*1024).run()['execution']['result'],
                      sort_keys=True) for _ in range(2)]
    assert run[0] == run[1]


def test_default_blocks_are_the_clause_93_tables():
    p, q = ComParameters(), Package()
    d = default_parameters()
    assert d['bit_rate_bps'] == p.bit_rate and d['ctle_dc_gains_db'] == list(p.ctle_dc_gains_db)
    assert d['dfe_bmax'] == list(p.dfe_bmax) and d['ctle_fz_hz'] is None
    assert default_package()['length_mm'] == list(q.length_mm) and default_package()['tau_ns_per_mm'] == q.tau


def _variants():
    thru, a, b = _pairs()
    base = json.loads(_document().dumps())
    two_port = LineNetwork(F, thru.s[:, :2, :2], np.full(2, 50.), ['p1', 'p2'])

    def edit(change):
        data = json.loads(json.dumps(base))
        change(data)
        return data
    def agg(network, count=1, side='fext'):
        def change(d):
            d['channel'][side] = [dict(name=f'x{k}', network=network, pairs=PAIRS) for k in range(count)]
        return change
    other, _, _ = _pairs(count=161)
    def uneven(net):      # steps differ by about 4e-8 of the mean step
        return LineNetwork(F*(1+1e-8*(np.arange(len(F)) % 2)), net.s, np.full(4, 50.), ['p1', 'p2', 'p3', 'p4'])
    unequal = LineNetwork(F, thru.s, np.array([50., 50., 50., 45.]), ['p1', 'p2', 'p3', 'p4'])
    with_dc = LineNetwork(np.r_[0, F[1:]], thru.s, np.full(4, 50.), ['p1', 'p2', 'p3', 'p4'])
    too_many = LineNetwork(np.round(np.linspace(5e7, 4e10, MAX_FREQUENCIES+1)),
                           np.broadcast_to(thru.s[:1], (MAX_FREQUENCIES+1, 4, 4)), np.full(4, 50.), ['p1', 'p2', 'p3', 'p4'])
    return {
        'two-port network': edit(lambda d: d['channel']['thru'].update(
            network=dict(kind='touchstone', text=dumps_touchstone(two_port, version='1', frequency_unit='Hz'),
                         ports=2, port_names=['p1', 'p2']))),
        'unknown port': edit(lambda d: d['channel']['thru'].update(pairs=dict(tx=['p1', 'p2'], rx=['p3', 'p9']))),
        'repeated port': edit(lambda d: d['channel']['thru'].update(pairs=dict(tx=['p1', 'p2'], rx=['p2', 'p4']))),
        'aggressor frequencies': edit(agg(_touchstone(other))),
        '0 Hz sample': edit(lambda d: d['channel']['thru'].update(network=_touchstone(with_dc))),
        'nine aggressors': edit(agg(_touchstone(a), MAX_AGGRESSORS+1)),
        'settings': edit(lambda d: d['parameters'].update(ctle_dc_gains_db=list(np.linspace(-12, 0, 64)),
                                                            tx_pre_values=list(np.linspace(-.18, 0, 10)),
                                                            tx_post_values=list(np.linspace(-.38, 0, 20)),
                                                            tx_main_min=.1)),
        'grid': edit(lambda d: d['parameters'].update(window_ui=8192, samples_per_ui=64)),
        'voltage step': edit(lambda d: d['parameters'].update(voltage_step_v=5e-6)),
        'zero seconds': edit(lambda d: d['budgets'].update(max_seconds=0)),
        'too many seconds': edit(lambda d: d['budgets'].update(max_seconds=3601)),
        'unknown key': edit(lambda d: d['channel'].update(board=None)),
        'unequal references': edit(lambda d: d['channel']['thru'].update(network=dict(
            kind='touchstone', text=dumps_touchstone(unequal, version='2.0', frequency_unit='Hz'),
            ports=4, port_names=['p1', 'p2', 'p3', 'p4']))),
        'too many frequencies': edit(lambda d: d['channel']['thru'].update(network=_touchstone(too_many))),
        'frequencies not uniformly spaced with aggressors': edit(lambda d: (
            d['channel']['thru'].update(network=_touchstone(uneven(thru))),
            agg(_touchstone(uneven(a)))(d))),
        'other network kind': edit(lambda d: d['channel']['thru'].update(network=dict(
            kind='lumped-network', document=None))),
    }


@pytest.mark.parametrize('name', list(_variants()))
def test_refused_before_any_calculation(name, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('com_estimate called for a refused document')
    monkeypatch.setattr(com_document, 'com_estimate', forbidden)
    with pytest.raises((ValueError, TypeError)):
        ComEstimateDocument.from_dict(_variants()[name])


def test_uneven_frequencies_are_refused_only_with_aggressors():
    thru, a, _ = _pairs()
    uneven = lambda net: LineNetwork(F*(1+1e-8*(np.arange(len(F)) % 2)), net.s, np.full(4, 50.), ['p1', 'p2', 'p3', 'p4'])
    data = json.loads(_document().dumps())
    data['channel']['thru']['network'] = _touchstone(uneven(thru))
    ComEstimateDocument.from_dict(data)                         # a thru alone runs on any increasing grid
    data['channel']['fext'] = [dict(name='A', network=_touchstone(uneven(a)), pairs=PAIRS)]
    with pytest.raises(ValueError, match=r'^crosstalk needs evenly spaced frequencies .*the limit of 1e-09 .*'
                                         r'a thru without aggressors is not affected$'):
        ComEstimateDocument.from_dict(data)


def test_nonfinite_numbers_are_refused():
    text = _document().dumps().replace('"max_seconds": 60.0', '"max_seconds": NaN')
    with pytest.raises(ValueError):
        ComEstimateDocument.loads(text)


def test_limits_are_the_registered_ones():
    assert (MAX_FREQUENCIES, MAX_AGGRESSORS, MAX_SETTINGS, MAX_GRID_SAMPLES) == (10000, 8, 4096, 2**18)


def test_time_budget_stops_the_run_without_a_result():
    doc = _document(seconds=1e-6)
    with pytest.raises(EyeCancelled):
        doc.analyze()
    receipt = SavedExecutionRequest(doc.dumps(), max_input_bytes=8*1024*1024).run()
    assert receipt['execution']['status'] == 'failed'
    assert receipt['execution']['error']['type'] == 'EyeCancelled'
    assert receipt['execution']['result'] is None
