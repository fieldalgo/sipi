# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Explicit two-ground straight-face currents and existing local metal laws."""
from dataclasses import dataclass
from importlib import import_module
from inspect import signature

import numpy as np

from .boundary_conductor import SurfaceMetal
from .crosssection import Trace
from .face_conductor import (TraceFaceMetals, ReferenceSurfaceMetals, GroundBandMetals,
    FaceCurrentFactors, FaceConductorLoss, _band_breaks, _face_samples, _join_mirror_bands)
from .panel_shape_conductor import _frozen, _relative
from .two_ground_conductor import (TwoGroundCurrentFactors, _current_arguments,
    _solve_current_factors)

__all__ = ['TwoGroundFaceCurrentFactors', 'two_ground_face_current_factors',
           'two_ground_conductor_loss_by_face']
_FACES = ('bottom', 'top', 'left', 'right')
_EDGES = (0, 2, 3, 1)


def _solver():
    try:
        solver = import_module('galerkin.panel_electrostatics').solve_two_ground_rectangle_edges
    except (ImportError, AttributeError) as exc:
        raise RuntimeError('Two-ground face currents require the pinned galerkin '
                           'development wheel with solve_two_ground_rectangle_edges') from exc
    if not {'ground_modes', 'interpolation_degree'} <= set(signature(solver).parameters):
        raise RuntimeError('Two-ground face currents require explicit shared resolution controls')
    return solver


def _band_solver():
    try:
        solver = import_module('galerkin.panel_electrostatics').solve_two_ground_rectangle_ground_bands
    except (ImportError, AttributeError) as exc:
        raise RuntimeError('Two-ground ground bands require the pinned galerkin development wheel '
                           'providing solve_two_ground_rectangle_ground_bands') from exc
    if not {'ground_modes', 'interpolation_degree', 'ground_breaks'} <= set(signature(solver).parameters):
        raise RuntimeError('Two-ground ground bands require explicit shared resolution controls')
    return solver


def _plane_labels(count):
    """Bottom and top labels: the bands inner to outer, then the plane beyond them."""
    bands = range(1, count+1)
    return (tuple(f'reference:bottom:band:{k}' for k in bands)+('reference:bottom',),
            tuple(f'reference:top:band:{k}' for k in bands)+('reference:top',))


def _expand(reference):
    """ReferenceSurfaceMetals with whole ground-trace metals applied to four faces (bands kept)."""
    if isinstance(reference, GroundBandMetals):
        return GroundBandMetals(_expand(reference.reference), reference.half_widths, reference.metals,
                                reference.top_metals)
    if not isinstance(reference, ReferenceSurfaceMetals):
        raise TypeError('reference must be ReferenceSurfaceMetals')
    return ReferenceSurfaceMetals(reference.bottom, reference.top, reference.sides,
        {name: TraceFaceMetals.uniform(metal) if isinstance(metal, SurfaceMetal) else metal
         for name, metal in reference.conductors.items()})


def _band_widths(reference):
    """Half widths of two-plane GroundBandMetals, None for plain metals; bottom-only bands are refused."""
    if not isinstance(reference, GroundBandMetals):
        return None
    if not reference.top_metals:
        raise ValueError('two-ground ground bands need a bottom and a top metal for every band')
    return reference.half_widths


def _arguments(section, panels_per_edge, ground_modes, interpolation_degree):
    args = _current_arguments(section, panels_per_edge, ground_modes, interpolation_degree)
    if any(not isinstance(t, Trace) for t in args[0].traces):
        raise ValueError('two-ground faces require finite rectangular or tapered Trace conductors')
    return args


@dataclass(frozen=True)
class TwoGroundFaceCurrentFactors(FaceCurrentFactors):
    """Four faces per signal, bottom/top planes, then four per ground trace.

    Each trace uses bottom/top/left/right in global cross-section coordinates.
    Ground traces remain at zero voltage, rather than floating potentials.
    ``band_count`` > 0 splits each plane into that many bands about the signals
    (labels 'reference:bottom:band:k' and 'reference:top:band:k', inner to outer,
    each before its plane's outer part); the bands and outer part of a plane sum
    to its whole part.
    """
    band_count: int = 0

    def __post_init__(self):
        if not isinstance(self.base, TwoGroundCurrentFactors):
            raise TypeError('base must retain whole two-ground currents')
        count = self.band_count
        if isinstance(count, bool) or not isinstance(count, int) or not 0 <= count <= 16:
            raise ValueError('band_count must be an integer in 0..16')
        bottom, top = _plane_labels(count)
        expected = bottom + top + tuple(
            'reference:ground:'+name+':'+face
            for name in self.base.ground_trace_names for face in _FACES)
        if tuple(self.reference_labels) != expected:
            raise ValueError('reference labels must preserve two-ground face order')
        super().__post_init__()
        n = len(self.names)
        planes = 2*(count+1)
        for key in ('parts', 'current_integrals'):
            value = _frozen(getattr(self, key))
            if not np.isfinite(value).all():
                raise ValueError('face current factors must be finite')
            object.__setattr__(self, key, value)
            tail = value.shape[1:]
            grouped = np.concatenate((value[:4*n].reshape(n, 4, *tail).sum(axis=1),
                value[4*n:4*n+planes].reshape(2, count+1, *tail).sum(axis=1),
                value[4*n+planes:].reshape(len(self.base.ground_trace_names), 4, *tail).sum(axis=1)))
            whole = getattr(self.base, 'boundary_parts' if key == 'parts' else 'boundary_integrals')
            error = _relative(grouped, whole) if key == 'parts' else float(np.max(abs(grouped-whole)))
            if not np.isfinite(error) or error > 1e-10:
                raise ValueError('face partition must preserve every whole two-ground boundary')
        symmetry = _relative(self.parts, self.parts.swapaxes(-1, -2))
        scale = np.max(abs(self.parts), axis=(-1, -2))
        eigenvalues = np.linalg.eigvalsh(self.parts)
        scaled = np.divide(eigenvalues, scale[:, None], out=np.zeros_like(eigenvalues),
                           where=scale[:, None] != 0)
        if symmetry > 1e-10 or np.min(scaled) < -1e-10:
            raise ValueError('face current Gram must be reciprocal and positive semidefinite')


