# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Measure refined cross-section meshes with the point limit lifted (max_points=None).

For every registered template, with the catalog's starting values and the v2
default box (as the web app builds a new design, tools/web_cost/measure.py),
each case runs in a fresh Python process with one BLAS thread:

- ``default``: the section's own mesh (default limit);
- ``refined``: edge_size, far_size and grade halved, the refinement of the
  accuracy estimate and of an impedance goal, with ``max_points=None``.

Each record keeps the point count, wall seconds of mesh plus line parameters,
and peak resident memory of the process; a case that passes the address-space
cap (--memory-gib, default 12) or the time cap (--timeout, default 1800 s) is
recorded with its error. With --conductors thick, a conductor thickness that
starts at 0 is 35 um.

    PYTHONPATH=src:<galerkin>/src:<meshine>/src python tools/point_limit/measure.py \\
        --out lifted.json --jobs 2
    python tools/point_limit/measure.py --summary lifted.json

This is a measurement tool, not a test: it changes no engine code and is not
part of the required checks.
"""
import argparse
import json
import os
import platform
import resource
import subprocess
import sys
import time
import warnings

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ADAPTER = os.path.join(ROOT, 'workbench', 'desktop', 'engine.py')
DEFAULT_LIMIT = 300_000


def _web_cost():
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'web_cost'))
    import measure as web_cost
    return web_cost


def section(template, thick):
    """The catalog document's cross-section, as the web app builds a new design."""
    web_cost = _web_cost()
    adapter = web_cost.load_adapter(ADAPTER)
    row = next(r for r in adapter.catalog()['templates'] if r['template'] == template)
    parameters = {p['name']: web_cost.starter(p) for p in row['parameters']}
    if thick:
        parameters.update({k: 35e-6 for k, v in parameters.items()
                           if k.endswith('thickness') and not k.startswith('coating') and v == 0})
    base = dict(action='catalog-document', template=template, parameters=parameters)
    return adapter.catalog_section(base, keys={'action', 'template', 'parameters', 'mesh', 'schema'}).cross_section


def run_case(template, thick):
    """One case in this process; prints its JSON record."""
    import numpy  # noqa: F401  (imports before the clock)
    from sipi import MeshPointLimitWarning
    cross = section(template, thick)
    settings = cross.section.mesh_settings(**cross.mesh_options)
    record = dict(template=template, box=[float(cross.section.width), float(cross.section.height)])
    refined = dict(settings, edge_size=settings['edge_size'] / 2, far_size=settings['far_size'] / 2,
                   grade=settings['grade'] / 2)
    if 'corner_size' in settings:
        refined['corner_size'] = settings['corner_size'] / 2
    for label, options, limit in (('default', settings, {}), ('refined', refined, dict(max_points=None))):
        start = time.perf_counter()
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('ignore', MeshPointLimitWarning)
                meshed = cross.section.mesh(**options, **limit)
            meshed.line_parameters()
            record[label] = dict(points=int(meshed.mesh.num_nodes), seconds=time.perf_counter() - start)
            del meshed
        except MemoryError as exc:
            record[label] = dict(error=f'MemoryError: {exc}'[:200], seconds=time.perf_counter() - start)
        except Exception as exc:
            record[label] = dict(error=f'{type(exc).__name__}: {exc}'[:200], seconds=time.perf_counter() - start)
        record[label]['peak_rss_mib'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    print(json.dumps(record))


def spawn(template, args):
    cap = int(args.memory_gib * 1024 ** 3)
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
    command = [sys.executable, os.path.abspath(__file__), '--case', template]
    if args.conductors == 'thick':
        command.append('--thick')
    try:
        done = subprocess.run(command, env=env, capture_output=True, text=True, timeout=args.timeout,
                              preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_AS, (cap, cap)))
    except subprocess.TimeoutExpired:
        return dict(template=template, error=f'timeout {args.timeout} s')
    if done.returncode != 0 or not done.stdout.strip():
        return dict(template=template, error=f'exit {done.returncode}: {done.stderr[-300:]}')
    return json.loads(done.stdout.strip().splitlines()[-1])


def environment():
    import numpy
    import scipy
    import sipi
    import meshine
    head = subprocess.run(['git', '-C', ROOT, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    with open(os.path.join(ROOT, 'dependencies.json'), encoding='utf-8') as fh:
        pin = json.load(fh)['development_source']['commit']
    return dict(sipi_commit=head, openphysics_pin=pin, sipi=sipi.__version__, python=platform.python_version(),
                numpy=numpy.__version__, scipy=scipy.__version__, meshine_path=os.path.relpath(meshine.__file__, ROOT),
                platform=platform.platform(), cpus=os.cpu_count())


def summary(path):
    data = json.load(open(path, encoding='utf-8'))
    rows = data['cases']
    ok = [r for r in rows if 'points' in r.get('refined', {})]
    over = [r for r in ok if r['refined']['points'] > DEFAULT_LIMIT]
    failed = [r for r in rows if r not in ok]
    lines = [f"cases {len(rows)}, refined with the limit lifted: {len(ok)}, failed: {len(failed)}",
             f"refined above {DEFAULT_LIMIT:,} points: {len(over)}"]
    if ok:
        top = max(ok, key=lambda r: r['refined']['points'])
        lines.append('largest refined: %s %d points, %.0f s, %.0f MiB' % (
            top['template'], top['refined']['points'], top['refined']['seconds'], top['refined']['peak_rss_mib']))
    lines.append('| template | default points | refined points | refined s | peak MiB |')
    lines.append('|---|---:|---:|---:|---:|')
    for r in sorted(over, key=lambda r: -r['refined']['points']):
        lines.append('| %s | %d | %d | %.0f | %.0f |' % (r['template'], r['default']['points'], r['refined']['points'],
                     r['refined']['seconds'], r['refined']['peak_rss_mib']))
    for r in failed:
        lines.append('failed: %s %s' % (r['template'], r.get('error') or r.get('refined', {}).get('error')))
    print('\n'.join(lines))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--out')
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--memory-gib', type=float, default=12.)
    parser.add_argument('--timeout', type=int, default=1800)
    parser.add_argument('--conductors', choices=['catalog', 'thick'], default='catalog')
    parser.add_argument('--case')
    parser.add_argument('--thick', action='store_true')
    parser.add_argument('--summary')
    parser.add_argument('templates', nargs='*')
    args = parser.parse_args(argv)
    if args.case:
        return run_case(args.case, args.thick)
    if args.summary:
        return summary(args.summary)
    from concurrent.futures import ThreadPoolExecutor
    from sipi._template_registry import _TEMPLATES
    names = args.templates or list(_TEMPLATES)
    with ThreadPoolExecutor(args.jobs) as pool:
        cases = list(pool.map(lambda t: spawn(t, args), names))
    out = dict(schema='sipi.point-limit-measure/1', conductors=args.conductors, memory_gib=args.memory_gib,
               timeout_s=args.timeout, environment=environment(), cases=cases)
    with open(args.out, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1)
        fh.write('\n')
    summary(args.out)


if __name__ == '__main__':
    main()
