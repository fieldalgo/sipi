"""pytest plugin: for the first 3 generate calls per sipi call site, time candidate_order
stable vs canonical alternately (R rounds each), record wall time and point counts to $GEN_TIMING (json)."""
import os, json, time, inspect, collections
import meshine
_orig = meshine.generate
R = int(os.environ.get('GEN_ROUNDS', '3'))
rows = []; count = collections.Counter()
def generate(domain, boundary_names='outer', **kw):
    site = inspect.stack()[1].frame.f_globals.get('__name__', '?')
    if site.startswith('sipi.') and count[site] < 3:
        count[site] += 1
        t = {'stable': [], 'canonical': []}; pts = {}; tris = {}
        for r in range(R):
            for order in (('stable', 'canonical') if r % 2 == 0 else ('canonical', 'stable')):
                k = dict(kw, candidate_order=order)
                t0 = time.perf_counter(); m = _orig(domain, boundary_names, **k); t[order].append(time.perf_counter()-t0)
                pts[order] = int(len(m.nodes)); tris[order] = int(len(m.triangles))
        rows.append(dict(site=site, index=count[site], product_order=kw.get('candidate_order'),
                         times=t, points=pts, triangles=tris))
    return _orig(domain, boundary_names, **kw)
meshine.generate = generate
def pytest_sessionfinish(session):
    with open(os.environ['GEN_TIMING'], 'w') as fh: json.dump(rows, fh, indent=1)