def two_ground_face_current_factors(section, *, panels_per_edge=32,
        ground_modes=128, interpolation_degree=12, ground_half_widths=None):
    """Extract four straight-face current factors from one shared checked solve.

    All traces must be finite rectangular/tapered Trace objects, between two
    grounded planes and open sides. Dielectric metadata does not enter this
    vacuum current calculation. Grounded traces remain at zero potential.
    Existing extraction defaults are unchanged; missing shared capability is
    an error, with no fallback. Refine panels and outer bounds per face quantity.

    ``ground_half_widths`` (m, strictly increasing), if given, splits both planes
    into bands about the signals' centre with one
    ``solve_two_ground_rectangle_ground_bands`` call, whose edges result is that
    of the unsplit solve bit for bit; each band joins its two mirror intervals.
    """
    checked, count, modes, degree, polygons = _arguments(
        section, panels_per_edge, ground_modes, interpolation_degree)
    options = dict(box_size=(checked.width, checked.height),
        panels_per_edge=count, ground_modes=modes, interpolation_degree=degree)
    if ground_half_widths is None:
        bands, shared = None, _solver()(polygons, **options)
    else:
        breaks = _band_breaks(checked, ground_half_widths)
        bands = _band_solver()(polygons, **options, ground_breaks=breaks)
        shared = bands.edges
    # Reuse the original reduction and diagnostics with the already computed
    # whole result; this adapter performs no second field solve.
    base = _solve_current_factors(checked, count, modes, degree, polygons,
                                 lambda *args, **kwargs: shared.whole)
    signal = [i for i, t in enumerate(checked.traces) if not t.ground]
    grounded = [i for i, t in enumerate(checked.traces) if t.ground]
    cap = shared.whole.capacitance_per_permittivity
    transform = np.linalg.solve(cap[np.ix_(signal, signal)].T, cap[:, signal].T).T
    parts = np.einsum('ai,kab,bj->kij', transform, shared.edge_current_gram, transform)
    currents = shared.edge_current_integrals @ transform
    tolerance = 128*np.finfo(float).eps*max(checked.width, checked.height)
    order = []
    for owner in signal+grounded:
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
    n = len(signal)
    planes, plane_integrals, band_count = base.boundary_parts[n:n+2], base.boundary_integrals[n:n+2], 0
    if bands is not None:
        band_count = len(ground_half_widths)
        grams = np.einsum('ai,pkab,bj->pkij', transform, bands.band_current_gram, transform)
        band_currents = bands.band_current_integrals @ transform
        planes = np.concatenate([_join_mirror_bands(grams[p], band_count) for p in range(2)])
        plane_integrals = np.concatenate([_join_mirror_bands(band_currents[p], band_count) for p in range(2)])
    values = np.concatenate((parts[order[:4*n]], planes, parts[order[4*n:]]))
    integrals = np.concatenate((currents[order[:4*n]], plane_integrals, currents[order[4*n:]]))
    bottom, top = _plane_labels(band_count)
    labels = bottom + top + tuple(
        'reference:ground:'+name+':'+face for name in base.ground_trace_names for face in _FACES)
    return TwoGroundFaceCurrentFactors(base, values, integrals, labels, band_count)


def two_ground_conductor_loss_by_face(section, frequency, *, conductors,
        reference, ground_thickness, panels_per_edge=32, ground_modes=128,
        interpolation_degree=12):
    """Apply local metals to signal faces, two foils and ground-trace faces.

    Signals require TraceFaceMetals. ReferenceSurfaceMetals specifies both
    foils, no side law and exactly the ground traces. A ground-trace SurfaceMetal
    is expanded uniformly to four faces; TraceFaceMetals retains its four laws.
    GroundBandMetals with bottom and top metals split both planes into bands.
    All original frequency, skin-depth, remaining-core, coating and roughness
    restrictions run before fields. This perturbative model does not resolve
    finite-metal diffusion, coating corners or measured-foil behavior.
    """
    checked, count, modes, degree, _ = _arguments(
        section, panels_per_edge, ground_modes, interpolation_degree)
    expanded = _expand(reference)
    widths = _band_widths(reference)
    traces, _, f, metals, depth, correction, zs, surfaces = _face_samples(
        checked, frequency, conductors, expanded, ground_thickness)
    factors = two_ground_face_current_factors(checked, panels_per_edge=count,
        ground_modes=modes, interpolation_degree=degree, ground_half_widths=widths)
    if factors.names != tuple(t.name for t in traces) or factors.reference_labels != tuple(s[0] for s in surfaces):
        raise ValueError('two-ground extraction changed face order')
    resistance = np.einsum('fb,bij->fij', zs.real, factors.parts)
    internal = np.einsum('fb,bij->fij', zs.imag/(2*np.pi*f[:, None]), factors.parts)
    return FaceConductorLoss(f, resistance, internal, depth, correction, zs, metals, factors)
