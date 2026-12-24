"""Record, bit for bit, what the native engine computes on this machine (a record, not a check).

    python workbench/tests/platform_fingerprint.py OUT.json

Writes the Python, NumPy and SciPy versions and NumPy's build configuration; the exact results
(float.hex) of math and NumPy functions on fixed inputs, of small dense and sparse solves; and,
for one fixed analysis (the finite coated coplanar pair of native_cases.py), every mesh that
meshine.generate returns (node and triangle counts, a hash and the node coordinates) and the line
results, once as shipped and once with each of meshine's tie-ordering options ("stable",
"canonical") forced. Comparing the files from two machines shows the first place where they differ. Nothing
here changes a tolerance or a reference; drivers do not read it.

It also records the round hole of the bare plane pair of workbench/tests/plane-pair-browser.mjs
(plane_pair_probe.json, the document that driver saves): the exact vertices meshine.Circle
builds from np.cos and np.sin, its projection of fixed points onto the circle, and every mesh the
engine generates for that document (as above, with node coordinates), with the run's mesh and
mode diagnostics (adapter action pdn-plane-diagnostics). Windows native built a different mesh
for that document than Linux and the browser (Browser drivers run 51597160140); this shows
whether the circle's own coordinates already differ.
"""

import hashlib
import json
import math
import platform
import sys
from pathlib import Path

import numpy as np
import scipy
import scipy.sparse
import scipy.sparse.linalg

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))


def hexes(values):
    return [float(v).hex() for v in np.ravel(values)]


def digest(values):
    return hashlib.sha256('\n'.join(values).encode()).hexdigest()


def record(values):
    values = hexes(values)
    return {'sha256': digest(values), 'values': values}


# Fixed inputs: an integer recurrence, so every machine draws the same numbers without a RNG.
state, draws = 12345, []
for _ in range(2000):
    state = (1103515245*state + 12345) % 2**31
    draws.append(state/2**31)
x = np.array(draws)
wide = (x - .5)*20                       # [-10, 10)
positive = x*1e3 + 1e-6                  # (0, 1000]
unit = 2*x - 1                           # [-1, 1)
pairs = list(zip(wide, np.roll(wide, 7)))

functions = {
    'math.sin': [math.sin(v) for v in wide], 'math.cos': [math.cos(v) for v in wide],
    'math.tan': [math.tan(v) for v in wide], 'math.exp': [math.exp(v) for v in wide],
    'math.log': [math.log(v) for v in positive], 'math.log2': [math.log2(v) for v in positive],
    'math.sqrt': [math.sqrt(v) for v in positive], 'math.acos': [math.acos(v) for v in unit],
    'math.asin': [math.asin(v) for v in unit], 'math.atan2': [math.atan2(a, b) for a, b in pairs],
    'math.hypot': [math.hypot(a, b) for a, b in pairs], 'math.pow': [math.pow(v, 1.7) for v in positive],
    'np.sin': np.sin(wide), 'np.cos': np.cos(wide), 'np.tan': np.tan(wide), 'np.exp': np.exp(wide),
    'np.log': np.log(positive), 'np.log2': np.log2(positive), 'np.sqrt': np.sqrt(positive),
    'np.arccos': np.arccos(unit), 'np.arctan2': np.arctan2(wide, np.roll(wide, 7)),
    'np.hypot': np.hypot(wide, np.roll(wide, 7)), 'np.power': np.power(positive, 1.7),
    'np.linalg.norm(rows)': np.linalg.norm(wide.reshape(-1, 2), axis=1),
    'np.sum': [np.sum(wide)], 'np.dot(vectors)': [np.dot(wide, np.roll(wide, 7))],
}
matrix = wide[:400].reshape(20, 20) + 40*np.eye(20)
functions['np.matmul(20x20)'] = matrix @ matrix.T
functions['np.linalg.solve(20x20)'] = np.linalg.solve(matrix, wide[:20])
functions['np.linalg.eigvalsh(20x20)'] = np.linalg.eigvalsh(matrix + matrix.T)
n = 500
laplacian = scipy.sparse.diags([-np.ones(n-1), 2 + positive[:n]/1e3, -np.ones(n-1)], [-1, 0, 1], format='csc')
functions['scipy.sparse.linalg.spsolve(500)'] = scipy.sparse.linalg.spsolve(laplacian, wide[:n])

