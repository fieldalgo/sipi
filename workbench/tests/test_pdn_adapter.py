"""Power delivery (sipi.pdn/1) through the workbench adapter.

The adapter adds no numerics: a document is the engine's canonical text, a run is the
`sipi run` receipt of the same document (on the same platform, byte for byte), and
reopening checks a receipt against its own input without running it. The run uses the
"cavity" method (closed-form modes, no mesh), well under a second.
"""
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import execute  # noqa: E402
from sipi import cli  # noqa: E402
from sipi.pdn import PdnDocument  # noqa: E402


def square(x, y, w):
    return dict(polygon=[[x - w/2, y - w/2], [x + w/2, y - w/2], [x + w/2, y + w/2], [x - w/2, y + w/2]])


def document(**changes):
    doc = dict(
        schema='sipi.pdn/1',
        plane_pair=dict(outline=dict(polygon=[[0, 0], [.1, 0], [.1, .08], [0, .08]]), holes=[], separation_m=1e-4,
                        dielectric={'schema': 'sipi.dielectric/1', 'kind': 'wideband',
                                    'parameters': {'eps_ref': 4.2, 'tan_delta_ref': .02, 'reference_hz': 1e9, 'low_hz': 1e3, 'high_hz': 1e12}},
                        conductor=dict(conductivity_s_per_m=5.8e7, thickness_m=35e-6, surface_impedance='finite')),
        ports=[dict(name='ic', shape=square(.02, .02, 2e-3), role='load', model=None),
               dict(name='c1', shape=square(.026, .02, 2e-3), role='decap',
                    model=dict(capacitance_f=1e-6, esr_ohms=.01, esl_h=.5e-9, mounting_inductance_h=.3e-9)),
               dict(name='vrm', shape=square(.09, .07, 2e-3), role='vrm', model=dict(resistance_ohms=2e-3, inductance_h=20e-9))],
        frequency_hz=[1e4 * 10 ** (5 * k / 59) for k in range(60)],
        target=dict(kind='ripple', voltage_v=1., ripple=.05, current_step_a=2., frequency_hz=[1e4, 1e8]),
        solver=dict(method='cavity', mode_ratio=3., cells_per_wavelength=20., cavity_lobes=8.,
                    mesh=dict(edge_size_m=None, far_size_m=None, grade=.15)),
        refinement=dict(max_added_frequencies=200, tolerance=.01, seed_resonances=True, minima=True),
        budgets=dict(max_nodes=30000, max_modes=400, max_ports=100, max_frequencies=5000), reference_ohms=50.,
        output=dict(plane_network=False, violation_details=True))
    doc.update(changes)
    return doc


def test_documents_are_the_engine_canonical_text_without_any_solve():
    built = execute(dict(action='pdn-document', document=document()))
    assert built['document_text'] == PdnDocument.from_dict(document()).dumps()
    assert built['controls'] == dict(max_input_bytes=262144, max_evaluations=128, diagnostics=[])
    opened = execute(dict(action='pdn-open', text=built['document_text']))
    assert opened['kind'] == 'document' and opened['document_text'] == built['document_text']
    # A document without the optional fields keeps its bytes (they stay absent).
    plain = document(); del plain['output']; plain['refinement'] = dict(max_added_frequencies=200, tolerance=.01)
    text = execute(dict(action='pdn-document', document=plain))['document_text']
    assert 'output' not in json.loads(text) and 'seed_resonances' not in json.loads(text)['refinement']


def test_the_direct_method_gets_one_evaluation_per_frequency():
    doc = document(solver=dict(method='direct', mode_ratio=3., cells_per_wavelength=20., cavity_lobes=8.,
                               mesh=dict(edge_size_m=None, far_size_m=None, grade=.15)),
                   refinement=dict(max_added_frequencies=200, tolerance=.01, minima=True))
    built = execute(dict(action='pdn-document', document=doc))
    # 60 given + the 100 MHz band end + 200 added: within the CLI's 10,000 evaluation limit.
    assert built['controls']['max_evaluations'] == 261
    assert type(built['controls']['max_evaluations']) is int


@pytest.mark.parametrize('request_', [dict(action='pdn-delete', text='{}'), dict(action='pdn-run', text='{"schema": "sipi.tdr/1"}'),
                                      dict(action='pdn-document', document=document(), extra=1)])
def test_wrong_requests_are_refused(request_):
    with pytest.raises(ValueError):
        execute(request_)


