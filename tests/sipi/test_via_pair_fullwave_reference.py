# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""DifferentialVia against a stored independent 3D full-wave reference (V6 for pairs).

The reference (NGSolve, run only as a separate process in fieldalgo/sipi-lab; results only) holds the
mixed-mode S of three via pairs with its port references (Z_d, Z_c). SIPI's single-ended S at
z_ref = 50 ohm is renormalized to those references and compared with the criteria registered before
the full-wave runs: |dSdd11|, |dSdd21| <= 0.05 and |d angle Sdd21| <= 3 deg (differential), and
|dScc11|, |dScc21| <= 0.05 (common mode, judged separately). Failures are kept as recorded.
"""
import json
import math
from pathlib import Path

import numpy as np
import pytest
from sipi import DifferentialVia, GroundViaRing, ViaDielectric, ViaMetal

RECORD = json.loads((Path(__file__).with_name('reference_values')/'ngsolve'/'via_pair_fullwave.json').read_text())
CASES = {case['name']: case for case in RECORD['cases']}
# V_mm = TV V and I_mm = TI I in the order d1, c1, d2, c2 (V_d = V_p - V_n, I_d = (I_p - I_n)/2).
TV = np.array([[1, -1, 0, 0], [.5, .5, 0, 0], [0, 0, 1, -1], [0, 0, .5, .5]])
TI = np.array([[.5, -.5, 0, 0], [1, 1, 0, 0], [0, 0, .5, -.5], [0, 0, 1, 1]])


def build(via):
    return DifferentialVia(
        metals=[ViaMetal(name, role) for name, role in via['metals']],
        dielectrics=[ViaDielectric(t, eps, tan) for t, eps, tan in via['dielectrics']],
        drill_diameter=via['drill_diameter'], pads=via['pads'], antipads=via['antipads'],
        ground_vias=GroundViaRing(**via['ground_vias']), entry=via['entry'], exit=via['exit'],
        pitch=via['pitch'])


def renormalize(s, z0, zref):
    eye = np.eye(4)
    z = z0*(eye+s)@np.linalg.inv(eye-s)
    zm = TV@z@np.linalg.inv(TI)
    r, root = np.diag(zref), np.diag(np.sqrt(zref))
    return np.linalg.inv(root)@(zm-r)@np.linalg.inv(zm+r)@root


def deltas(case):
    f = np.array(case['frequencies_hz'])
    result = build(case['via']).analyze(f, z_ref=50.)
    assert tuple(result.network.port_names) == ('entry_p', 'entry_n', 'exit_p', 'exit_n')
    rows = []
    for s_se, zref, stored in zip(result.network.s, case['z_ref_ohm'], case['s_mixed']):
        fw = np.array([[complex(*c) for c in row] for row in stored])
        sp = renormalize(s_se, 50., np.array(zref))
        rows.append(dict(dSdd11=abs(sp[0, 0]-fw[0, 0]), dSdd21=abs(sp[2, 0]-fw[2, 0]),
                         dangSdd21=abs(math.degrees(np.angle(sp[2, 0]/fw[2, 0]))),
                         dScc11=abs(sp[1, 1]-fw[1, 1]), dScc21=abs(sp[3, 1]-fw[3, 1])))
    return f, rows


def test_renormalization_matches_mixed_mode_at_equal_references():
    case = CASES['P1']
    result = build(case['via']).analyze(np.array(case['frequencies_hz'][:3]), z_ref=50.)
    mm = result.network.mixed_mode()
    for s_se, s_mm in zip(result.network.s, mm.s):
        sp = renormalize(s_se, 50., np.array([100., 25., 100., 25.]))
        # mixed_mode orders d1, d2, c1, c2.
        order = [0, 2, 1, 3]
        assert np.allclose(sp, s_mm[np.ix_(order, order)], atol=1e-12)


def test_reference_is_reciprocal_and_mode_pure():
    for case in RECORD['cases']:
        for stored in case['s_mixed']:
            s = np.array([[complex(*c) for c in row] for row in stored])
            assert np.abs(s-s.T).max() < 2e-3, case['name']
            assert abs(s[0, 1]) < 1e-3 and abs(s[2, 1]) < 1e-3, case['name']


@pytest.mark.parametrize('name', sorted(CASES))
def test_pair_against_fullwave_reference_up_to_f_max(name):
    case = CASES[name]
    verdict = case['verdict']
    f, rows = deltas(case)
    assert f.max() == pytest.approx(case['f_max_hz'], rel=1e-9)
    dd = [r['dSdd11'] <= .05 and r['dSdd21'] <= .05 and r['dangSdd21'] <= 3. for r in rows]
    cc = [r['dScc11'] <= .05 and r['dScc21'] <= .05 for r in rows]
    # The verdicts stay as recorded: a point that passed keeps passing and a recorded failure is not hidden.
    assert [float(x) for x, ok in zip(f, dd) if not ok] == pytest.approx(verdict['failed_dd_hz'])
    assert [float(x) for x, ok in zip(f, cc) if not ok] == pytest.approx(verdict['failed_cc_hz'])
    for key, recorded in verdict['max_judged'].items():
        if key.startswith('fw'):
            continue
        assert max(r[key] for r in rows) == pytest.approx(abs(recorded), abs=2e-3), key
