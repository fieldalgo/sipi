# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Straight-face panel currents under one bottom ground with open top and sides.

One ``galerkin.panel_electrostatics.solve_grounded_rectangle_edges`` solve
supplies both the whole-conductor result (bit for bit the
``solve_grounded_rectangle`` result the whole-conductor panel path uses) and
the current Gram of each straight conductor edge. Edges are matched to the
physical bottom/top/left/right faces of each Trace by their end points; the
grounded bottom plane stays one surface.
"""
from dataclasses import dataclass
from importlib import import_module
from inspect import signature

import numpy as np

from .boundary_conductor import SurfaceMetal
from .crosssection import Trace
from .face_conductor import (TraceFaceMetals, ReferenceSurfaceMetals, GroundBandMetals, FaceCurrentFactors,
                             FaceConductorLoss, _face_samples)
from .panel_conductor import PanelCurrentFactors, _grounded_section, _reduce
from .panel_shape_conductor import _frozen, _relative

__all__ = ['GroundedFaceCurrentFactors', 'grounded_face_current_factors',
           'grounded_conductor_loss_by_face', 'ground_breaks']
_FACES = ('bottom', 'top', 'left', 'right')
# Trace.corners() runs counter-clockwise from the bottom-left corner, so its
# edges 0, 1, 2, 3 are the bottom, right, top and left faces.
_EDGES = (0, 2, 3, 1)


def _solver():
    try:
        solver = import_module('galerkin.panel_electrostatics').solve_grounded_rectangle_edges
    except (ImportError, AttributeError) as exc:
        raise RuntimeError('Bottom-ground face currents require the pinned galerkin development '
                           'wheel with solve_grounded_rectangle_edges') from exc
    if not {'ground_modes', 'interpolation_degree'} <= set(signature(solver).parameters):
        raise RuntimeError('Bottom-ground face currents require explicit shared resolution controls')
    return solver


def _band_solver():
    try:
        solver = import_module('galerkin.panel_electrostatics').solve_grounded_rectangle_ground_bands
    except (ImportError, AttributeError) as exc:
        raise RuntimeError('Ground bands require the pinned galerkin development wheel providing '
                           'solve_grounded_rectangle_ground_bands') from exc
    if not {'ground_modes', 'interpolation_degree', 'ground_breaks'} <= set(signature(solver).parameters):
        raise RuntimeError('Ground bands require explicit shared resolution controls')
    return solver


def _section(section):
    checked = _grounded_section(section)
    if any(not isinstance(t, Trace) for t in checked.traces):
        raise ValueError('bottom-ground faces require finite rectangular or tapered Trace conductors')
    return checked


@dataclass(frozen=True)
class GroundedFaceCurrentFactors(FaceCurrentFactors):
    """Four faces per signal, the bottom plane, then four faces per ground trace.

    ``base`` is the whole-conductor ``PanelCurrentFactors`` of the same solve,
    equal bit for bit to ``panel_surface_current_factors``. Faces use
    bottom/top/left/right in global cross-section coordinates (left/right follow
    the sloping faces of a tapered Trace). Ground traces stay at zero voltage.
    ``edge_partition_error`` is the engine's measured edge-sum residual.
    """
    edge_partition_error: float = 0.
    #: labels of the bottom plane: 'reference:bottom', or ground band labels and then it
    bottom_labels: tuple = ('reference:bottom',)

    def __post_init__(self):
        if not isinstance(self.base, PanelCurrentFactors):
            raise TypeError('base must retain whole bottom-ground panel currents')
        bottom = tuple(self.bottom_labels)
        if not bottom or bottom[-1] != 'reference:bottom' or any(
                label != f'reference:bottom:band:{k}' for k, label in enumerate(bottom[:-1], 1)):
            raise ValueError('bottom labels must be the ground bands, inner to outer, then reference:bottom')
        object.__setattr__(self, 'bottom_labels', bottom)
        expected = bottom + tuple(
            'reference:ground:'+name+':'+face for name in self.base.ground_trace_names for face in _FACES)
        if tuple(self.reference_labels) != expected:
            raise ValueError('reference labels must preserve bottom-ground face order')
        super().__post_init__()
        n = len(self.names)
        for key in ('parts', 'current_integrals'):
            value = _frozen(getattr(self, key))
            if not np.isfinite(value).all():
                raise ValueError('face current factors must be finite')
            object.__setattr__(self, key, value)
            tail = value.shape[1:]
            grouped = np.concatenate((value[:4*n].reshape(n, 4, *tail).sum(axis=1),
                                      value[4*n:].sum(axis=0, keepdims=True)))
            whole = getattr(self.base, key)
            error = _relative(grouped, whole) if key == 'parts' else float(np.max(abs(grouped-whole)))
            if not np.isfinite(error) or error > 1e-10:
                raise ValueError('face partition must preserve every whole bottom-ground boundary')
        symmetry = _relative(self.parts, self.parts.swapaxes(-1, -2))
        scale = np.max(abs(self.parts), axis=(-1, -2))
        eigenvalues = np.linalg.eigvalsh(self.parts)
        scaled = np.divide(eigenvalues, scale[:, None], out=np.zeros_like(eigenvalues),
                           where=scale[:, None] != 0)
        if symmetry > 1e-10 or np.min(scaled) < -1e-10:
            raise ValueError('face current Gram must be reciprocal and positive semidefinite')
        object.__setattr__(self, 'edge_partition_error', float(self.edge_partition_error))


def ground_breaks(section, half_widths):
    """Engine band breaks (box coordinates, m) for half widths about the signals' centre.

    The centre is the midpoint of the signal traces' leftmost and rightmost x.
    Every break c -+ w must lie strictly inside the box; otherwise ValueError.
    """
    checked = _section(section)
    signals = [t for t in checked.traces if not t.ground]
    if not signals:
        raise ValueError('ground bands need at least one signal trace')
    xs = np.concatenate([t.corners()[:, 0] for t in signals])+checked.width/2
    centre = (xs.min()+xs.max())/2
    widths = np.asarray(half_widths, dtype=float)
    breaks = np.concatenate((centre-widths[::-1], centre+widths))
    if breaks[0] <= 0 or breaks[-1] >= checked.width:
        raise ValueError('ground band half widths must keep every band edge strictly inside the box')
    return breaks


def _face_order(shared, polygons, owners, scale):
    """Edge rows of each owner's bottom, top, left and right faces, in that order."""
    tolerance = 128*np.finfo(float).eps*scale
    order = []
    for owner in owners:
        candidates = np.flatnonzero(shared.edge_owners == owner)
        if len(candidates) != 4:
            raise ValueError('shared edges must preserve four edges per Trace')
        p = polygons[owner]
        matches = []
        for edge in _EDGES:
            start, end = p[edge], p[(edge+1) % 4]
            same = np.maximum(np.max(abs(shared.edge_starts[candidates]-start), axis=1),
                              np.max(abs(shared.edge_ends[candidates]-end), axis=1)) <= tolerance
            reverse = np.maximum(np.max(abs(shared.edge_ends[candidates]-start), axis=1),
                                 np.max(abs(shared.edge_starts[candidates]-end), axis=1)) <= tolerance
            selected = candidates[same | reverse]
            if len(selected) != 1:
                raise ValueError('shared edges must uniquely match physical Trace faces')
            matches.append(int(selected[0]))
        if len(set(matches)) != 4:
            raise ValueError('shared edges must cover every physical Trace face once')
        order.extend(matches)
    return order


