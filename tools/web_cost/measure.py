# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Measure the cost of the web calculations for every registered template.

Each case runs in a fresh Python process pinned to one CPU with one BLAS
thread, through the workbench adapter the web app uses (``execute`` in
``workbench/desktop/engine.py``, or the file given with ``--adapter``):

- ``analyze``: ``catalog-analyze`` with the catalog's starting values
  (sipi.template-section/2, default mesh, v2 boxes);
- ``lossy``: ``saved-analyze`` of a sipi.transmission-line/8 document of that
  section, 11 frequencies from 0.1 to 10 GHz (log spaced), smooth copper
  (58 MS/m, 35 um ground), 0.1 m, default panel currents; a conductor
  thickness that starts at 0 is 35 um here, because surface loss needs finite
  conductors;
- ``search``: ``design`` (find a width), only for the templates with a workbench
  form, as the catalog view sends it: the resolved parameters, bounds
  0.1-0.6 mm, tolerance 0.1 ohm (--tolerance), target = the analyze result for the starting
  values, so every search is bracketed and starts away from its answer.

Each record keeps wall and CPU seconds, the largest mesh (points) and the number
of meshes, peak resident memory and the resident memory after imports; a search
also keeps the adapter's search mesh and its point-limit retry (``mesh_retry``,
null when the search ran once) where the adapter reports them.

    PYTHONPATH=src:<galerkin>/src:<meshine>/src python tools/web_cost/measure.py \
        --adapter workbench/desktop/engine.py --out cost.json --jobs 3

