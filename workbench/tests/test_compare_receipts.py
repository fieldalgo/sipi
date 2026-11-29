"""The browser-versus-CLI receipt comparison (no engine)."""
import copy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'packaging'))
import compare_receipts as cr  # noqa: E402

RECEIPT = {'schema': 'sipi.execution-receipt/1',
           'request': {'request_id': 'a' * 64, 'input_sha256': 'b' * 64, 'controls': {'max_input_bytes': 262144, 'max_evaluations': 128, 'diagnostics': []},
                       'input': {'schema': 'sipi.eye/1', 'bits': 64}},
           'execution': {'schema': 'sipi.execution/1', 'status': 'complete', 'error': None,
                         'result': {'eye_height': 0.4123456789, 'samples': [1e-15, 0.5, -0.25], 'mask': {'passed': True}}}}


def test_identical_receipts_agree():
    problems, stats = cr.compare_receipts(RECEIPT, copy.deepcopy(RECEIPT))
    assert problems == [] and stats['numbers'] == 4 and stats['max_rel'] == 0


def test_last_digit_differences_within_the_measured_platform_spread_agree():
    other = copy.deepcopy(RECEIPT)
    other['execution']['result']['eye_height'] *= 1 + 1.4e-11     # the largest measured relative difference
    other['execution']['result']['samples'][0] += 6.1e-15         # the largest measured absolute difference
    problems, stats = cr.compare_receipts(RECEIPT, other)
    assert problems == []
    assert stats['numbers'] == 4 and stats['max_abs'] > 0


def test_real_differences_are_reported():
    other = copy.deepcopy(RECEIPT)
    other['execution']['result']['eye_height'] *= 1 + 1e-6
    other['execution']['result']['mask']['passed'] = False
    other['execution']['result']['samples'].append(0)
    problems, _ = cr.compare_receipts(RECEIPT, other)
    assert any('eye_height' in p for p in problems)
    assert any('mask.passed' in p for p in problems)
    assert any('samples: 3 != 4 items' in p for p in problems)


def test_the_request_must_be_byte_identical():
    other = copy.deepcopy(RECEIPT)
    other['request']['input']['bits'] = 65
    problems, _ = cr.compare_receipts(RECEIPT, other)
    assert problems == ['request: not byte-identical (different input, controls or identity)']


def test_command_line(tmp_path, capsys):
    a, b = tmp_path / 'a.json', tmp_path / 'b.json'
    import json
    a.write_text(json.dumps(RECEIPT)); b.write_text(json.dumps(RECEIPT))
    assert cr.main([str(a), str(b)]) == 0
    assert '"agree": true' in capsys.readouterr().out
    other = copy.deepcopy(RECEIPT); other['execution']['status'] = 'failed'
    b.write_text(json.dumps(other))
    assert cr.main([str(a), str(b)]) == 1
