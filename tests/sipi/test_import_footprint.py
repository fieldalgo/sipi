"""`import sipi` must not load scipy subpackages that only some analyses use.

The browser engine imports sipi before every first calculation; scipy.signal
alone pulls in stats, interpolate, ndimage and integrate. Modules that need
these import them inside the function that calls them.
"""
import json
import os
from pathlib import Path
import subprocess
import sys

import sipi

DEFERRED = ('scipy.signal', 'scipy.stats', 'scipy.interpolate', 'scipy.ndimage',
            'scipy.integrate', 'scipy.optimize')


def test_import_sipi_leaves_deferred_scipy_subpackages_unloaded():
    source = str(Path(sipi.__file__).resolve().parents[1])
    env = {**os.environ, 'PYTHONPATH': os.pathsep.join(filter(None, [source, os.environ.get('PYTHONPATH')]))}
    code = ('import json, sys; import sipi; '
            'print(json.dumps(sorted(m for m in sys.modules if m.split(".")[0] == "scipy")))')
    out = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True, check=True)
    loaded = set(json.loads(out.stdout))
    assert 'scipy.sparse' in loaded  # the check itself sees scipy
    assert not [name for name in DEFERRED if name in loaded]
