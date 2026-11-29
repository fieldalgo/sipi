# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Research measurements around the width search (no engine or adapter change).

precheck   Full catalog width searches with and without an adapter-side
           pre-check: before searching, solve the search and refined meshes
           at the middle of the bounds; stop when the drift makes the check
           certain to fail (|drift| > tolerance + search_tolerance).
reroot     For searches whose refined check fails, keep the refined mesh and
           correct the width by secant steps (slope from the search history)
           until the refined impedance is within tolerance; counts the extra
           refined solves and their time.
meshes     Candidate search meshes (the adapter's, far_size x2, x4, and
           far_size x2 with edge_size x2) at 0.1, 0.3 and 0.6 mm: search and
           refined points and the drift at 0.3 mm.

    PYTHONPATH=src:<galerkin>/src:<meshine>/src python tools/width_search/studies.py \\
        precheck --adapter <engine.py> --drift tools/width_search/results/drift.json --out precheck.json
"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drift as tools  # noqa: E402

SUCCESS = ('stripline', 'microstrip', 'offset_stripline', 'layered_stripline', 'coupled_stripline')
FAILURE = ('asymmetric_coupled_stripline', 'asymmetric_coupled_microstrip', 'unbacked_coplanar',
           'layered_microstrip', 'coupled_layered_stripline')
REROOT = ('asymmetric_coupled_stripline', 'unbacked_coplanar', 'coupled_conformal_coated_grounded_coplanar')
MESH_CASES = ('grounded_coplanar', 'layered_grounded_coplanar', 'coupled_layered_grounded_coplanar',
              'asymmetric_coupled_coated_grounded_coplanar', 'asymmetric_coupled_coated_unbacked_coplanar',
              'coated_microstrip', 'coupled_coated_unbacked_coplanar')


def request_for(adapter, template, target, tolerance):
    request = tools.search_request(adapter, template)
    request['design'].update(target=target, tolerance=tolerance)
    return request


def search(adapter, request):
    import sipi
    start = time.perf_counter()
    try:
        reply = adapter.execute(request)
        return dict(status='complete', seconds=time.perf_counter() - start,
                    width=reply['design'].get('width', reply['design'].get('parameter')),
                    evaluations=len(reply['design']['history']))
    except sipi.GoalSeekError as exc:
        return dict(status='failed', seconds=time.perf_counter() - start, error=str(exc)[:120],
                    history=[vars(h) for h in exc.history])


def precheck_case(adapter, template, target, tolerance):
    request = request_for(adapter, template, target, tolerance)
    _, _, _, _, _, tol, stol = tools.search_setup(adapter, request)
    plain = search(adapter, request)
    start = time.perf_counter()
    middle = sum(tools.BOUNDS) / 2
    row = tools.refinement_drift(adapter, request, [middle])[0]
    verdict = tools.required_tolerance(row['drift'], stol, tol) if 'drift' in row else dict(verdict='point limit')
    checked = time.perf_counter() - start
    stop = verdict['verdict'] in ('fail', 'point limit')
    with_check = dict(stopped=stop, precheck_seconds=round(checked, 1),
                      seconds=round(checked + (0 if stop else plain['seconds']), 1))
    return dict(template=template, target=target, tolerance=tol, search_tolerance=stol,
                drift_at_middle=row.get('drift'), verdict=verdict['verdict'],
                without=dict(status=plain['status'], seconds=round(plain['seconds'], 1)),
                with_precheck=with_check,
                wrong_stop=stop and plain['status'] == 'complete')