def test_a_run_is_the_cli_receipt_and_reopens_checked(tmp_path):
    built = execute(dict(action='pdn-document', document=document()))
    reply = execute(dict(action='pdn-run', text=built['document_text']))
    execution = reply['receipt']['execution']
    assert execution['status'] == 'complete'
    result = execution['result']
    assert result['model'] == 'plane-pair-pdn' and result['method'] == 'cavity' and 'plane_network' not in result
    assert result['load_ports'] == ['ic'] and result['target']['coverage'] == 'frequency-samples-only'
    assert abs(result['target']['impedance_ohms'] - .025) < 1e-15
    assert result['target']['notes'] and all('dips' in d for c in result['target']['checks'] for d in c.get('violation_details', []))
    source, out = tmp_path / 'pdn.json', tmp_path / 'r.json'
    source.write_text(built['document_text'], encoding='utf-8')
    assert cli.main(['run', str(source), '--output', str(out)]) == 0
    assert out.read_text(encoding='utf-8') == reply['receipt_text']     # same platform: byte for byte
    opened = execute(dict(action='pdn-open', text=reply['receipt_text']))
    assert opened['kind'] == 'receipt' and opened['consistent'] and opened['result'] == result
    edited = json.loads(reply['receipt_text']); edited['request']['input']['reference_ohms'] = 25.
    assert execute(dict(action='pdn-open', text=json.dumps(edited)))['consistent'] is False


def open_planes(**changes):
    """The bare plane pair: every port open, no target, the plane network in the result."""
    doc = document(**changes)
    doc['ports'] = [dict(p, role='open', model=None) for p in doc['ports']]
    doc['target'] = None
    doc['refinement'] = dict(max_added_frequencies=200, tolerance=.01, seed_resonances=True)   # minima needs a target
    doc['output'] = dict(plane_network=True, violation_details=False)
    return doc


def test_the_bare_planes_come_with_their_touchstone_text_and_z(tmp_path):
    import numpy as np
    from sipi.touchstone import loads_touchstone
    built = execute(dict(action='pdn-document', document=open_planes()))
    reply = execute(dict(action='pdn-run', text=built['document_text']))
    plane = reply['plane']
    # P1: the same document run by the engine itself, on the same platform.
    direct = PdnDocument.loads(built['document_text']).analyze()
    assert plane['touchstone'] == direct.plane.touchstone(direct.reference_ohms)
    assert plane['extension'] == 's3p' and plane['port_names'] == ['ic', 'c1', 'vrm']
    z = np.asarray(plane['z_ohms']['real']) + 1j * np.asarray(plane['z_ohms']['imag'])
    assert np.allclose(z, direct.plane.z, rtol=1e-9, atol=1e-12)
    assert np.array_equal(plane['frequency_hz'], direct.plane.frequency)
    read = loads_touchstone(plane['touchstone'], ports=3, port_names=plane['port_names'])
    assert np.allclose(read.s, direct.network().s, rtol=1e-9, atol=1e-12)
    # The receipt is the CLI's, unchanged by the added files.
    source, out = tmp_path / 'planes.json', tmp_path / 'r.json'
    source.write_text(built['document_text'], encoding='utf-8')
    assert cli.main(['run', str(source), '--output', str(out)]) == 0
    assert out.read_text(encoding='utf-8') == reply['receipt_text']
    # P4: a reopened receipt gives the same files; a reopened document keeps its bytes.
    opened = execute(dict(action='pdn-open', text=reply['receipt_text']))
    assert opened['kind'] == 'receipt' and opened['consistent'] and opened['plane'] == plane
    again = execute(dict(action='pdn-open', text=built['document_text']))
    assert again['document_text'] == built['document_text'] and 'plane' not in again


def test_without_the_plane_network_there_are_no_plane_files():
    built = execute(dict(action='pdn-document', document=document()))
    assert 'plane' not in execute(dict(action='pdn-run', text=built['document_text']))


def test_plane_diagnostics_report_the_mesh_and_modes_of_the_run():
    # Diagnostic only (plane-pair-browser.mjs compares two platforms with it).
    doc = open_planes(solver=dict(method='modal', mode_ratio=3., cells_per_wavelength=20., cavity_lobes=8.,
                                  mesh=dict(edge_size_m=None, far_size_m=None, grade=.15)))
    text = execute(dict(action='pdn-document', document=doc))['document_text']
    first = execute(dict(action='pdn-plane-diagnostics', text=text))
    again = execute(dict(action='pdn-plane-diagnostics', text=text))
    mesh, modes = first['mesh'], first['modes']
    assert mesh['nodes'] > 0 and mesh['triangles'] > 0 and len(mesh['nodes_sha256']) == 64
    assert first['mesh'] == again['mesh'] and first['modes'] == again['modes']     # same platform: identical
    assert 0 < len(modes['eigenvalues']) <= 14 and modes['eigenvalues'] == sorted(modes['eigenvalues'])
    assert len(modes['frequency_hz']) == len(modes['wavenumbers'])
    with pytest.raises(ValueError):
        execute(dict(action='pdn-plane-diagnostics', text=text, extra=1))
