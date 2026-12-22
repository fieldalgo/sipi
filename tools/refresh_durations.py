# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Rebuild the three durations tables from one complete Validate run.

Run from the repository root, once a month or when the coverage job warns about units
missing from the tables (user decision, 2026-12-22; never automatically)::

    python tools/refresh_durations.py download --run <run id> --dir <empty directory>
    python tools/refresh_durations.py build --dir <that directory>

``download`` needs the ``gh`` command, signed in. It refuses a run that is not a completed
Validate run with every ``validation-<os>-<source|installed>-<0..23>`` artifact, then saves
and unpacks each artifact into its own subdirectory and writes ``run.json`` (run, event, branch,
commit, date and the engine pin of ``dependencies.json`` at that commit).

``build`` reads only that directory. For each platform it requires every partition's JUnit
XML and manifest, joins the manifests' ``all_nodeids`` (the node IDs collected by that run on
that platform) and runs ``tools/pytest_shard.py``'s update with one group per suite and the
split modules of the current table. The same directory gives the same tables.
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


def check_artifacts(artifacts, count=COUNT):
    """Refuse a run without every partition artifact, or with an expired one."""
    names = {a['name']: a for a in artifacts}
    missing = [name for name in expected_artifacts(count) if name not in names]
    if missing:
        raise SystemExit(f'the run is not complete: {len(missing)} artifacts missing, e.g. {missing[:5]}')
    expired = [name for name in expected_artifacts(count) if names[name].get('expired')]
    if expired:
        raise SystemExit(f'{len(expired)} artifacts have expired, e.g. {expired[:5]}')
    return [names[name] for name in expected_artifacts(count)]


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


def download(run, directory, repo='fieldalgo/sipi', gh=_gh):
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
    chosen = check_artifacts(artifacts)
    sha = meta['head_sha']
    dependencies = json.loads(base64.b64decode(gh(f'repos/{repo}/contents/dependencies.json?ref={sha}')['content']))
    for artifact in chosen:
        archive = directory / (artifact['name'] + '.zip')
        archive.write_bytes(gh(f"repos/{repo}/actions/artifacts/{artifact['id']}/zip", raw=True))
        extract(archive, directory / artifact['name'])
        archive.unlink()
    info = dict(repository=repo, run=int(run), event=meta['event'], branch=meta['head_branch'], commit=sha,
                date=meta['created_at'][:10], engine_pin=dependencies['development_source']['commit'])
    (directory / 'run.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf-8')
    return info


def platform_reports(directory, os_name):
    """Per suite, the JUnit XML paths (in name order) and manifests of every partition."""
    groups, manifests = [], []
    for suite in SUITES:
        parts = sorted(Path(directory).glob(f'validation-{os_name}-{suite}-*'))
        indices = sorted(int(p.name.rsplit('-', 1)[1]) for p in parts)
        reports = [json.loads((p / f'{suite}-shard.json').read_text(encoding='utf-8')) for p in parts]
        count = reports[0]['count'] if reports else 0
        if not reports or indices != list(range(count)) or any(r['count'] != count for r in reports):
            raise SystemExit(f'{os_name} {suite}: partitions {indices} do not form one complete run')
        # Failed tests still have their times; a collection error leaves cases out.
        if any(r['collection_errors'] for r in reports):
            raise SystemExit(f'{os_name} {suite}: a partition had collection errors')
        groups.append([p / f'{suite}.xml' for p in parts])
        manifests += reports
    return groups, manifests


def ran_slow_examples(groups):
    """Whether the run executed (not skipped) a slow documentation example (SIPI_SLOW_EXAMPLES=1)."""
    for paths in groups:
        for path in paths:
            for case in ET.parse(path).getroot().iter('testcase'):
                if case.get('name', '').startswith('test_slow_examples_run') and case.find('skipped') is None:
                    return True
    return False


def source_text(info, os_name, slow):
    text = (f"Validate run {info['run']} ({info['event']} on {info['branch']} {info['commit'][:8]}, "
            f"{info['date']}, engine pin openphysics {info['engine_pin'][:8]}), {os_name}: mean of the source "
            f"and installed suite runs that have each unit (validation-{os_name}-<source|installed>-0..23/"
            "<source|installed>.xml); node IDs collected now taken from the partition manifests "
            "(all_nodeids) of the same run")
    if slow:
        text += '; the run includes the slow documentation examples (SIPI_SLOW_EXAMPLES=1)'
    return text


def build(directory, output=None, root=ROOT, tables=None):
    """Write each table from the saved run; returns {table: (units, total seconds)}."""
    directory = Path(directory)
    info = json.loads((directory / 'run.json').read_text(encoding='utf-8'))
    output = Path(output) if output else shard.SHARDS
    done = {}
    for table in tables or PLATFORMS:
        os_name = PLATFORMS[table]
        groups, manifests = platform_reports(directory, os_name)
        collected = set().union(*(r['all_nodeids'] for r in manifests))
        current = output / f'durations-{table}.json'
        split = json.loads(current.read_text(encoding='utf-8'))['split'] if current.exists() else []
        result = shard.update(groups, source_text(info, os_name, ran_slow_examples(groups)), current,
                              root=root, split=split, collected=collected)
        done[table] = (len(result['seconds']), sum(result['seconds'].values()))
    return done


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    commands = parser.add_subparsers(dest='command', required=True)
    get = commands.add_parser('download', help='save the partition artifacts of one complete run (needs gh)')
    get.add_argument('--run', required=True, type=int)
    get.add_argument('--dir', required=True, type=Path)
    get.add_argument('--repo', default='fieldalgo/sipi')
    make = commands.add_parser('build', help='write the three tables from a downloaded run')
    make.add_argument('--dir', required=True, type=Path)
    make.add_argument('--output', type=Path, default=None, help='default: tools/shards')
    args = parser.parse_args(argv)
    if args.command == 'download':
        info = download(args.run, args.dir, args.repo)
        print(json.dumps(info, indent=1))
    else:
        for table, (units, seconds) in build(args.dir, args.output).items():
            print(f'durations-{table}.json: {units} units, {seconds / 60:.1f} min')


if __name__ == '__main__':
    sys.exit(main())
