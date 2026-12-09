# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""``sipi project``: edits, plans and runs of bundles, their JSON output and exit codes."""
from datetime import datetime, timezone
import json
import os

import pytest
from sipi import LumpedNetworkDocument
from sipi.cli import main
from sipi.execution_request import SavedExecutionRequest
from sipi.execution_record import SavedExecutionRecord
from sipi.project import SavedProject
from sipi.project_bundle import read_bundle
from sipi.project_io import save_project
import sipi.project_cli as project_cli

# Synthetic declaration for the tests; no claim about an actual build.
ITEMS = [dict(component='sipi', version='example-only', kind='wheel', sha256='1'*64)]


def _load(far=50):
    return json.dumps({'schema': 'sipi.circuit/4', 'network': {'$ref': {'node': 'channel', 'mode': 'result'}},
                       'excitation': {'kind': 'sources', 'voltages': {'near': 1}}, 'terminations': {'far': far}})


@pytest.fixture
def files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'channel.json').write_text(
        LumpedNetworkDocument([0, 1e9], resistance=10, inductance=2e-9).dumps(), encoding='utf-8')
    (tmp_path / 'load.json').write_text(_load(), encoding='utf-8')
    (tmp_path / 'load75.json').write_text(_load(75), encoding='utf-8')
    (tmp_path / 'art.json').write_text(json.dumps(ITEMS), encoding='utf-8')
    return tmp_path


def sipi(capsys, *argv):
    """(exit code, parsed stdout JSON or text, stderr)."""
    code = main(list(argv))
    out, err = capsys.readouterr()
    try:
        out = json.loads(out)
    except ValueError:
        pass
    return code, out, err


@pytest.fixture
def board(files, capsys):
    assert sipi(capsys, 'project', 'init', 'board', 'channel.json', '--project-id', 'demo:board',
                '--title', '보드', '--node', 'channel')[0] == 0
    assert sipi(capsys, 'project', 'node', 'add', 'board', 'load', 'load.json')[0] == 0
    return files / 'board'


def test_plan_run_reuse_and_status(board, capsys):
    code, out, _ = sipi(capsys, 'project', 'plan', 'board', 'load', '--artifacts', 'art.json', '--json')
    assert (code, out) == (0, dict(design='baseline', plan=['channel', 'load']))
    code, out, _ = sipi(capsys, 'project', 'run', 'board', 'load', '--artifacts', 'art.json', '--json', '--select')
    assert code == 0 and [r['node'] for r in out['runs']] == ['channel', 'load']
    assert all(r['status'] == 'complete' and r['saved'] for r in out['runs'])
    first = {r['node']: r['run_id'] for r in out['runs']}
    project = read_bundle(board).project
    assert project.current_record('baseline', 'load').run_id == first['load']
    # The stored record is the request the project prepares: running it again gives the same receipt.
    record = project.current_record('baseline', 'channel')
    assert record.prepare().run() == record.receipt

    assert sipi(capsys, 'project', 'design', 'add', 'board', 'b', '--label', '75 ohm')[0] == 0
    assert sipi(capsys, 'project', 'design', 'override', 'board', 'b', 'load', 'load75.json')[0] == 0
    code, out, _ = sipi(capsys, 'project', 'status', 'board', '--design', 'b', '--artifacts', 'art.json', '--json')
    states = {row['node']: (row['state'], row['run_id'], row['overridden']) for row in out['nodes']}
    assert code == 0 and states == {'channel': ('current', first['channel'], False), 'load': ('stale', None, True)}
    code, out, _ = sipi(capsys, 'project', 'run', 'board', 'load', '--design', 'b', '--artifacts', 'art.json', '--json')
    assert code == 0 and out['planned'] == ['load']  # the upstream result of the other design is reused
    code, out, _ = sipi(capsys, 'project', 'plan', 'board', 'load', '--design', 'b', '--artifacts', 'art.json')
    assert (code, out.strip()) == (0, 'nothing to run: every target is current')
    # Another engine declaration makes every result stale.
    other = [dict(ITEMS[0], version='other')]
    (board.parent / 'other.json').write_text(json.dumps(dict(schema='sipi.artifact-declaration/1',
                                                             verification='host-declared', items=other)))
    code, out, _ = sipi(capsys, 'project', 'status', 'board', '--artifacts', 'other.json', '--json')
    reasons = {row['node']: (row['state'], row['reason']) for row in out['nodes']}
    assert reasons == {'channel': ('stale', 'engine-changed'), 'load': ('stale', 'upstream-not-current')}