This is a measurement tool, not a test: it changes no engine code.
"""
import argparse
import importlib.util
import json
import os
import platform
try:
    import resource
except ImportError:  # Pyodide
    resource = None
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OPERATIONS = ('analyze', 'lossy', 'search')
FREQUENCIES = [float(f) for f in __import__('numpy').logspace(8, 10, 11)]
LENGTH_KINDS = ('length', 'signed_length')
# --thick-conductors: every operation uses 35 um where a conductor thickness starts at 0.
THICK = os.environ.get('SIPI_WEB_COST_THICK') == '1'
# --tolerance: width-search tolerance in ohm (the catalog view's default is 0.1).
TOLERANCE = float(os.environ.get('SIPI_WEB_COST_TOLERANCE', '0.1'))
# Port of STARTERS and starter() in workbench/ui/catalog.js (values in mm).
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


def rss_mib():
    # ru_maxrss is KiB on Linux; None where the module is missing (Pyodide).
    return None if resource is None else resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def requests(adapter, template, operation, target=None, schema=None):
    """The adapter request for one case (built before timing)."""
    row = next(r for r in adapter.catalog()['templates'] if r['template'] == template)
    parameters = {p['name']: starter(p) for p in row['parameters']}
    base = dict(action='catalog-document', template=template, parameters=parameters)
    if schema:  # 'sipi.template-section/1' measures with the v1 default boxes
        base['schema'] = schema
    # Conductor thicknesses that start at the factory's 0 (coatings are dielectric).
    thick = {k: 35e-6 for k, v in parameters.items()
             if k.endswith('thickness') and not k.startswith('coating') and v == 0}
    if THICK and thick:
        parameters.update(thick)
    if operation == 'analyze':
        return dict(base, action='catalog-analyze'), row
    editable = adapter.catalog_section(base, keys={'action', 'template', 'parameters', 'mesh', 'schema'})
    if operation == 'lossy':
        # Surface loss needs finite conductors: a conductor thickness that starts
        # at the factory's 0 is 35 um here (coatings are dielectric and unchanged).
        if thick and not THICK:
            editable = adapter.catalog_section(dict(base, parameters=dict(parameters, **thick)),
                                               keys={'action', 'template', 'parameters', 'mesh', 'schema'})
        from sipi.default_line import DefaultPanelTransmissionLineDocument
        saved = DefaultPanelTransmissionLineDocument(editable.cross_section, FREQUENCIES, materials={},
            length=.1, conductor=dict(kind='surface', conductivity=58e6, ground_thickness=35e-6,
                                      relative_permeability=1., roughness=dict(kind='smooth')))
        return dict(action='saved-analyze', text=saved.dumps()), row
    if not row['search_variables']:
        return None, row
    variable = row['search_variables'][0]
    design = dict(target=target, bounds=[.1e-3, .6e-3], tolerance=TOLERANCE)
    if variable != 'width':
        design['variable'] = variable
    return dict(action='design', template=template, parameters=dict(editable.parameters), design=design), row


def impedance(line, quantity):
    if quantity == 'z_diff_forward':
        return line['z_diff_forward']
    return line['z_diff'] if quantity == 'z_diff' else line['z0']


def run_case(adapter_path, template, operation, target, schema=None):
    """Run one case in this process and return its record."""
    import numpy  # noqa: F401  (imports before the baseline)
    import sipi
    adapter = load_adapter(adapter_path)
    meshes = []
    original = sipi.CrossSection.mesh

    def counted(self, *args, **kwargs):
        field = original(self, *args, **kwargs)
        meshes.append(len(field.mesh.nodes))
        return field
    sipi.CrossSection.mesh = counted
    record = dict(template=template, operation=operation)
    request, row = requests(adapter, template, operation, target, schema)
    if request is None:
        return dict(record, status='not offered')
    baseline = rss_mib()
    wall, cpu = time.perf_counter(), time.process_time()
    try:
        reply = adapter.execute(request)
        status, error = 'complete', None
    except Exception as exc:  # recorded, not hidden
        reply, status, error = None, 'error', f'{type(exc).__name__}: {exc}'[:300]
    wall, cpu = time.perf_counter() - wall, time.process_time() - cpu
    record.update(status=status, wall_s=round(wall, 3), cpu_s=round(cpu, 3),
                  meshes=len(meshes), mesh_points_max=max(meshes, default=0),
                  peak_rss_mib=None if baseline is None else round(rss_mib(), 1),
                  baseline_rss_mib=None if baseline is None else round(baseline, 1))
    if error:
        record['error'] = error
    if reply is not None and operation == 'analyze':
        record['quantity'] = row['quantity']
        record['impedance_ohm'] = impedance(reply['line'], row['quantity'])
    if reply is not None and operation == 'lossy':
        execution = reply['execution']
        record['status'] = execution['status']
        if execution['status'] != 'complete':
            record['error'] = json.dumps(execution.get('error'))[:300]
    if reply is not None and operation == 'search':
        record['evaluations'] = len(reply['design']['history'])
        record['target_ohm'] = target
        # The mesh the adapter searched on, and its point-limit retry when it made one.
        if 'search_mesh' in reply['design']:
            record['search_mesh'] = reply['design']['search_mesh']
        retry = reply['design'].get('mesh_retry')
        record['mesh_retry'] = None if retry is None else {
            k: retry.get(k) for k in ('first_stage', 'first_parameter', 'first_evaluations', 'first_error')}
    return record


def spawn(args, template, operation, core, target=None):
    env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1',
               SIPI_WEB_COST_THICK='1' if args.thick_conductors else '0',
               SIPI_WEB_COST_TOLERANCE=repr(args.tolerance))
    command = [sys.executable, os.path.abspath(__file__), '--case', template, operation,
               '--adapter', args.adapter, '--core', str(core)]
    if target is not None:
        command += ['--target', repr(target)]
    if args.schema:
        command += ['--schema', args.schema]
    done = subprocess.run(command, env=env, capture_output=True, text=True, timeout=args.timeout)
    lines = [line for line in done.stdout.splitlines() if line.startswith('{')]
    if done.returncode or not lines:
        return dict(template=template, operation=operation, status='error',
                    error=(done.stderr or done.stdout)[-300:])
    return json.loads(lines[-1])


def environment(adapter_path):
    import numpy
    import scipy
    import sipi
    commit = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True,
                            cwd=os.path.dirname(sipi.__file__)).stdout.strip()
    return dict(python=platform.python_version(), machine=platform.machine(),
                processor=platform.processor() or None, system=platform.system(),
                numpy=numpy.__version__, scipy=scipy.__version__, sipi=sipi.__version__,
                sipi_commit=commit or None, adapter=os.path.relpath(adapter_path),
                threads=1, frequencies_hz=FREQUENCIES)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--adapter', default=os.path.join(HERE, '..', '..', 'workbench', 'desktop', 'engine.py'))
    parser.add_argument('--out')
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--timeout', type=float, default=1800)
    parser.add_argument('--templates', nargs='*')
    parser.add_argument('--operations', nargs='*', default=list(OPERATIONS))
    parser.add_argument('--case', nargs=2, metavar=('TEMPLATE', 'OPERATION'))
    parser.add_argument('--core', type=int)
    parser.add_argument('--target', type=float)
    parser.add_argument('--tolerance', type=float, default=.1, help='width-search tolerance, ohm')
    parser.add_argument('--thick-conductors', action='store_true',
                        help='35 um conductors in every operation where the catalog starts at 0')
    parser.add_argument('--schema', help="catalog document schema (default: the adapter's, /2)")
    args = parser.parse_args(argv)
    if args.case:
        if args.core is not None and hasattr(os, 'sched_setaffinity'):
            os.sched_setaffinity(0, {args.core})
        print(json.dumps(run_case(args.adapter, *args.case, args.target, args.schema)))
        return 0
    from concurrent.futures import ThreadPoolExecutor
    from sipi._template_registry import _TEMPLATES
    templates = args.templates or list(_TEMPLATES)
    cores = sorted(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else [0]
    free = list(cores[-args.jobs:])
    import threading
    lock = threading.Lock()

    def one(template):
        with lock:
            core = free.pop()
        try:
            out = []
            analyze = spawn(args, template, 'analyze', core)
            if 'analyze' in args.operations:
                out.append(analyze)
            if 'lossy' in args.operations:
                out.append(spawn(args, template, 'lossy', core))
            if 'search' in args.operations:
                target = analyze.get('impedance_ohm')
                out.append(spawn(args, template, 'search', core, target) if target is not None
                           else dict(template=template, operation='search', status='not run',
                                     error='no starting impedance'))
            for record in out:
                print(json.dumps(record), flush=True)
            return out
        finally:
            with lock:
                free.append(core)
    with ThreadPoolExecutor(args.jobs) as pool:
        records = [r for rows in pool.map(one, templates) for r in rows]
    env = environment(args.adapter)
    env['catalog_schema'] = args.schema or 'sipi.template-section/2'
    env['thick_conductors'] = bool(args.thick_conductors)
    env['search_tolerance_ohm'] = args.tolerance
    result = dict(schema='sipi.web-cost-measurement/1', environment=env,
                  records=records)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as handle:
            json.dump(result, handle, indent=1)
            handle.write('\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
