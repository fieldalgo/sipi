"""Judge accuracy_order runs with the current product factors (no refit):
impedance 1.05; permittivity by sign of first change, rising 1.15 / other 2.65.
A: every judged quantity covered. B: actual >= floor -> estimate/actual <= limit."""
import json, math, sys
sys.path.insert(0, 'tools/accuracy_order')
import run as R
from sipi.accuracy import SAFETY_FACTORS, PERMITTIVITY_SIGN_FACTORS
def judge(path):
    data = json.load(open(path)); rows = []; solved = 0
    for rec in data['records']:
        lv = rec['levels']
        if len(lv) < 4: continue
        solved += 1
        for key in lv[0]['quantities']:
            q = [l['quantities'][key] for l in lv]
            b = R.judge_quantity(q, 2.0)
            if b['status'] != 'judged': rows.append(dict(case=rec['id'], quantity=key, status=b['status'])); continue
            kind = R.KINDS[key]
            group = ('rising' if q[1] > q[0] else 'other') if kind == 'permittivity' else 'impedance'
            f = SAFETY_FACTORS['impedance'] if kind == 'impedance' else PERMITTIVITY_SIGN_FACTORS[group]
            est = b['estimate'] * f; ratio = est / b['actual'] if b['actual'] else math.inf
            limit = R.IMPEDANCE_OVER_ESTIMATE_LIMIT if kind == 'impedance' else R.OVER_ESTIMATE_LIMIT
            rows.append(dict(case=rec['id'], quantity=key, status='judged', kind=kind, group=group, factor=f,
                             actual=b['actual'], ratio=ratio, covered=est >= b['actual'],
                             over=b['actual'] >= R.OVER_ESTIMATE_FLOOR and ratio > limit))
    out = dict(solved=solved, below_noise=sum(r['status'] == 'below-noise' for r in rows))
    for g in ('impedance', 'rising', 'other'):
        rs = [r for r in rows if r.get('group') == g]
        if not rs: out[g] = None; continue
        fl = [r for r in rs if r['actual'] >= R.OVER_ESTIMATE_FLOOR]
        out[g] = dict(judged=len(rs), covered=sum(r['covered'] for r in rs), A=all(r['covered'] for r in rs),
                      B=not any(r['over'] for r in rs), ratio=[min(r['ratio'] for r in rs), max(r['ratio'] for r in rs)],
                      at_floor=len(fl), ratio_at_floor=[min(r['ratio'] for r in fl), max(r['ratio'] for r in fl)] if fl else None,
                      under=[(r['case'], r['quantity'], r['ratio']) for r in rs if not r['covered']],
                      over=[(r['case'], r['quantity'], r['ratio']) for r in rs if r['over']])
    return out
for p in sys.argv[1:]:
    print('==', p); print(json.dumps(judge(p), indent=1))