def _expand(reference):
    """ReferenceSurfaceMetals with every whole ground-trace metal applied to its four faces.

    GroundBandMetals keep their bands around the expanded reference.
    """
    if isinstance(reference, GroundBandMetals):
        return GroundBandMetals(_expand(reference.reference), reference.half_widths, reference.metals)
    if not isinstance(reference, ReferenceSurfaceMetals):
        raise TypeError('reference must be ReferenceSurfaceMetals')
    return ReferenceSurfaceMetals(reference.bottom, reference.top, reference.sides,
        {name: TraceFaceMetals.uniform(metal) if isinstance(metal, SurfaceMetal) else metal
         for name, metal in reference.conductors.items()})


def grounded_face_current_factors(section, *, panels_per_edge=32, ground_modes=512,
                                  interpolation_degree=10, ground_half_widths=None):
    """Four straight-face current factors per Trace from one bottom-ground panel solve.

    The whole-conductor factors (``base``) are those of
    ``panel_surface_current_factors`` with the same controls, bit for bit; the
    faces of each conductor sum back to it at relative 1e-10. The bottom plane
    is one surface. Dielectric metadata does not enter this vacuum solve. A
    missing shared capability raises RuntimeError without fallback.

    ``ground_half_widths`` (m, strictly increasing), if given, splits the
    bottom plane into bands about the signals' centre (``ground_breaks``) with
    one ``solve_grounded_rectangle_ground_bands`` call, whose edges result is
    that of the unsplit solve bit for bit: the bottom becomes the labels
    'reference:bottom:band:1'..k (inner to outer, each joining its two mirror
    intervals) and then 'reference:bottom' for the bottom beyond.
    """
    checked = _section(section)
    polygons = [t.corners()+np.array([checked.width/2, 0.]) for t in checked.traces]
    options = dict(box_size=(checked.width, checked.height), panels_per_edge=panels_per_edge,
                   ground_modes=ground_modes, interpolation_degree=interpolation_degree)
    if ground_half_widths is None:
        return _face_factors(checked, polygons, _solver()(polygons, **options))
    breaks = ground_breaks(checked, ground_half_widths)
    result = _band_solver()(polygons, **options, ground_breaks=breaks)
    return _face_factors(checked, polygons, result.edges, bands=(result, len(breaks)//2))


def _face_factors(checked, polygons, shared, bands=None):
    """Face factors of a finished bottom-ground edges result (constant or corner panels).

    ``bands``, if given, is ``(ground-bands result, number of half widths)``:
    the engine's bands of breaks c -+ half widths (see
    ``grounded_corner_conductor``); each band joins its two mirror intervals
    (the central interval for the first) and the two outer intervals stay
    'reference:bottom'.
    """
    # The original reduction and checks on the whole result; no second solve.
    base = _reduce(checked, shared.whole)
    signal = [i for i, t in enumerate(checked.traces) if not t.ground]
    grounded = [i for i, t in enumerate(checked.traces) if t.ground]
    cap = shared.whole.capacitance_per_permittivity
    transform = np.linalg.solve(cap[np.ix_(signal, signal)].T, cap[:, signal].T).T
    bottom = len(checked.traces)
    plane = np.einsum('ai,kab,bj->kij', transform, shared.whole.current_gram, transform)[bottom][None]
    plane_current = (shared.whole.current_integrals @ transform)[bottom][None]
    bottom_labels = ('reference:bottom',)
    if bands is not None:
        result, count = bands
        grams = np.einsum('ai,kab,bj->kij', transform, result.band_current_gram, transform)
        currents_b = result.band_current_integrals @ transform
        if len(grams) != 2*count+1:
            raise ValueError('ground bands must give two intervals per half width and one centre interval')
        groups = [[count]]+[[count-k, count+k] for k in range(1, count)]+[[0, 2*count]]
        plane = np.array([grams[g].sum(axis=0) for g in groups])
        plane_current = np.array([currents_b[g].sum(axis=0) for g in groups])
        bottom_labels = tuple(f'reference:bottom:band:{k}' for k in range(1, count+1))+('reference:bottom',)
    parts = np.einsum('ai,kab,bj->kij', transform, shared.edge_current_gram, transform)
    currents = shared.edge_current_integrals @ transform
    order = _face_order(shared, polygons, signal+grounded, max(checked.width, checked.height))
    n = len(signal)
    values = np.concatenate((parts[order[:4*n]], plane, parts[order[4*n:]]))
    integrals = np.concatenate((currents[order[:4*n]], plane_current, currents[order[4*n:]]))
    labels = bottom_labels + tuple(
        'reference:ground:'+name+':'+face for name in base.ground_trace_names for face in _FACES)
    return GroundedFaceCurrentFactors(base, values, integrals, labels, shared.partition_error, bottom_labels)


def grounded_conductor_loss_by_face(section, frequency, *, conductors, reference, ground_thickness,
                                    panels_per_edge=32, ground_modes=512, interpolation_degree=10):
    """Apply local metals to signal faces, the bottom plane and ground-trace faces.

    Signals require TraceFaceMetals. ReferenceSurfaceMetals gives the bottom
    plane, no top or side law, and exactly the ground traces; a ground-trace
    SurfaceMetal is expanded uniformly to its four faces. R and internal L are
    sum_b Re(Zs_b) parts_b and sum_b Im(Zs_b)/omega parts_b. All frequency,
    skin-depth, coating and roughness restrictions run before the field solve.
    A GroundBandMetals reference splits the bottom plane into its bands, each
    with its own metal. This perturbative surface model does not resolve
    finite-metal diffusion.
    """
    checked = _section(section)
    traces, _, f, metals, depth, correction, zs, surfaces = _face_samples(
        checked, frequency, conductors, _expand(reference), ground_thickness)
    bands = reference.half_widths if isinstance(reference, GroundBandMetals) else None
    factors = grounded_face_current_factors(checked, panels_per_edge=panels_per_edge,
        ground_modes=ground_modes, interpolation_degree=interpolation_degree, ground_half_widths=bands)
    if factors.names != tuple(t.name for t in traces) or factors.reference_labels != tuple(s[0] for s in surfaces):
        raise ValueError('bottom-ground extraction changed face order')
    resistance = np.einsum('fb,bij->fij', zs.real, factors.parts)
    internal = np.einsum('fb,bij->fij', zs.imag/(2*np.pi*f[:, None]), factors.parts)
    return FaceConductorLoss(f, resistance, internal, depth, correction, zs, metals, factors)
