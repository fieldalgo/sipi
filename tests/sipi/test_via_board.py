# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""sipi.via/2: closed-form references (A2, A3), version 1 identity (B5) and consistency.

A2, A3 and B5 are preregistered: their criteria were fixed before the model was written.
The plane-pair references A1 and A4 are in test_plane_pair_rims.py.
"""
import json
import math

import numpy as np
import pytest
from scipy.constants import c, mu_0
from scipy.optimize import brentq
from scipy.special import j0, y0

from sipi.plane import circle
from sipi.via import CAVITY_WARNING, Backdrill, GroundViaRing, Via, ViaDielectric, ViaMetal, ground_ring_equivalent_radius
from sipi.via_board import (OPEN_RIM_WARNING, PARTIAL_CAVITY_WARNING, Board, BoardVia, BoardViaDocument,
                            PlaneConductor)

MM = 1e-3


def plane_pair_via(*, count=4, ring_radius=.6*MM, tan=0., board=None, conductor=None):
    """The plane-pair stackup of the full-wave comparison: L1 / 0.15 / L2 plane / 0.4 / L3 plane / 0.15 / L4."""
    return BoardVia([ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'plane'),
                     ViaMetal('L4', 'signal')],
                    [ViaDielectric(.15*MM, 4., tan), ViaDielectric(.4*MM, 4., tan), ViaDielectric(.15*MM, 4., tan)],
                    .25*MM, {'L1': .5*MM, 'L4': .5*MM}, {'L2': .7*MM, 'L3': .7*MM},
                    GroundViaRing(count, ring_radius, .25*MM), 'L1', 'L4', board=board, plane_conductor=conductor)


class _AnyReturnCount(BoardVia):
    """Test-only: lifts the four-ground-via rule so that the cavity of a three-via ring can be solved."""

    def _check_return_count(self, planes, end):
        pass


def shorted_board(radius=8*MM):
    return Board(circle((0., 0.), radius), 'shorted', (0., 0.), 45.)


# ------------------------------------------------------------------ A2

@pytest.mark.parametrize('count', [4, 8])
def test_a2_low_frequency_limit_is_the_coaxial_inductance(count):
    """A2: Z_c / (j omega) at 10 MHz equals mu0 d / (2 pi) ln(r_eq / a) within 0.5 %, 8 mm shorted board."""
    via = plane_pair_via(count=count, board=shorted_board())
    result = via.analyze([1e7])
    cavity, = result.cavities
    inductance = (cavity.impedance[0]/(2j*math.pi*1e7)).real
    r_eq = ground_ring_equivalent_radius(.25*MM, via.ground_vias).radius
    expected = mu_0*.4*MM/(2*math.pi)*math.log(r_eq/(.125*MM))
    assert inductance == pytest.approx(expected, rel=5e-3)
    if count == 4:
        assert expected == pytest.approx(123.64e-12, abs=.01e-12)


# ------------------------------------------------------------------ A3

def _annulus_tm01(inner, outer, eps):
    f = lambda k: j0(k*inner)*y0(k*outer)-j0(k*outer)*y0(k*inner)
    ks = np.linspace(20., 6000., 20000)
    values = f(ks)
    i = int(np.flatnonzero(values[:-1]*values[1:] < 0)[0])
    return brentq(f, ks[i], ks[i+1])*c/(2*math.pi*math.sqrt(eps))


@pytest.mark.parametrize('count,tolerance', [(8, 5e-3), (4, 1e-2)])
def test_a3_first_cavity_resonance_is_the_annular_tm01(count, tolerance):
    """A3: 8 mm shorted round board, via at the centre: first resonance vs the r_eq-wall annulus TM01."""
    via = plane_pair_via(count=count, board=shorted_board())
    cavity, = via.analyze([1e9]).cavities
    r_eq = ground_ring_equivalent_radius(.25*MM, via.ground_vias).radius
    assert cavity.resonances[0] == pytest.approx(_annulus_tm01(r_eq, 8*MM, 4.), rel=tolerance)


# ------------------------------------------------------------------ B5

def _v1_cases():
    s = {'S1': ([('L1', 'signal'), ('L2', 'plane'), ('L3', 'signal')], [.2, .2], 4, 'L1', 'L3', None),
         'S2': ([('L1', 'signal'), ('L2', 'plane'), ('L3', 'plane'), ('L4', 'signal')], [.15, .4, .15], 4,
                'L1', 'L4', None),
         'S3': ([('L1', 'signal'), ('L2', 'plane'), ('L3', 'plane'), ('L4', 'signal')], [.15, .4, .15], 8,
                'L1', 'L4', None),
         'S4': ([('L1', 'signal'), ('L2', 'plane'), ('L3', 'signal'), ('L4', 'plane'), ('L5', 'plane'),
                 ('L6', 'plane')], [.2, .4, .4, .4, .4], 4, 'L1', 'L3', (.3, .4))}
    for name, (metals, thickness, count, entry, exit_, backdrill) in s.items():
        yield name, dict(metals=[ViaMetal(*m) for m in metals],
                         dielectrics=[ViaDielectric(t*MM, 4., .01) for t in thickness],
                         drill_diameter=.25*MM, pads={m: .5*MM for m, r in metals if r == 'signal' and m in (entry, exit_)},
                         antipads={m: .7*MM for m, r in metals if r == 'plane'},
                         ground_vias=GroundViaRing(count, .6*MM, .25*MM), entry=entry, exit=exit_,
                         backdrill=None if backdrill is None else Backdrill(backdrill[0]*MM, backdrill[1]*MM))
    yield 'six-layer stub', dict(
        metals=[ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'signal'),
                ViaMetal('L4', 'plane'), ViaMetal('L5', 'plane'), ViaMetal('L6', 'signal')],
        dielectrics=[ViaDielectric(t, e, .02) for t, e in
                     [(.1*MM, 3.7), (.2*MM, 4.0), (.3*MM, 4.2), (.2*MM, 4.0), (.1*MM, 3.7)]],
        drill_diameter=.25*MM, pads={'L1': .5*MM, 'L3': .5*MM}, antipads={'L2': .7*MM, 'L4': .7*MM, 'L5': .7*MM},
        ground_vias=GroundViaRing(6, 1.*MM, .25*MM), entry='L3', exit='L1')


@pytest.mark.parametrize('name,parts', list(_v1_cases()), ids=[n for n, _ in _v1_cases()])
def test_b5_without_a_board_version_2_is_version_1(name, parts):
    """B5: no board: S, record and f_max equal sipi.via/1 to 1e-12 relative."""
    via1, via2 = Via(**parts), BoardVia(**parts)
    assert via2.frequency_limit() == via1.frequency_limit()
    f = np.linspace(0., via1.frequency_limit()[0], 7)
    r1, r2 = via1.analyze(f), via2.analyze(f)
    assert np.max(np.abs(r2.network.s-r1.network.s)) <= 1e-12*np.max(np.abs(r1.network.s))
    record = r2.record()
    assert record.pop('schema') == 'sipi.via-result/2'
    assert record.pop('cavities') == [] and record.pop('board_rim') is None
    assert record.pop('local_crossing_correction') is None
    expected = r1.record()
    expected.pop('schema')
    assert record == expected
    document = json.loads(BoardViaDocument(via2, f).dumps())
    assert document['schema'] == 'sipi.via/2' and document['board'] is None


# ------------------------------------------------------------------ consistency

def test_board_result_record_and_rules():
    via = plane_pair_via(board=Board(circle((0., 0.), 6*MM), 'open', (0., 0.)))
    f_max, basis = via.frequency_limit()
    names = [x['criterion'] for x in basis]
    assert names == ['return_loop', 'section_length', 'cavity_sheet', 'plane_mesh']
    assert f_max == pytest.approx(min(x['limit_hz'] for x in basis))
    result = via.analyze([0., 1e9, 5e9])
    record = result.record()
    assert record['schema'] == 'sipi.via-result/2' and record['board_rim'] == 'open'
    assert record['local_crossing_correction'] == 'none'
    cavity, = record['cavities']
    assert (cavity['top_plane'], cavity['bottom_plane'], cavity['sections']) == ('L2', 'L3', [1])
    assert cavity['impedance_ohm']['real'][0] == 0 and cavity['impedance_ohm']['imag'][0] == 0
    assert CAVITY_WARNING not in result.warnings and OPEN_RIM_WARNING in result.warnings
    lossy = plane_pair_via(tan=.01, board=Board(circle((0., 0.), 6*MM), 'open', (0., 0.)))
    assert OPEN_RIM_WARNING not in lossy.model_warnings()


def test_dc_resistance_of_lossy_planes():
    via = plane_pair_via(board=shorted_board(4*MM), conductor=PlaneConductor(5.8e7, 35e-6))
    # At 10 kHz the 35 um copper is far thinner than the skin depth (0.66 mm).
    cavity, = via.analyze([0., 1e4]).cavities
    assert cavity.impedance[0].imag == 0 and cavity.impedance[0].real > 0
    assert cavity.impedance[1].real == pytest.approx(cavity.impedance[0].real, rel=1e-3)


def test_backdrill_ending_between_planes_keeps_the_coaxial_section():
    metals = [ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'signal'), ViaMetal('L4', 'plane'),
              ViaMetal('L5', 'plane'), ViaMetal('L6', 'plane')]
    via = BoardVia(metals, [ViaDielectric(t*MM, 4.) for t in (.2, .4, .4, .4, .4)], .25*MM,
                   {'L1': .5*MM, 'L3': .5*MM}, {f'L{k}': .7*MM for k in (2, 4, 5, 6)},
                   GroundViaRing(4, .6*MM, .25*MM), 'L1', 'L3', backdrill=Backdrill(.6*MM, .4*MM),
                   board=shorted_board(4*MM))
    # Barrel from 1.8 mm down to 0.6 mm: crosses L2-L4 (with the signal layer L3), ends inside L4-L5.
    result = via.analyze([1e9])
    cavity, = result.cavities
    assert (cavity.top_plane, cavity.bottom_plane, cavity.sections) == ('L2', 'L4', (1, 2))
    assert PARTIAL_CAVITY_WARNING.format(top='L4', bottom='L5') in result.warnings
    assert PARTIAL_CAVITY_WARNING.format(top='L5', bottom='L6') not in result.warnings


def test_document_round_trip():
    via = plane_pair_via(board=Board(circle((1*MM, 2*MM), 5*MM), 'shorted', (1*MM, 2*MM), 30.),
                         conductor=PlaneConductor())
    document = BoardViaDocument(via, [1e9, 2e9])
    data = json.loads(document.dumps())
    assert data['board'] == dict(outline=dict(circle=dict(center=[1*MM, 2*MM], radius=5*MM)), rim='shorted',
                                 via_position=[1*MM, 2*MM])
    assert data['ground_vias']['start_angle_deg'] == 30.
    again = BoardViaDocument.loads(document.dumps())
    assert again.dumps() == document.dumps()
    assert np.array_equal(again.analyze().network.s, document.analyze().network.s)
    polygon = dict(data, board=dict(data['board'], outline=dict(polygon=[[-4*MM, -3*MM], [6*MM, -3*MM],
                                                                          [6*MM, 7*MM], [-4*MM, 7*MM]])))
    assert BoardViaDocument.from_dict(polygon).via.board.is_circle is False


@pytest.mark.parametrize('change,message', [
    (lambda d: d['board'].pop('rim'), 'missing'),
    (lambda d: d['board'].update(rim='lossy'), 'rim'),
    (lambda d: d['board'].update(rim='matched', via_position=[1e-3, 0.]), 'centred'),
    (lambda d: d['board'].update(via_position=[4.9e-3, 0.]), 'inside'),
    (lambda d: d['ground_vias'].update(count=3), 'four'),
    (lambda d: d.update(board=None), 'needs a board'),
    (lambda d: d['frequency_hz'].append(30e9), 'f_max'),
], ids=['no rim', 'unknown rim', 'matched off centre', 'off the board', 'three vias', 'angle without board',
        'above f_max'])
def test_document_errors(change, message):
    data = json.loads(BoardViaDocument(plane_pair_via(board=shorted_board(5*MM)), [1e9]).dumps())
    change(data)
    with pytest.raises(ValueError, match=message):
        BoardViaDocument.from_dict(data)
