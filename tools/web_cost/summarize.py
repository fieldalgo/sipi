# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Build the web cost table from native and Pyodide measurements.

    python tools/web_cost/summarize.py --native native-main.json native-batch.json \
        --pyodide pyodide.json --out tools/web_cost/results/cost-table.json \
        [--replace-search native-search.json [later.json ...]] \
        [--replace native-cases.json [later.json ...]]

The browser time of every case is estimated as the native single-core time times
the Pyodide/native ratio measured on the representative cases (median and the
largest ratio are both kept). Tiers follow the proposed rule in TIERS.
"""
import argparse
import json
import statistics

# Proposed tiers on the estimated browser time (native x median Pyodide ratio).
TIERS = (('fast', 2.0), ('moderate', 15.0), ('heavy', float('inf')))
RULE = ('Estimated browser seconds = native one-core seconds x the median Pyodide/native '
        'ratio of the representative cases. fast < 2 s, moderate < 15 s, heavy >= 15 s. '
        'Proposal: run fast and moderate on any device; refuse heavy on a constrained '
        'device (the phone hand-off) and show the estimate before starting elsewhere.')


def tier(seconds):
    return next(name for name, limit in TIERS if seconds < limit)


def _cell(row):
    if row is None or row['status'] == 'not offered':
        return '–'
    if 'wall_s' not in row:
        return row['status']
    text = f"{row['wall_s']:.1f} s · {row['mesh_points_max'] / 1000:.0f}k · {row['tier']}"
    if row['operation'] == 'search':
        text = f"{row['wall_s']:.0f} s · {row.get('evaluations', '–')} ev · {row['tier']}"
        if row['status'] != 'complete':
            retry = next((r for r in row.get('retries', ())), None)
            fail = 'point limit' if 'point limit' in row.get('error', '') or 'far_size' in row.get('error', '') else 'refine miss'
            text += f" · **{fail}**"
            if retry:
                text += f" (0.5 Ω: {retry['status'] if retry['status'] != 'complete' else 'ok'})"
    elif row['status'] != 'complete':
        text = f"**{row['status']}**"
    return text


def markdown(rows):
    """Per-template table: native one-core time, largest mesh (k points) and tier."""
    by = {}
    for row in rows:
        by.setdefault(row['template'], {})[row['operation']] = row
    lines = ['| Template | Analyze | Lossy line (11 f) | Width search |', '|---|---|---|---|']
    for template in sorted(by):
        ops = by[template]
        lines.append(f"| `{template}` | {_cell(ops.get('analyze'))} | {_cell(ops.get('lossy'))} | "
                     f"{_cell(ops.get('search'))} |")
    return '\n'.join(lines) + '\n'


def load(paths):
    records, environments = [], []
    for path in paths:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
        environments.append(data['environment'])
        for record in data['records']:
            records.append(dict(record, source=len(environments) - 1))
    return records, environments


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--native', nargs='+', required=True)
    parser.add_argument('--pyodide', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--markdown', help='also write the per-template table as Markdown')
    parser.add_argument('--search', nargs='*', default=(),
                        help='extra search measurements (e.g. a looser tolerance), kept per template')
    parser.add_argument('--replace-search', nargs='*', default=(),
                        help='newer native search measurements that replace the search rows of --native '
                             '(the Pyodide ratio keeps the --native records it was measured against)')
    parser.add_argument('--replace', nargs='*', default=(),
                        help='newer native measurements of any operation that replace the rows of the same '
                             'template and operation (applied after --replace-search; a later file wins)')
    args = parser.parse_args(argv)
    native, environments = load(args.native)
    with open(args.pyodide, encoding='utf-8') as handle:
        browser = json.load(handle)
    by_case = {(r['template'], r['operation']): r for r in native}
    ratios = []
    for record in browser['records']:
        base = by_case.get((record['template'], record['operation']))
        if base and record['status'] == base['status'] == 'complete' and base['wall_s'] > 0:
            ratios.append(dict(template=record['template'], operation=record['operation'],
                               native_s=base['wall_s'], pyodide_s=record['wall_s'],
                               ratio=round(record['wall_s'] / base['wall_s'], 2),
                               same_mesh_points=record['mesh_points_max'] == base['mesh_points_max'],
                               wasm_heap_mib=record['wasm_heap_mib']))
    factor = statistics.median(r['ratio'] for r in ratios)
    worst = max(r['ratio'] for r in ratios)
    if args.replace_search:
        newer, more = load(args.replace_search)
        offset = len(environments)
        environments += more
        if {r['operation'] for r in newer} != {'search'}:
            raise SystemExit('--replace-search takes search records')
        # One record per template in each file; a later file replaces an earlier one's record
        # (a template measured again after a rule change, e.g. the refined-mesh correction).
        latest = {}
        for r in newer:
            if (r['template'], r['source']) in {(t, l['source']) for t, l in latest.items()}:
                raise SystemExit('--replace-search takes one search record per template in each file')
            latest[r['template']] = r
        newer, replaced = list(latest.values()), set(latest)
        native = [r for r in native if not (r['operation'] == 'search' and r['template'] in replaced)]
        native += [dict(r, source=r['source'] + offset) for r in newer]
    if args.replace:
        newer, more = load(args.replace)
        offset = len(environments)
        environments += more
        latest = {}
        for r in newer:
            key = (r['template'], r['operation'])
            if key in latest and latest[key]['source'] == r['source']:
                raise SystemExit('--replace takes one record per template and operation in each file')
            latest[key] = r
        native = [r for r in native if (r['template'], r['operation']) not in latest]
        native += [dict(r, source=r['source'] + offset) for r in latest.values()]
    rows = []
    for record in native:
        row = {k: record.get(k) for k in ('template', 'operation', 'status', 'wall_s', 'cpu_s',
                                          'mesh_points_max', 'meshes', 'peak_rss_mib', 'evaluations', 'error')
               if record.get(k) is not None}
        row['engine'] = environments[record['source']].get('sipi_commit')
        if record.get('wall_s') is not None:
            row['browser_s_estimate'] = round(record['wall_s'] * factor, 1)
            row['browser_s_upper'] = round(record['wall_s'] * worst, 1)
            row['tier'] = tier(row['browser_s_estimate'])
        rows.append(row)
    rows.sort(key=lambda r: (r['template'], ('analyze', 'lossy', 'search').index(r['operation'])))
    extra = []
    for path in args.search:
        records, env = load([path])
        extra.append(dict(environment=env[0], records=records))
        by_template = {r['template']: r for r in records}
        for row in rows:
            other = by_template.get(row['template'])
            if row['operation'] == 'search' and other:
                row.setdefault('retries', []).append(dict(
                    tolerance_ohm=env[0].get('search_tolerance_ohm'),
                    **{k: other.get(k) for k in ('status', 'wall_s', 'evaluations', 'mesh_points_max', 'error')
                       if other.get(k) is not None}))
    out = dict(schema='sipi.web-cost-table/1', rule=RULE, tiers={n: l for n, l in TIERS[:-1]},
               pyodide_ratio=dict(median=factor, max=worst, cases=ratios, environment=browser['environment']),
               native_environments=environments, rows=rows)
    with open(args.out, 'w', encoding='utf-8') as handle:
        json.dump(out, handle, indent=1, ensure_ascii=False)
        handle.write('\n')
    if args.markdown:
        with open(args.markdown, 'w', encoding='utf-8') as handle:
            handle.write(markdown(rows))
    counts = {}
    for row in rows:
        key = (row['operation'], row.get('tier', row['status']))
        counts[key] = counts.get(key, 0) + 1
    print(json.dumps(dict(ratio_median=factor, ratio_max=worst,
                          counts={f'{o}:{t}': n for (o, t), n in sorted(counts.items())}), indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
