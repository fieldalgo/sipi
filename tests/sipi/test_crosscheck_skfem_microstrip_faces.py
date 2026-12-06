# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Microstrip face currents of the SIPI panel path against an independent quadratic volume solution.

``sipi.grounded_face_conductor.grounded_face_current_factors`` labels each straight edge of
galerkin's bottom-ground panel solve as the bottom, top, left or right face of a Trace and
transforms it to the signal unit-current basis. This test solves the same vacuum section with
scikit-fem (quadratic triangles on a tensor grid graded geometrically toward the conductor
corners; no code shared with the panel solver), identifies each face by its coordinates, and
compares every face entry (i, j) with the SIPI value carrying the same label. A wrong edge-to-face
assignment (an edge order, orientation or owner mix-up) moves values by tens of per cent.

The volume method, its corner-series tail fit and the two gates are those of the OpenPhysics
cross-check ``tests/galerkin/test_crosscheck_skfem_panel_edge_currents.py`` at
fieldalgo/openphysics 0514fce8 (study: ``benchmarks/panel_edge_currents_volume.md``, where the
full study's reference values for these two sections are tabulated): values at the test's
resolutions (128 panels per edge; 2 grid lines per octave) within 2e-2, and the limits both
sequences point to (panels first order from 64 to 128, volume levels second order from 1 to 2
lines per octave) within 2e-3 and closer than the panels' own last change. Section: strips
0.3 mm x 35 um, 0.2 mm above the bottom ground, box 6 mm x 3 mm; the pair has a 0.2 mm gap.
"""
from functools import lru_cache

import numpy as np
import pytest
from crosscheck import Stopwatch, emit, make_record, observable, require_tool

from sipi.constants import epsilon_0
from sipi.grounded_corner_conductor import grounded_corner_face_current_factors
from sipi.grounded_face_conductor import grounded_face_current_factors
from sipi.templates import coupled_microstrip, microstrip

THICKNESS = 35e-6
R0 = 1e-6 * THICKNESS                       # smallest grid cell
WINDOW = (1e-4, 1e-1)                       # fitted cuts rho, relative to the face length
EXPONENTS = (1 / 3, 1.0, 5 / 3, 7 / 3)
FACES = ('bottom', 'top', 'left', 'right')
SHAPE = dict(substrate_height=.2e-3, eps_r=1., thickness=THICKNESS, air_height=2.8e-3, box_width=6e-3)
SECTIONS = {'microstrip': lambda: microstrip(width=.3e-3, **SHAPE),
            'coupled-microstrip': lambda: coupled_microstrip(width=.3e-3, gap=.2e-3, **SHAPE)}


def _interval(a, b, singular_a, singular_b, per_octave, cap):
    """Points of [a, b] at offsets R0 2^(k/per_octave) from each singular end, steps at most cap."""
    length, q = b - a, 2.0 ** (1.0 / per_octave)

    def offsets(limit):
        d, out = R0, [0.0]
        while d < limit:
            out.append(d)
            d = min(d * q, d + cap)
        if limit - out[-1] < 0.3 * (out[-1] - out[-2]):
            out.pop()
        return np.asarray(out)

    if singular_a and singular_b:
        half = offsets(length / 2)
        return np.concatenate((a + half, [a + length / 2], (b - half)[::-1]))
    if singular_a:
        return np.concatenate((a + offsets(length), [b]))
    if singular_b:
        return np.concatenate(([a], (b - offsets(length))[::-1]))
    return np.linspace(a, b, max(2, int(np.ceil(length / cap)) + 1))


def _axis(breaks, extent, per_octave, cap):
    points = sorted({0.0, extent, *breaks})
    parts = [_interval(a, b, a in breaks, b in breaks, per_octave, cap)[:-1] for a, b in zip(points, points[1:])]
    return np.concatenate((*parts, [extent]))


def _volume_faces(sk, rectangles, box, per_octave):
    """F0[c, face, i, j] for unit charges, the capacitance matrix / permittivity and charge sums.

    rectangles: (x0, x1, y0, y1) per conductor in box coordinates; the bottom (y = 0) is grounded,
    the other walls are far and carry zero normal flux, as in the panel solve's open top and sides.
    """
    from scipy.sparse.linalg import splu
    from skfem.helpers import dot, grad

    width, height = box
    cap = min(box) / (8 * per_octave)
    x = _axis({float(v) for r in rectangles for v in r[:2]}, width, per_octave, cap)
    y = _axis({float(v) for r in rectangles for v in r[2:]}, height, per_octave, cap)
    mesh = sk.MeshTri.init_tensor(x, y)
    cx, cy = mesh.p[:, mesh.t].mean(axis=1)
    inside = np.zeros(len(cx), dtype=bool)
    for x0, x1, y0, y1 in rectangles:
        inside |= (cx > x0) & (cx < x1) & (cy > y0) & (cy < y1)
    mesh = mesh.remove_elements(np.flatnonzero(inside))
    element = sk.ElementTriP2()
    basis = sk.Basis(mesh, element)
    facets = mesh.boundary_facets()
    mid = mesh.p[:, mesh.facets[:, facets]].mean(axis=1).T
    tol = 1e-9 * max(box)

    def face(rectangle, name):
        """Boundary facets of one face, found by coordinates; its end points and outward normal."""
        x0, x1, y0, y1 = rectangle
        if name in ('bottom', 'top'):
            level = y0 if name == 'bottom' else y1
            hit = (abs(mid[:, 1] - level) < tol) & (mid[:, 0] > x0 - tol) & (mid[:, 0] < x1 + tol)
            ends = np.array([[x0, level], [x1, level]])
        else:
            level = x0 if name == 'left' else x1
            hit = (abs(mid[:, 0] - level) < tol) & (mid[:, 1] > y0 - tol) & (mid[:, 1] < y1 + tol)
            ends = np.array([[level, y0], [level, y1]])
        return facets[hit], ends

    surfaces = [np.concatenate([face(r, f)[0] for f in FACES]) for r in rectangles]
    ground = facets[mid[:, 1] < tol]
    dofs = [basis.get_dofs(facets=s).all() for s in surfaces]
    fixed = np.unique(np.concatenate(dofs + [basis.get_dofs(facets=ground).all()]))
    free = np.setdiff1d(np.arange(basis.N), fixed)

    @sk.BilinearForm
    def laplace(u, v, w):
        return dot(grad(u), grad(v))

    stiffness = laplace.assemble(basis).tocsr()
    lu = splu(stiffness[free][:, free].tocsc())
    potentials = []
    for held in dofs:
        potential = np.zeros(basis.N)
        potential[held] = 1.0
        potential[free] = lu.solve(-(stiffness[free] @ potential))
        potentials.append(potential)
    potentials = np.asarray(potentials)
    capacitance = potentials @ (stiffness @ potentials.T)              # energy, per permittivity
    to_charge = np.linalg.inv(capacitance)                              # unit charge on conductor i
    n = len(rectangles)
    out = np.zeros((n, 4, n, n))
    charge = np.zeros((n, n))
    for c, rectangle in enumerate(rectangles):
        for f, name in enumerate(FACES):
            selected, (a, b) = face(rectangle, name)
            length = float(np.linalg.norm(b - a))
            t = (b - a) / length
            fb = sk.FacetBasis(mesh, element, facets=selected, intorder=6)
            point = fb.global_coordinates().value
            along = ((point[0] - a[0]) * t[0] + (point[1] - a[1]) * t[1]).ravel()
            weights = fb.dx.ravel()
            # Outward normal of the field region is into the conductor: sigma = -dphi/dn_conductor.
            sigma = np.asarray([(lambda g: (g[0] * fb.normals[0] + g[1] * fb.normals[1]).ravel())(
                fb.interpolate(p).grad) for p in potentials])
            density = to_charge @ sigma                                  # s_i, unit charge on i
            charge[c] += density @ weights
            nodes = (mesh.p[:, np.unique(mesh.facets[:, fb.find])].T - a) @ t
            cuts = np.unique(np.minimum(nodes, length - nodes))
            cuts = cuts[(cuts >= WINDOW[0] * length) & (cuts <= WINDOW[1] * length)]   # cuts on grid lines
            distance = np.minimum(along, length - along)
            design = np.column_stack([np.ones(len(cuts))] + [-(cuts / length) ** m for m in EXPONENTS])
            for i in range(n):
                for j in range(i, n):
                    product = weights * density[i] * density[j]
                    partial = np.asarray([np.sum(product[distance > cut]) for cut in cuts])
                    out[c, f, i, j] = out[c, f, j, i] = np.linalg.lstsq(design, partial, rcond=None)[0][0]
    return out, capacitance, charge


@lru_cache(maxsize=4)
def _constant(name, count):
    return grounded_face_current_factors(SECTIONS[name](), panels_per_edge=count, ground_modes=512,
                                         interpolation_degree=14)


@lru_cache(maxsize=2)
def _volume(name):
    """Volume levels 1 and 2 lines per octave of one section (shared by the two tests)."""
    sk = require_tool('scikit-fem')
    section = SECTIONS[name]()
    rectangles = [(t.x0 + section.width / 2, t.x1 + section.width / 2, t.y, t.y1) for t in section.traces]
    return tuple(_volume_faces(sk, rectangles, (section.width, section.height), level) for level in (1, 2))


@pytest.mark.parametrize('name', list(SECTIONS))
def test_sipi_face_labels_and_values_against_independent_quadratic_volume(name):
    require_tool('scikit-fem')
    section = SECTIONS[name]()
    n = len(section.traces)
    box = (section.width, section.height)
    assert box == pytest.approx((6e-3, 3e-3), rel=1e-12)
    clock = Stopwatch()
    with clock('openphysics'):
        coarse, fine = (_constant(name, count) for count in (64, 128))
    with clock('reference'):
        (v1, _, _), (v2, capacitance, charge) = _volume(name)
    # SIPI parts: four faces per signal in bottom/top/left/right order, then the bottom plane.
    g64, g128 = (f.parts[:4 * n].reshape(n, 4, n, n) for f in (coarse, fine))
    assert fine.labels[:4 * n] == tuple(f'signal:{t.name}:{face}' for t in section.traces for face in FACES)
    upper = np.triu_indices(n)
    entries = lambda g: g[:, :, upper[0], upper[1]]   # noqa: E731 - (conductor, face, unique (i, j))
    panel_limit = entries(2 * g128 - g64)                # first order in the panel count
    volume_limit = entries(v2 + (v2 - v1) / 3)           # second order in the lines per octave
    at_resolution = np.abs(entries(g128) - entries(v2)) / np.abs(entries(v2))
    limits = np.abs(panel_limit - volume_limit) / np.abs(volume_limit)
    panel_change = np.abs(entries(g128 - g64)) / np.abs(entries(g128))
    capacitance_difference = float(np.max(abs(fine.C0 / epsilon_0 - capacitance)) / np.max(abs(capacitance)))
    # The reference's own checks: unit charges from the boundary sums, and the energy capacitance.
    assert np.max(abs(charge - np.eye(n))) <= 1e-2           # direct sums miss part of each corner
    assert capacitance_difference <= 1e-4
    # At the test's resolutions the two differ by their own corner errors, the side faces most.
    assert np.max(at_resolution) <= 2e-2
    # The limits of the two sequences agree an order of magnitude closer.
    assert np.max(limits) <= 2e-3
    assert np.max(limits) < np.max(panel_change)
    # A face label swap would show here: the bottom face (towards the ground) carries the most.
    for c in range(n):
        assert np.argmax(v2[c, :, c, c]) == 0 and np.argmax(g128[c, :, c, c]) == 0
    labels = [f'{c} {face} ({i}, {j})' for c in range(n) for face in FACES for i, j in zip(*upper)]
    emit(make_record(
        case=f'sipi-microstrip-faces-{name}', physics='2D homogeneous Laplace boundary',
        api='sipi.grounded_face_conductor.grounded_face_current_factors',
        discretization='galerkin constant boundary panels, 64 and 128 per edge, edges labelled as Trace faces',
        tool='scikit-fem', tool_discretization='ElementTriP2 on a tensor grid graded to the corners, 1 and 2 lines '
                                               'per octave, corner-series tail fit of the squared normal derivative',
        matched=['same rectangles, grounded bottom and far open walls; homogeneous permittivity divided out',
                 'unit integrated current per signal conductor; faces identified by coordinates on each side'],
        not_matched=['boundary panels vs quadratic volume elements',
                     'limits assume first order (panels) and second order (volume levels), as measured upstream'],
        observables=[observable('capacitance / permittivity', '1', 'relative difference', capacitance_difference, 1e-4)]
        + [observable(f'{label} face Gram at 128 panels and 2 lines per octave', '1/m', 'relative difference',
                      value, 2e-2) for label, value in zip(labels, at_resolution.ravel())]
        + [observable(f'{label} face Gram, extrapolated limits', '1/m', 'relative difference', value, 2e-3)
           for label, value in zip(labels, limits.ravel())],
        stopwatch=clock, analytical_acceptance='tests/sipi/test_default_line_faces.py'))


@pytest.mark.parametrize('name', list(SECTIONS))
def test_sipi_corner_faces_at_the_default_against_the_volume_limit(name):
    """The corner-power faces (default: 64 and 128 subdivisions, extrapolated) against the volume limit.

    Gate 2e-3, the bound of the constant panels' extrapolated limits above; measured 6.9e-4
    (microstrip) and 1.3e-3 (pair) on 2026-12-06 (Linux, Python 3.13.18, NumPy 2.5.3, scikit-fem
    12.0.2, openphysics 64c576a2). The two-level volume limit
    carries its own error; the engine's comparison with the three-level study references is in
    tests/galerkin/test_laplace_grounded_corner_field.py of fieldalgo/openphysics.
    """
    require_tool('scikit-fem')
    section = SECTIONS[name]()
    n = len(section.traces)
    clock = Stopwatch()
    with clock('openphysics'):
        corner = grounded_corner_face_current_factors(section)
        constant = _constant(name, 128)
    with clock('reference'):
        (v1, _, _), (v2, capacitance, _) = _volume(name)
    assert corner.labels == constant.labels and corner.reference_labels == constant.reference_labels
    upper = np.triu_indices(n)
    entries = lambda g: g[:, :, upper[0], upper[1]]   # noqa: E731 - (conductor, face, unique (i, j))
    volume_limit = entries(v2 + (v2 - v1) / 3)
    g = corner.parts[:4 * n].reshape(n, 4, n, n)
    limits = np.abs(entries(g) - volume_limit) / np.abs(volume_limit)
    plain = np.abs(entries(constant.parts[:4 * n].reshape(n, 4, n, n)) - volume_limit) / np.abs(volume_limit)
    capacitance_difference = float(np.max(abs(corner.C0 / epsilon_0 - capacitance)) / np.max(abs(capacitance)))
    assert capacitance_difference <= 1e-4                   # measured 2.4e-5, 2.0e-5
    assert np.max(limits) <= 2e-3
    # closer at the default than the constant panels at 128 per edge (side faces about 6e-3 there)
    assert np.max(limits) < np.max(plain) / 2
    for c in range(n):
        assert np.argmax(g[c, :, c, c]) == 0
    labels = [f'{c} {face} ({i}, {j})' for c in range(n) for face in FACES for i, j in zip(*upper)]
    emit(make_record(
        case=f'sipi-microstrip-corner-faces-{name}', physics='2D homogeneous Laplace boundary',
        api='sipi.grounded_corner_conductor.grounded_corner_face_current_factors',
        discretization='galerkin corner-power boundary panels, 64 and 128 subdivisions per edge, two-level '
                       'extrapolation, edges labelled as Trace faces',
        tool='scikit-fem', tool_discretization='ElementTriP2 on a tensor grid graded to the corners, 1 and 2 lines '
                                               'per octave, corner-series tail fit of the squared normal derivative',
        matched=['same rectangles, grounded bottom and far open walls; homogeneous permittivity divided out',
                 'unit integrated current per signal conductor; faces identified by coordinates on each side'],
        not_matched=['boundary panels vs quadratic volume elements',
                     'volume limit assumes second order in the lines per octave, as measured upstream'],
        observables=[observable('capacitance / permittivity', '1', 'relative difference', capacitance_difference, 1e-4)]
        + [observable(f'{label} face Gram at the corner default against the volume limit', '1/m',
                      'relative difference', value, 2e-3) for label, value in zip(labels, limits.ravel())],
        stopwatch=clock, analytical_acceptance='tests/sipi/test_grounded_corner_face_panel_line.py'))
