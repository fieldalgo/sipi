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
from scipy.constants import c, epsilon_0, mu_0
from scipy.optimize import brentq
from scipy.special import j0, y0

from crosscheck import require_tool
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


def _shorted_rim_capacitance(count, rim=8*MM, refinement=1):
    """2D vacuum C' [F/m] between the barrel and the ground vias plus a grounded round rim.

    The A2 amendment's reference for three ground vias (preregistration amendment 1, user decision
    2026-12-14): the same meshine + P1 electrostatic rule as ground_ring_equivalent_radius, with the far
    circle at the board rim and grounded instead of insulated at 40 ring radii.
    """
    from galerkin import from_mesher
    from meshine import Circle, Domain, generate
    from sipi.quasistatic import capacitance_matrix
    a = b = .125*MM
    d = .6*MM
    scale = d+b
    polygon = 64*2**refinement
    centres = [(0., 0.)]+[(d/scale*math.cos(2*math.pi*k/count), d/scale*math.sin(2*math.pi*k/count))
                          for k in range(count)]
    radii = np.array([a/scale]+[b/scale]*count)
    centre = np.array(centres)
    outer = rim/scale
    domain = Domain(size=1.)
    domain.add_region('vacuum', Circle((0., 0.), outer, 256*2**refinement),
                      holes=[Circle(p, r, polygon) for p, r in zip(centres, radii)])
    slope = .1/2**refinement

    def size(x, y):
        gap = np.hypot(x[:, None]-centre[:, 0], y[:, None]-centre[:, 1])-radii
        nearest = np.argmin(gap, axis=1)
        return 2*np.pi*radii[nearest]/polygon+slope*np.maximum(gap[np.arange(len(x)), nearest], 0)

    def boundary(point):
        r = math.hypot(*point)
        return 'rim' if r > .99*outer else 'signal' if r < (a+d-b)/2/scale else 'ground'

    mesh = from_mesher(generate(domain, boundary, size_fn=size, candidate_order='stable'))
    mesh.nodes *= scale
    ground = np.union1d(mesh.boundary['ground'], mesh.boundary['rim'])
    return float(capacitance_matrix(mesh, 1., {'signal': mesh.boundary['signal']}, ground)[0, 0])


def test_a2_three_ground_vias_against_the_shorted_rim_electrostatics():
    """A2, N 3 (amendment 1, user decision 2026-12-14): Z_c / (j omega) at 10 MHz equals
    mu0 eps0 d / C' of the same shorted 8 mm rim within 0.5 %.

    The comparison with r_eq (insulated far wall) is recorded only, not judged: the leak through the
    three-via ring to the rim lowers L by 0.75 % (independent 2D electrostatics), more than the 0.5 %
    tolerance. Three ground vias are outside the product rules; the test lifts the rule to solve the
    cavity alone.
    """
    parts = plane_pair_via(count=4)
    via = _AnyReturnCount(parts.metals, parts.dielectrics, parts.drill_diameter, dict(parts.pads),
                          dict(parts.antipads), GroundViaRing(3, .6*MM, .25*MM), 'L1', 'L4',
                          board=Board(circle((0., 0.), 8*MM), 'shorted', (0., 0.), 0.))
    cavity, = via.analyze([1e7]).cavities
    inductance = (cavity.impedance[0]/(2j*math.pi*1e7)).real
    expected = mu_0*epsilon_0*.4*MM/_shorted_rim_capacitance(3)
    assert inductance == pytest.approx(expected, rel=5e-3)


# ------------------------------------------------------------------ A3

def _annulus_tm01(inner, outer, eps):
    f = lambda k: j0(k*inner)*y0(k*outer)-j0(k*outer)*y0(k*inner)
    ks = np.linspace(20., 6000., 20000)
    values = f(ks)
    i = int(np.flatnonzero(values[:-1]*values[1:] < 0)[0])
    return brentq(f, ks[i], ks[i+1])*c/(2*math.pi*math.sqrt(eps))


def test_a3_first_cavity_resonance_is_the_annular_tm01():
    """A3, N 4: 8 mm shorted round board, via at the centre: first resonance vs the r_eq-wall annulus
    TM01 within 1 %.

    A3 for N 8 (within 0.5 %) is NOT MET: 9.6568 GHz against 9.3496 GHz, +3.3 %. It is recorded in
    the documentation and not asserted here; see test_n8_first_resonance_against_scikit_fem (post hoc).
    """
    via = plane_pair_via(count=4, board=shorted_board())
    cavity, = via.analyze([1e9]).cavities
    r_eq = ground_ring_equivalent_radius(.25*MM, via.ground_vias).radius
    assert cavity.resonances[0] == pytest.approx(_annulus_tm01(r_eq, 8*MM, 4.), rel=1e-2)


def _scikit_fem_first_resonance(count, rim=8*MM, eps=4.):
    """First TM resonance [Hz] of the shorted round pair with the ground-via holes at V = 0, solved
    with scikit-fem P2 on a meshine triangulation (barrel hole left with a natural edge)."""
    skfem = require_tool('scikit-fem')
    from scipy.sparse.linalg import eigsh
    from skfem.helpers import dot, grad
    from galerkin import from_mesher
    from meshine import Circle, Domain, generate
    a = b = .125*MM
    ring = .6*MM
    centres = [(ring*math.cos(2*math.pi*k/count), ring*math.sin(2*math.pi*k/count)) for k in range(count)]
    domain = Domain(size=.25*MM)
    domain.add_region('p', Circle((0., 0.), rim, 256),
                      holes=[Circle((0., 0.), a, 64)]+[Circle(p, b, 64) for p in centres])

    def size(x, y):
        return np.minimum(.03*MM+.1*np.maximum(np.hypot(x, y)-.7*MM, 0), .25*MM)

    mesh = from_mesher(generate(domain, lambda p: 'edge', size_fn=size, candidate_order='stable'))
    tri = skfem.MeshTri(mesh.nodes.T.copy(), mesh.triangles.T.copy())
    basis = skfem.Basis(tri, skfem.ElementTriP2())
    stiffness = skfem.BilinearForm(lambda u, v, w: dot(grad(u), grad(v))).assemble(basis)
    mass = skfem.BilinearForm(lambda u, v, w: u*v).assemble(basis)
    facets = tri.boundary_facets()
    radius = np.hypot(*tri.p[:, tri.facets[:, facets]].mean(axis=1))
    fixed = basis.get_dofs(facets=facets[(radius > .99*rim) | ((radius > .4*MM) & (radius < .8*MM))]).all()
    free = np.setdiff1d(np.arange(basis.N), fixed)
    lam = eigsh(stiffness[free][:, free], k=1, M=mass[free][:, free], sigma=0, which='LM')[0]
    return float(np.sqrt(lam[0])*c/(2*math.pi*math.sqrt(eps)))


def test_n8_first_resonance_against_scikit_fem():
    """Post hoc (added 2026-12-14 after A3 N 8 was not met; not a preregistered criterion): the first
    resonance with eight ground vias against an independent scikit-fem P2 solve of the same 2D
    eigenproblem, within 0.5 %. The r_eq annulus of A3 uses the barrel-side equivalent radius; the
    outer mode sees the ring from outside (cage radius R (N b / R)^(1/N))."""
    via = plane_pair_via(count=8, board=Board(circle((0., 0.), 8*MM), 'shorted', (0., 0.), 0.))
    cavity, = via.analyze([1e9]).cavities
    assert cavity.resonances[0] == pytest.approx(_scikit_fem_first_resonance(8), rel=5e-3)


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
