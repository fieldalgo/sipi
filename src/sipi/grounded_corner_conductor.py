# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Corner-power face currents under one bottom ground with open top and sides.

One ``galerkin.panel_electrostatics.solve_grounded_corner_rectangle_edges``
call supplies the whole-conductor and straight-edge currents. Each edge has a
corner-power density at both ends and constant panels between them; by default
the engine solves at n and 2n cubic subdivisions per edge and returns the
two-level extrapolation 2*value(2n) - value(n). Faces, the bottom plane and
ground traces are reduced exactly as in ``grounded_face_conductor``; the
constant-panel path and its saved documents are unchanged.
"""
from importlib import import_module
from inspect import signature

import numpy as np

from .face_conductor import FaceConductorLoss, _face_samples
from .grounded_face_conductor import _expand, _face_factors, _section
from .panel_shape_conductor import _integer

__all__ = ['grounded_corner_face_current_factors', 'grounded_corner_conductor_loss_by_face']
_CONTROLS = ('panels_per_edge', 'ground_modes', 'interpolation_degree', 'extrapolate')


def _solver():
    try:
        solver = import_module('galerkin.panel_electrostatics').solve_grounded_corner_rectangle_edges
    except (ImportError, AttributeError) as exc:
        raise RuntimeError('Bottom-ground corner currents require the pinned galerkin development '
                           'wheel providing solve_grounded_corner_rectangle_edges') from exc
    if not set(_CONTROLS) <= set(signature(solver).parameters):
        raise RuntimeError('Bottom-ground corner currents require explicit shared resolution controls')
    return solver


def _options(section, panels_per_edge, ground_modes, interpolation_degree, extrapolate):
    """Field-free admission of the section and controls, with the engine's limits.

    Returns the checked section, its polygons in box coordinates and the
    normalized controls. The clearance and panel-budget rules repeat the
    engine's so that a saved document is refused before any field work.
    """
    checked = _section(section)
    if not isinstance(extrapolate, (bool, np.bool_)):
        raise ValueError('extrapolate must be true or false')
    extrapolate = bool(extrapolate)
    count = _integer(panels_per_edge, 'panels_per_edge', 16, 256 if extrapolate else 512)
    modes = _integer(ground_modes, 'ground_modes', 64, 4096)
    degree = _integer(interpolation_degree, 'interpolation_degree', 24, 24)
    if count % 2 or modes % 2:
        raise ValueError('corner subdivisions and ground modes must be even')
    if len(checked.traces) > 16:
        raise ValueError('corner currents admit at most 16 traces')
    polygons = [t.corners()+np.array([checked.width/2, 0.]) for t in checked.traces]
    finest = 2*count if extrapolate else count
    if sum(len(p) for p in polygons)*(finest-6) > 4096:
        raise ValueError('corner panel count exceeds the shared limit of 4096')
    points = np.concatenate(polygons)
    lower, upper = points.min(axis=0), points.max(axis=0)
    if min(lower[0], checked.width-upper[0], checked.height-upper[1]) < np.max(upper-lower):
        raise ValueError('corner currents require the traces at least their own extent '
                         'from the side walls and the top of the box')
    return checked, polygons, dict(panels_per_edge=count, ground_modes=modes,
                                   interpolation_degree=degree, extrapolate=extrapolate)


def grounded_corner_face_current_factors(section, *, panels_per_edge=64, ground_modes=512,
                                         interpolation_degree=24, extrapolate=True):
    """Four straight-face current factors per Trace from the bottom-ground corner solve.

    The record is ``GroundedFaceCurrentFactors``: four faces per signal, the
    bottom plane, then four faces per ground trace; ``base`` holds the
    whole-conductor factors of the same (extrapolated) result, and the faces
    sum back to it at relative 1e-10. Dielectric metadata does not enter this
    vacuum solve. A missing shared capability raises RuntimeError without
    fallback.
    """
    checked, polygons, options = _options(section, panels_per_edge, ground_modes,
                                          interpolation_degree, extrapolate)
    shared = _solver()(polygons, box_size=(checked.width, checked.height), **options)
    return _face_factors(checked, polygons, shared)


def grounded_corner_conductor_loss_by_face(section, frequency, *, conductors, reference, ground_thickness,
                                           panels_per_edge=64, ground_modes=512, interpolation_degree=24,
                                           extrapolate=True):
    """``grounded_conductor_loss_by_face`` with the corner-power face currents.

    Metals, frequency, skin-depth, coating and roughness admission run before
    the field solve, as in the constant-panel path. This perturbative surface
    model does not resolve finite-metal diffusion.
    """
    checked = _section(section)
    traces, _, f, metals, depth, correction, zs, surfaces = _face_samples(
        checked, frequency, conductors, _expand(reference), ground_thickness)
    factors = grounded_corner_face_current_factors(checked, panels_per_edge=panels_per_edge,
        ground_modes=ground_modes, interpolation_degree=interpolation_degree, extrapolate=extrapolate)
    if factors.names != tuple(t.name for t in traces) or factors.reference_labels != tuple(s[0] for s in surfaces):
        raise ValueError('bottom-ground corner extraction changed face order')
    resistance = np.einsum('fb,bij->fij', zs.real, factors.parts)
    internal = np.einsum('fb,bij->fij', zs.imag/(2*np.pi*f[:, None]), factors.parts)
    return FaceConductorLoss(f, resistance, internal, depth, correction, zs, metals, factors)
