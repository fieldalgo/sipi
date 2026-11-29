# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Measure the width-search refinement drift of each workbench form template.

A width search (``sipi.seek_impedance`` through the workbench adapter's
``design`` action) finds the width on its search mesh and then requires a
refined mesh (edge_size, far_size and grade halved) to meet the same
tolerance. The check fails when |Z_refined - Z_search| plus the search
residual exceeds the tolerance. This tool solves, for each template at the
catalog starting values, the default mesh, the adapter's search mesh and the
refined mesh at the starting width and at both search bounds, and records the
impedances, the drift and the mesh points (or the point-limit stage).

    PYTHONPATH=src:<galerkin>/src:<meshine>/src python tools/width_search/drift.py \
        --adapter <web adapter engine.py> --jobs 4 --out drift.json
"""
import argparse
import json
import os
import subprocess
import sys
import time

import importlib.util

BOUNDS = (.1e-3, .6e-3)
LENGTH_KINDS = ('length', 'signed_length')
# Port of STARTERS and starter() in the web branch's workbench/ui/catalog.js (mm).
STARTERS = dict(width=.3, left_width=.3, right_width=.25, lower_width=.3, upper_width=.3,
                lower_top_width=.28, upper_top_width=.28, gap=.2, ground_gap=.2, ground_width=1,
                substrate_height=.2, plane_spacing=1, lower_height=.2, upper_height=.3,
                gap_lower_height=.1, trace_height=.3, thickness=.035, left_thickness=.035,
                right_thickness=.035, lower_thickness=.035, upper_thickness=.035,
                coating_height=.05, coating_thickness=.02, offset=0)


def starter(parameter):
    """Starting value in SI units, as the catalog view fills a new design."""
    if parameter['nullable']:
        return None
    length = parameter['kind'] in LENGTH_KINDS
    if parameter['default'] is not None:
        return parameter['default']
    if parameter['name'] in STARTERS:
        value = STARTERS[parameter['name']]
    elif parameter['kind'] == 'relative_permittivity':
        value = 3.5 if parameter['name'].startswith('coating') else 4
    elif parameter['kind'] == 'loss_tangent':
        value = 0
    else:
        value = .1 if length else 1
    return value * 1e-3 if length else value


def load_adapter(path):
    spec = importlib.util.spec_from_file_location('web_adapter', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def search_request(adapter, template):
    """The catalog view's width-search request (resolved v2 parameters), or None."""
    row = next(r for r in adapter.catalog()['templates'] if r['template'] == template)
    if not row['search_variables']:
        return None
    parameters = {p['name']: starter(p) for p in row['parameters']}
    editable = adapter.catalog_section(dict(action='catalog-document', template=template, parameters=parameters),
                                       keys={'action', 'template', 'parameters', 'mesh', 'schema'})
    design = dict(target=100., bounds=list(BOUNDS), tolerance=.1)
    if row['search_variables'][0] != 'width':
        design['variable'] = row['search_variables'][0]
    return dict(action='design', template=template, parameters=dict(editable.parameters), design=design)


def solve(section, mesh):
    import sipi
    from sipi.design import MeshSizeLimitError
    points = []
    original = sipi.CrossSection.mesh

    def counted(self, *a, **k):
        field = original(self, *a, **k)
        points.append(len(field.mesh.nodes))
        return field
    sipi.CrossSection.mesh = counted
    start = time.perf_counter()
    try:
        line = section.analyze(**mesh)
        return dict(line=line, points=points[-1], seconds=round(time.perf_counter() - start, 2))
    except MeshSizeLimitError as exc:
        return dict(error=f'point limit: {str(exc)[:160]}', seconds=round(time.perf_counter() - start, 2))
    finally:
        sipi.CrossSection.mesh = original


def impedance(line, quantity):
    if quantity == 'z_diff_forward':
        return float(line.z_diff_forward)
    return float(line.even_odd()['z_diff']) if quantity == 'z_diff' else float(line.z0)


def search_setup(adapter, request):
    """(factory, params, variable, search mesh, quantity, tolerance, search_tolerance) of a design request."""
    doc = adapter.document(request)
    settings, asymmetric, variable, params, factory, mesh, options = adapter.design_inputs(request, doc)
    template = request['template']
    quantity = ('z_diff_forward' if template in adapter.FORWARD_PAIR_TEMPLATES
                else 'z_diff' if template in adapter.PAIR_TEMPLATES else 'z0')
    tolerance = settings.get('tolerance', .1)
    return factory, params, variable, mesh, quantity, tolerance, options.get('search_tolerance', tolerance)


