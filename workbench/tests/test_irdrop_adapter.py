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


def stack_document():
    """Two layers joined by two vias, the cpu returning through a ground layer (sipi.ir-drop/2)."""
    layer = lambda name, z: dict(name=name, outline=rect(0, 0, .06, .04), holes=[], thickness_m=35e-6,  # noqa: E731
                                 conductivity_s_per_m=5.8e7, z_m=z)
    return dict(schema='sipi.ir-drop/2', layers=[layer('top', 0.0), layer('inner', 2e-4), layer('gnd', 4e-4)],
                sources=[dict(name='vrm', layer='top', contact=disc(.006, .006, .002), voltage_v=1.),
                         dict(name='vrm_gnd', layer='gnd', contact=disc(.006, .012, .002), voltage_v=0.)],
                loads=[dict(name='cpu', current_a=10., supply=dict(layer='inner', contact=disc(.048, .026, .003)),
                            **{'return': dict(layer='gnd', contact=disc(.048, .026, .003))})],
                vias=[dict(name=f'v{k}', contact=disc(x, .02, 2e-4), layers=['top', 'inner'],
                           barrel=dict(drill_m=3e-4, plating_m=25e-6, conductivity_s_per_m=5.8e7), resistances_ohms=None)
                      for k, x in enumerate((.040, .044))],
                mesh=dict(edge_size_m=None, far_size_m=None, grade=.2, min_angle_deg=28.), output=dict(field=True))


def test_a_stack_document_runs_through_the_same_actions(tmp_path):
    from sipi.ir_drop_document import IRDropStackDocument
    built = execute(dict(action='irdrop-document', document=stack_document()))
    assert built['document_text'] == IRDropStackDocument.from_dict(stack_document()).dumps()
    reply = execute_interactive(dict(action='irdrop-run', text=built['document_text']), lambda event: None, max_points=300000)
    result = reply['receipt']['execution']['result']
    assert result['model'] == 'plane-stack-ir-drop' and [f['name'] for f in result['field']] == ['top', 'inner', 'gnd']
    assert abs(sum(v['current_a'] for v in result['vias']) - 10.0) <= 1e-9
    source, out = tmp_path / 'stack.json', tmp_path / 'r.json'
    source.write_text(built['document_text'], encoding='utf-8')
    assert cli.main(['run', str(source), '--output', str(out)]) == 0
    assert out.read_text(encoding='utf-8') == reply['receipt_text']
    opened = execute(dict(action='irdrop-open', text=reply['receipt_text']))
    assert opened['kind'] == 'receipt' and opened['consistent'] and opened['document']['schema'] == 'sipi.ir-drop/2'
    assert execute(dict(action='irdrop-open', text=built['document_text']))['kind'] == 'document'
    # A sipi.ir-drop/1 text still opens as before.
    assert execute(dict(action='irdrop-open', text=IRDropDocument.from_dict(document()).dumps()))['document']['schema'] == 'sipi.ir-drop/1'
