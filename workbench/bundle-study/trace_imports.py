"""Record which modules each browser adapter action imports (investigation only).

Runs natively or inside Pyodide. The engine adapter directory (workbench/desktop,
or the staged copy) must be on sys.path. Prints one JSON document: for every
step, the modules first imported by that step, and the overall union.

    python workbench/bundle-study/trace_imports.py [--quick] > trace.json
"""
import hashlib
import json
import sys
import time

QUICK = '--quick' in sys.argv
LOAD_ONLY = '--load-only' in sys.argv  # stop after the Worker's import line
CALLS = '--calls' in sys.argv  # also record which scipy functions each step calls (slow)
_seen = set(sys.modules)
steps = []


def record(name, ok=True, error=None, seconds=None, digest=None):
    global _seen
    new = sorted(set(sys.modules) - _seen)
    _seen |= set(new)
    steps.append({'step': name, 'ok': ok, 'error': error, 'seconds': seconds, 'result_sha256': digest,
                  'new_modules': [m for m in new if m.split('.')[0] in ('scipy', 'shapely', 'numpy')],
                  'new_files': sorted({getattr(sys.modules[m], '__file__', None) or '' for m in new
                                       if m.split('.')[0] in ('scipy', 'shapely', 'numpy') and m in sys.modules} - {''}),
                  'new_other': len([m for m in new if m.split('.')[0] not in ('scipy', 'shapely', 'numpy')])})


_called = set()


def _profile(frame, event, arg):
    if event == 'call':
        path = frame.f_code.co_filename.replace('\\', '/')
        if '/scipy/' in path and '/scipy/_lib/' not in path:
            _called.add(path.split('/scipy/', 1)[1].rsplit('.', 1)[0].replace('/', '.') + ':' + frame.f_code.co_name)
    elif event == 'c_call':
        module = getattr(arg, '__module__', None) or ''
        if module.startswith('scipy') and not module.startswith('scipy._lib'):
            _called.add(module + ':' + getattr(arg, '__name__', '?'))


def run(name, request):
    started = time.perf_counter()
    _called.clear()
    if CALLS:
        sys.setprofile(_profile)
    try:
        result = execute(request)
        sys.setprofile(None)
        seconds = round(time.perf_counter() - started, 3)
        # Hash the numbers, not the engine block (versions differ between runtimes by design).
        body = {k: v for k, v in result.items() if k != 'engine'}
        record(name, seconds=seconds, digest=hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest())
        if CALLS:
            steps[-1]['scipy_calls'] = sorted(_called)
        return result
    except Exception as exc:  # recorded, not hidden: a refused input is still a code path
        sys.setprofile(None)
        record(name, ok=False, error=f'{type(exc).__name__}: {exc}'[:300], seconds=round(time.perf_counter() - started, 3))
        return None


# Same imports as the Worker after loading packages (engine imports sipi).
started = time.perf_counter()
from engine import execute  # noqa: E402
import sipi, numpy, scipy  # noqa: E401,E402,F401
record('worker import', seconds=round(time.perf_counter() - started, 3))
if LOAD_ONLY:
    print(json.dumps({'steps': steps, 'union': sorted(steps[0]['new_modules']), 'files': steps[0]['new_files']}))
    sys.exit(0)

# Catalog starter values: a port of workbench/ui/catalog.js starter().
LENGTH = {'length', 'signed_length'}
STARTERS = {'width': 0.3, 'left_width': 0.3, 'right_width': 0.25, 'lower_width': 0.3, 'upper_width': 0.3,
            'lower_top_width': 0.28, 'upper_top_width': 0.28, 'gap': 0.2, 'ground_gap': 0.2, 'ground_width': 1,
            'substrate_height': 0.2, 'plane_spacing': 1, 'lower_height': 0.2, 'upper_height': 0.3,
            'gap_lower_height': 0.1, 'trace_height': 0.3, 'thickness': 0.035, 'left_thickness': 0.035,
            'right_thickness': 0.035, 'lower_thickness': 0.035, 'upper_thickness': 0.035,
            'coating_height': 0.05, 'coating_thickness': 0.02, 'offset': 0}


