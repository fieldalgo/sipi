# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""The table refresh: complete runs only, safe unpacking, and the same tables from the same run."""
import base64
import importlib.util
import io
import json
from pathlib import Path
import sys
import zipfile
import pytest

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
spec = importlib.util.spec_from_file_location('refresh_durations', TOOLS / 'refresh_durations.py')
refresh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(refresh)
shard = refresh.shard
INFO = dict(repository='fieldalgo/sipi', run=123, event='workflow_dispatch', branch='main',
            commit='0123456789abcdef0123456789abcdef01234567', date='2026-12-20',
            engine_pin='fedcba9876543210fedcba9876543210fedcba98')


def junit(cases):
    body = ''.join(f'<testcase classname="{c}" name="{n}" time="{t}"/>' for c, n, t in cases)
    return f'<testsuites><testsuite name="pytest">{body}</testsuite></testsuites>'


def saved_run(tmp_path, count=2, times=None, collected=None, errors=0):
    """A downloaded run of two partitions per platform and suite over two small test modules."""
    root = tmp_path / 'checkout'
    (root / 'tests').mkdir(parents=True)
    for name in ('test_a', 'test_b'):
        (root / 'tests' / f'{name}.py').write_text('def test_x():\n    pass\n', encoding='utf-8')
    run = tmp_path / 'run'
    run.mkdir()
    (run / 'run.json').write_text(json.dumps(INFO), encoding='utf-8')
    nodeids = collected or ['tests/test_a.py::test_x', 'tests/test_b.py::test_x[1]', 'tests/test_b.py::test_x[2]']
    for table, os_name in refresh.PLATFORMS.items():
        scale = dict(linux=1, darwin=2, win32=3)[table]
        for suite in refresh.SUITES:
            for i in range(count):
                part = run / f'validation-{os_name}-{suite}-{i}'
                part.mkdir()
                cases = [('tests.test_a', 'test_x', scale * (1.0 if suite == 'source' else 3.0))] if i == 0 else [
                    ('tests.test_b', 'test_x[1]', scale * 2.0), ('tests.test_b', 'test_x[2]', scale * 4.0)]
                (part / f'{suite}.xml').write_text(junit(times(cases) if times else cases), encoding='utf-8')
                (part / f'{suite}-shard.json').write_text(json.dumps(dict(
                    count=count, index=i, all_nodeids=nodeids, collection_errors=errors, exit_status=0)),
                    encoding='utf-8')
    out = tmp_path / 'shards'
    out.mkdir()
    for table in refresh.PLATFORMS:
        (out / f'durations-{table}.json').write_text(json.dumps(dict(
            source='old', command='python tools/pytest_shard.py --table old', split=['tests/test_b.py'],
            seconds={'tests/test_a.py': 9.0})), encoding='utf-8')
    return root, run, out


def test_the_tables_come_from_the_saved_run_and_repeat_byte_for_byte(tmp_path):
    root, run, out = saved_run(tmp_path)
    done = refresh.build(run, out, root=root)
    assert done == {'linux': (3, 2.0 + 2.0 + 4.0), 'darwin': (3, 16.0), 'win32': (3, 24.0)}
    table = json.loads((out / 'durations-darwin.json').read_text(encoding='utf-8'))
    # Mean of the source and installed runs; the split module keeps its cases as units.
    assert table['seconds'] == {'tests/test_a.py': 4.0, 'tests/test_b.py::test_x[1]': 4.0,
                                'tests/test_b.py::test_x[2]': 8.0}
    assert table['split'] == ['tests/test_b.py']
    assert table['source'].startswith('Validate run 123 (workflow_dispatch on main 01234567, 2026-12-20, '
                                      'engine pin openphysics fedcba98), macos-15: mean of')
    assert 'slow documentation examples' not in table['source']
    first = {t: (out / f'durations-{t}.json').read_bytes() for t in refresh.PLATFORMS}
    refresh.build(run, out, root=root)
    assert {t: (out / f'durations-{t}.json').read_bytes() for t in refresh.PLATFORMS} == first
    # The same inputs through pytest_shard's own update give the same seconds.
    direct = shard.update([sorted(run.glob(f'validation-macos-15-{s}-*/{s}.xml')) for s in refresh.SUITES],
                          'x', tmp_path / 'direct.json', root=root, split=['tests/test_b.py'],
                          collected=set(json.loads((run / 'validation-macos-15-source-0/source-shard.json')
                                                   .read_text(encoding='utf-8'))['all_nodeids']))
    assert direct['seconds'] == table['seconds']


def test_cases_no_longer_collected_are_left_out_and_slow_examples_are_named(tmp_path):
    root, run, out = saved_run(tmp_path, collected=['tests/test_a.py::test_x', 'tests/test_b.py::test_x[1]'])
    refresh.build(run, out, root=root, tables=['linux'])
    table = json.loads((out / 'durations-linux.json').read_text(encoding='utf-8'))
    assert set(table['seconds']) == {'tests/test_a.py', 'tests/test_b.py::test_x[1]'}
    root2, run2, out2 = saved_run(tmp_path / 'slow', times=lambda cases: cases + [
        ('tests.docs.test_examples', 'test_slow_examples_run[docs/a.md]', 5.0)],
        collected=['tests/test_a.py::test_x', 'tests/docs/test_examples.py::test_slow_examples_run[docs/a.md]'])
    (root2 / 'tests/docs').mkdir()
    (root2 / 'tests/docs/test_examples.py').write_text('', encoding='utf-8')
    refresh.build(run2, out2, root=root2, tables=['win32'])
    table = json.loads((out2 / 'durations-win32.json').read_text(encoding='utf-8'))
    assert table['source'].endswith('; the run includes the slow documentation examples (SIPI_SLOW_EXAMPLES=1)')
    # A skipped slow example (pull requests and pushes) does not count.
    for path in run2.glob('validation-windows-latest-*/*.xml'):
        path.write_text(path.read_text(encoding='utf-8').replace(
            'time="5.0"/>', 'time="0.0"><skipped message="slow"/></testcase>'), encoding='utf-8')
    refresh.build(run2, out2, root=root2, tables=['win32'])
    assert 'slow' not in json.loads((out2 / 'durations-win32.json').read_text(encoding='utf-8'))['source']


