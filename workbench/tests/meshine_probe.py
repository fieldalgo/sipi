"""Record every internal step of meshine.generate for one fixed analysis (a record, not a check).

    python workbench/tests/meshine_probe.py OUT_PREFIX
    python workbench/tests/meshine_probe.py OUT_PREFIX --template NAME [--refined] [--hashes-only]
    python workbench/tests/meshine_probe.py OUT_PREFIX --template ir_drop_guide [--hashes-only]

Runs the fixed analysis of platform_fingerprint.py (the finite coated coplanar pair of
native_cases.py), or with --template the cross-section of one catalog template as
tools/point_limit/measure.py builds it (its default mesh, or with --refined the halved sizes with
max_points=None), or with --template ir_drop_guide the copper plane of the DC voltage drop
guide (docs/power-plane-drop.md; the sipi.ir-drop/1 document of workbench/tests/test_irdrop_adapter.py
with its default mesh), with meshine's ``candidate_order='stable'`` forced on every generate call, and
wraps meshine.refine's internal steps from outside (meshine itself is unchanged): Qhull's
Delaunay, the triangle data (circumcentres, radii, angles, centroids), the target sizes, the
region classification, segment presence and encroachment, the in-domain filter, the KD-tree
neighbour queries, the candidate separation and the Laplacian smoothing. For every call it writes
the SHA-256 of each input and output array to OUT_PREFIX.json and the arrays themselves to
OUT_PREFIX.npz (--hashes-only writes no arrays, for meshes too large to keep). Comparing the files
from two machines gives the first call whose inputs agree bit for bit and whose outputs do not. Nothing here changes a tolerance or a reference; drivers do not
read it.
"""

import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path

import numpy as np
import scipy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))

import meshine.refine as refine  # noqa: E402

parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
parser.add_argument('prefix')
parser.add_argument('--template', help='a catalog template instead of the fixed analysis')
parser.add_argument('--refined', action='store_true', help='with --template: the refined mesh, max_points=None')
parser.add_argument('--hashes-only', action='store_true', help='write no arrays (no .npz)')
cli = parser.parse_args()
if cli.refined and not cli.template:
    parser.error('--refined needs --template')
calls, arrays, state, options = [], {}, {'generate': -1}, []


def digest(value):
    value = np.ascontiguousarray(value)
    header = f'{value.dtype.str}{value.shape}'.encode()
    return hashlib.sha256(header + value.tobytes()).hexdigest()


def note(name, inputs, outputs):
    index = len(calls)
    calls.append({'index': index, 'generate': state['generate'], 'name': name,
                  'inputs': {key: digest(value) for key, value in inputs.items()},
                  'outputs': {key: digest(value) for key, value in outputs.items()}})
    if cli.hashes_only:
        return
    for side, values in (('in', inputs), ('out', outputs)):
        for key, value in values.items():
            arrays[f'{index:05d}.{name}.{side}.{key}'] = np.ascontiguousarray(value)


def flat(lists):
    """A list of index lists as (lengths, concatenated sorted indices)."""
    lengths = np.fromiter(map(len, lists), dtype=np.int64, count=len(lists))
    joined = [np.sort(np.asarray(item, dtype=np.int64)) for item in lists]
    return lengths, (np.concatenate(joined) if joined else np.zeros(0, dtype=np.int64))


Delaunay, cKDTree = refine.Delaunay, refine.cKDTree


def delaunay(points, *args, **kwargs):
    tri = Delaunay(points, *args, **kwargs)
    note('Delaunay', {'points': points}, {'simplices': tri.simplices, 'neighbors': tri.neighbors,
                                          'coplanar': tri.coplanar})
    return tri


class Tree(cKDTree):
    def query_ball_point(self, x, r, *args, **kwargs):
        found = super().query_ball_point(x, r, *args, **kwargs)
        lengths, joined = flat(found)
        note('cKDTree.query_ball_point', {'data': self.data, 'x': x, 'r': np.asarray(r)},
             {'lengths': lengths, 'indices': joined})
        return found


def wrap(name, inputs, outputs):
    original = getattr(refine, name)

    def wrapped(*args, **kwargs):
        result = original(*args, **kwargs)
        note(name, inputs(*args, **kwargs), outputs(result, *args, **kwargs))
        return result
    setattr(refine, name, wrapped)


refine.Delaunay, refine.cKDTree = delaunay, Tree
wrap('_triangle_data', lambda P, T: {'T': T},
     lambda r, P, T: {'cc': r[0], 'R': r[1], 'angles': r[2], 'centroids': r[3]})
wrap('_target_sizes', lambda size_fn, cent: {'centroids': cent}, lambda r, *a: {'sizes': r})
wrap('_classify', lambda P, simp, regions, keys, neighbors, on_segment: {'simp': simp, 'on_segment': on_segment},
     lambda r, *a: {'region_id': r[0], 'degenerate': r[1]})
wrap('_edges_present', lambda vnv, pairs: {'indptr': vnv[0], 'indices': vnv[1], 'pairs': pairs},
     lambda r, *a: {'present': r})
