"""Files the web app saves open unchanged in the `sipi` command line, and back.

No field solve: these run wherever SIPI imports (about 2 s). The adapter builds
each file exactly as the browser asks it to; `sipi validate` must return the same
canonical bytes, and the web adapter must reopen the CLI output unchanged.
`test_roundtrip_run.py` covers `sipi run` results (field solves).
"""
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import execute  # noqa: E402
from sipi import cli  # noqa: E402
from sipi.project import SavedProject  # noqa: E402

PAIR = dict(width=.3e-3, gap=.2e-3, substrate_height=.2e-3, thickness=.035e-3, eps_r=4.0, box_width=8e-3, air_height=2e-3)
TWO_PORT = '# GHz S RI R 50\n1 0.1 0 0.9 0 0.9 0 0.1 0\n2 0.2 0.1 0.8 -0.1 0.8 -0.1 0.2 0.1\n'


def validate(tmp_path, name, text):
    """Run `sipi validate FILE --output OUT` and return the canonical output text."""
    source, out = tmp_path / f'{name}.json', tmp_path / f'{name}.canonical.json'
    source.write_text(text, encoding='utf-8')
    assert cli.main(['validate', str(source), '--output', str(out)]) == 0
    canonical = out.read_text(encoding='utf-8')
    again = tmp_path / f'{name}.again.json'
    assert cli.main(['validate', str(out), '--output', str(again)]) == 0
    assert again.read_text(encoding='utf-8') == canonical, 'validate is idempotent'
    return canonical


def web_files():
    """(name, text, reopen action) as the browser saves them."""
    files = []
    for schema in ('sipi.template-section/1', 'sipi.template-section/2'):
        # Guided pair form: template-document; version 1 without a schema field.
        request = dict(action='template-document', template='coupled_microstrip', parameters=PAIR)
        if schema.endswith('/2'):
            request['schema'] = schema
        files.append((f'pair-{schema[-1]}', execute(request)['document_text'], 'template-open'))
    # Catalog view: any registered template, version 2 by default, automatic boxes resolved.
    for template, parameters in [('coupled_microstrip', {k: v for k, v in PAIR.items() if k not in ('box_width', 'air_height')}),
                                 ('stripline', dict(width=.3e-3, plane_spacing=1e-3, eps_r=4.0))]:
        files.append((f'catalog-{template}', execute(dict(action='catalog-document', template=template, parameters=parameters))['document_text'], 'catalog-open'))
    # Width search saved for a computer (phone hand-off) and a tolerance study.
    files.append(('search', execute(dict(action='design-document', template='coupled_microstrip', parameters=PAIR,
                                         design=dict(target=100, bounds=[.1e-3, .6e-3], tolerance=.1)))['document_text'], 'design-open'))
    files.append(('study', execute(dict(action='study-document', template='coupled_microstrip', parameters=PAIR,
                                        study=dict(mode='corners', variables=[dict(parameter='gap', lower=.18e-3, upper=.22e-3)], points=2, seed=0)))['document_text'], 'study-open'))
    # Channel module: a transmission-line/8 model of the design and a cascade with a Touchstone file.
    section = execute(dict(action='catalog-document', template='coupled_microstrip', parameters=PAIR))['document']
    line = dict(schema='sipi.transmission-line/8', cross_section=section, frequency_hz=[1e9, 2e9], materials={}, length_m=.1, reference_ohms=50,
                conductor=dict(kind='surface', conductivity=5.8e7, ground_thickness=3.5e-5, relative_permeability=1, roughness=dict(kind='smooth')))
    files.append(('line', json.dumps(line), None))
    touchstone = dict(kind='touchstone', text=TWO_PORT, ports=2, port_names=['in', 'out'])
    cascade = dict(schema='sipi.network-assembly/2', network=touchstone,
                   connections=[dict(network=dict(touchstone, port_names=['a', 'b']), ports=[['out', 'a']], port_names=['in', 'b'])])
    files.append(('cascade', json.dumps(cascade), None))
    return files


