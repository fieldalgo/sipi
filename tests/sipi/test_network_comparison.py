# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Saved measured-versus-model comparison: closed cases, alignment and strictness."""
import copy
import hashlib
import json
import math

import numpy as np
import pytest

from sipi import CrossSection, LineNetwork, LumpedNetworkDocument, rlgc_network
from sipi.execution import execute_saved, normalize_saved, saved_schemas
from sipi.execution_request import SavedExecutionRequest
from sipi.line_model import TransmissionLineDocument
from sipi.network_comparison import NetworkComparisonDocument
from test_execution import cross

F = [1e6, 1e8, 5e8, 1e9, 2e9]
# Lossless line matched to 50 ohm: sqrt(L/C) = 50, delay sqrt(L*C) = 8 ns/m.
L, C = 400e-9, 160e-12
TAU = math.sqrt(L*C)


def rlgc(length, *, f=F, R=0., G=0., z_ref=50.):
    return dict(kind='rlgc', frequency_hz=list(f), R=[[R]], L=[[L]], G=[[G]], C=[[C]],
                length_m=length, reference_ohms=z_ref, names=['sig'])


def network(record):
    return rlgc_network(record['frequency_hz'], R=record['R'], L=record['L'], G=record['G'],
                        C=record['C'], length=record['length_m'], z_ref=record['reference_ohms'],
                        names=record['names'])


def touchstone(net, names=('P1', 'P2')):
    return dict(kind='touchstone', text=net.touchstone(), ports=len(names), port_names=list(names))


PAIRS = [dict(measured='P1', model='near:sig'), dict(measured='P2', model='far:sig')]
EXACT = dict(grid='model', interpolation='none', outside='reject')
ALL = [dict(name='s21_db', kind='magnitude_db', output_port='far:sig', input_port='near:sig', limit=None),
       dict(name='s21_phase', kind='phase_deg', output_port='far:sig', input_port='near:sig', limit=None),
       dict(name='s11', kind='complex', output_port='near:sig', input_port='near:sig', limit=None)]


def comparison(measured, model, **kw):
    values = dict(provenance=dict(label='synthetic'), ports=PAIRS, reference=dict(kind='require-equal'),
                  frequency=EXACT, quantities=ALL)
    values.update(kw)
    return NetworkComparisonDocument(measured, model, **values)


def by_name(result):
    return {q['name']: q for q in result['quantities']}


def test_identical_networks_differ_by_exactly_zero_and_replay_canonically():
    record = rlgc(.1, R=2., G=1e-3)
    doc = comparison(touchstone(network(record)), record, bands=[dict(name='low', frequency_hz=[0, 1e8])],
                     quantities=[dict(q, limit=0.) for q in ALL])
    assert NetworkComparisonDocument.loads(doc.dumps()).dumps() == doc.dumps()
    assert normalize_saved(doc.dumps()) == doc.dumps() and 'sipi.network-comparison/1' in saved_schemas()
    receipt = SavedExecutionRequest(doc.dumps()).run()
    result = receipt['execution']['result']
    assert receipt['execution']['status'] == 'complete' and result['passed'] is True
    for q in result['quantities']:
        assert q['max_abs_difference'] == 0 and q['rms_difference'] == 0 and q['minimum_margin'] == 0
        assert q['bands'] == [dict(name='low', frequency_hz=[0., 1e8], samples=2,
                                   max_abs_difference=0., rms_difference=0.)]
    assert result['frequency_hz'] == F and result['alignment']['dropped_frequency_hz'] == []
    assert result['provenance']['text_sha256'] == hashlib.sha256(
        doc.to_dict()['measured']['network']['text'].encode()).hexdigest()
    assert result['diagnostics']['model']['samples_with_singular_value_above_one'] == 0


def test_known_length_difference_gives_the_closed_form_phase_slope_and_delay_removal():
    extra = .02  # measured coupon is 20 mm longer than the model line
    measured, model = rlgc(.1 + extra), rlgc(.1)
    doc = comparison(touchstone(network(measured)), model)
    result = by_name(doc.analyze().to_dict())
    omega = 2*np.pi*np.array(F)
    # Model minus measured phase: +omega*tau*extra, wrapped to [-180, 180).
    expected = np.degrees((omega*TAU*extra + np.pi) % (2*np.pi) - np.pi)
    np.testing.assert_allclose(result['s21_phase']['difference'], expected, rtol=0, atol=1e-9)
    assert max(abs(x) for x in result['s21_db']['difference']) < 1e-12  # matched and lossless
    # Removing the extra delay on the measured ports (split over the two ports) cancels it.
    removed = comparison(touchstone(network(measured)), model,
                         port_delay_s=dict(measured_s=[TAU*extra/2]*2, model_s=[0., 0.]))
    assert by_name(removed.analyze().to_dict())['s21_phase']['max_abs_difference'] < 1e-9
    # The same delay on the model side doubles the slope instead.
    doubled = comparison(touchstone(network(measured)), model,
                         port_delay_s=dict(measured_s=[0., 0.], model_s=[TAU*extra/2]*2))
    np.testing.assert_allclose(by_name(doubled.analyze().to_dict())['s21_phase']['difference'],
                               np.degrees((2*omega*TAU*extra + np.pi) % (2*np.pi) - np.pi), atol=1e-9)