wrap('_encroached', lambda cand, mids, half: {'cand': cand, 'mids': mids, 'half': half},
     lambda r, *a: {'encroaches': r[0], 'seg_ids': r[1]})
wrap('points_in_loops', lambda pts, loops: {'pts': pts, 'loops': np.concatenate(loops) if len(loops) else np.zeros((0, 2))},
     lambda r, *a: {'inside': r})
wrap('_separate', lambda cand, R, *a, **k: {'cand': cand, 'R': R}, lambda r, *a, **k: {'accepted': r})

smooth = refine._laplacian_smooth


def laplacian(mesh, fixed, *args, **kwargs):
    before = np.array(mesh.nodes, copy=True)
    result = smooth(mesh, fixed, *args, **kwargs)
    note('_laplacian_smooth', {'nodes': before, 'triangles': mesh.triangles, 'fixed': fixed},
         {'nodes': mesh.nodes})
    return result


refine._laplacian_smooth = laplacian
generate = refine.generate


def stable_generate(*args, **kwargs):
    state['generate'] += 1
    kwargs['candidate_order'] = 'stable'
    options.append({key: value for key, value in kwargs.items()
                    if isinstance(value, (bool, int, float, str)) or value is None})
    mesh = generate(*args, **kwargs)
    note('generate', {}, {'nodes': mesh.nodes, 'triangles': mesh.triangles})
    return mesh


import meshine  # noqa: E402

refine.generate = meshine.generate = stable_generate
# Every hook above is in place before SIPI is imported (it binds `generate` on import).
from engine import execute  # noqa: E402

coated = dict(width=.5e-3, gap=.3e-3, ground_gap=.2e-3, ground_width=1e-3, substrate_height=.5e-3, eps_r=4.,
              tan_delta=.01, thickness=.035e-3, top_width=.4e-3, coating_height=.1e-3, coating_eps_r=3.5,
              coating_tan_delta=.02, air_height=6e-3, box_width=12e-3)
request = dict(action='analyze', template='coupled_coated_grounded_coplanar', parameters=coated,
               mesh=dict(edge_size=4e-6, far_size=.25e-3, grade=.2))
if cli.template == 'ir_drop_guide':
    if cli.refined:
        parser.error('ir_drop_guide has no refined mesh')
    from sipi.ir_drop_document import IRDropDocument

    def rect(x0, y0, x1, y1):
        return dict(polygon=[[x0, y0], [x1, y0], [x1, y1], [x0, y1]])

    def disc(x, y, r):
        return dict(circle=dict(center=[x, y], radius_m=r, segments=32))
    plane = IRDropDocument(rect(0, 0, .06, .04), 35e-6,
        [dict(name='vrm', role='source', contact=disc(.006, .006, .002), voltage_v=1.),
         dict(name='cpu', role='sink', contact=disc(.048, .026, .003), current_a=10.),
         dict(name='mem', role='sink', contact=disc(.05, .008, .0015), current_a=3.)],
        holes=[rect(.025, .01, .032, .032)])
    solved = plane.analyze()
    request = dict(template=cli.template, refined=False, document=plane.to_dict())
    result = {'points': int(solved.mesh.num_nodes),
              'drops_v': [row['drop_v'].hex() for row in plane.result_record(solved)['sinks']]}
elif cli.template:
    import warnings
    from sipi import MeshPointLimitWarning
    import importlib.util
    # The same cross-section and sizes as the measurement. Loaded under its own name: it imports
    # tools/web_cost/measure.py as `measure`.
    spec = importlib.util.spec_from_file_location(
        'point_limit_measure', Path(__file__).resolve().parents[2] / 'tools' / 'point_limit' / 'measure.py')
    point_limit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(point_limit)
    cross = point_limit.section(cli.template, False)
    settings = cross.section.mesh_settings(**cross.mesh_options)
    limit = {}
    if cli.refined:
        settings = dict(settings, edge_size=settings['edge_size'] / 2, far_size=settings['far_size'] / 2,
                        grade=settings['grade'] / 2)
        if 'corner_size' in settings:
            settings['corner_size'] = settings['corner_size'] / 2
        limit = dict(max_points=None)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', MeshPointLimitWarning)
        meshed = cross.section.mesh(**settings, **limit)
    request = dict(template=cli.template, refined=cli.refined, mesh={k: v for k, v in settings.items()
                                                                     if isinstance(v, (bool, int, float, str))})
    result = {'points': int(meshed.mesh.num_nodes)}
else:
    line = execute(request)['line']
    result = {'z_even': line['z_even'].hex()}
prefix = Path(cli.prefix)
if not cli.hashes_only:
    np.savez_compressed(prefix.with_suffix('.npz'), **arrays)
prefix.with_suffix('.json').write_text(json.dumps({
    'environment': {'platform': platform.platform(), 'machine': platform.machine(), 'python': sys.version,
                    'numpy': np.__version__, 'scipy': scipy.__version__},
    'request': request, **result, 'generate_options': options, 'calls': calls},
    indent=1) + '\n', encoding='utf-8')
print(json.dumps({'calls': len(calls), 'generate': state['generate'] + 1,
                  **({'points': result['points']} if cli.template else {'z_even': line['z_even']})}))
