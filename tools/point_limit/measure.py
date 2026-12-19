# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Measure refined cross-section meshes with the point limit lifted (max_points=None).

For every registered template, with the catalog's starting values and the v2
default box (as the web app builds a new design, tools/web_cost/measure.py),
each case runs in a fresh Python process with one BLAS thread:

Starting values are those of the catalog view, read from workbench/ui/catalog.js
itself (STARTERS, TEMPLATE_STARTERS and the order of starter()), so a template with
its own starting values, such as cutout_reference_microstrip, is built as there.

- ``default``: the section's own mesh (default limit);
- ``refined``: edge_size, far_size and grade halved, the refinement of the
  accuracy estimate and of an impedance goal, with ``max_points=None``.

Each record keeps the point count, wall seconds of mesh plus line parameters,
and peak resident memory of the process; a case that passes the address-space
cap (--memory-gib, default 12; Linux only, 0 for none) or the time cap
(--timeout, default 1800 s) is recorded with its error. Peak memory is
ru_maxrss on Linux (KiB) and macOS (bytes) and the peak working set on Windows. With --conductors thick, a conductor thickness that
starts at 0 is 35 um.

    PYTHONPATH=src:<galerkin>/src:<meshine>/src python tools/point_limit/measure.py \\
        --out lifted.json --jobs 2
    python tools/point_limit/measure.py --summary lifted.json
    python tools/point_limit/measure.py --compare linux.json macos.json windows.json

This is a measurement tool, not a test: it changes no engine code and is not
part of the required checks.
"""
import argparse
import json
import os
import platform
try:
    import resource
except ImportError:  # Windows
    resource = None
import subprocess
import sys
import time
import warnings

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ADAPTER = os.path.join(ROOT, 'workbench', 'desktop', 'engine.py')
CATALOG_JS = os.path.join(ROOT, 'workbench', 'ui', 'catalog.js')
LENGTH_KINDS = ('length', 'signed_length')
DEFAULT_LIMIT = 300_000


def peak_rss_mib():
    """Peak resident memory of this process in MiB."""
    if resource is not None:
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return peak / 2 ** 20 if sys.platform == 'darwin' else peak / 1024   # bytes on macOS, KiB on Linux
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD),
                    ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),
                    ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t), ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                    ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t)]
    counters = Counters(cb=ctypes.sizeof(Counters))
    # Declared types: without them ctypes passes the pseudo-handle as a 32-bit int and the call
    # fails on 64-bit Windows (every reading was None in Platform fingerprint run 50351717153).
    current = ctypes.windll.kernel32.GetCurrentProcess
    current.argtypes, current.restype = [], wintypes.HANDLE
    info = ctypes.windll.psapi.GetProcessMemoryInfo
    info.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    info.restype = wintypes.BOOL
    if not info(current(), ctypes.byref(counters), counters.cb):
        return None
    return counters.PeakWorkingSetSize / 2 ** 20


def capped(args):
    """Whether the address-space cap applies: Linux only (macOS does not enforce RLIMIT_AS)."""
    return args.memory_gib > 0 and sys.platform.startswith('linux')


def _web_cost():
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'web_cost'))
    import measure as web_cost
    return web_cost


def _object_literal(source, name):
    """The JavaScript object literal assigned to ``const <name> =`` (nested objects, quoted
    string values, bare keys), as a dict. Fails loudly when the declaration is missing."""
    import re
    match = re.search(r'\bconst\s+' + name + r'\s*=\s*\{', source)
    if not match:
        raise ValueError(f'{name} not found in {CATALOG_JS}')
    start = match.end() - 1
    depth = 0
    for end in range(start, len(source)):
        depth += {'{': 1, '}': -1}.get(source[end], 0)
        if depth == 0:
            break
    text = source[start:end + 1]
    text = re.sub(r"'([^'\\]*)'", lambda m: json.dumps(m.group(1)), text)       # 'x' -> "x"
    text = re.sub(r'([{,]\s*)([A-Za-z_]\w*)\s*:', r'\1"\2":', text)             # bare keys
    return json.loads(text)


def catalog_starters(path=CATALOG_JS):
    """(STARTERS, TEMPLATE_STARTERS) of the catalog view, values as its text (mm for lengths)."""
    with open(path, encoding='utf-8') as fh:
        source = fh.read()
    return _object_literal(source, 'STARTERS'), _object_literal(source, 'TEMPLATE_STARTERS')


def starter(parameter, template, starters, template_starters):
    """The SI value the catalog view sends for a new design: starter() of catalog.js, then
    catalogRequest()'s conversion (lengths are entered in mm and sent in metres)."""
    length = parameter['kind'] in LENGTH_KINDS
    own = template_starters.get(template, {})
    if parameter['name'] in own:
        text = own[parameter['name']]
    elif parameter['nullable']:
        return None
    elif parameter['default'] is not None:
        default = parameter['default']
        text = f'{default * 1e3:.12g}' if length else str(default)
    elif parameter['name'] in starters:
        text = starters[parameter['name']]
    elif parameter['kind'] == 'relative_permittivity':
        text = '3.5' if parameter['name'].startswith('coating') else '4'
    elif parameter['kind'] == 'loss_tangent':
        text = '0'
    else:
        text = '0.1' if length else '1'
    number = float(text)
    return number * 1e-3 if length else number


def catalog_parameters(row, starters=None, template_starters=None):
    """Every parameter of a catalog row with its catalog starting value."""
    if starters is None:
        starters, template_starters = catalog_starters()
    return {p['name']: starter(p, row['template'], starters, template_starters) for p in row['parameters']}