def test_explicit_port_pairs_reorder_the_measured_file():
    record = rlgc(.1, R=2., G=1e-3)
    net = network(record)
    swapped = LineNetwork(net.frequency, net.s[:, ::-1][:, :, ::-1], net.z_ref, ('far', 'near'))
    doc = comparison(touchstone(swapped, ('far', 'near')), record,
                     ports=[dict(measured='near', model='near:sig'), dict(measured='far', model='far:sig')])
    result = doc.analyze().to_dict()
    assert result['port_names'] == ['near:sig', 'far:sig']
    assert all(q['max_abs_difference'] == 0 for q in result['quantities'])


def test_reference_mismatch_needs_explicit_renormalization():
    record = rlgc(.1, R=2., G=1e-3)
    at75 = network(record).renormalized(75.)
    with pytest.raises(ValueError, match='reference impedances differ; select an explicit renormalize'):
        comparison(touchstone(at75), record)
    doc = comparison(touchstone(at75), record, reference=dict(kind='renormalize', reference_ohms=50.))
    result = doc.analyze().to_dict()
    assert result['reference_ohms'] == [50., 50.]
    assert all(q['max_abs_difference'] < 1e-14 for q in result['quantities'])
    per_port = comparison(touchstone(at75), record, reference=dict(kind='renormalize', reference_ohms=[75., 75.]))
    assert per_port.to_dict()['reference']['reference_ohms'] == [75., 75.]
    assert all(q['max_abs_difference'] < 1e-14 for q in per_port.analyze().to_dict()['quantities'])


def test_frequency_alignment_is_explicit_and_never_extrapolates():
    dense = [1e6, 1e8, 2e8, 5e8, 1e9, 2e9, 3e9]
    measured = touchstone(network(rlgc(.1, f=dense)))
    # Model samples are a subset: exact alignment on the model grid.
    assert comparison(measured, rlgc(.1)).analyze().to_dict()['frequency_hz'] == F
    # Measured grid: 2e8 and 3e9 are absent from the model.
    grid = dict(grid='measured', interpolation='none', outside='reject')
    with pytest.raises(ValueError, match='2 measured grid frequencies are absent from the other network'):
        comparison(measured, rlgc(.1), frequency=grid).analyze()
    dropped = comparison(measured, rlgc(.1), frequency=dict(grid, outside='drop')).analyze().to_dict()
    assert dropped['frequency_hz'] == F and dropped['alignment']['dropped_frequency_hz'] == [2e8, 3e9]
    # Linear interpolation: exact for S that is linear in frequency, inside the range only.
    f = np.array([1e8, 1e9, 2e9])
    s = np.zeros((3, 2, 2), complex); s[:, 1, 0] = s[:, 0, 1] = .9 - 1e-10j*f; s[:, 0, 0] = s[:, 1, 1] = 1e-11*f
    linear = LineNetwork(f, s, [50., 50.], ('P1', 'P2'))
    target = [5e8, 1.5e9]
    model_s = np.zeros((2, 2, 2), complex)
    for k, x in enumerate(target):
        model_s[k, 1, 0] = model_s[k, 0, 1] = .9 - 1e-10j*x; model_s[k, 0, 0] = model_s[k, 1, 1] = 1e-11*x
    model = touchstone(LineNetwork(target, model_s, [50., 50.], ('near:sig', 'far:sig')), ('near:sig', 'far:sig'))
    doc = comparison(touchstone(linear), model, frequency=dict(grid='model', interpolation='linear', outside='reject'))
    assert all(q['max_abs_difference'] < 1e-13 for q in doc.analyze().to_dict()['quantities'])
    with pytest.raises(ValueError, match='outside the range of the other network'):
        comparison(touchstone(linear), touchstone(network(rlgc(.1)), ('near:sig', 'far:sig')),
                   frequency=dict(grid='model', interpolation='linear', outside='reject')).analyze()


