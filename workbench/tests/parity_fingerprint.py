"""Record, for the fixtures of the Worker parity drivers, every mesh the native engine builds (a record, not a check).

    python workbench/tests/parity_fingerprint.py OUT.json

The Worker parity drivers compare the browser (Pyodide) result with a fixture that the runner's
own Python computes natively (workbench/BROWSER_DRIVERS.md). On macOS sixteen of them fail and
stay visible as failures; one case, coupled_coated_grounded_coplanar, was traced to a Delaunay
tie that macOS native resolves differently (Known platform mesh difference). This runs each of
those fixture scripts, unchanged, in this process with meshine.generate wrapped, and writes, per
script and in call order, every mesh (node and triangle counts and a SHA-256 of the node and
triangle arrays) and a SHA-256 of the script's output with each number written as float.hex.
Comparing the files of two runners shows, per fixture, whether the meshes already differ (the
mesh is the first divergence) or only the results do (the solve or later). Nothing here changes
a tolerance, a reference or a driver; drivers do not read it.
"""

import contextlib
import hashlib
import io
import json
import math
import runpy
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'desktop')]

# Fixture script per Worker parity driver (workbench/tests/browser-drivers.json), as the drivers run them.
FIXTURES = {
    'browser:worker': ['editable_cases.py', 'native_cases.py'],
    'saved:worker': ['saved_cases.py'],
    'goal-failure:worker': ['failed_goal_cases.py'],
    'pair-failure:worker': ['failed_pair_cases.py'],
    'study-csv:worker': ['study_csv_cases.py'],
    'material-corner-form:worker': ['material_corner_form_cases.py'],
    'material-correlated-form:worker': ['correlated_material_form_cases.py'],
    'material-goal-form:worker': ['material_goal_form_cases.py'],
    'material-normal-form:worker': ['material_normal_form_cases.py'],
    'material-pair-form:worker': ['material_pair_form_cases.py'],
    'material-sweep-form:worker': ['material_sweep_form_cases.py'],
    'material-uniform-form:worker': ['material_uniform_form_cases.py'],
    'extended-forms:worker:extended and saved-controls:worker:extended': ['extended_form_cases.py'],
    'extended-forms:worker:layered-surface and saved-controls:worker:layered-surface': ['layered_surface_cases.py'],
}

import meshine  # noqa: E402  (patched before the engine imports it)
import meshine.refine  # noqa: E402

meshes, original = [], meshine.refine.generate


def generate(*args, **kwargs):
    mesh = original(*args, **kwargs)
    nodes = np.ascontiguousarray(mesh.nodes, dtype=float)
    triangles = np.ascontiguousarray(mesh.triangles, dtype=np.int64)
    meshes.append({'nodes': len(nodes), 'triangles': len(triangles),
                   'sha256': hashlib.sha256(nodes.tobytes() + triangles.tobytes()).hexdigest()})
    return mesh


meshine.refine.generate = meshine.generate = generate


def exact(value):
    """The value with every float written as float.hex, so the hash sees every bit."""
    if isinstance(value, float):
        return value.hex() if math.isfinite(value) else repr(value)
    if isinstance(value, dict):
        return {k: exact(v) for k, v in value.items()}
    if isinstance(value, list):
        return [exact(v) for v in value]
    return value


def output_digest(text, folder):
    """SHA-256 of the script's JSON output (stdout, or the JSON files it wrote to its folder)."""
    # The scripts that write to a folder name their files in it; the folder is a fresh temporary one.
    same = lambda raw: json.loads(raw.replace(json.dumps(str(Path(folder).resolve()))[1:-1], '<folder>'))
    parts = []
    if text.strip():
        parts.append(('stdout', same(text)))
    parts += [(p.name, same(p.read_text(encoding='utf-8'))) for p in sorted(Path(folder).glob('*.json'))]
    canonical = json.dumps([[name, exact(value)] for name, value in parts], sort_keys=True)
    return hashlib.sha256(canonical.encode()).hexdigest()


def run(script):
    """Run one fixture script as its driver does, from the repository root; record its meshes and output."""
    del meshes[:]
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as folder:
        argv, sys.argv = sys.argv, [str(HERE / script), folder]
        stdout = io.StringIO()
        try:
            with contextlib.redirect_stdout(stdout):
                runpy.run_path(str(HERE / script), run_name='__main__')
            digest, error = output_digest(stdout.getvalue(), folder), None
        except Exception as exc:  # recorded, not raised: the other fixtures still run
            digest, error = None, f'{type(exc).__name__}: {exc}'
        finally:
            sys.argv = argv
    return {'meshes': list(meshes), 'output_sha256': digest, 'error': error,
            'seconds': round(time.perf_counter() - started, 1)}


if __name__ == '__main__':
    import platform
    import scipy
    out = Path(sys.argv[1]).resolve()
    record = {'environment': {'platform': platform.platform(), 'machine': platform.machine(),
                              'python': sys.version, 'numpy': np.__version__, 'scipy': scipy.__version__},
              'drivers': {}}
    for driver, scripts in FIXTURES.items():
        record['drivers'][driver] = {script: run(script) for script in scripts}
    out.write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8')
    print(out)
