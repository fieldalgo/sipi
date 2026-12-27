"""Measure outer-box statistics of the pair line goal test fixture (sipi-lab
notes/pair-line-chaos-free-gate-2026-12-27). Usage: measure.py DELTA OUT.json

DELTA scales the goal search's first start value by (1 + DELTA). The script runs
the goal search of tests/sipi/test_pair_line_goal.py's physical_goal fixture, then:
- the current statistic (single sample, as the test computes it);
- for each member eps of the ensemble E6, both goal parameters scaled by
  (1 + eps), the differential and common results at the boxes 24/10, 36/15 and
  48/20 mm with the refined mesh.
"""
import json, platform, sys, time
import numpy as np
sys.path.insert(0, 'tests/sipi')
import test_pair_line_goal as t
from sipi.line_model import TransmissionLineDocument

E6 = [-1e-6, -1e-8, -1e-10, 1e-10, 1e-8, 1e-6]
BOXES = [(24e-3, 10e-3), (36e-3, 15e-3), (48e-3, 20e-3)]
delta = float(sys.argv[1])
start = time.perf_counter()
result = t.seek_forward_pair_impedances(t.document, [[.4e-3, .9e-3], [.2e-3, .6e-3]], [110., 40.],
    tolerances=[.25, .125], initial=[.7e-3 * (1 + delta), .35e-3], max_evaluations=64)
goal_seconds = time.perf_counter() - start
mesh = result.refined_document.to_dict()['cross_section']['mesh']
w, s = result.parameters

def z(width, gap, box, air):
    raw = t.document(width, gap, box=box, air=air).to_dict()
    raw['cross_section']['mesh'] = mesh
    line = TransmissionLineDocument.from_dict(raw).analyze()
    return [float(v) for v in np.diag(line.characteristic().mixed_mode().z_characteristic[0]).real]

# Current statistic, as the test: base = refined result at 24/10, then 36/15 and 48/20.
start = time.perf_counter()
current = [[float(v) for v in result.refined_impedances]] + [z(w, s, b, a) for b, a in BOXES[1:]]
current_seconds = time.perf_counter() - start
ensemble = []
start = time.perf_counter()
for eps in E6:
    ensemble.append(dict(eps=eps, z=[z(w * (1 + eps), s * (1 + eps), b, a) for b, a in BOXES]))
ensemble_seconds = time.perf_counter() - start

def stats(rows):
    Z = np.array(rows)                      # members x boxes x 2
    d = np.diff(Z, axis=1).mean(axis=0)     # mean signed adjacent change, boxes-1 x 2
    return dict(mean_changes=d.tolist(), S=float(abs(d[:, 0]).max()),
                common_decreasing=bool(abs(d[1, 1]) < abs(d[0, 1])))

c = np.diff(np.array(current), axis=0)
record = dict(delta=delta, parameters=[float(w), float(s)], refined=[float(v) for v in result.refined_impedances],
    tolerances=[float(v) for v in result.tolerances], mesh=mesh,
    current=dict(z=current, S=float(abs(c[:, 0]).max()), common_decreasing=bool(abs(c[1, 1]) < abs(c[0, 1]))),
    ensemble=ensemble,
    G6=stats([m['z'] for m in ensemble]),
    G4=stats([m['z'] for m in ensemble if abs(m['eps']) in (1e-8, 1e-10)]),
    seconds=dict(goal=goal_seconds, current=current_seconds, ensemble=ensemble_seconds),
    environment=dict(python=sys.version, platform=platform.platform(), machine=platform.machine(),
                     processor=platform.processor(), numpy=np.__version__))
json.dump(record, open(sys.argv[2], 'w'), indent=1)
print(json.dumps(dict(delta=delta, current=record['current']['S'], G4=record['G4']['S'], G6=record['G6']['S'],
                      seconds=record['seconds'])))