def test_text_output_and_show(board, capsys):
    code, out, _ = sipi(capsys, 'project', 'status', 'board', '--artifacts', 'art.json')
    assert code == 0 and out.splitlines()[1].split() == ['node', 'state', 'reason', 'run_id']
    code, out, _ = sipi(capsys, 'project', 'show', 'board', '--json')
    assert code == 0 and out['title'] == '보드' and [n['node'] for n in out['nodes']] == ['channel', 'load']
    code, out, _ = sipi(capsys, 'project', 'show', 'board', '--node', 'load')
    assert code == 0 and out == json.loads(_load())  # the original text, printed as written
    sipi(capsys, 'project', 'run', 'board', 'channel', '--artifacts', 'art.json')
    run = read_bundle(board).project.design('baseline')['records'][0]['record']['run_id']
    code, out, _ = sipi(capsys, 'project', 'show', 'board', '--run', run, '--json')
    assert code == 0 and (out['design'], out['node']) == ('baseline', 'channel')
    assert out['record']['run_id'] == run


def test_edits_select_and_gc(board, capsys):
    sipi(capsys, 'project', 'run', 'board', 'load', '--artifacts', 'art.json')
    project = read_bundle(board).project
    run = project.design('baseline')['records'][1]['record']['run_id']
    assert sipi(capsys, 'project', 'select', 'board', 'baseline', 'load', run)[0] == 0
    assert read_bundle(board).project.current_record('baseline', 'load').run_id == run
    assert sipi(capsys, 'project', 'select', 'board', 'baseline', 'load', '--clear')[0] == 0
    assert read_bundle(board).project.current_record('baseline', 'load') is None
    assert sipi(capsys, 'project', 'select', 'board', 'baseline', 'load')[0] == 2
    assert sipi(capsys, 'project', 'node', 'set', 'board', 'load', 'load75.json', '--label', 'Load')[0] == 0
    assert read_bundle(board).project.node('load')['label'] == 'Load'
    assert sipi(capsys, 'project', 'design', 'add', 'board', 'c', '--copy-from', 'baseline')[0] == 0
    assert sipi(capsys, 'project', 'design', 'override', 'board', 'c', 'load', 'load.json')[0] == 0
    assert sipi(capsys, 'project', 'design', 'clear', 'board', 'c', 'load')[0] == 0
    assert sipi(capsys, 'project', 'design', 'rm', 'board', 'c')[0] == 0
    assert sipi(capsys, 'project', 'node', 'rm', 'board', 'load')[0] == 0
    assert read_bundle(board).project.node_ids == ('channel',)
    code, out, _ = sipi(capsys, 'project', 'gc', 'board', '--json')
    assert code == 0 and out == dict(removed=[])


def test_refusals_are_input_errors_and_save_nothing(board, capsys):
    before = (board / 'project.json').read_bytes()
    for argv in (['project', 'node', 'add', 'board', 'load', 'load.json'],      # duplicate node
                 ['project', 'node', 'rm', 'board', 'channel'],                  # still referenced
                 ['project', 'design', 'rm', 'board', 'baseline'],               # the last design
                 ['project', 'design', 'clear', 'board', 'baseline', 'load'],    # no override
                 ['project', 'status', 'board', '--design', 'nope', '--artifacts', 'art.json'],
                 ['project', 'node', 'add', 'board', 'x', 'missing.json'],
                 ['project', 'status', 'missing', '--artifacts', 'art.json'],
                 ['project', 'status', 'board', '--artifacts', 'missing.json']):
        code, _, err = sipi(capsys, *argv)
        assert code == 2 and err.startswith('sipi: project: '), argv
    assert (board / 'project.json').read_bytes() == before
    assert sipi(capsys, 'project', 'init', 'board', 'channel.json', '--project-id', 'p', '--title', 't')[0] == 2


def test_lock_and_concurrent_change_exit_4(board, capsys, monkeypatch):
    (board / '.sipi-project-bundle.lock').write_bytes(b'')
    code, _, err = sipi(capsys, 'project', 'design', 'add', 'board', 'b')
    assert code == 4 and 'lock' in err
    (board / '.sipi-project-bundle.lock').unlink()
    # Another writer saves between this command's read and its save.
    real = project_cli._Bundle.save

    def racing(self, project):
        other = read_bundle(board)
        from sipi.project_bundle import save_bundle
        save_bundle(board, other.project.add_design('other', 'other'), expected_sha256=other.index_sha256)
        return real(self, project)
    monkeypatch.setattr(project_cli._Bundle, 'save', racing)
    code, _, err = sipi(capsys, 'project', 'design', 'add', 'board', 'b')
    assert code == 4 and 'nothing was saved' in err
    assert read_bundle(board).project.design_ids == ('baseline', 'other')


def test_save_error_exit_3(board, capsys, monkeypatch):
    from sipi.project_io import ProjectSaveError

    def fail(*args, **kwargs):
        raise ProjectSaveError(published=False, file_sha256='0'*64)
    monkeypatch.setattr('sipi.project_bundle.save_bundle', fail)
    code, _, err = sipi(capsys, 'project', 'design', 'add', 'board', 'b')
    assert code == 3 and 'save failed' in err