def reroot_case(adapter, template, target, tolerance):
    request = request_for(adapter, template, target, tolerance)
    factory, params, variable, mesh, quantity, tol, stol = tools.search_setup(adapter, request)
    first = search(adapter, request)
    out = dict(template=template, target=target, tolerance=tol, search_tolerance=stol,
               search=dict(status=first['status'], seconds=round(first['seconds'], 1)))
    if first['status'] == 'complete':
        return dict(out, note='search passed; nothing to re-root')
    history = first['history']
    points = [h for h in history if h['stage'] == 'search']
    x = history[-1]['parameter']
    z = history[-1]['impedance']
    # Slope of impedance with width from the last two distinct search points.
    a, b = sorted(points[-2:], key=lambda h: h['parameter'])
    slope = (b['impedance'] - a['impedance']) / (b['parameter'] - a['parameter'])
    steps, start = [], time.perf_counter()
    while abs(z - target) > tol and len(steps) < 6:
        x = x - (z - target) / slope
        section = factory(**{**params, variable: x})
        fine = section.mesh_settings(**mesh)
        for key in ('edge_size', 'far_size', 'grade'):
            fine[key] /= 2
        result = tools.solve(section, fine)
        if 'line' not in result:
            steps.append(dict(width=x, error=result['error']))
            break
        new = tools.impedance(result['line'], quantity)
        if len(steps) or True:
            previous = steps[-1] if steps else dict(width=history[-1]['parameter'], z=history[-1]['impedance'])
            if previous['width'] != x:
                slope = (new - previous['z']) / (x - previous['width'])
        z = new
        steps.append(dict(width=x, z=z, seconds=result['seconds'], points=result['points']))
    return dict(out, refined_solves=len(steps), reroot_seconds=round(time.perf_counter() - start, 1),
                found=abs(z - target) <= tol, search_width=history[-1]['parameter'], width=x,
                width_change_um=round((x - history[-1]['parameter']) * 1e6, 3), steps=steps)


def mesh_case(adapter, template):
    request = tools.search_request(adapter, template)
    _, _, _, mesh, _, _, _ = tools.search_setup(adapter, request)
    candidates = {
        'adapter (far/4)': dict(mesh),
        'far x2 (far/2)': dict(mesh, far_size=mesh['far_size'] * 2),
        'far x4 (default far)': dict(mesh, far_size=mesh['far_size'] * 4),
        'far x2, edge x2': dict(mesh, far_size=mesh['far_size'] * 2, edge_size=mesh['edge_size'] * 2),
    }
    out = dict(template=template, candidates={})
    for name, options in candidates.items():
        rows = tools.refinement_drift(adapter, request, (tools.BOUNDS[0], .3e-3, tools.BOUNDS[1]), mesh=options)
        start = rows[1]
        out['candidates'][name] = dict(
            search_points_max=max(r['search'].get('points', 0) for r in rows),
            refined_points_max=max((r['refined'].get('points', 0) for r in rows), default=0),
            refined_over_limit=[r['width'] for r in rows if 'error' in r['refined']],
            drift_at_0_3mm=start.get('drift'),
            search_seconds_0_3mm=start['search'].get('seconds'),
            refined_seconds_0_3mm=start['refined'].get('seconds'),
            z_refined_0_3mm=start['refined'].get('z'))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('study', choices=('precheck', 'reroot', 'meshes'))
    parser.add_argument('--adapter', required=True)
    parser.add_argument('--drift', default=os.path.join(HERE, 'results', 'drift.json'),
                        help='drift.json; targets are its default-mesh impedance at the starting width')
    parser.add_argument('--tolerance', type=float, default=.1)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--out')
    parser.add_argument('--case')
    args = parser.parse_args(argv)
    targets = {r['template']: r['start']['default']['z'] for r in json.load(open(args.drift))['records']
               if 'start' in r}
    if args.case:
        adapter = tools.load_adapter(args.adapter)
        if args.study == 'precheck':
            record = precheck_case(adapter, args.case, targets[args.case], args.tolerance)
        elif args.study == 'reroot':
            record = reroot_case(adapter, args.case, targets[args.case], args.tolerance)
        else:
            record = mesh_case(adapter, args.case)
        print(json.dumps(record))
        return 0
    cases = (SUCCESS + FAILURE if args.study == 'precheck' else REROOT if args.study == 'reroot' else MESH_CASES)
    env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
    from concurrent.futures import ThreadPoolExecutor

    def one(template):
        tolerance = args.tolerance
        if args.study == 'reroot' and template == 'coupled_conformal_coated_grounded_coplanar':
            tolerance = .5  # fails even at 0.5 ohm
        done = subprocess.run([sys.executable, os.path.abspath(__file__), args.study, '--adapter', args.adapter,
                               '--drift', args.drift, '--tolerance', str(tolerance), '--case', template],
                              env=env, capture_output=True, text=True)
        lines = [l for l in done.stdout.splitlines() if l.startswith('{')]
        record = json.loads(lines[-1]) if lines else dict(template=template, error=done.stderr[-500:])
        print(json.dumps(record), flush=True)
        return record
    with ThreadPoolExecutor(args.jobs) as pool:
        records = list(pool.map(one, cases))
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as handle:
            json.dump(dict(schema=f'sipi.width-search-{args.study}/1', records=records), handle, indent=1)
            handle.write('\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
