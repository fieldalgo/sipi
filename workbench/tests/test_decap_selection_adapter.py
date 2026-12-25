"""Decap selection (sipi.decap-selection/1) through the workbench's Saved analysis.

There is no dedicated panel yet. Saved analysis runs any saved document with the
engine's ``execute_saved``, so the browser and the installed app take this document as
JSON; the receipt's result is the ``sipi run`` result of the same text (native here).
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import execute_interactive  # noqa: E402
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
