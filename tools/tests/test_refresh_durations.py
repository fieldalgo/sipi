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
            engine_pin='fedcba9876543210fedcba9876543210fedcba98', missing=[])


def junit(cases):
    body = ''.join(f'<testcase classname="{c}" name="{n}" time="{t}"/>' for c, n, t in cases)
    return f'<testsuites><testsuite name="pytest">{body}</testsuite></testsuites>'


def saved_run(tmp_path, count=2, times=None, collected=None, errors=0, info=None, factor=1.0):
    """A downloaded run of ``count`` partitions per platform and suite over two small test modules."""
    root = tmp_path / 'checkout'
    if not root.exists():
        (root / 'tests').mkdir(parents=True)
        for name in ('test_a', 'test_b'):
            (root / 'tests' / f'{name}.py').write_text('def test_x():\n    pass\n', encoding='utf-8')
    info = info or INFO
    run = tmp_path / f"run-{info['run']}"
    run.mkdir()
    (run / 'run.json').write_text(json.dumps(info), encoding='utf-8')
    nodeids = collected or ['tests/test_a.py::test_x', 'tests/test_b.py::test_x[1]', 'tests/test_b.py::test_x[2]']
    for table, os_name in refresh.PLATFORMS.items():
        scale = dict(linux=1, darwin=2, win32=3)[table] * factor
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
    if out.exists():
        return root, run, out
    out.mkdir()
    for table in refresh.PLATFORMS:
        (out / f'durations-{table}.json').write_text(json.dumps(dict(
            source='old', command='python tools/pytest_shard.py --table old', split=['tests/test_b.py'],
            seconds={'tests/test_a.py': 9.0})), encoding='utf-8')
    return root, run, out


@pytest.fixture(autouse=True)
def two_partitions(monkeypatch):
    """The saved runs here have two partitions per suite, not the workflow's 24."""
    monkeypatch.setattr(refresh.suite_reports, '__defaults__', (2,))


def test_the_tables_come_from_the_saved_run_and_repeat_byte_for_byte(tmp_path):
    root, run, out = saved_run(tmp_path)
    done = refresh.build(run, out, root=root)
    assert done == {'linux': (3, 2.0 + 2.0 + 4.0, []), 'darwin': (3, 16.0, []), 'win32': (3, 24.0, [])}
    table = json.loads((out / 'durations-darwin.json').read_text(encoding='utf-8'))
    # Mean of the source and installed runs; the split module keeps its cases as units.
    assert table['seconds'] == {'tests/test_a.py': 4.0, 'tests/test_b.py::test_x[1]': 4.0,
                                'tests/test_b.py::test_x[2]': 8.0}
    assert table['split'] == ['tests/test_b.py']
    assert table['source'].startswith('Validate run 123 (workflow_dispatch on main 01234567, 2026-12-20, '
                                      'engine pin openphysics fedcba98), macos-15: mean of')
    assert table['source'].endswith('node IDs collected now taken from the partition manifests (all_nodeids) of run 123')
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


def test_several_runs_give_the_mean_of_every_complete_suite_run(tmp_path):
    """Each platform and suite of each run is one group; a unit's time is the mean over the groups."""
    root, first, out = saved_run(tmp_path)
    _, second, _ = saved_run(tmp_path, info=dict(INFO, run=124, date='2026-12-21', commit='1' * 40), factor=2.0)
    done = refresh.build([second, first], out, root=root)
    table = json.loads((out / 'durations-linux.json').read_text(encoding='utf-8'))
    # test_a: source 1 and installed 3 in the first run, 2 and 6 in the second: mean 3.0.
    assert table['seconds'] == {'tests/test_a.py': 3.0, 'tests/test_b.py::test_x[1]': 3.0,
                                'tests/test_b.py::test_x[2]': 6.0}
    assert done['linux'] == (3, 12.0, [])
    assert table['source'].startswith('Validate runs 123 (workflow_dispatch on main 01234567, 2026-12-20, engine pin '
                                      'openphysics fedcba98), 124 (workflow_dispatch on main 11111111, 2026-12-21, ')
    assert table['source'].endswith('(all_nodeids) of run 124')
    assert table['command'].count('--update') == 4
    first_bytes = (out / 'durations-linux.json').read_bytes()
    refresh.build([first, second], out, root=root)        # the order given does not matter
    assert (out / 'durations-linux.json').read_bytes() == first_bytes
    with pytest.raises(SystemExit, match='twice'):
        refresh.build([first, first], out, root=root)


