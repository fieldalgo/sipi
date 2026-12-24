# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Reject missing, overlapping, incomplete or inconsistent validation partitions.

By default the partitions must cover the whole collection, as main pushes and the full
validation run them. With ``--fast`` (pull requests) they must all carry the same fast subset
(``tools/pytest_shard.py --sipi-fast-seconds``) and together run every case of that subset.

With ``--warn-missing`` it instead warns, without failing, about collected test units that
the durations tables do not record.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path

_spec = importlib.util.spec_from_file_location('sipi_pytest_shard', Path(__file__).with_name('pytest_shard.py'))
shard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(shard)


def verify(reports, *, collect_only=False, table=None, durations=None, fast=False):
    """Require an exact partition and, normally, execution of every collected case.

    With ``fast``, every report must name the same fast subset and the partitions must cover
    exactly the cases of the collection in that subset; without it, no report may name a
    subset and they must cover the whole collection.

    Each selection must equal the assignment ``tools/pytest_shard.py`` computes from the
    durations table the reports name, whose SHA-256 every report must carry. With ``table``,
    that name must be ``table`` (the platform of the run); ``durations`` overrides the path.
    """
    if not reports:
        raise ValueError('no partition reports')
    first = reports[0]
    count = first['count']
    if type(count) is not int or not 1 <= count <= 64:
        raise ValueError('invalid partition count')
    indices = [report['index'] for report in reports]
    if any(type(i) is not int for i in indices) or sorted(indices) != list(range(count)):
        raise ValueError('missing or duplicate partition indices')
    original = first['all_nodeids']
    if not original or len(set(original)) != len(original):
        raise ValueError('empty or duplicate original collection')
    checksum = hashlib.sha256(json.dumps(original, ensure_ascii=True, separators=(',', ':')).encode('ascii')).hexdigest()
    name = first.get('durations_table')
    if name not in shard.TABLES or (table is not None and name != table):
        raise ValueError(f'partition used durations table {name!r}, expected {table or shard.TABLES}')
    durations = durations or shard.table_path(name)
    digest = shard.durations_digest(durations)
    subset = first.get('subset')
    if fast:
        if not isinstance(subset, dict) or subset.get('kind') != 'fast' or set(subset) != {
                'kind', 'seconds', 'changed_modules'} or type(subset['seconds']) not in (int, float) \
                or not subset['seconds'] > 0 or not isinstance(subset['changed_modules'], list) \
                or subset['changed_modules'] != sorted(set(subset['changed_modules'])):
            raise ValueError('pull-request partitions must name one fast subset')
    elif subset is not None:
        raise ValueError('a fast subset does not establish full partition coverage')
    covered = [nodeid for nodeid in original if shard.in_subset(nodeid, subset, durations)]
    if not covered:
        raise ValueError('empty fast subset')
    union = set()
    sizes = []
    for report in reports:
        if report['schema'] != shard.SCHEMA or report['count'] != count or report.get('durations_table') != name \
                or report.get('subset') != subset:
            raise ValueError('inconsistent partition contract')
        if report['durations_sha256'] != digest:
            raise ValueError('partition used a different durations table')
        if report['all_nodeids'] != original or report['collection_sha256'] != checksum:
            raise ValueError('different original collection')
        if report['collection_errors'] != 0 or report['exit_status'] != 0 or report['collect_only'] is not collect_only:
            raise ValueError('failed, interrupted or unexecuted partition')
        selected = report['selected_nodeids']
        expected = [nodeid for nodeid in covered
                    if shard.partition(nodeid, count, durations, subset) == report['index']]
        if not selected or selected != expected:
            raise ValueError('partition selection differs from its module assignment')
        if union.intersection(selected):
            raise ValueError('overlapping partition selection')
        if collect_only:
            if report['completed_nodeids']:
                raise ValueError('collection unexpectedly executed tests')
        elif report['completed_nodeids'] != selected:
            raise ValueError('partition did not complete all selected cases')
        union.update(selected)
        sizes.append(len(selected))
    if union != set(covered):
        raise ValueError('partition union differs from original collection' if subset is None
                         else 'partition union differs from the fast subset of the collection')
    return dict(cases=len(original), covered=len(covered), partitions=count, sizes=sizes,
                collection_sha256=checksum, durations_table=name, subset=subset,
                executed=not collect_only)


def missing_units(nodeids, tables=None):
    """Per durations table, the sorted units of ``nodeids`` it does not record.

    A missing unit is still partitioned (by its path hash) and covered, but its time is
    unknown and the pull-request quick check on that platform leaves it out. ``tables``
    maps table names to paths; the default is the three tables of the checkout.
    """
    tables = tables or {name: shard.table_path(name) for name in shard.TABLES}
    missing = {}
    for name, path in tables.items():
        seconds, split = shard.load_table(path)
        missing[name] = sorted({shard.unit_of(nodeid, split) for nodeid in nodeids} - set(seconds))
    return missing


def _annotation(text):
    return text.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')


def warn_missing(reports, tables=None, summary=None, shown=10):
    """Warn, never fail, about collected units missing from the durations tables.

    The node IDs are the union of the reports' ``all_nodeids``. Each table with missing
    units gets one GitHub ``::warning::`` annotation naming the first ``shown`` of them;
    the full lists go to standard output and, with ``summary`` (a path such as
    ``GITHUB_STEP_SUMMARY``), a count per table is appended there as Markdown.
    """
    nodeids = set()
    for report in reports:
        nodeids.update(report['all_nodeids'])
    missing = missing_units(nodeids, tables)
    for name, units in missing.items():
        if not units:
            print(f'durations-{name}.json records every one of the collected units')
            continue
        rest = f', and {len(units) - shown} more' if len(units) > shown else ''
        print('::warning title=Durations table ' + name + '::' + _annotation(
            f'{len(units)} collected test units are missing from tools/shards/durations-{name}.json '
            '(partitioned by path hash, left out of the quick check on that platform): '
            + ', '.join(units[:shown]) + rest))
        print(f'durations-{name}.json is missing {len(units)} units:')
        for unit in units:
            print('  ' + unit)
    if summary:
        rows = ''.join(f'| {name} | {len(units)} |\n' for name, units in missing.items())
        with open(summary, 'a', encoding='utf-8') as stream:
            stream.write('### Units missing from the durations tables\n\n'
                         f'{len(nodeids)} collected node IDs.\n\n| table | missing units |\n|---|---|\n'
                         + rows + '\n')
    return missing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reports', type=Path, nargs='+')
    parser.add_argument('--collect-only', action='store_true', help='validate discovery only, not executed regression')
    parser.add_argument('--fast', action='store_true',
                        help='pull request: require one fast subset (pytest_shard.py --sipi-fast-seconds) '
                             'and its every case, instead of the whole collection')
    parser.add_argument('--durations-table', choices=shard.TABLES, default=None,
                        help='require this durations table (the platform of the run)')
    parser.add_argument('--warn-missing', action='store_true',
                        help='instead of verifying, warn about collected units missing from the three '
                             'durations tables (never fails; a count goes to GITHUB_STEP_SUMMARY if set)')
    args = parser.parse_args()
    reports = [json.loads(p.read_text(encoding='utf-8')) for p in args.reports]
    if args.warn_missing:
        if args.collect_only or args.durations_table or args.fast:
            parser.error('--warn-missing does not verify; give it no other option')
        warn_missing(reports, summary=os.environ.get('GITHUB_STEP_SUMMARY'))
        return
    print(json.dumps(verify(reports, collect_only=args.collect_only, table=args.durations_table, fast=args.fast),
                     indent=2))


if __name__ == '__main__':
    main()
