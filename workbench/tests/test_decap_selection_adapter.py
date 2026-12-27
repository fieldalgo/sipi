"""Decap selection (sipi.decap-selection/1) through the workbench adapter.

The power module's decap panel (ui/decap.js) uses the decap-document, decap-run and
decap-open actions; Saved analysis runs the same document as raw JSON. The adapter adds no
numerics: a document is the engine's canonical text, a run is the ``sipi run`` receipt of the
same document (on the same platform, byte for byte), and reopening checks a receipt against
its own input without running it.
"""
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import execute, execute_interactive  # noqa: E402
from sipi import cli  # noqa: E402
from sipi.decap_selection import DecapSelectionDocument  # noqa: E402

DOCUMENT = dict(
    schema='sipi.decap-selection/1', frequency=dict(start_hz=1e4, stop_hz=2e7, points=121),
    target=dict(impedance_ohms=0.025), vrm=dict(resistance_ohms=1e-3, inductance_h=20e-9),
    plane_capacitance_f=5e-9, fixed=[],
    parts=[dict(name='100u', capacitance_f=100e-6, esr_ohms=5e-3, esl_h=1.5e-9, mounting_inductance_h=0.5e-9,
                max_count=4, cost=0.30),
           dict(name='10u', capacitance_f=10e-6, esr_ohms=3e-3, esl_h=0.5e-9, mounting_inductance_h=0.4e-9,
                max_count=8, cost=0.05),
           dict(name='1u', capacitance_f=1e-6, esr_ohms=8e-3, esl_h=0.4e-9, mounting_inductance_h=0.4e-9,
                max_count=8, cost=0.02),
           dict(name='100n', capacitance_f=100e-9, esr_ohms=20e-3, esl_h=0.35e-9, mounting_inductance_h=0.4e-9,
                max_count=8, cost=0.01)],
    search=dict(max_parts=12))


def test_saved_analysis_runs_the_document_as_sipi_run_does(tmp_path):
    text = DecapSelectionDocument.from_dict(DOCUMENT).dumps()
    reply = execute_interactive({'action': 'saved-analyze', 'text': text}, lambda *a, **k: None)
    assert reply['execution']['status'] == 'complete'
    result = reply['execution']['result']
    # The example of docs/packages/sipi/decap_selection.md.
    assert result['status'] == 'selected'
    assert [c['count'] for c in result['selection']['counts']] == [3, 3, 1, 0]
    path, out = tmp_path / 'decaps.json', tmp_path / 'result.json'
    path.write_text(text, encoding='utf-8')
    assert cli.main(['run', str(path), '--output', str(out)]) == 0
    native = json.loads(out.read_text(encoding='utf-8'))['execution']['result']
    assert json.dumps(result, sort_keys=True) == json.dumps(native, sort_keys=True)


def test_panel_documents_are_the_engine_canonical_text_without_any_solve():
    built = execute(dict(action='decap-document', document=DOCUMENT))
    assert built['document_text'] == DecapSelectionDocument.from_dict(DOCUMENT).dumps()
    assert built['controls'] == dict(max_input_bytes=262144, max_evaluations=128, diagnostics=[])
    opened = execute(dict(action='decap-open', text=built['document_text']))
    assert opened['kind'] == 'document' and opened['document_text'] == built['document_text']
    assert opened['document'] == built['document']


@pytest.mark.parametrize('request_', [dict(action='decap-delete', text='{}'),
                                      dict(action='decap-run', text='{"schema": "sipi.pdn/1"}'),
                                      dict(action='decap-open', text='{"schema": "sipi.tdr/1"}'),
                                      dict(action='decap-document', document=DOCUMENT, extra=1)])
def test_wrong_panel_requests_are_refused(request_):
    with pytest.raises(ValueError):
        execute(request_)


def test_a_panel_run_is_the_cli_receipt_and_reopens_checked(tmp_path):
    built = execute(dict(action='decap-document', document=DOCUMENT))
    reply = execute_interactive(dict(action='decap-run', text=built['document_text']), lambda event: None)
    execution = reply['receipt']['execution']
    assert execution['status'] == 'complete' and execution['result']['status'] == 'selected'
    source, out = tmp_path / 'decaps.json', tmp_path / 'r.json'
    source.write_text(built['document_text'], encoding='utf-8')
    assert cli.main(['run', str(source), '--output', str(out)]) == 0
    assert out.read_text(encoding='utf-8') == reply['receipt_text']     # same platform: byte for byte
    opened = execute(dict(action='decap-open', text=reply['receipt_text']))
    assert opened['kind'] == 'receipt' and opened['consistent'] and opened['result'] == execution['result']
    again = execute(dict(action='decap-run', text=execute(dict(action='decap-document', document=opened['document']))['document_text']))
    assert again['receipt_text'] == reply['receipt_text']
    edited = json.loads(reply['receipt_text']); edited['request']['input']['search']['max_parts'] = 3
    assert execute(dict(action='decap-open', text=json.dumps(edited)))['consistent'] is False