@pytest.mark.parametrize('name,text,reopen', web_files(), ids=lambda v: v if isinstance(v, str) and len(v) < 40 else '')
def test_web_files_are_canonical_for_the_cli_and_reopen_unchanged(tmp_path, name, text, reopen):
    canonical = validate(tmp_path, name, text)
    if reopen in ('template-open', 'catalog-open', 'design-open', 'study-open'):
        # The adapter already saves canonical text: identical bytes to the CLI output.
        assert canonical == text + '\n'
        opened = execute(dict(action=reopen, text=canonical))
        assert opened['document_text'] == text, 'the web reopens the CLI output unchanged'
    else:
        # Hand-built documents (line, cascade) are accepted and canonicalised by the CLI.
        assert json.loads(canonical) == json.loads(execute(dict(action='saved-normalize', text=text))['document_text'])


def test_a_web_project_keeps_every_design_valid_for_the_cli(tmp_path):
    first = execute(dict(action='template-document', template='coupled_microstrip', parameters=PAIR, schema='sipi.template-section/2'))
    project = execute(dict(action='project-create', text=first['document_text'], project_id='p', design_id='a', title='Board', label='A'))['project_text']
    project = execute(dict(action='project-duplicate', project_text=project, source_id='a', design_id='b', label='B'))['project_text']
    other = execute(dict(action='catalog-document', template='stripline', parameters=dict(width=.3e-3, plane_spacing=1e-3, eps_r=4.0)))
    project = execute(dict(action='project-update', project_text=project, design_id='b', text=other['document_text']))['project_text']
    assert SavedProject.loads(project).dumps() == project
    assert execute(dict(action='project-open', project_text=project))['project_text'] == project
    for design in json.loads(project)['designs']:
        assert validate(tmp_path, design['design_id'], design['source_text']) == design['source_text'] + '\n'


def test_a_cli_receipt_opens_in_the_web_and_matches_the_network_view(tmp_path):
    # A Touchstone-only cascade needs no field solve, so `sipi run` runs here too.
    text = next(t for n, t, _ in web_files() if n == 'cascade')
    source, out = tmp_path / 'cascade.json', tmp_path / 'receipt.json'
    source.write_text(text, encoding='utf-8')
    assert cli.main(['run', str(source), '--output', str(out)]) == 0
    receipt_text = out.read_text(encoding='utf-8')
    opened = execute(dict(action='receipt-open', text=receipt_text))
    assert opened['consistent'] is True and opened['status'] == 'complete'
    assert opened['input_schema'] == 'sipi.network-assembly/2'
    network = json.loads(receipt_text)['execution']['result']['network']
    view = execute(dict(action='network-view', source={'network': network}))['network']
    assert view['port_names'] == ['in', 'b'] and view['real'] == network['s']['real'] and view['imag'] == network['s']['imag']
    # Editing the receipt is reported, not trusted.
    edited = json.loads(receipt_text); edited['request']['controls']['max_evaluations'] = 64
    assert execute(dict(action='receipt-open', text=json.dumps(edited)))['consistent'] is False


def test_receipts_do_not_name_their_engine(tmp_path):
    # A receipt identifies its request, not the engine build that ran it, so the
    # web shows the current engine beside an opened receipt instead of comparing.
    text = next(t for n, t, _ in web_files() if n == 'cascade')
    source, out = tmp_path / 'c.json', tmp_path / 'r.json'
    source.write_text(text, encoding='utf-8')
    assert cli.main(['run', str(source), '--output', str(out)]) == 0
    receipt = json.loads(out.read_text(encoding='utf-8'))
    assert set(receipt) == {'schema', 'request', 'execution'}
    assert 'engine' not in json.dumps(receipt['request']) and 'sipi_version' not in json.dumps(receipt)
    assert 'engine' in execute(dict(action='receipt-open', text=json.dumps(receipt)))