import meshine  # noqa: E402  (patched before the engine imports it)
import meshine.refine  # noqa: E402
meshes, original, order = [], meshine.refine.generate, [None]


def generate(*args, **kwargs):
    if order[0] is not None:
        kwargs['candidate_order'] = order[0]
    mesh = original(*args, **kwargs)
    nodes, triangles = np.ascontiguousarray(mesh.nodes, dtype=float), np.ascontiguousarray(mesh.triangles, dtype=np.int64)
    meshes.append({'nodes': len(nodes), 'triangles': len(triangles),
                   'sha256': hashlib.sha256(nodes.tobytes() + triangles.tobytes()).hexdigest(),
                   'node_coordinates': hexes(nodes)})
    return mesh


meshine.refine.generate = meshine.generate = generate
from engine import execute  # noqa: E402

coated = dict(width=.5e-3, gap=.3e-3, ground_gap=.2e-3, ground_width=1e-3, substrate_height=.5e-3, eps_r=4.,
              tan_delta=.01, thickness=.035e-3, top_width=.4e-3, coating_height=.1e-3, coating_eps_r=3.5,
              coating_tan_delta=.02, air_height=6e-3, box_width=12e-3)
request = dict(action='analyze', template='coupled_coated_grounded_coplanar', parameters=coated,
               mesh=dict(edge_size=4e-6, far_size=.25e-3, grade=.2))
cases = {}
for name in ('default', 'stable', 'canonical'):
    # default: the engine as shipped; stable and canonical: meshine's tie-ordering options, forced
    # on every generate call for this observation only.
    order[0] = None if name == 'default' else name
    meshes = []
    line = execute(request)['line']
    cases[name] = {'meshes': meshes, 'line': {k: (v.hex() if isinstance(v, float) else v) for k, v in line.items()
                                              if isinstance(v, (float, int, str))}}
# The round hole of the plane-pair driver's document, then the meshes of that document.
from meshine.geometry import Circle  # noqa: E402
probe_document = json.loads((Path(__file__).with_name('plane_pair_probe.json')).read_text(encoding='utf-8'))
hole = probe_document['plane_pair']['holes'][0]['circle']
circle = Circle(tuple(hole['center']), hole['radius_m'], n=hole['segments'])
theta = np.linspace(0, 2 * np.pi, circle.n, endpoint=False)
vertices = circle.vertices()
midpoints = (vertices + np.roll(vertices, -1, axis=0)) / 2      # chord midpoints, projected back onto the circle
circle_record = {'circle': hole, 'theta': record(theta), 'cos': record(np.cos(theta)), 'sin': record(np.sin(theta)),
                 'vertices': record(vertices), 'projected_midpoints': record([circle.project(p) for p in midpoints])}
order[0] = None
meshes = []
plane_text = execute(dict(action='pdn-document', document=probe_document))['document_text']
plane_diagnostics = execute(dict(action='pdn-plane-diagnostics', text=plane_text))
cases['plane_pair'] = {'meshes': meshes, 'diagnostics': {k: plane_diagnostics[k] for k in ('mesh', 'modes')}}
config = {}
try:
    config = np.show_config(mode='dicts')
except TypeError:
    pass
output = {
    'environment': {'platform': platform.platform(), 'machine': platform.machine(), 'python': sys.version,
                    'numpy': np.__version__, 'scipy': scipy.__version__, 'numpy_config': config},
    'functions': {name: record(values) for name, values in functions.items()},
    'request': request, 'cases': cases, 'circle': circle_record,
}
Path(sys.argv[1]).write_text(json.dumps(output, indent=1, default=str) + '\n', encoding='utf-8')
print(json.dumps({'cases': {name: {'meshes': [{k: m[k] for k in ('nodes', 'triangles', 'sha256')} for m in case['meshes']],
                                    **({'z_even': float.fromhex(case['line']['z_even'])} if 'line' in case else
                                       {'mode_eigenvalues': case['diagnostics']['modes']['eigenvalues'][:3]})}
                           for name, case in cases.items()},
                  'circle': {k: v['sha256'][:12] for k, v in circle_record.items() if isinstance(v, dict) and 'sha256' in v},
                  'functions': {k: v['sha256'][:12] for k, v in output['functions'].items()}}, indent=1))