def test_an_incomplete_or_badly_collected_run_is_refused(tmp_path):
    root, run, out = saved_run(tmp_path)
    for path in (run / 'validation-windows-latest-installed-1').iterdir():
        path.unlink()
    (run / 'validation-windows-latest-installed-1').rmdir()
    with pytest.raises(SystemExit, match='windows-latest installed: partitions'):
        refresh.build(run, out, root=root)
    root, run, out = saved_run(tmp_path / 'errors', errors=1)
    with pytest.raises(SystemExit, match='collection errors'):
        refresh.build(run, out, root=root)


def test_only_a_run_with_every_live_partition_artifact_is_accepted():
    names = refresh.expected_artifacts()
    assert len(names) == 3 * 2 * 24 and refresh.COUNT == 24
    workflow = (TOOLS.parent / '.github/workflows/validate.yml').read_text(encoding='utf-8')
    assert f'for i in range(8 if fast else {refresh.COUNT})' in workflow
    artifacts = [dict(id=i, name=name, expired=False) for i, name in enumerate(names)]
    extra = artifacts + [dict(id=999, name='validation-macos-15-quick-0', expired=False)]
    assert [a['name'] for a in refresh.check_artifacts(extra)] == names
    with pytest.raises(SystemExit, match='1 artifacts missing'):
        refresh.check_artifacts(artifacts[1:])
    artifacts[5]['expired'] = True
    with pytest.raises(SystemExit, match='expired'):
        refresh.check_artifacts(artifacts)


def zipped(members):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return buffer.getvalue()


@pytest.mark.parametrize('name', ['../source.xml', 'sub/source.xml', 'script.py', '.hidden'])
def test_unpacking_takes_only_the_plain_report_files(tmp_path, name):
    archive = tmp_path / 'a.zip'
    archive.write_bytes(zipped({'source.xml': '<x/>', name: 'bad'}))
    with pytest.raises(SystemExit, match='unexpected member'):
        refresh.extract(archive, tmp_path / 'out')
    assert not (tmp_path / 'source.xml').exists()
    archive.write_bytes(zipped({'source.xml': '<x/>', 'source-shard.json': '{}', 'tools.xml': '<x/>'}))
    refresh.extract(archive, tmp_path / 'ok')
    assert sorted(p.name for p in (tmp_path / 'ok').iterdir()) == ['source-shard.json', 'source.xml', 'tools.xml']


def fake_gh(name='Validate', status='completed'):
    names = refresh.expected_artifacts()
    artifacts = [dict(id=i, name=n, expired=False) for i, n in enumerate(names)]
    calls = []

    def gh(path, raw=False):
        calls.append(path)
        if path.endswith('/runs/7'):
            return dict(name=name, status=status, event='workflow_dispatch', head_branch='main',
                        head_sha=INFO['commit'], created_at='2026-12-20T20:42:37Z')
        if '/artifacts?per_page=100&page=' in path:
            page = int(path.rsplit('=', 1)[1])
            return dict(artifacts=artifacts[(page - 1) * 100:page * 100])
        if 'contents/dependencies.json?ref=' + INFO['commit'] in path:
            text = json.dumps(dict(development_source=dict(commit=INFO['engine_pin'])))
            return dict(content=base64.b64encode(text.encode()).decode())
        if path.endswith('/zip'):
            name_ = names[int(path.split('/')[-2])]
            suite = 'source' if '-source-' in name_ else 'installed'
            return zipped({f'{suite}.xml': '<testsuites/>', f'{suite}-shard.json': '{}'})
        raise AssertionError(path)
    return gh, calls


def test_download_saves_every_partition_and_the_run_facts(tmp_path):
    gh, calls = fake_gh()
    info = refresh.download(7, tmp_path / 'run', gh=gh)
    assert info == dict(INFO, run=7)
    assert json.loads((tmp_path / 'run/run.json').read_text(encoding='utf-8')) == info
    parts = sorted(p.name for p in (tmp_path / 'run').iterdir() if p.is_dir())
    assert parts == refresh.expected_artifacts() and not list((tmp_path / 'run').glob('*.zip'))
    assert sum('/artifacts?per_page=100&page=' in c for c in calls) == 2
    with pytest.raises(SystemExit, match='not empty'):
        refresh.download(7, tmp_path / 'run', gh=gh)
    for kind in (dict(name='Validate daily'), dict(status='in_progress')):
        gh, _ = fake_gh(**kind)
        with pytest.raises(SystemExit, match='not a completed Validate run'):
            refresh.download(7, tmp_path / ('other' + str(len(kind))), gh=gh)