def test_mixed_mode_coupled_pair():
    Lm = [[400e-9, 80e-9], [80e-9, 400e-9]]; Cm = [[160e-12, -20e-12], [-20e-12, 160e-12]]
    record = dict(kind='rlgc', frequency_hz=F, R=[[2., 0.], [0., 2.]], L=Lm, G=[[0., 0.], [0., 0.]], C=Cm,
                  length_m=.05, reference_ohms=50., names=['p', 'n'])
    net = network(record)
    names = ('m1', 'm2', 'm3', 'm4')
    pairs = [dict(measured=m, model=p) for m, p in zip(names, ('near:p', 'near:n', 'far:p', 'far:n'))]
    quantities = [dict(name='sdd21', kind='magnitude_db', output_port='d_far', input_port='d_near', limit=0.),
                  dict(name='scc21', kind='phase_deg', output_port='c_far', input_port='c_near', limit=0.),
                  dict(name='scd21', kind='complex', output_port='c_far', input_port='d_near', limit=0.)]
    doc = comparison(touchstone(net, names), record, ports=pairs, basis='mixed-mode', quantities=quantities)
    result = doc.analyze().to_dict()
    assert result['port_names'] == ['d_near', 'd_far', 'c_near', 'c_far'] and result['passed'] is True
    assert result['reference_ohms'] == [100., 100., 25., 25.]
    expected = net.mixed_mode().s[:, 1, 0]
    np.testing.assert_array_equal(by_name(result)['sdd21']['model'], 20*np.log10(abs(expected)))
    with pytest.raises(ValueError, match='mixed-mode needs four pairs'):
        comparison(touchstone(network(rlgc(.1))), rlgc(.1), basis='mixed-mode',
                   quantities=[dict(ALL[2], output_port='d_near', input_port='d_near')])


def test_limits_bands_and_failed_judgement():
    record = rlgc(.1, R=2., G=1e-3)
    net = network(record)
    scaled = LineNetwork(net.frequency, net.s*1.01, net.z_ref, ('P1', 'P2'))
    quantities = [dict(ALL[0], limit=.1), dict(ALL[0], name='tight', limit=.05)]
    doc = comparison(touchstone(scaled), record, quantities=quantities,
                     bands=[dict(name='low', frequency_hz=[0, 1e8]), dict(name='high', frequency_hz=[5e8, 2e9])])
    result = doc.analyze().to_dict()
    loose, tight = by_name(result)['s21_db'], by_name(result)['tight']
    expected = 20*math.log10(1.01)
    assert loose['passed'] is True and tight['passed'] is False and result['passed'] is False
    assert math.isclose(loose['max_abs_difference'], expected, rel_tol=1e-12)
    assert math.isclose(tight['minimum_margin'], .05 - expected, rel_tol=1e-12)
    assert [b['samples'] for b in loose['bands']] == [2, 3]
    no_samples = comparison(touchstone(scaled), record, bands=[dict(name='gap', frequency_hz=[2e8, 4e8])])
    with pytest.raises(ValueError, match="band 'gap' contains no aligned frequency sample"):
        no_samples.analyze()


def test_zero_s_makes_db_and_phase_undefined():
    record = rlgc(0.)  # zero length: S11 = 0 exactly
    with pytest.raises(ValueError, match="quantity 's11_db': magnitude_db is undefined for zero S"):
        comparison(touchstone(network(record)), record,
                   quantities=[dict(ALL[0], name='s11_db', output_port='near:sig')]).analyze()


def test_provenance_hash_and_model_receipt_link():
    lumped = LumpedNetworkDocument([1e6, 1e9], resistance=10., inductance=2e-9)
    net = lumped.analyze()
    measured = dict(kind='touchstone', text=net.touchstone(), ports=2, port_names=['P1', 'P2'])
    digest = hashlib.sha256(measured['text'].encode()).hexdigest()
    pairs = [dict(measured='P1', model='near'), dict(measured='P2', model='far')]
    q = [dict(name='s21', kind='complex', output_port='far', input_port='near', limit=0.)]
    receipt = SavedExecutionRequest(lumped.dumps()).run()
    model = dict(kind='execution-receipt', receipt=receipt)
    doc = NetworkComparisonDocument(measured, model, ports=pairs, reference=dict(kind='require-equal'),
        provenance=dict(label='coupon A', file_name='a.s2p', sha256=digest, instrument='VNA', date='2026-11-29'),
        frequency=EXACT, quantities=q)
    result = doc.analyze().to_dict()
    assert result['passed'] is True and result['model_receipt_request_id'] == receipt['request']['request_id']
    assert result['provenance']['file_name'] == 'a.s2p' and result['provenance']['text_sha256'] == digest
    with pytest.raises(ValueError, match='sha256 does not match'):
        NetworkComparisonDocument(measured, model, ports=pairs, reference=dict(kind='require-equal'),
            provenance=dict(label='x', sha256='0'*64), frequency=EXACT, quantities=q)
    tampered = copy.deepcopy(receipt); tampered['request']['input']['resistance'] = 11.
    tampered['execution']['input'] = tampered['request']['input']
    with pytest.raises(ValueError, match='request identity does not match'):
        NetworkComparisonDocument(measured, dict(model, receipt=tampered), ports=pairs,
            reference=dict(kind='require-equal'), provenance=dict(label='x'), frequency=EXACT, quantities=q)
    failed = copy.deepcopy(receipt); failed['execution']['status'] = 'failed'
    with pytest.raises(ValueError, match='complete execution'):
        NetworkComparisonDocument(measured, dict(model, receipt=failed), ports=pairs,
            reference=dict(kind='require-equal'), provenance=dict(label='x'), frequency=EXACT, quantities=q)


