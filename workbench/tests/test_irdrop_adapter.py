"""DC voltage drop (sipi.ir-drop/1) through the workbench adapter.

The adapter adds no numerics: a document is the engine's canonical text, a run is the
`sipi run` receipt of the same document (on the same platform, byte for byte), and
reopening checks a receipt against its own input without running it. Saving the reopened
document and running it again gives the same receipt (HQ piece sipi-ir-drop-document-web, R3).
"""
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import execute, execute_interactive  # noqa: E402
from sipi import cli  # noqa: E402
from sipi.ir_drop_document import IRDropDocument  # noqa: E402


def rect(x0, y0, x1, y1):
    return dict(polygon=[[x0, y0], [x1, y0], [x1, y1], [x0, y1]])


def disc(x, y, r, n=32):
    return dict(circle=dict(center=[x, y], radius_m=r, segments=n))


def document(**changes):
    """The plane of docs/power-plane-drop.md, as the web panel builds it."""
    doc = dict(
        schema='sipi.ir-drop/1',
        plane=dict(outline=rect(0, 0, .06, .04), holes=[rect(.025, .01, .032, .032)],
                   thickness_m=35e-6, conductivity_s_per_m=5.8e7),
        terminals=[dict(name='vrm', role='source', contact=disc(.006, .006, .002), voltage_v=1.),
                   dict(name='cpu', role='sink', contact=disc(.048, .026, .003), current_a=10.),
                   dict(name='mem', role='sink', contact=disc(.05, .008, .0015), current_a=3.)],
        mesh=dict(edge_size_m=None, far_size_m=None, grade=.2, min_angle_deg=28.),
        output=dict(field=True))
    doc.update(changes)
    return doc


def test_documents_are_the_engine_canonical_text_without_any_solve():
    built = execute(dict(action='irdrop-document', document=document()))
    assert built['document_text'] == IRDropDocument.from_dict(document()).dumps()
    assert built['controls'] == dict(max_input_bytes=262144, max_evaluations=128, diagnostics=[])
    opened = execute(dict(action='irdrop-open', text=built['document_text']))
    assert opened['kind'] == 'document' and opened['document_text'] == built['document_text']
    assert opened['document'] == built['document']


@pytest.mark.parametrize('request_', [dict(action='irdrop-delete', text='{}'),
                                      dict(action='irdrop-run', text='{"schema": "sipi.pdn/1"}'),
                                      dict(action='irdrop-open', text='{"schema": "sipi.tdr/1"}'),
                                      dict(action='irdrop-document', document=document(), extra=1)])
def test_wrong_requests_are_refused(request_):
    with pytest.raises(ValueError):
        execute(request_)


def test_a_run_is_the_cli_receipt_and_reopens_checked(tmp_path):
    built = execute(dict(action='irdrop-document', document=document()))
    # The browser Worker and the desktop application call execute_interactive.
    reply = execute_interactive(dict(action='irdrop-run', text=built['document_text']), lambda event: None,
                                max_points=300000)
    execution = reply['receipt']['execution']
    assert execution['status'] == 'complete'
    result = execution['result']
    assert result['model'] == 'power-plane-ir-drop' and [s['name'] for s in result['sinks']] == ['cpu', 'mem']
    assert len(result['field']['potential_v']) == result['mesh']['nodes'] == len(result['field']['nodes'])
    assert len(result['field']['triangles']) == result['mesh']['triangles'] == len(result['field']['current_density_a_per_m2'])
    source, out = tmp_path / 'irdrop.json', tmp_path / 'r.json'
    source.write_text(built['document_text'], encoding='utf-8')
    assert cli.main(['run', str(source), '--output', str(out)]) == 0
    assert out.read_text(encoding='utf-8') == reply['receipt_text']     # same platform: byte for byte
    opened = execute(dict(action='irdrop-open', text=reply['receipt_text']))
    assert opened['kind'] == 'receipt' and opened['consistent'] and opened['result'] == result
    # Save the reopened document and run it again: the same receipt.
    again = execute(dict(action='irdrop-run', text=execute(dict(action='irdrop-document', document=opened['document']))['document_text']))
    assert again['receipt_text'] == reply['receipt_text']
    edited = json.loads(reply['receipt_text']); edited['request']['input']['plane']['thickness_m'] = 70e-6
    assert execute(dict(action='irdrop-open', text=json.dumps(edited)))['consistent'] is False
