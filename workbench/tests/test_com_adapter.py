"""COM estimate (sipi.com-estimate/1) through the workbench adapter.

The eye module's COM panel (ui/com.js) uses the com-document, com-run and com-open
actions; Saved analysis runs the same document as raw JSON. The adapter adds no numerics:
a document is the engine's canonical text, a run is the ``sipi run`` receipt of the same
document (on the same platform, byte for byte), and reopening checks a receipt against its
own input without running it. A document above 8 MiB is refused before any calculation.
"""
import json
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import execute, execute_interactive  # noqa: E402
from sipi import cli  # noqa: E402
from sipi.com_document import ComEstimateDocument, default_parameters  # noqa: E402

PARAMETERS = {**default_parameters(), 'samples_per_ui': 8, 'window_ui': 256, 'pre_ui': 16,
              'ctle_dc_gains_db': [-6., -3., 0.], 'tx_pre_values': [-.1, 0.], 'tx_post_values': [-.2, 0.],
              'dfe_bmax': [1., 1., 1.]}
LINE = dict(kind='rlgc', frequency_hz=[float(x) for x in np.linspace(5e7, 3e10, 61)],
            R=[[5., .5], [.5, 5.]], L=[[3e-7, 3e-8], [3e-8, 3e-7]], G=[[0., 0.], [0., 0.]],
            C=[[1.2e-10, -1e-11], [-1e-11, 1.2e-10]], length_m=.2, reference_ohms=50., names=['p', 'n'])
PAIRS = dict(tx=['near:p', 'near:n'], rx=['far:p', 'far:n'])
DOCUMENT = dict(schema='sipi.com-estimate/1',
                channel=dict(reference_ohms=50., thru=dict(network=LINE, pairs=PAIRS),
                             fext=[dict(name='a', network={**LINE, 'length_m': .05}, pairs=PAIRS)], next=[]),
                parameters=PARAMETERS, package=None, budgets=dict(max_seconds=60.))


def test_panel_documents_are_the_engine_canonical_text_without_any_calculation():
    built = execute(dict(action='com-document', document=DOCUMENT))
    assert built['document_text'] == ComEstimateDocument.from_dict(DOCUMENT).dumps()
    assert built['controls'] == dict(max_input_bytes=262144, max_evaluations=128, diagnostics=[])
    opened = execute(dict(action='com-open', text=built['document_text']))
    assert opened['kind'] == 'document' and opened['document_text'] == built['document_text']
    assert opened['document'] == built['document']


@pytest.mark.parametrize('request_', [dict(action='com-delete', text='{}'),
                                      dict(action='com-run', text='{"schema": "sipi.pdn/1"}'),
                                      dict(action='com-open', text='{"schema": "sipi.tdr/1"}'),
                                      dict(action='com-document', document=DOCUMENT, extra=1)])
def test_wrong_panel_requests_are_refused(request_):
    with pytest.raises(ValueError):
        execute(request_)


def test_a_document_above_8_mib_is_refused_before_any_calculation():
    big = json.loads(json.dumps(DOCUMENT))
    big['channel']['thru']['network'] = {**LINE, 'frequency_hz': [float(x) for x in np.linspace(5e7, 3e10, 9000)]}
    big['channel']['fext'] = []
    text = ComEstimateDocument.from_dict(big).dumps()
    padded = text[:-1] + ' '*(8*1024*1024 - len(text.encode('utf-8')) + 1) + '}'
    with pytest.raises(ValueError, match='up to 8 MiB'):
        execute(dict(action='com-run', text=padded))


def test_a_panel_run_is_the_cli_receipt_and_reopens_checked(tmp_path):
    built = execute(dict(action='com-document', document=DOCUMENT))
    reply = execute_interactive(dict(action='com-run', text=built['document_text']), lambda event: None)
    execution = reply['receipt']['execution']
    assert execution['status'] == 'complete' and execution['result']['evaluated'] == 3*2*2
    source, out = tmp_path / 'com.json', tmp_path / 'r.json'
    source.write_text(built['document_text'], encoding='utf-8')
    assert cli.main(['run', str(source), '--output', str(out)]) == 0
    assert out.read_text(encoding='utf-8') == reply['receipt_text']     # same platform: byte for byte
    opened = execute(dict(action='com-open', text=reply['receipt_text']))
    assert opened['kind'] == 'receipt' and opened['consistent'] and opened['result'] == execution['result']
    edited = json.loads(reply['receipt_text']); edited['request']['input']['budgets']['max_seconds'] = 30.
    assert execute(dict(action='com-open', text=json.dumps(edited)))['consistent'] is False


def test_saved_analysis_runs_the_document_as_sipi_run_does():
    text = ComEstimateDocument.from_dict(DOCUMENT).dumps()
    reply = execute_interactive({'action': 'saved-analyze', 'text': text}, lambda *a, **k: None)
    assert reply['execution']['status'] == 'complete'
    assert reply['execution']['result']['sigma_xt_v'] > 0
