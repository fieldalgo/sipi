# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Exercise real collection, module fixtures, failures and interrupted partitions."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import pytest

TOOLS = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('check_shards', TOOLS / 'check_shards.py')
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


@pytest.fixture
def suite(tmp_path):
    (tmp_path / 'tools').mkdir()
    shutil.copy2(TOOLS / 'pytest_shard.py', tmp_path / 'tools/pytest_shard.py')
    shutil.copytree(TOOLS / 'shards', tmp_path / 'tools/shards')
    (tmp_path / 'tests').mkdir()
    (tmp_path / 'pytest.ini').write_text('[pytest]\n', encoding='utf-8')
    for i in range(12):
        (tmp_path / 'tests' / f'test_module_{i}.py').write_text('''import pytest
from pathlib import Path
@pytest.fixture(scope='module')
def once():
    with Path('fixtures.txt').open('a') as f:f.write(__name__+'\\n')
@pytest.mark.parametrize('value',[0,1,2],ids=['zero','one','two'])
def test_case(once,value):
    assert value>=0
''', encoding='utf-8')
    return tmp_path


def run(root, *args):
    env = dict(os.environ, PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
    env.pop('PYTHONPATH', None)
    return subprocess.run([sys.executable, '-m', 'pytest', '-q', *map(str, args)],
                          cwd=root, env=env, capture_output=True, text=True)


def shard(root, index, *args):
    return run(root, 'tests', '-p', 'tools.pytest_shard', '--sipi-shard-count=3',
               f'--sipi-shard-index={index}', f'--sipi-shard-report={index}.json', *args)


@pytest.fixture
def completed(suite):
    plain = run(suite, 'tests', '--junitxml=plain.xml')
    assert plain.returncode == 0, plain.stdout + plain.stderr
    plain_fixtures = (suite / 'fixtures.txt').read_text().splitlines()
    (suite / 'fixtures.txt').unlink()
    reports = []
    for index in range(3):
        result = shard(suite, index, f'--junitxml=part-{index}.xml')
        assert result.returncode == 0, result.stdout + result.stderr
        reports.append(json.loads((suite / f'{index}.json').read_text()))
    assert sorted(plain_fixtures) == sorted((suite / 'fixtures.txt').read_text().splitlines())
    def cases(path):
        return {(x.get('classname'), x.get('name')) for x in ET.parse(path).findall('.//testcase')}
    parts = [cases(suite / f'part-{i}.xml') for i in range(3)]
    assert set.union(*parts) == cases(suite / 'plain.xml')
    assert sum(map(len, parts)) == len(cases(suite / 'plain.xml')) == 36
    return suite, reports


def test_full_collection_and_whole_module_fixtures_are_preserved(completed):
    root, reports = completed
    result = checker.verify(reports)
    assert result['cases'] == 36 and result['executed'] and result['partitions'] == 3
    # Unnamed, each part uses the running platform's table, which the coverage job requires.
    assert result['durations_table'] == reports[0]['durations_table'] == checker.shard.platform_table()
    assert checker.verify(reports, table=checker.shard.platform_table()) == result
    other = next(name for name in checker.shard.TABLES if name != checker.shard.platform_table())
    with pytest.raises(ValueError, match='expected'):checker.verify(reports, table=other)
    with pytest.raises(ValueError):checker.verify(reports, collect_only=True)
    command = subprocess.run([sys.executable, str(TOOLS / 'check_shards.py'),
                              *[str(root / f'{i}.json') for i in range(3)]], capture_output=True, text=True)
    assert command.returncode == 0 and json.loads(command.stdout) == result


@pytest.mark.parametrize('fault', ['missing', 'duplicate', 'changed-collection', 'changed-digest',
    'overlap', 'omission', 'wrong-module', 'unfinished', 'failed', 'collect-only', 'collection-error',
    'other-table', 'old-schema', 'mixed-tables', 'unknown-table'])
def test_missing_or_incomplete_evidence_never_passes(completed, fault):
    _, reports = completed; reports = copy.deepcopy(reports)
    if fault == 'missing':reports.pop()
    elif fault == 'duplicate':reports[1] = reports[0]
    elif fault == 'changed-collection':reports[1]['all_nodeids'].pop()
    elif fault == 'changed-digest':reports[1]['collection_sha256'] = 'wrong'
    elif fault == 'overlap':reports[1]['selected_nodeids'].append(reports[0]['selected_nodeids'][0])
    elif fault == 'omission':reports[1]['selected_nodeids'].pop()
    elif fault == 'wrong-module':reports[1]['selected_nodeids'], reports[0]['selected_nodeids'] = reports[0]['selected_nodeids'], reports[1]['selected_nodeids']
    elif fault == 'unfinished':reports[1]['completed_nodeids'].pop()
    elif fault == 'failed':reports[1]['exit_status'] = 1
    elif fault == 'collect-only':reports[1]['collect_only'] = True
    elif fault == 'collection-error':reports[1]['collection_errors'] = 1
    elif fault == 'other-table':reports[1]['durations_sha256'] = '0' * 64
    elif fault == 'old-schema':reports[1]['schema'] = 'sipi.pytest-partition/2'
    elif fault == 'mixed-tables':reports[1]['durations_table'] = next(t for t in checker.shard.TABLES if t != reports[0]['durations_table'])
    elif fault == 'unknown-table':
        for report in reports:report['durations_table'] = 'durations'
    with pytest.raises(ValueError):checker.verify(reports)


@pytest.mark.parametrize('table', ['linux', 'darwin', 'win32'])
def test_a_named_table_is_used_and_recorded(suite, table):
    """Each platform's job may use its own plan; the evidence names the table it used."""
    reports = []
    for i in range(3):
        result = shard(suite, i, '--collect-only', f'--sipi-shard-durations={table}')
        assert result.returncode == 0, result.stdout + result.stderr
        reports.append(json.loads((suite / f'{i}.json').read_text()))
    assert {r['durations_table'] for r in reports} == {table}
    assert checker.verify(reports, collect_only=True, table=table)['durations_table'] == table
    assert shard(suite, 0, '--collect-only', '--sipi-shard-durations=durations').returncode != 0


def test_split_module_cases_are_separate_units(suite):
    """A split module's cases go to parts of their own; the evidence still covers each case once."""
    table = json.loads((suite / 'tools/shards/durations-linux.json').read_text())
    table.update(split=['tests/test_module_0.py'], seconds={
        'tests/test_module_0.py::test_case[zero]': 30., 'tests/test_module_0.py::test_case[one]': 20.,
        'tests/test_module_0.py::test_case[two]': 10., 'tests/test_module_1.py': 1.})
    (suite / 'tools/shards/durations-linux.json').write_text(json.dumps(table), encoding='utf-8')
    reports = []
    for i in range(3):
        result = shard(suite, i, '--sipi-shard-durations=linux')
        assert result.returncode == 0, result.stdout + result.stderr
        reports.append(json.loads((suite / f'{i}.json').read_text()))
    path = suite / 'tools/shards/durations-linux.json'
    assert checker.verify(reports, table='linux', durations=path)['cases'] == 36
    with pytest.raises(ValueError, match='different durations table'):checker.verify(reports, table='linux')
    parts = [[n for n in r['selected_nodeids'] if n.startswith('tests/test_module_0.py')] for r in reports]
    assert parts == [['tests/test_module_0.py::test_case[zero]'], ['tests/test_module_0.py::test_case[one]'],
                     ['tests/test_module_0.py::test_case[two]']]
    # The module fixture then runs once in each part that holds one of its cases.
    assert (suite / 'fixtures.txt').read_text().splitlines().count('test_module_0') == 3


def test_discovery_only_never_claims_execution(suite):
    reports = []
    for i in range(3):
        result = shard(suite, i, '--collect-only')
        assert result.returncode == 0, result.stdout + result.stderr
        reports.append(json.loads((suite / f'{i}.json').read_text()))
    assert not (suite / 'fixtures.txt').exists()
    assert checker.verify(reports, collect_only=True)['executed'] is False
    with pytest.raises(ValueError):checker.verify(reports)


@pytest.mark.parametrize('extra', [['--sipi-shard-index=3'], ['--sipi-shard-count=0'],
    ['-k', 'case'], ['-m', 'slow'], ['--deselect=tests/test_module_0.py::test_case[zero]']])
def test_invalid_or_partial_selection_is_rejected_before_execution(suite, extra):
    result = shard(suite, 0, *extra)
    assert result.returncode != 0 and not (suite / 'fixtures.txt').exists()


def test_existing_evidence_is_preserved(suite):
    (suite / '0.json').write_text('original failure', encoding='utf-8')
    result = shard(suite, 0)
    assert result.returncode != 0 and (suite / '0.json').read_text() == 'original failure'
    assert not (suite / 'fixtures.txt').exists()


@pytest.mark.parametrize('stop', [False, True])
def test_real_failure_is_retained_and_never_reported_as_pass(suite, stop):
    for path in (suite / 'tests').glob('*.py'):
        path.write_text(path.read_text().replace('assert value>=0', 'assert value != 0'), encoding='utf-8')
    result = shard(suite, 0, '--junitxml=failure.xml', *(['-x'] if stop else []))
    assert result.returncode == 1
    report = json.loads((suite / '0.json').read_text())
    assert report['exit_status'] == 1 and ET.parse(suite / 'failure.xml').findall('.//failure')
    assert bool(len(report['completed_nodeids']) < len(report['selected_nodeids'])) is stop


def test_collection_error_and_empty_shard_are_not_success(suite):
    (suite / 'tests/test_broken.py').write_text('raise RuntimeError("collection failure")', encoding='utf-8')
    result = shard(suite, 0)
    assert result.returncode != 0
    report = json.loads((suite / '0.json').read_text())
    assert report['collection_errors'] > 0 and report['exit_status'] != 0
    assert not report['completed_nodeids']
    # All parameterizations of a single module must stay together; empty parts fail.
    for path in (suite / 'tests').glob('*.py'):
        if path.name != 'test_module_0.py':path.unlink()
    (suite / '0.json').unlink()
    results = [shard(suite, i) for i in range(3)]
    assert sorted(result.returncode for result in results) == [0, 4, 4]


def quick_table(root, seconds, split=()):
    path = root / 'tools/shards/durations-linux.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    data.update(seconds=seconds, split=list(split))
    path.write_text(json.dumps(data), encoding='utf-8')


def test_quick_subset_keeps_only_units_recorded_at_most_the_limit(suite):
    # Modules 0-2 are recorded fast, 3 slow, the others are missing from the table; module 4 is
    # split, so its cases are units of their own.
    quick_table(suite, {'tests/test_module_0.py': 0.5, 'tests/test_module_1.py': 2.0,
                        'tests/test_module_2.py': 2.5, 'tests/test_module_3.py': 40.0,
                        'tests/test_module_4.py::test_case[zero]': 1.0,
                        'tests/test_module_4.py::test_case[one]': 9.0},
                split=['tests/test_module_4.py'])
    result = run(suite, 'tests', '-p', 'tools.pytest_shard', '--sipi-shard-durations=linux',
                 '--sipi-quick-seconds=2.5', '--junitxml=quick.xml')
    assert result.returncode == 0, result.stdout + result.stderr
    ran = sorted(f"{c.get('classname')}::{c.get('name')}" for c in ET.parse(suite / 'quick.xml').iter('testcase'))
    assert ran == sorted([f'tests.test_module_{m}::test_case[{v}]' for m in (0, 1, 2) for v in ('zero', 'one', 'two')]
                         + ['tests.test_module_4::test_case[zero]'])


@pytest.mark.parametrize('args, message', [
    (['--sipi-quick-seconds=5', '--sipi-shard-count=3', '--sipi-shard-index=0', '--sipi-shard-report=r.json'],
     'not a partition'),
    (['--sipi-quick-seconds=0'], 'must be positive'),
    (['--sipi-quick-seconds=0.1'], 'quick subset is empty'),
])
def test_quick_subset_refuses_partitions_bad_limits_and_empty_selections(suite, args, message):
    quick_table(suite, {'tests/test_module_0.py': 0.5})
    result = run(suite, 'tests', '-p', 'tools.pytest_shard', '--sipi-shard-durations=linux', *args)
    assert result.returncode != 0 and message in result.stdout + result.stderr, result.stdout + result.stderr


def fast_parts(suite, *extra):
    """Three fast parts: modules 0-2 recorded fast, 3 and 4 slow, 4 changed, 5-11 new."""
    quick_table(suite, {'tests/test_module_0.py': 1.0, 'tests/test_module_1.py': 2.0,
                        'tests/test_module_2.py': 30.0, 'tests/test_module_3.py': 40.0,
                        'tests/test_module_4.py': 50.0})
    (suite / 'changed.txt').write_text('tests/test_module_4.py\nsrc/sipi/other.py\ndocs/page.md\n', encoding='utf-8')
    reports = []
    for index in range(3):
        result = shard(suite, index, '--sipi-shard-durations=linux', '--sipi-fast-seconds=30',
                       '--sipi-changed-files=changed.txt', f'--junitxml=fast-{index}.xml', *extra)
        assert result.returncode == 0, result.stdout + result.stderr
        reports.append(json.loads((suite / f'{index}.json').read_text()))
    return reports


def test_fast_parts_cover_the_fast_new_and_changed_units_exactly_once(suite):
    reports = fast_parts(suite)
    path = suite / 'tools/shards/durations-linux.json'
    assert {json.dumps(r['subset'], sort_keys=True) for r in reports} == {json.dumps(
        dict(kind='fast', seconds=30.0, changed_modules=['tests/test_module_4.py']), sort_keys=True)}
    result = checker.verify(reports, table='linux', durations=path, fast=True)
    assert result['cases'] == 36 and result['covered'] == 33 and sum(result['sizes']) == 33
    ran = set()
    for index in range(3):
        ran |= {c.get('classname') for c in ET.parse(suite / f'fast-{index}.xml').iter('testcase')}
    # The slow unchanged module alone is left out; the slow changed one and the new ones run.
    assert ran == {f'tests.test_module_{m}' for m in range(12) if m != 3}
    # A fast run is never full coverage, and full coverage is never claimed as a fast run.
    with pytest.raises(ValueError, match='fast subset does not establish full'):
        checker.verify(reports, table='linux', durations=path)
    full = []
    for index in range(3):
        (suite / f'{index}.json').unlink()
        assert shard(suite, index, '--sipi-shard-durations=linux').returncode == 0
        full.append(json.loads((suite / f'{index}.json').read_text()))
    assert checker.verify(full, table='linux', durations=path)['covered'] == 36
    with pytest.raises(ValueError, match='one fast subset'):
        checker.verify(full, table='linux', durations=path, fast=True)


@pytest.mark.parametrize('fault', ['other-limit', 'other-changes', 'omission', 'slow-added', 'unordered'])
def test_fast_evidence_that_differs_from_its_subset_never_passes(suite, fault):
    reports = fast_parts(suite)
    path = suite / 'tools/shards/durations-linux.json'
    if fault == 'other-limit':reports[1]['subset']['seconds'] = 45.0
    elif fault == 'other-changes':reports[1]['subset']['changed_modules'] = []
    elif fault == 'omission':
        reports[0]['selected_nodeids'].pop();reports[0]['completed_nodeids'].pop()
    elif fault == 'slow-added':
        extra = 'tests/test_module_3.py::test_case[zero]'
        reports[0]['selected_nodeids'].append(extra);reports[0]['completed_nodeids'].append(extra)
    elif fault == 'unordered':
        for report in reports:report['subset']['changed_modules'] = ['tests/z.py', 'tests/a.py']
    with pytest.raises(ValueError):checker.verify(reports, table='linux', durations=path, fast=True)


@pytest.mark.parametrize('args, message', [
    (['--sipi-changed-files=changed.txt'], 'needs sipi-fast-seconds'),
    (['--sipi-fast-seconds=30', '--sipi-changed-files', 'changed.txt'], 'equals sign'),
    (['--sipi-fast-seconds=30'], 'needs the shard options'),
    (['--sipi-fast-seconds=0', '--sipi-shard-count=3', '--sipi-shard-index=0', '--sipi-shard-report=r.json'],
     'must be positive'),
    (['--sipi-fast-seconds=30', '--sipi-quick-seconds=5', '--sipi-shard-count=3', '--sipi-shard-index=0',
      '--sipi-shard-report=r.json'], 'do not combine'),
])
def test_fast_subset_refuses_misuse(suite, args, message):
    (suite / 'changed.txt').write_text('tests/test_module_0.py\n', encoding='utf-8')
    result = run(suite, 'tests', '-p', 'tools.pytest_shard', '--sipi-shard-durations=linux', *args)
    assert result.returncode != 0 and message in result.stdout + result.stderr, result.stdout + result.stderr


def missing_tables(tmp_path):
    """Three small tables: linux records all, darwin lacks a module, win32 a split-module case."""
    def write(name, seconds, split=()):
        path = tmp_path / f'durations-{name}.json'
        path.write_text(json.dumps(dict(source='test run', command='python tools/pytest_shard.py --table x',
                                        split=sorted(split), seconds=seconds)), encoding='utf-8')
        return path
    return {
        'linux': write('linux', {'tests/test_a.py': 1.0, 'tests/test_b.py': 2.0}),
        'darwin': write('darwin', {'tests/test_a.py': 1.0}),
        'win32': write('win32', {'tests/test_a.py': 1.0, 'tests/test_b.py::test_x[1%]': 2.0},
                       split=['tests/test_b.py']),
    }


def test_units_missing_from_the_tables_are_warned_never_failed(tmp_path, capsys):
    """Warnings name each table's missing units (cases of a split module are units of their own)."""
    tables = missing_tables(tmp_path)
    reports = [dict(all_nodeids=['tests/test_a.py::test_one', 'tests/test_b.py::test_x[1%]']),
               dict(all_nodeids=['tests/test_b.py::test_x[2%]'])]
    summary = tmp_path / 'summary.md'
    missing = checker.warn_missing(reports, tables, summary=summary, shown=1)
    assert missing == {'linux': [], 'darwin': ['tests/test_b.py'], 'win32': ['tests/test_b.py::test_x[2%]']}
    out = capsys.readouterr().out
    warnings = [line for line in out.splitlines() if line.startswith('::warning')]
    assert warnings == [
        '::warning title=Durations table darwin::1 collected test units are missing from '
        'tools/shards/durations-darwin.json (partitioned by path hash, left out of the quick check on '
        'that platform): tests/test_b.py',
        '::warning title=Durations table win32::1 collected test units are missing from '
        'tools/shards/durations-win32.json (partitioned by path hash, left out of the quick check on '
        'that platform): tests/test_b.py::test_x[2%25]']
    assert 'durations-linux.json records every one of the collected units' in out
    assert '  tests/test_b.py::test_x[2%]' in out.splitlines()
    text = summary.read_text(encoding='utf-8')
    assert '3 collected node IDs.' in text
    assert '| linux | 0 |' in text and '| darwin | 1 |' in text and '| win32 | 1 |' in text
    many = [dict(all_nodeids=[f'tests/test_{c}.py::test_x' for c in 'cdef'])]
    out = (checker.warn_missing(many, tables, shown=2), capsys.readouterr().out)[1]
    assert 'tests/test_c.py, tests/test_d.py, and 2 more' in out


def test_the_warning_command_exits_zero_and_takes_no_verification_option(tmp_path):
    report = tmp_path / 'installed-shard.json'
    report.write_text(json.dumps(dict(all_nodeids=['tests/sipi/test_not_a_module_anywhere.py::test_x'])),
                      encoding='utf-8')
    command = [sys.executable, str(TOOLS / 'check_shards.py'), '--warn-missing', str(report)]
    env = {k: v for k, v in os.environ.items() if k != 'GITHUB_STEP_SUMMARY'}
    result = subprocess.run(command, capture_output=True, text=True, env=env)
    assert result.returncode == 0, result.stderr
    assert result.stdout.count('::warning title=Durations table ') == 3
    result = subprocess.run(command + ['--durations-table', 'linux'], capture_output=True, text=True, env=env)
    assert result.returncode != 0 and 'does not verify' in result.stderr


def test_the_coverage_job_warns_about_missing_units_without_failing():
    workflow = (TOOLS.parent / '.github/workflows/validate.yml').read_text(encoding='utf-8')
    step = workflow.split('- name: Warn about collected units missing from the durations tables', 1)[1]
    step = step.split('\n      - ', 1)[0]
    assert "if: ${{ !cancelled() }}" in step and "'--warn-missing'" in step
    assert "validation-*-installed-0/installed-shard.json" in step and 'continue-on-error' not in step