def section(template, thick):
    """The catalog document's cross-section, as the web app builds a new design."""
    web_cost = _web_cost()
    adapter = web_cost.load_adapter(ADAPTER)
    row = next(r for r in adapter.catalog()['templates'] if r['template'] == template)
    parameters = catalog_parameters(row)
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
        record[label]['peak_rss_mib'] = peak_rss_mib()
    print(json.dumps(record))


def spawn(template, args):
    cap = int(args.memory_gib * 1024 ** 3)
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
    command = [sys.executable, os.path.abspath(__file__), '--case', template]
    if args.conductors == 'thick':
        command.append('--thick')
    limit = dict(preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_AS, (cap, cap))) if capped(args) else {}
    try:
        done = subprocess.run(command, env=env, capture_output=True, text=True, timeout=args.timeout, **limit)
    except subprocess.TimeoutExpired:
        return dict(template=template, error=f'timeout {args.timeout} s')
    if done.returncode != 0 or not done.stdout.strip():
        return dict(template=template, error=f'exit {done.returncode}: {done.stderr[-300:]}')
    return json.loads(done.stdout.strip().splitlines()[-1])


def _where(path):
    """A module path relative to the checkout, or 'outside the checkout: <parent>/<package>' (any drive)."""
    path = os.path.abspath(path)
    try:
        relative = os.path.relpath(path, ROOT)
    except ValueError:  # Windows: another drive than the checkout
        relative = None
    if relative is None or relative.startswith('..'):
        return 'outside the checkout: ' + os.path.basename(os.path.dirname(os.path.dirname(path))) + '/' + \
            os.path.basename(os.path.dirname(path))
    return relative.replace(os.sep, '/')


def environment():
    import numpy
    import scipy
    import sipi
    import meshine
    head = subprocess.run(['git', '-C', ROOT, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    with open(os.path.join(ROOT, 'dependencies.json'), encoding='utf-8') as fh:
        pin = json.load(fh)['development_source']['commit']
    return dict(sipi_commit=head, openphysics_pin=pin, sipi=sipi.__version__, python=platform.python_version(),
                numpy=numpy.__version__, scipy=scipy.__version__, meshine_path=_where(meshine.__file__),
                platform=platform.platform(), cpus=os.cpu_count())


def _mib(record):
    value = record.get('peak_rss_mib')
    return '–' if value is None else '%.0f' % value


def compare(paths):
    """Point counts per template across result files (one per platform), and time/memory ranges."""
    runs = []
    for path in paths:
        data = json.load(open(path, encoding='utf-8'))
        runs.append((data['environment']['platform'], {r['template']: r for r in data['cases']}))
    every = set().union(*(cases for _, cases in runs))
    names = sorted(set.intersection(*(set(cases) for _, cases in runs)))
    same, differ = 0, []
    for name in names:
        counts = [tuple(cases.get(name, {}).get(k, {}).get('points') for k in ('default', 'refined')) for _, cases in runs]
        if len(set(counts)) == 1:
            same += 1
        else:
            differ.append((name, counts))
    lines = ['platforms: ' + '; '.join(p for p, _ in runs),
             f'templates with the same default and refined point counts on every platform: {same} of {len(names)}'
             + (f' (missing from some files: {len(every) - len(names)})' if len(every) > len(names) else '')]
    for name, counts in differ:
        lines.append(f'differ: {name} ' + ', '.join(f'{p.split("-")[0]} {c}' for (p, _), c in zip(runs, counts)))
    for platform, cases in runs:
        ok = [r['refined'] for r in cases.values() if 'points' in r.get('refined', {})]
        over = [r for r in ok if r['points'] > DEFAULT_LIMIT]
        mem = [r['peak_rss_mib'] for r in over if r.get('peak_rss_mib') is not None]
        lines.append('%s: refined %d, above %d: %d, their seconds %.0f-%.0f, peak MiB %s' % (
            platform, len(ok), DEFAULT_LIMIT, len(over), min((r['seconds'] for r in over), default=0),
            max((r['seconds'] for r in over), default=0), '%.0f-%.0f' % (min(mem), max(mem)) if mem else '–'))
    print('\n'.join(lines))


def _environment_or_error():
    """environment(), or its error: a metadata failure must not discard measured cases."""
    try:
        return environment()
    except Exception as exc:
        return dict(error=f'{type(exc).__name__}: {exc}'[:300])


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
        lines.append('largest refined: %s %d points, %.0f s, %s MiB' % (
            top['template'], top['refined']['points'], top['refined']['seconds'], _mib(top['refined'])))
    lines.append('| template | default points | refined points | refined s | peak MiB |')
    lines.append('|---|---:|---:|---:|---:|')
    for r in sorted(over, key=lambda r: -r['refined']['points']):
        lines.append('| %s | %d | %d | %.0f | %s |' % (r['template'], r['default']['points'], r['refined']['points'],
                     r['refined']['seconds'], _mib(r['refined'])))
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
    parser.add_argument('--compare', nargs='+', metavar='RESULT')
    parser.add_argument('templates', nargs='*')
    args = parser.parse_args(argv)
    if args.case:
        return run_case(args.case, args.thick)
    if args.summary:
        return summary(args.summary)
    if args.compare:
        return compare(args.compare)
    from concurrent.futures import ThreadPoolExecutor
    from sipi._template_registry import _TEMPLATES
    names = args.templates or list(_TEMPLATES)
    with ThreadPoolExecutor(args.jobs) as pool:
        cases = list(pool.map(lambda t: spawn(t, args), names))
    out = dict(schema='sipi.point-limit-measure/1', conductors=args.conductors,
               memory_gib=args.memory_gib if capped(args) else None,
               timeout_s=args.timeout, environment=_environment_or_error(), cases=cases)
    with open(args.out, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1)
        fh.write('\n')
    summary(args.out)


if __name__ == '__main__':
    main()
