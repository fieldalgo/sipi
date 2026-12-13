"""Print the quantities behind the canonical-only failures. Run with cwd = a sipi worktree."""
import json, sys, traceback
import numpy as np
sys.path.insert(0, '.'); sys.path.insert(0, 'tests/_support')
out = {}
import sipi.face_conductor as fc
seen = []
orig = fc._surface_current_data
def rec(*a, **k):
    r = orig(*a, **k); seen.append(float(r[0].current_error)); return r
fc._surface_current_data = rec

import tests.sipi.test_boundary_conductor as bc
s, coarse, fine, wider = bc.coupled.__wrapped__()
out['boundary_conductor'] = dict(
    fine_vs_coarse=float(np.max(abs(fine.R-coarse.R))/np.max(abs(fine.R))),
    wider_vs_fine=float(np.max(abs(wider.R-fine.R))/np.max(abs(wider.R))),
    current_error_coarse=float(coarse.factors.current_error), current_error_fine=float(fine.factors.current_error))

import tests.sipi.test_ground_faces as gf
def section(width):
    base = gf.boxed_pair(width)
    return gf.CrossSection(base.layers, base.traces, width, top='ground', sides='open')
refined = {k: v/2 for k, v in gf.FINE.items()}
c = gf.solve(section(6e-3), **gf.FINE); f = gf.solve(section(6e-3), **refined); o = gf.solve(section(12e-3), **refined)
out['ground_faces'] = dict(changes=[float(np.max(abs(v.R-f.R))/np.max(abs(f.R))) for v in (c, o)],
    current_errors=[float(v.factors.current_error) for v in (c, f, o)])

import tests.sipi.test_face_conductor as tf
seen.clear()
try:
    tf.coupled.__wrapped__(); out['face_conductor'] = dict(ok=True, current_errors=seen[:])
except Exception as e:
    out['face_conductor'] = dict(ok=False, error=str(e), current_errors=seen[:])

import tests.sipi.test_impedance_design_refined_root as ir
from sipi import seek_impedance
factory = lambda w: ir.stripline(**dict(ir.P, width=w))
common = dict(quantity='z0', tolerance=.02, mesh=ir.MESH, max_evaluations=20)
cases = [((.3e-3, .7e-3), 50., dict(policy='root', max_refined_evaluations=1), {}),
         ((.3e-3, .49e-3), 50.3, dict(policy='root'), dict(tolerance=.1)),
         ((.3e-3, .7e-3), 50., dict(policy='root'), dict(tolerance=.1, max_evaluations=9))]
res = []
for b, target, ref, extra in cases:
    try:
        r = seek_impedance(factory, b, target, refinement=ref, **dict(common, **extra))
        res.append(dict(raised=False, result=repr(r)[:600]))
    except Exception as e:
        res.append(dict(raised=True, error=f'{type(e).__name__}: {e}'[:300]))
out['impedance_refined_root'] = res
print(json.dumps(out, indent=1))
