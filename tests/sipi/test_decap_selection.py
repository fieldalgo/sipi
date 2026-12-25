# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Decap selection (sipi.decap_selection): closed forms, an independent enumeration, the document.

The pre-registered study (V1-V5, 306 cases) is in sipi-lab notes/decap-selection-2026-12-25;
these tests keep its checks on a smaller set.
"""
import cmath
import itertools
import json
import math
import random

import numpy as np
import pytest

from sipi import cli
from sipi.decap_selection import (MAX_COMBINATIONS, DecapPart, DecapSelectionDocument, decap_combinations,
                                  select_decaps, target_from_table)
from sipi.pdn import Decap, Vrm

F = np.geomspace(1e4, 1e9, 200)
D1 = Decap(1e-6, esr=8e-3, esl=4e-10, mounting_inductance=3e-10)
D2 = Decap(1e-8, esr=2e-2, esl=3e-10, mounting_inductance=2e-10)


def branch(d, f):
    w = 2 * math.pi * f
    return complex(d.esr, w * (d.esl + d.mounting_inductance) - 1 / (w * d.capacitance))


def rel(a, b):
    return abs(a - b) / abs(b)


def test_single_and_identical_decaps_match_the_series_rlc():
    for n in range(1, 9):
        z = select_decaps(F, 1.0, [], max_parts=0, fixed=[(D1, n)]).impedance
        assert max(rel(a, abs(branch(D1, f)) / n) for f, a in zip(F, z)) <= 1e-12


def test_vrm_and_plane_capacitance_match_the_parallel_closed_form():
    vrm, cp = Vrm(3e-3, 8e-9), 2e-8
    z = select_decaps(F, 1.0, [], max_parts=0, vrm=vrm, plane_capacitance=cp).impedance
    for f, a in zip(F, z):
        w = 2 * math.pi * f
        exact = abs(complex(vrm.resistance, w * vrm.inductance)
                    / complex(1 - w * w * vrm.inductance * cp, w * vrm.resistance * cp))
        assert rel(a, exact) <= 1e-12


def test_two_decaps_in_parallel_and_their_antiresonance():
    z = select_decaps(F, 1.0, [], max_parts=0, fixed=[(D1, 1), (D2, 1)]).impedance
    for f, a in zip(F, z):
        z1, z2 = branch(D1, f), branch(D2, f)
        assert rel(a, abs(z1 * z2 / (z1 + z2))) <= 1e-12
    srf = [1 / (2 * math.pi * math.sqrt((d.esl + d.mounting_inductance) * d.capacitance)) for d in (D1, D2)]
    peaks = [k for k in range(1, len(F) - 1) if srf[0] < F[k] < srf[1] and z[k] > z[k - 1] and z[k] > z[k + 1]]
    assert peaks


def test_series_resonance_gives_the_esr():
    f0 = 1 / (2 * math.pi * math.sqrt((D1.esl + D1.mounting_inductance) * D1.capacitance))
    doc = DecapSelectionDocument(dict(start_hz=f0, stop_hz=f0, points=1), dict(impedance_ohms=1.0), [],
                                 max_parts=0, fixed=[dict(name='d', capacitance_f=D1.capacitance, esr_ohms=D1.esr,
                                                          esl_h=D1.esl, mounting_inductance_h=D1.mounting_inductance,
                                                          count=1)])
    assert rel(float(doc.analyze().impedance[0]), D1.esr) <= 1e-9


def test_target_table_is_linear_in_log_frequency_and_log_impedance():
    table = [(1e4, 0.02), (1e6, 0.005), (1e8, 0.05)]
    assert np.allclose(target_from_table([t[0] for t in table], table), [t[1] for t in table], rtol=1e-12, atol=0)
    mids = [math.sqrt(a[0] * b[0]) for a, b in zip(table, table[1:])]
    expect = [math.sqrt(a[1] * b[1]) for a, b in zip(table, table[1:])]
    assert np.allclose(target_from_table(mids, table), expect, rtol=1e-12, atol=0)
    with pytest.raises(ValueError, match='inside the target table'):
        target_from_table([1e3], table)


VRM = Vrm(2e-3, 5e-9)
BAND = np.geomspace(1e5, 3e7, 40)


def test_fewest_parts_first_then_cost_over_margin():
    damped = DecapPart('damped', Decap(1e-6, esr=1e-2, esl=5e-10), 4, cost=0.5)
    cheap = DecapPart('cheap', Decap(1e-6, esr=5e-3, esl=3e-10), 4, cost=0.1)
    result = select_decaps(BAND, 0.7, [damped, cheap], max_parts=6, vrm=VRM)
    assert result.status == 'selected' and result.counts == (0, 1) and result.cost == 0.1
    # The damped part alone has the smaller margin; cost ranks before margin.
    alone = select_decaps(BAND, 0.7, [damped], max_parts=1, vrm=VRM)
    assert alone.counts == (1,) and alone.margin < result.margin <= 1
    # Without costs the margin decides.
    free = [DecapPart(p.name, p.decap, p.max_count) for p in (damped, cheap)]
    assert select_decaps(BAND, 0.7, free, max_parts=6, vrm=VRM).counts == (1, 0)


def test_tie_break_takes_the_smallest_count_vector():
    same = Decap(1e-6, esr=1e-2, esl=5e-10)
    result = select_decaps(BAND, 0.5, [DecapPart('a', same, 4), DecapPart('b', same, 4)], max_parts=6, vrm=VRM)
    assert result.status == 'selected' and result.counts == (0, 1)


def test_none_reports_the_closest_combination():
    part = DecapPart('10u', Decap(1e-5, esr=5e-3, esl=6e-10), 2)
    result = select_decaps(np.geomspace(1e5, 1e8, 40), 1e-4, [part], max_parts=6, vrm=VRM)
    assert result.status == 'none' and result.counts == (2,) and result.margin > 1
    record = result.to_dict()
    assert record['selection'] is None and record['closest']['counts'] == [dict(name='10u', count=2)]


def test_empty_combination_is_infinite_and_never_meets_the_target():
    part = DecapPart('1u', Decap(1e-6, esr=1e-2, esl=5e-10), 3)
    result = select_decaps(np.geomspace(1e5, 1e8, 40), 1.0, [part], max_parts=3)
    assert result.counts == (2,) and result.combinations == 4
    record = select_decaps(np.geomspace(1e5, 1e8, 40), 1e-9, [], max_parts=0).to_dict()
    assert record['status'] == 'none' and record['closest']['margin'] is None
    assert record['closest']['impedance_ohms'][0] is None


def test_vrm_alone_needs_no_part():
    part = DecapPart('10u', Decap(1e-5, esr=5e-3, esl=6e-10), 4)
    result = select_decaps(np.geomspace(1e3, 1e5, 40), 1.0, [part], max_parts=4, vrm=VRM)
    assert result.status == 'selected' and result.counts == (0,) and result.parts == 0


def independent(frequency, target, parts, max_parts, vrm):
    """Pure-Python enumeration with the documented ranking (margins equal within 1e-12)."""
    rows = []
    for counts in itertools.product(*[range(p.max_count + 1) for p in parts]):
        if sum(counts) > max_parts:
            continue
        worst = 0.0
        for f, zt in zip(frequency, target):
            y = 1 / complex(vrm.resistance, 2 * math.pi * f * vrm.inductance)
            for n, p in zip(counts, parts):
                y += n / branch(p.decap, f)
            worst = max(worst, abs(1 / y) / zt)
        cost = sum(n * p.cost for n, p in zip(counts, parts)) if parts and parts[0].cost is not None else 0.0
        rows.append((counts, sum(counts), cost, worst))
    met = [r for r in rows if r[3] <= 1]
    if met:
        fewest = min(r[1] for r in met)
        pool = [r for r in met if r[1] == fewest]
        cheapest = min(r[2] for r in pool)
        pool = [r for r in pool if math.isclose(r[2], cheapest, rel_tol=1e-12)]
    else:
        pool = rows
    best = min(r[3] for r in pool)
    pool = [r for r in pool if math.isclose(r[3], best, rel_tol=1e-12)]
    if not met:
        fewest = min(r[1] for r in pool)
        pool = [r for r in pool if r[1] == fewest]
        cheapest = min(r[2] for r in pool)
        pool = [r for r in pool if math.isclose(r[2], cheapest, rel_tol=1e-12)]
    return ('selected' if met else 'none'), min(pool)


@pytest.mark.parametrize('seed', range(40))
def test_agrees_with_an_independent_enumeration(seed):
    rng = random.Random(1000 + seed)
    priced = rng.random() < 0.5
    parts = [DecapPart(f'p{k}', Decap(math.exp(rng.uniform(math.log(1e-9), math.log(1e-4))),
                                      esr=rng.uniform(1e-3, .1), esl=rng.uniform(2e-10, 2e-9),
                                      mounting_inductance=rng.uniform(0, 1e-9)),
                       rng.randint(0, 3), cost=round(rng.uniform(.01, 1), 2) if priced else None)
             for k in range(rng.randint(1, 3))]
    frequency = np.geomspace(10 ** rng.uniform(4, 6), 10 ** rng.uniform(6.5, 8), 20)
    target = np.full(len(frequency), math.exp(rng.uniform(math.log(5e-3), math.log(1.0))))
    vrm = Vrm(rng.uniform(1e-3, 1e-2), rng.uniform(1e-9, 5e-8))
    max_parts = rng.randint(0, 6)
    result = select_decaps(frequency, target, parts, max_parts=max_parts, vrm=vrm)
    status, (counts, size, cost, margin) = independent(frequency, target, parts, max_parts, vrm)
    assert (result.status, result.counts, result.parts) == (status, counts, size)
    assert rel(result.margin, margin) <= 1e-12


def doc_data(**changes):
    data = dict(schema='sipi.decap-selection/1', frequency=dict(start_hz=1e5, stop_hz=3e7, points=40),
                target=dict(impedance_ohms=0.7), vrm=dict(resistance_ohms=2e-3, inductance_h=5e-9),
                plane_capacitance_f=0.0, fixed=[],
                parts=[dict(name='damped', capacitance_f=1e-6, esr_ohms=1e-2, esl_h=5e-10, mounting_inductance_h=0.0,
                            max_count=4, cost=0.5),
                       dict(name='cheap', capacitance_f=1e-6, esr_ohms=5e-3, esl_h=3e-10, mounting_inductance_h=0.0,
                            max_count=4, cost=0.1)],
                search=dict(max_parts=6))
    data.update(changes)
    return data


def test_document_round_trip_and_the_python_call():
    doc = DecapSelectionDocument.from_dict(doc_data())
    assert DecapSelectionDocument.loads(doc.dumps()).dumps() == doc.dumps()
    parts = [DecapPart(p['name'], Decap(p['capacitance_f'], esr=p['esr_ohms'], esl=p['esl_h'],
                                        mounting_inductance=p['mounting_inductance_h']), p['max_count'], p['cost'])
             for p in doc_data()['parts']]
    direct = select_decaps(np.geomspace(1e5, 3e7, 40), 0.7, parts, max_parts=6, vrm=VRM)
    assert doc.analyze().to_dict() == direct.to_dict()


def test_save_validate_and_run_twice_give_the_same_result(tmp_path, capsys):
    path = tmp_path / 'decaps.json'
    path.write_text(DecapSelectionDocument.from_dict(doc_data()).dumps(), encoding='utf-8')
    assert cli.main(['validate', str(path)]) == 0
    outputs = []
    for k in range(2):
        out = tmp_path / f'run{k}.json'
        assert cli.main(['run', str(path), '--output', str(out)]) == 0
        outputs.append(json.loads(out.read_text(encoding='utf-8'))['execution']['result'])
    assert json.dumps(outputs[0], sort_keys=True) == json.dumps(outputs[1], sort_keys=True)
    result = outputs[0]
    assert result['status'] == 'selected' and result['selection']['counts'][1] == dict(name='cheap', count=1)
    assert result['model'] == 'lumped-decap-selection' and result['coverage'] == 'frequency-samples-only'


def part(name, **changes):
    return dict(dict(name=name, capacitance_f=1e-6, esr_ohms=1e-2, esl_h=5e-10, mounting_inductance_h=0.0,
                     max_count=4, cost=None), **changes)


@pytest.mark.parametrize('changes, message', [
    (dict(parts=[part(f'x{k}', max_count=64) for k in range(8)], search=dict(max_parts=64)), 'exceed the limit'),
    (dict(parts=[part('a', cost=0.1), part('b')]), 'cost for every part'),
    (dict(target=dict(table=[dict(frequency_hz=1e6, impedance_ohms=.1), dict(frequency_hz=1e7, impedance_ohms=.1)])),
     'inside the target table'),
    (dict(frequency=dict(start_hz=1e8, stop_hz=1e5, points=40)), 'must not exceed'),
    (dict(frequency=dict(start_hz=1e5, stop_hz=1e5, points=2)), 'points 1'),
    (dict(parts=[part('z', capacitance_f=0.0)]), 'capacitance_f must be > 0'),
    (dict(parts=[part('n', esr_ohms=-1e-2)]), 'esr_ohms must be >= 0'),
    (dict(parts=[part('a'), part('a')]), 'unique'),
    (dict(parts=[part('a', max_count=65)]), 'max_count'),
    (dict(vrm=dict(resistance_ohms=0.0, inductance_h=0.0)), 'needs resistance or inductance'),
    (dict(target=dict(impedance_ohms=0.0)), 'must be > 0'),
    (dict(extra=1), 'missing or unknown'),
])
def test_document_refuses(changes, message):
    with pytest.raises(ValueError, match=message):
        DecapSelectionDocument.from_dict(doc_data(**changes))


def test_combination_count():
    assert decap_combinations([], 5) == 1
    assert decap_combinations([3, 4], 5) == 17
    assert decap_combinations([2, 2, 2], 6) == 27
    assert decap_combinations([64] * 8, 64) > MAX_COMBINATIONS