def starter(p):
    if p['nullable']:
        return None
    if p['default'] is not None:
        return p['default']
    if p['name'] in STARTERS:
        value = STARTERS[p['name']]
    elif p['kind'] == 'relative_permittivity':
        return 3.5 if p['name'].startswith('coating') else 4
    elif p['kind'] == 'loss_tangent':
        return 0
    else:
        value = 0.1 if p['kind'] in LENGTH else 1
    return value * 1e-3 if p['kind'] in LENGTH else value


catalog = run('catalog', {'action': 'catalog'})
templates = catalog['templates'] if catalog else []
if QUICK:
    templates = templates[:3]
for entry in templates:
    parameters = {p['name']: starter(p) for p in entry['parameters']}
    run('catalog-analyze ' + entry['template'], {'action': 'catalog-analyze', 'template': entry['template'],
        'parameters': parameters, 'schema': 'sipi.template-section/2'})

pair = {'template': 'coupled_microstrip', 'parameters': {'width': 3e-4, 'gap': 2e-4, 'substrate_height': 2e-4,
        'thickness': 3.5e-5, 'eps_r': 4, 'box_width': 8e-3, 'air_height': 2e-3}}
run('analyze pair', {'action': 'analyze', **pair})
run('template-document', {'action': 'template-document', **pair})
run('network pair', {'action': 'network', **pair, 'network': {'start_hz': 1e6, 'stop_hz': 1e9, 'points': 5,
    'length': 0.05, 'resistance': 0, 'z_ref': 50}})
run('study pair', {'action': 'study', **pair, 'study': {'mode': 'corners', 'variables': [
    {'parameter': 'width', 'lower': 2.8e-4, 'upper': 3.2e-4}], 'points': 2, 'seed': 1}})
line = ('{"schema":"sipi.transmission-line/8","cross_section":{"box":{"bottom":"ground","sides":"open","top":"open",'
        '"width":0.008},"layers":[{"eps_r":4,"name":"substrate","tan_delta":0,"thickness":0.0002},{"eps_r":1,"name":"air",'
        '"tan_delta":0,"thickness":0.002}],"length_unit":"m","mesh":{"edge_size":0.000002,"far_size":0.0003333333333333333,'
        '"grade":0.15,"min_angle":28},"schema":"sipi.cross-section/1","traces":[{"ground":false,"name":"positive",'
        '"thickness":0.000035,"width":0.0003,"x":-0.00025,"y":0.0002},{"ground":false,"name":"negative",'
        '"thickness":0.000035,"width":0.0003,"x":0.00025,"y":0.0002}]},"frequency_hz":[1000000000,5000000000,'
        '10000000000],"materials":{},"conductor":{"kind":"surface","conductivity":58000000,"ground_thickness":0.000035,'
        '"relative_permeability":1,"roughness":{"kind":"smooth"}},"length_m":1,"reference_ohms":50}')
run('saved-analyze line/8 loss', {'action': 'saved-analyze', 'text': line, 'diagnostics': ['modes']})
if not QUICK:
    run('design pair 100 ohm', {'action': 'design', **pair, 'design': {'target': 100, 'bounds': [1e-4, 6e-4], 'tolerance': 0.1}})

union = sorted({m for s in steps for m in s['new_modules']})
files = sorted({getattr(m, '__file__', None) or '' for k, m in list(sys.modules.items())
                if k.split('.')[0] in ('scipy', 'shapely', 'numpy')} - {''})
print(json.dumps({'files': files, 'python': sys.version.split()[0], 'platform': sys.platform,
                  'versions': {'numpy': numpy.__version__, 'scipy': scipy.__version__},
                  'steps': steps, 'union': union}, indent=1))