def test_an_incomplete_suite_is_left_out_of_its_run_only(tmp_path):
    """A missing partition (a runner that never started) or a collection error drops that platform
    and suite of that run; the run's other suites and platforms, and the other runs, still count."""
    root, first, out = saved_run(tmp_path)
    _, second, _ = saved_run(tmp_path, info=dict(INFO, run=124, date='2026-12-21'), factor=2.0)
    for path in (second / 'validation-macos-15-source-1').iterdir():
        path.unlink()
    (second / 'validation-macos-15-source-1').rmdir()
    done = refresh.build([first, second], out, root=root)
    assert done['darwin'][2] == ['124 source (partition 1 missing)'] and done['linux'][2] == []
    darwin = json.loads((out / 'durations-darwin.json').read_text(encoding='utf-8'))
    # test_a on macOS: 2 and 6 in the first run, only the second's installed 12: mean of 2, 6, 12.
    assert darwin['seconds']['tests/test_a.py'] == round((2 + 6 + 12) / 3, 1)
    assert 'left out as incomplete: 124 source (partition 1 missing)' in darwin['source']
    assert darwin['command'].count('--update') == 3
    _, third, _ = saved_run(tmp_path, info=dict(INFO, run=125, date='2026-12-22'), errors=1)
    done = refresh.build([first, third], out, root=root, tables=['win32'])
    assert done['win32'][2] == ['125 source (collection errors)', '125 installed (collection errors)']
    win32 = json.loads((out / 'durations-win32.json').read_text(encoding='utf-8'))
    assert win32['source'].endswith('(all_nodeids) of run 123')      # the newest run with a complete suite
    with pytest.raises(SystemExit, match='no complete suite run'):
        refresh.build([third], out, root=root, tables=['win32'])


def test_only_a_run_with_every_live_partition_artifact_is_accepted():
    names = refresh.expected_artifacts()
    assert len(names) == 3 * 2 * 24 and refresh.COUNT == 24
    workflow = (TOOLS.parent / '.github/workflows/validate.yml').read_text(encoding='utf-8')
    assert f'for i in range(8 if fast else {refresh.COUNT})' in workflow
    artifacts = [dict(id=i, name=name, expired=False) for i, name in enumerate(names)]
    extra = artifacts + [dict(id=999, name='validation-macos-15-quick-0', expired=False)]
    chosen, missing = refresh.check_artifacts(extra)
    assert [a["name"] for a in chosen] == names and missing == []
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


def fake_gh(name='Validate', status='completed', gone=()):
    names = refresh.expected_artifacts()
    artifacts = [dict(id=i, name=n, expired=False) for i, n in enumerate(names) if n not in gone]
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
    assert info['missing'] == []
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


def test_an_incomplete_run_is_downloaded_only_when_allowed(tmp_path):
    names = refresh.expected_artifacts()
    gone = 'validation-macos-15-source-6'
    artifacts = [dict(id=i, name=n, expired=False) for i, n in enumerate(names) if n != gone]
    with pytest.raises(SystemExit, match='1 artifacts missing'):
        refresh.check_artifacts(artifacts)
    chosen, missing = refresh.check_artifacts(artifacts, allow_incomplete=True)
    assert missing == [gone] and len(chosen) == 143
    artifacts[0]['expired'] = True
    chosen, missing = refresh.check_artifacts(artifacts, allow_incomplete=True)
    assert missing == sorted([gone, names[0]]) and len(chosen) == 142
    without, _ = fake_gh(gone=[gone])
    with pytest.raises(SystemExit, match='not complete'):
        refresh.download(7, tmp_path / 'refused', gh=without)
    info = refresh.download(7, tmp_path / 'run', gh=without, allow_incomplete=True)
    assert info['missing'] == [gone] and not (tmp_path / 'run' / gone).exists()