def refinement_drift(adapter, request, widths, *, mesh=None):
    """Search-mesh and refined-mesh impedance at each width, as the search would check it.

    request is the adapter's ``design`` request; mesh optionally replaces the
    search mesh the adapter would build (a dict of mesh_settings options, or a
    callable taking the default settings and returning them). Returns one dict
    per width with the search and refined impedance (or the point-limit error),
    their mesh points and seconds, and drift = refined - search.
    """
    factory, params, variable, search_mesh, quantity, _, _ = search_setup(adapter, request)
    rows = []
    for value in widths:
        section = factory(**{**params, variable: value})
        if mesh is None:
            search = section.mesh_settings(**search_mesh)
        elif callable(mesh):
            search = section.mesh_settings(**mesh(section.mesh_settings()))
        else:
            search = section.mesh_settings(**mesh)
        fine = dict(search)
        for key in ('edge_size', 'far_size', 'grade'):
            fine[key] /= 2
        row = dict(width=value)
        for name, options in (('search', search), ('refined', fine)):
            result = solve(section, options)
            row[name] = (dict(z=impedance(result['line'], quantity), points=result['points'],
                              seconds=result['seconds']) if 'line' in result else result)
        if 'z' in row['search'] and 'z' in row['refined']:
            row['drift'] = row['refined']['z'] - row['search']['z']
        rows.append(row)
    return rows


def required_tolerance(drift, search_tolerance, tolerance):
    """What a measured drift means for a search with these tolerances.

    The search stops with |Z_search - target| <= search_tolerance; the check
    needs |Z_search + drift - target| <= tolerance. So the check certainly
    passes when |drift| <= tolerance - search_tolerance, certainly fails when
    |drift| > tolerance + search_tolerance, and otherwise depends on where the
    search stops. With search_tolerance = tolerance / 2 a pass is guaranteed
    from tolerance >= 2 |drift|. The drift at another width can differ.
    """
    d = abs(drift)
    verdict = ('pass' if d <= tolerance - search_tolerance else
               'fail' if d > tolerance + search_tolerance else 'depends on the stopping residual')
    return dict(drift=drift, verdict=verdict, tolerance_for_guarantee_at_half=2 * d,
                search_tolerance_for_guarantee=max(tolerance - d, 0.))


def run_template(adapter_path, template):
    adapter = load_adapter(adapter_path)
    request = search_request(adapter, template)
    if request is None:
        return dict(template=template, status='not offered')
    doc = adapter.document(request)
    settings, asymmetric, variable, params, factory, mesh, options = adapter.design_inputs(request, doc)
    quantity = ('z_diff_forward' if template in adapter.FORWARD_PAIR_TEMPLATES
                else 'z_diff' if template in adapter.PAIR_TEMPLATES else 'z0')
    out = dict(template=template, quantity=quantity, variable=variable,
               search_tolerance=options.get('search_tolerance'))
    for label, value in (('start', params[variable]), ('lower', BOUNDS[0]), ('upper', BOUNDS[1])):
        section = factory(**{**params, variable: value})
        default = section.mesh_settings()
        search = section.mesh_settings(**mesh)
        fine = dict(search)
        for key in ('edge_size', 'far_size', 'grade'):
            fine[key] /= 2
        entry = dict(width=value)
        for name, settings_ in (('default', default), ('search', search), ('refined', fine)):
            if label != 'start' and name == 'default':
                continue
            result = solve(section, settings_)
            if 'line' in result:
                entry[name] = dict(z=impedance(result['line'], quantity), points=result['points'],
                                   seconds=result['seconds'])
            else:
                entry[name] = result
        if 'z' in entry.get('search', {}) and 'z' in entry.get('refined', {}):
            entry['drift'] = entry['refined']['z'] - entry['search']['z']
        if 'z' in entry.get('default', {}) and 'z' in entry.get('refined', {}):
            entry['default_minus_refined'] = entry['default']['z'] - entry['refined']['z']
        out[label] = entry
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--adapter', required=True)
    parser.add_argument('--out')
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--templates', nargs='*')
    parser.add_argument('--case')
    args = parser.parse_args(argv)
    if args.case:
        print(json.dumps(run_template(args.adapter, args.case)))
        return 0
    from concurrent.futures import ThreadPoolExecutor
    adapter = load_adapter(args.adapter)
    templates = args.templates or sorted(adapter.TEMPLATES)
    env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')

    def one(template):
        done = subprocess.run([sys.executable, os.path.abspath(__file__), '--adapter', args.adapter,
                               '--case', template], env=env, capture_output=True, text=True)
        lines = [l for l in done.stdout.splitlines() if l.startswith('{')]
        record = json.loads(lines[-1]) if lines else dict(template=template, status='error',
                                                           error=done.stderr[-400:])
        print(json.dumps(record), flush=True)
        return record
    with ThreadPoolExecutor(args.jobs) as pool:
        records = list(pool.map(one, templates))
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as handle:
            json.dump(dict(schema='sipi.width-search-drift/1', bounds_m=BOUNDS, records=records), handle, indent=1)
            handle.write('\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