def test_failed_and_raising_calculations_exit_1(board, capsys, monkeypatch):
    real = SavedExecutionRequest.run

    def incomplete(self):
        receipt = real(self)
        receipt['execution'] = dict(receipt['execution'], status='failed', result=None,
                                    error=dict(type='ValueError', message='synthetic failure'))
        return receipt
    monkeypatch.setattr(SavedExecutionRequest, 'run', incomplete)
    code, out, _ = sipi(capsys, 'project', 'run', 'board', 'load', '--artifacts', 'art.json', '--json', '--select')
    # Nothing downstream runs. The failed record is kept as history, not selected and not current.
    assert code == 1 and [(r['node'], r['status'], r['error'], r['saved']) for r in out['runs']] == [
        ('channel', 'failed', 'synthetic failure', True)]
    project = read_bundle(board).project
    assert len(project.design('baseline')['records']) == 1 and project.design('baseline')['selected'] == {}
    code, out, _ = sipi(capsys, 'project', 'status', 'board', '--artifacts', 'art.json', '--json')
    assert out['nodes'][0]['state'] == 'stale' and out['nodes'][0]['reason'] == 'run-not-complete'

    def boom(self):
        raise RuntimeError('solver exploded')
    monkeypatch.setattr(SavedExecutionRequest, 'run', boom)
    code, out, err = sipi(capsys, 'project', 'run', 'board', 'load', '--artifacts', 'art.json', '--json')
    assert code == 1, err
    assert out['runs'] == [dict(node='channel', run_id=None, status='exception',
                                              error='solver exploded', saved=False)]
    assert len(read_bundle(board).project.design('baseline')['records']) == 1
    # A retry runs the node again, and its consumer on the new result.
    monkeypatch.setattr(SavedExecutionRequest, 'run', real)
    code, out, _ = sipi(capsys, 'project', 'run', 'board', 'load', '--artifacts', 'art.json', '--json')
    assert code == 0 and [r['node'] for r in out['runs']] == ['channel', 'load']
    assert len(read_bundle(board).project.design('baseline')['records']) == 3


def test_upgrade_version_1_file(files, capsys):
    request = SavedExecutionRequest((files / 'channel.json').read_text())
    project = SavedProject(request, project_id='demo:old', design_id='a', title='old', label='A')
    project = project.attach_record('a', SavedExecutionRecord(request, request.run(), run_id='old:1',
                                                              artifacts=ITEMS), select=True)
    save_project(files / 'old.json', project)
    before = (files / 'old.json').read_bytes()
    code, _, _ = sipi(capsys, 'project', 'upgrade', 'old.json', 'new', '--node-id', 'channel')
    assert code == 0 and (files / 'old.json').read_bytes() == before
    upgraded = read_bundle(files / 'new').project
    assert upgraded.current_record('a', 'channel').run_id == 'old:1'
    assert sipi(capsys, 'project', 'upgrade', 'old.json', 'new')[0] == 2  # never overwritten
    code, out, _ = sipi(capsys, 'project', 'status', 'new', '--artifacts', 'art.json', '--json')
    assert out['nodes'][0]['state'] == 'current'


def test_installed_artifacts_declare_record_files(monkeypatch):
    from importlib import metadata

    class Dist:
        def __init__(self, name):
            self.version = '0.0.2'
            self._record = f'{name}/__init__.py,sha256=abc,10\n'

        def read_text(self, name):
            return self._record if name == 'RECORD' else None
    monkeypatch.setattr(metadata, 'distribution', Dist)
    items = project_cli.installed_artifacts()
    assert [(i['component'], i['kind'], i['version']) for i in items] == [
        ('sipi', 'runtime', '0.0.2'), ('galerkin', 'runtime', '0.0.2'), ('meshine', 'runtime', '0.0.2')]
    import hashlib
    assert items[0]['sha256'] == hashlib.sha256(b'sipi/__init__.py,sha256=abc,10\n').hexdigest()

    def missing(name):
        raise metadata.PackageNotFoundError(name)
    monkeypatch.setattr(metadata, 'distribution', missing)
    with pytest.raises(ValueError, match='pass --artifacts FILE'):
        project_cli.installed_artifacts()


def test_run_id_rule():
    now = datetime(2026, 12, 8, 1, 2, 3, tzinfo=timezone.utc)
    assert project_cli.run_id('b', 'load', now, 'abcd0123') == 'b:load:20261208T010203Z-abcd0123'
    long = project_cli.run_id('d'*100, 'n'*100, now)
    assert len(long) == 33 and long.startswith('20261208T010203Z-')
    assert project_cli.run_id('b', 'load') != project_cli.run_id('b', 'load')


def test_importing_the_cli_parser_stays_light():
    import subprocess
    import sys
    code = ('import sys, sipi.cli as c; c._parser(); '
            'print(int(any(m in sys.modules for m in ("sipi.project_bundle", "sipi.graph_project"))))')
    out = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, env=os.environ, check=True)
    assert out.stdout.strip() == '0'
