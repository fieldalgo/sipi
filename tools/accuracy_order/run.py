# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Check the order assumed by sipi.accuracy against three mesh refinements.

Unshipped developer study. ``run`` solves each case of cases.json on the
default mesh (level 0) and on levels 1-3, where edge_size, far_size and grade
(and corner_size, if set) are divided by 2**level, and writes the raw values.
``judge`` applies the criteria fixed in README.md to that file. The 300,000
point mesher limit is raised for this study only (``--max-points``).

    python tools/accuracy_order/run.py run tools/accuracy_order/cases.json OUT.json
    python tools/accuracy_order/run.py judge OUT.json
"""
import argparse
import json
import math
import platform
import sys
import time

# Criteria (README.md, "Criteria"). Changing them after a run is a new study.
NOISE_RELATIVE = 2e-5          # quantity skipped when every level change is below this
OVER_ESTIMATE_LIMIT = 4.0      # criterion B: estimate / actual, for actual >= OVER_ESTIMATE_FLOOR
OVER_ESTIMATE_FLOOR = 1e-4
ORDER_CLIP = (0.5, 3.0)        # observed order used for the reference extrapolation
SAFETY_MARGIN = 1.25           # adjustment: factor = margin * worst actual / estimate, up to 0.05


def run(cases_path, out_path, max_points):
    from sipi import crosssection
    from sipi.accuracy import _quantities
    from sipi.template_document import TemplateSectionDocument
    original = crosssection.generate

    def generate(*args, **kwargs):
        kwargs['max_points'] = max_points
        return original(*args, **kwargs)
    crosssection.generate = generate
    cases = json.load(open(cases_path, encoding='utf-8'))['cases']
    records = []
    for case in cases:
        doc = TemplateSectionDocument(case['template'], case['parameters'])
        section = doc.section
        base = section.mesh_settings(**doc.mesh_options)
        levels = []
        for level in range(4):
            scale = 2.0 ** -level
            settings = dict(base, edge_size=base['edge_size'] * scale, far_size=base['far_size'] * scale,
                            grade=base['grade'] * scale)
            if 'corner_size' in base:
                settings['corner_size'] = base['corner_size'] * scale
            start = time.perf_counter()
            try:
                meshed = section.mesh(**settings)
                values = _quantities(meshed.line_parameters())
            except (MemoryError, ValueError) as exc:   # recorded; judge-kinds skips incomplete cases
                print(case['id'], level, 'failed', type(exc).__name__, exc, flush=True)
                break
            levels.append(dict(level=level, nodes=int(meshed.mesh.num_nodes),
                               seconds=round(time.perf_counter() - start, 2), quantities=values))
            print(case['id'], level, levels[-1]['nodes'], levels[-1]['seconds'], values, flush=True)
        records.append(dict(case, levels=levels))
        json.dump(dict(schema='sipi-tools.accuracy-order-run/1', python=sys.version.split()[0],
                       platform=platform.platform(), max_points=max_points, records=records),
                  open(out_path, 'w', encoding='utf-8'), indent=1)


def _order(a, b):
    return math.log2(abs(a) / abs(b)) if a and b else None


def judge_quantity(q, factor):
    q0, q1, q2, q3 = q
    d1, d2, d3 = q1 - q0, q2 - q1, q3 - q2
    out = dict(order_01_12=_order(d1, d2), order_12_23=_order(d2, d3))
    if max(abs(d1), abs(d2), abs(d3)) / abs(q0) < NOISE_RELATIVE:
        return dict(out, status='below-noise')
    p = out['order_12_23']
    if d2 * d3 > 0 and abs(d3) < abs(d2):
        p = min(max(p, ORDER_CLIP[0]), ORDER_CLIP[1])
        reference, asymptotic = q3 + d3 / (2 ** p - 1), True
    else:
        reference, asymptotic = q3, False
    estimate = abs(d1 / q0) * factor
    actual = abs(q0 / reference - 1)
    ratio = estimate / actual if actual else math.inf
    return dict(out, status='judged', asymptotic=asymptotic, reference=reference,
                estimate=estimate, actual=actual, actual_vs_finest=abs(q0 / q3 - 1),
                covered=estimate >= actual, ratio=ratio,
                over_estimate=actual >= OVER_ESTIMATE_FLOOR and ratio > OVER_ESTIMATE_LIMIT)


def judge(out_path):
    from sipi.accuracy import ASSUMED_ORDER
    factor = 2.0 ** ASSUMED_ORDER / (2.0 ** ASSUMED_ORDER - 1)
    data = json.load(open(out_path, encoding='utf-8'))
    rows, worst = [], {}
    for record in data['records']:
        for key in record['levels'][0]['quantities']:
            q = [lv['quantities'][key] for lv in record['levels']]
            row = dict(case=record['id'], family=record['family'], quantity=key, **judge_quantity(q, factor))
            rows.append(row)
            if row['status'] == 'judged':
                worst[record['family']] = max(worst.get(record['family'], 0.0), row['actual'] / row['estimate'])
    judged = [r for r in rows if r['status'] == 'judged']
    missed = sorted({r['family'] for r in judged if not r['covered']})
    if len(missed) * 2 >= len(worst):
        adjust = dict(scope='global', factor=_round_up(SAFETY_MARGIN * max(worst.values())))
    else:
        adjust = dict(scope='family', factors={f: _round_up(SAFETY_MARGIN * worst[f]) for f in missed})
    return dict(rows=rows, coverage=sum(r['covered'] for r in judged) / len(judged),
                criterion_a=not missed, criterion_b=not any(r['over_estimate'] for r in judged),
                missed_families=missed, worst_actual_over_estimate=worst,
                adjustment=adjust if missed else None)


# Study 2 (README "Study 2"): per-kind factors. Fixed before the validation run.
KINDS = {'z0': 'impedance', 'z_diff': 'impedance', 'z_common': 'impedance',
         'eps_eff': 'permittivity', 'eps_eff_odd': 'permittivity', 'eps_eff_even': 'permittivity'}
REGISTERED_KIND_FACTORS = {'impedance': 1.05, 'permittivity': 2.65}
MIN_VALIDATION_CASES = 12


def kind_factors(calibration_path):
    """Factor per kind from the calibration run: 1.25 x worst actual/estimate, up to 0.05, at least 1."""
    rows = judge(calibration_path)['rows']
    worst = {}
    for row in rows:
        if row['status'] == 'judged':
            kind = KINDS[row['quantity']]
            worst[kind] = max(worst.get(kind, 0.0), row['actual'] / row['estimate'])
    return {kind: max(1.0, _round_up(SAFETY_MARGIN * value)) for kind, value in worst.items()}


def judge_kinds(calibration_path, validation_path):
    factors = kind_factors(calibration_path)
    assert all(abs(factors[k] - REGISTERED_KIND_FACTORS[k]) < 1e-9 for k in factors), factors
    data = json.load(open(validation_path, encoding='utf-8'))
    rows, solved = [], 0
    for record in data['records']:
        if len(record['levels']) < 4:
            continue
        solved += 1
        levels = record['levels']
        for key in levels[0]['quantities']:
            q = [lv['quantities'][key] for lv in levels]
            base = judge_quantity(q, 2.0)                  # order-1 estimate, factor applied below
            row = dict(case=record['id'], family=record['family'], quantity=key, kind=KINDS[key], **base)
            if base['status'] == 'judged':
                for name, factor in (('kinds', factors[KINDS[key]]), ('global', 2.65)):
                    estimate = base['estimate'] * factor
                    ratio = estimate / base['actual'] if base['actual'] else math.inf
                    row[name] = dict(estimate=estimate, covered=estimate >= base['actual'], ratio=ratio,
                                     over_estimate=base['actual'] >= OVER_ESTIMATE_FLOOR and ratio > OVER_ESTIMATE_LIMIT)
            if KINDS[key] == 'permittivity':           # report only: cancellation indicator
                partner = 'z0' if key == 'eps_eff' else ('z_diff' if key == 'eps_eff_odd' else 'z_common')
                qz = [lv['quantities'][partner] for lv in levels]
                row['first_change_vs_impedance'] = abs((q[1] - q[0]) / q[0]) / abs((qz[1] - qz[0]) / qz[0])
            rows.append(row)
    judged = [r for r in rows if r['status'] == 'judged']
    enough = solved >= MIN_VALIDATION_CASES
    verdict = dict(
        solved_cases=solved, enough_cases=enough,
        coverage_kinds=sum(r['kinds']['covered'] for r in judged) / len(judged),
        coverage_global=sum(r['global']['covered'] for r in judged) / len(judged),
        criterion_a=all(r['kinds']['covered'] for r in judged),
        criterion_b=not any(r['kinds']['over_estimate'] for r in judged))
    verdict['adopt_kinds'] = enough and verdict['criterion_a'] and verdict['criterion_b']
    return dict(factors=factors, verdict=verdict, rows=rows)


def _round_up(x):
    return math.ceil(x / 0.05 - 1e-9) * 0.05


def main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='command', required=True)
    r = sub.add_parser('run')
    r.add_argument('cases')
    r.add_argument('out')
    r.add_argument('--max-points', type=int, default=2_000_000)
    j = sub.add_parser('judge')
    j.add_argument('out')
    k = sub.add_parser('judge-kinds')
    k.add_argument('calibration')
    k.add_argument('validation')
    args = parser.parse_args(argv)
    if args.command == 'run':
        run(args.cases, args.out, args.max_points)
    elif args.command == 'judge':
        print(json.dumps(judge(args.out), indent=1))
    else:
        print(json.dumps(judge_kinds(args.calibration, args.validation), indent=1))


if __name__ == '__main__':
    main()
