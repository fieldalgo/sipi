# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Rebuild the three durations tables from one or more daily Validate runs.

Run from the repository root, once a month or when the coverage job warns about units
missing from the tables (user decision, 2026-12-22; never automatically)::

    python tools/refresh_durations.py download --run <run id> --dir <empty directory>
    python tools/refresh_durations.py build --dir <directory> [<directory> ...]

``download`` needs the ``gh`` command, signed in. It refuses a run that is not a completed
Validate run, and one without every ``validation-<os>-<source|installed>-<0..23>`` artifact
unless ``--allow-incomplete`` is given. It saves and unpacks each artifact into its own
subdirectory and writes ``run.json`` (run, event, branch, commit, date, the engine pin of
``dependencies.json`` at that commit, and the artifacts that were missing).

``build`` reads only those directories. A unit's time is the mean over the complete suite
runs that have it (several runs, user decision 2026-12-23): each platform and suite of each
run is one ``--update`` group of ``tools/pytest_shard.py``. A platform and suite with a
missing partition or a collection error is left out of that run, and named in the table's
source line; the run's other platforms and suites are kept. The collected node IDs are the
manifests' ``all_nodeids`` of the newest run on that platform, and the split modules are the
current table's. The same directories give the same tables.
"""
import argparse
import base64
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

import pytest_shard as shard

ROOT = Path(__file__).resolve().parents[1]
PLATFORMS = {'linux': 'ubuntu-latest', 'darwin': 'macos-15', 'win32': 'windows-latest'}
SUITES = ('source', 'installed')
COUNT = 24  # .github/workflows/validate.yml: twenty-four partitions per platform and suite
ALLOWED = {f'{suite}{suffix}' for suite in SUITES for suffix in ('.xml', '-shard.json')} | {'tools.xml', 'installed.json'}


def expected_artifacts(count=COUNT):
    return sorted(f'validation-{os}-{suite}-{i}' for os in PLATFORMS.values() for suite in SUITES for i in range(count))


def check_artifacts(artifacts, count=COUNT, allow_incomplete=False):
    """The partition artifacts to save and the names missing (absent or expired).

    Without ``allow_incomplete`` a missing or expired artifact refuses the run.
    """
    names = {a['name']: a for a in artifacts}
    absent = [name for name in expected_artifacts(count) if name not in names]
    expired = [name for name in expected_artifacts(count) if name in names and names[name].get('expired')]
    if not allow_incomplete:
        if absent:
            raise SystemExit(f'the run is not complete: {len(absent)} artifacts missing, e.g. {absent[:5]}')
        if expired:
            raise SystemExit(f'{len(expired)} artifacts have expired, e.g. {expired[:5]}')
    missing = sorted(absent + expired)
    return [names[name] for name in expected_artifacts(count) if name not in missing], missing


def extract(archive, directory):
    """Unpack one artifact: plain file names of the expected reports only, nothing else."""
    directory.mkdir(parents=True)
    with zipfile.ZipFile(archive) as zipped:
        for member in zipped.infolist():
            name = member.filename
            if member.is_dir() or '/' in name or '\\' in name or name not in ALLOWED:
                raise SystemExit(f'{archive}: unexpected member {name!r}')
            (directory / name).write_bytes(zipped.read(member))


def _gh(path, raw=False):
    result = subprocess.run(['gh', 'api', path], capture_output=True, check=True)
    return result.stdout if raw else json.loads(result.stdout)


def download(run, directory, repo='fieldalgo/sipi', gh=_gh, allow_incomplete=False):
    directory = Path(directory)
    if directory.exists() and any(directory.iterdir()):
        raise SystemExit(f'{directory} is not empty')
    directory.mkdir(parents=True, exist_ok=True)
    meta = gh(f'repos/{repo}/actions/runs/{run}')
    if meta.get('name') != 'Validate' or meta.get('status') != 'completed':
        raise SystemExit(f'run {run} is not a completed Validate run')
    artifacts, page = [], 1
    while True:
        batch = gh(f'repos/{repo}/actions/runs/{run}/artifacts?per_page=100&page={page}')['artifacts']
        artifacts += batch
        if len(batch) < 100:
            break
        page += 1
    chosen, missing = check_artifacts(artifacts, allow_incomplete=allow_incomplete)
    sha = meta['head_sha']
    dependencies = json.loads(base64.b64decode(gh(f'repos/{repo}/contents/dependencies.json?ref={sha}')['content']))
    for artifact in chosen:
        archive = directory / (artifact['name'] + '.zip')
        archive.write_bytes(gh(f"repos/{repo}/actions/artifacts/{artifact['id']}/zip", raw=True))
        extract(archive, directory / artifact['name'])
        archive.unlink()
    info = dict(repository=repo, run=int(run), event=meta['event'], branch=meta['head_branch'], commit=sha,
                date=meta['created_at'][:10], engine_pin=dependencies['development_source']['commit'],
                missing=missing)
    (directory / 'run.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf-8')
    return info


class Incomplete(Exception):
    """A platform and suite of a run that cannot count as one complete suite run."""


def suite_reports(directory, os_name, suite, count=COUNT):
    """The JUnit XML paths (in name order) and manifests of every partition of one suite."""
    parts = sorted(Path(directory).glob(f'validation-{os_name}-{suite}-*'))
    indices = sorted(int(p.name.rsplit('-', 1)[1]) for p in parts)
    if indices != list(range(count)):
        absent = sorted(set(range(count)) - set(indices))
        raise Incomplete(f'partition {", ".join(map(str, absent))} missing' if absent else f'partitions {indices}')
    paths = [p / f'{suite}.xml' for p in parts]
    if not all(path.is_file() and (p / f'{suite}-shard.json').is_file() for path, p in zip(paths, parts)):
        raise Incomplete('a partition has no report')
    reports = [json.loads((p / f'{suite}-shard.json').read_text(encoding='utf-8')) for p in parts]
    if any(r['count'] != count for r in reports):
        raise Incomplete('a partition of another count')
    # Failed tests still have their times; a collection error leaves cases out.
    if any(r['collection_errors'] for r in reports):
        raise Incomplete('collection errors')
    return paths, reports


def ran_slow_examples(groups):
    """Whether the run executed (not skipped) a slow documentation example (SIPI_SLOW_EXAMPLES=1)."""
    for paths in groups:
        for path in paths:
            for case in ET.parse(path).getroot().iter('testcase'):
                if case.get('name', '').startswith('test_slow_examples_run') and case.find('skipped') is None:
                    return True
    return False


def source_text(infos, os_name, slow, skipped, newest):
    runs = ', '.join(f"{i['run']} ({i['event']} on {i['branch']} {i['commit'][:8]}, {i['date']}, "
                     f"engine pin openphysics {i['engine_pin'][:8]})" for i in infos)
    text = (f"Validate run{'s' if len(infos) > 1 else ''} {runs}, {os_name}: mean of the source and installed "
            f"suite runs that have each unit (validation-{os_name}-<source|installed>-0..23/"
            "<source|installed>.xml of each run)")
    if skipped:
        text += '; left out as incomplete: ' + ', '.join(skipped)
    text += f'; node IDs collected now taken from the partition manifests (all_nodeids) of run {newest}'
    if slow:
        text += f"; the run{'s include' if len(infos) > 1 else ' includes'} the slow documentation examples (SIPI_SLOW_EXAMPLES=1)"
    return text


def build(directories, output=None, root=ROOT, tables=None):
    """Write each table from the saved runs; returns {table: (units, total seconds, skipped)}."""
    if isinstance(directories, (str, Path)):
        directories = [directories]
    runs = []
    for directory in directories:
        info = json.loads((Path(directory) / 'run.json').read_text(encoding='utf-8'))
        runs.append((info['date'], info['run'], Path(directory), info))
    runs.sort(key=lambda item: item[:2])
    if len({run for _, run, _, _ in runs}) != len(runs):
        raise SystemExit('the same run was given twice')
    output = Path(output) if output else shard.SHARDS
    done = {}
    for table in tables or PLATFORMS:
        os_name = PLATFORMS[table]
        groups, skipped, newest = [], [], None
        for _, run, directory, info in runs:
            manifests = []
            for suite in SUITES:
                try:
                    paths, reports = suite_reports(directory, os_name, suite)
                except Incomplete as reason:
                    skipped.append(f'{run} {suite} ({reason})')
                    continue
                groups.append(paths)
                manifests += reports
            if manifests:
                newest = (run, set().union(*(r['all_nodeids'] for r in manifests)))
        if newest is None:
            raise SystemExit(f'{os_name}: no complete suite run in the given runs')
        current = output / f'durations-{table}.json'
        split = json.loads(current.read_text(encoding='utf-8'))['split'] if current.exists() else []
        text = source_text([info for *_, info in runs], os_name, ran_slow_examples(groups), skipped, newest[0])
        result = shard.update(groups, text, current, root=root, split=split, collected=newest[1])
        done[table] = (len(result['seconds']), sum(result['seconds'].values()), skipped)
    return done


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    commands = parser.add_subparsers(dest='command', required=True)
    get = commands.add_parser('download', help='save the partition artifacts of one complete run (needs gh)')
    get.add_argument('--run', required=True, type=int)
    get.add_argument('--dir', required=True, type=Path)
    get.add_argument('--repo', default='fieldalgo/sipi')
    get.add_argument('--allow-incomplete', action='store_true',
                     help='save a run with missing partition artifacts; build leaves out those suites')
    make = commands.add_parser('build', help='write the three tables from downloaded runs (mean per unit)')
    make.add_argument('--dir', required=True, type=Path, nargs='+', help='one directory per run')
    make.add_argument('--output', type=Path, default=None, help='default: tools/shards')
    args = parser.parse_args(argv)
    if args.command == 'download':
        info = download(args.run, args.dir, args.repo, allow_incomplete=args.allow_incomplete)
        print(json.dumps(info, indent=1))
    else:
        for table, (units, seconds, skipped) in build(args.dir, args.output).items():
            print(f'durations-{table}.json: {units} units, {seconds / 60:.1f} min'
                  + (f'; left out: {", ".join(skipped)}' if skipped else ''))


if __name__ == '__main__':
    sys.exit(main())
