# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Validate refinement policy 'root' on the workbench form templates' width searches.

For each case the catalog's width search (the workbench adapter's design inputs:
resolved v2-box starting values, its search mesh and search tolerance, bounds
0.1-0.6 mm, 32 evaluations, target = the default-mesh impedance at the starting
width) runs through sipi.seek_impedance with refinement {'policy': 'root'} and,
for comparison, without it. Where the mesh allows, the corrected width is also
solved once more refined (edge_size, far_size and grade halved again) as an
independent check of "within tolerance on the refined mesh".

    PYTHONPATH=src:<galerkin>/src:<meshine>/src python tools/design_refined_root/study.py \
        --adapter <web adapter engine.py> --jobs 4 --out study.json
"""
import argparse
import importlib.util
import json
import os
import subprocess
import sys
import time

REFINE_MISS = ["asymmetric_coupled_conformal_coated_grounded_coplanar", "asymmetric_coupled_conformal_coated_microstrip", "asymmetric_coupled_conformal_coated_unbacked_coplanar", "asymmetric_coupled_coplanar_stripline", "asymmetric_coupled_grounded_coplanar", "asymmetric_coupled_layered_coplanar_stripline", "asymmetric_coupled_layered_grounded_coplanar", "asymmetric_coupled_layered_microstrip", "asymmetric_coupled_layered_stripline", "asymmetric_coupled_microstrip", "asymmetric_coupled_stripline", "asymmetric_coupled_unbacked_coplanar", "coated_grounded_coplanar", "coated_unbacked_coplanar", "conformal_coated_microstrip", "conformal_coated_unbacked_coplanar", "coupled_coated_unbacked_coplanar", "coupled_conformal_coated_grounded_coplanar", "coupled_conformal_coated_microstrip", "coupled_conformal_coated_unbacked_coplanar", "coupled_coplanar_stripline", "coupled_grounded_coplanar", "coupled_layered_stripline", "coupled_unbacked_coplanar", "layered_microstrip", "unbacked_coplanar"]
POINT_LIMIT = ["asymmetric_coupled_coated_grounded_coplanar", "asymmetric_coupled_coated_unbacked_coplanar", "coupled_layered_grounded_coplanar", "grounded_coplanar", "layered_grounded_coplanar"]
PASSING_SAMPLE = ["stripline", "microstrip", "offset_stripline", "layered_stripline", "coupled_stripline", "coupled_microstrip", "coplanar_stripline", "conformal_coated_grounded_coplanar"]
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


def setup(adapter, template):
    """The adapter's width-search inputs for the catalog starting values."""
    row = next(r for r in adapter.catalog()['templates'] if r['template'] == template)
    parameters = {p['name']: starter(p) for p in row['parameters']}
    editable = adapter.catalog_section(dict(action='catalog-document', template=template, parameters=parameters),
                                       keys={'action', 'template', 'parameters', 'mesh', 'schema'})
    design = dict(target=100., bounds=list(BOUNDS), tolerance=.1)
    if row['search_variables'][0] != 'width':
        design['variable'] = row['search_variables'][0]
    request = dict(action='design', template=template, parameters=dict(editable.parameters), design=design)
    doc = adapter.document(request)
    _, _, variable, params, factory, mesh, options = adapter.design_inputs(request, doc)
    quantity = ('z_diff_forward' if template in adapter.FORWARD_PAIR_TEMPLATES
                else 'z_diff' if template in adapter.PAIR_TEMPLATES else 'z0')
    start = editable.analyze()
    target = (float(start.z_diff_forward) if quantity == 'z_diff_forward' else
              float(start.even_odd()['z_diff']) if quantity == 'z_diff' else float(start.z0))
    return (lambda value: factory(**{**params, variable: value})), mesh, options, quantity, target


def impedance(line, quantity):
    if quantity == 'z_diff_forward':
        return float(line.z_diff_forward)
    return float(line.even_odd()['z_diff']) if quantity == 'z_diff' else float(line.z0)


def run(adapter_path, template, tolerance):
    import sipi
    adapter = load_adapter(adapter_path)
    factory, mesh, options, quantity, target = setup(adapter, template)
    record = dict(template=template, target=target, tolerance=tolerance,
                  search_tolerance=options.get('search_tolerance'))
    for name, refinement in (('check', None), ('root', dict(policy='root'))):
        start = time.perf_counter()
        try:
            result = sipi.seek_impedance(factory, BOUNDS, target, quantity=quantity, tolerance=tolerance,
                                         mesh=mesh, max_evaluations=32, refinement=refinement, **options)
            out = dict(status='complete', width=result.parameter, impedance=result.impedance,
                       refined_impedance=result.refined_impedance,
                       refined_error=abs(result.refined_impedance - target),
                       evaluations=len(result.history),
                       root_steps=sum(row.stage == 'root' for row in result.history),
                       basis=result.basis, search_width=result.search_parameter)
        except sipi.GoalSeekError as exc:
            result = None
            out = dict(status='failed', error=str(exc)[:240], evaluations=len(exc.history),
                       stage=getattr(exc, 'stage', None))
        out['seconds'] = round(time.perf_counter() - start, 1)
        record[name] = out
        if name == 'root' and result is not None:
            # Independent check: one more refinement at the corrected width.
            section = factory(result.parameter)
            finer = section.mesh_settings(**result.document.mesh_options)
            for key in ('edge_size', 'far_size', 'grade'):
                finer[key] /= 4
            start = time.perf_counter()
            try:
                value = impedance(section.analyze(**finer), quantity)
                record['finer'] = dict(impedance=value, error=abs(value - target),
                                       seconds=round(time.perf_counter() - start, 1))
            except Exception as exc:  # the point limit is expected on large sections
                record['finer'] = dict(status=type(exc).__name__, error_text=str(exc)[:120])
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--adapter', required=True)
    parser.add_argument('--tolerance', type=float, default=.1)
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--templates', nargs='*')
    parser.add_argument('--case')
    parser.add_argument('--out')
    args = parser.parse_args(argv)
    if args.case:
        print(json.dumps(run(args.adapter, args.case, args.tolerance)))
        return 0
    from concurrent.futures import ThreadPoolExecutor
    templates = args.templates or (REFINE_MISS + POINT_LIMIT + PASSING_SAMPLE)
    env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')

    def one(template):
        done = subprocess.run([sys.executable, os.path.abspath(__file__), '--adapter', args.adapter,
                               '--tolerance', str(args.tolerance), '--case', template],
                              env=env, capture_output=True, text=True)
        lines = [line for line in done.stdout.splitlines() if line.startswith('{')]
        record = json.loads(lines[-1]) if lines else dict(template=template, error=done.stderr[-400:])
        record['group'] = ('refine miss' if template in REFINE_MISS else
                           'point limit' if template in POINT_LIMIT else 'passing')
        print(json.dumps(record), flush=True)
        return record
    with ThreadPoolExecutor(args.jobs) as pool:
        records = list(pool.map(one, templates))
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as handle:
            json.dump(dict(schema='sipi.refined-root-study/1', records=records), handle, indent=1)
            handle.write('\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