def test_field_line_model_validates_without_meshing_and_compares(monkeypatch):
    line = TransmissionLineDocument(cross(), [1e8, 1e9], materials={}, conductor={'kind': 'perfect'},
                                    length=.05, schema='sipi.transmission-line/2')
    net = line.analyze().network
    model = dict(kind='transmission-line', document=line.to_dict())
    assert net.port_names == ('near:signal', 'far:signal')
    doc = comparison(touchstone(net), model,
                     ports=[dict(measured='P1', model='near:signal'), dict(measured='P2', model='far:signal')],
                     quantities=[dict(ALL[0], output_port='far:signal', input_port='near:signal', limit=0.)])
    with monkeypatch.context() as m:
        m.setattr(CrossSection, 'mesh', lambda *a, **k: pytest.fail('validation meshed'))
        assert normalize_saved(doc.dumps()) == doc.dumps()
    result = execute_saved(doc.dumps())
    assert result['status'] == 'complete' and result['result']['passed'] is True


def base():
    record = rlgc(.1)
    return comparison(touchstone(network(record)), record).to_dict()


def mutated(path, value):
    data = base()
    target = data
    for key in path[:-1]:
        target = target[key]
    if value is KeyError:
        del target[path[-1]]
    else:
        target[path[-1]] = value
    return data


@pytest.mark.parametrize('path,value,message', [
    (('schema',), 'sipi.network-comparison/2', 'unsupported network-comparison schema'),
    (('extra',), 1, 'network comparison has missing or unknown fields'),
    (('bands',), KeyError, 'network comparison has missing or unknown fields'),
    (('measured', 'provenance'), {}, 'measured provenance has missing or unknown fields'),
    (('measured', 'provenance', 'label'), ' ', 'provenance label must be a nonempty'),
    (('measured', 'network'), dict(kind='transmission-line', document={}), 'measured network must be touchstone, rlgc or lumped-network'),
    (('ports',), PAIRS[:1], 'ports must pair every measured and every model port'),
    (('ports',), [PAIRS[0], dict(measured='P1', model='far:sig')], 'may appear in only one pair'),
    (('ports',), [PAIRS[0], dict(measured='P3', model='far:sig')], "names a port the networks do not have"),
    (('reference',), dict(kind='auto'), 'reference kind must be require-equal or renormalize'),
    (('reference',), dict(kind='renormalize', reference_ohms=-50.), None),
    (('port_delay_s',), dict(measured_s=[0.], model_s=[0., 0.]), 'one delay in seconds per port pair'),
    (('frequency', 'grid'), 'union', 'frequency grid must be model or measured'),
    (('frequency', 'interpolation'), 'cubic', 'interpolation must be none or linear'),
    (('frequency', 'outside'), 'extrapolate', 'extrapolation is never performed'),
    (('basis',), 'modal', 'basis must be single-ended or mixed-mode'),
    (('quantities',), [], 'quantities must contain 1..64'),
    (('quantities', 0, 'kind'), 'group_delay', 'quantity kind must be complex, magnitude_db, phase_deg or group_delay_s'),
    (('quantities', 0, 'output_port'), 'P2', "output_port must be one of near:sig, far:sig"),
    (('quantities', 0, 'limit'), -1., 'nonnegative finite scalar or null'),
    (('quantities', 1, 'name'), 's21_db', 'quantity names must be unique'),
    (('bands',), [dict(name='b', frequency_hz=[2e9, 1e9])], 'two increasing nonnegative values'),
])
def test_strict_rejections(path, value, message):
    with pytest.raises(ValueError, match=message):
        NetworkComparisonDocument.from_dict(mutated(path, value))


def test_json_level_strictness():
    text = json.dumps(base())
    with pytest.raises(ValueError, match='duplicate JSON field'):
        NetworkComparisonDocument.loads(text[:-1] + ', "basis": "single-ended"}')
    with pytest.raises(ValueError, match='nonfinite JSON number'):
        NetworkComparisonDocument.loads(text.replace('"limit": null', '"limit": NaN', 1))
