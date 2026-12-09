# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Corner-power face currents under one bottom ground with open top and sides.

One ``galerkin.panel_electrostatics.solve_grounded_corner_rectangle_edges``
call supplies the whole-conductor and straight-edge currents. Each edge has a
corner-power density at both ends and constant panels between them; by default
these functions ask the engine for its two-level extrapolation
2*value(2n) - value(n) from n and 2n cubic subdivisions per edge
(``extrapolation_stages=2``, which saved documents of ``sipi.transmission-line/12``
and ``sipi.grounded-corner-face-panel-transmission-line/1`` rely on); 3 asks for
(value(n/2) - 18*value(n) + 32*value(2n)) / 15. Faces, the bottom plane and
ground traces are reduced exactly as in ``grounded_face_conductor``; the
constant-panel path and its saved documents are unchanged.
"""
from importlib import import_module
from inspect import signature

import numpy as np

from .face_conductor import FaceConductorLoss, GroundBandMetals, _face_samples
from .grounded_face_conductor import _expand, _face_factors, _section
from .panel_shape_conductor import _integer

__all__ = ['grounded_corner_face_current_factors', 'grounded_corner_conductor_loss_by_face', 'ground_breaks']
_CONTROLS = ('panels_per_edge', 'ground_modes', 'interpolation_degree', 'extrapolate')


def _band_solver():
    try:
        solver = import_module('galerkin.panel_electrostatics').solve_grounded_corner_rectangle_ground_bands
    except (ImportError, AttributeError) as exc:
        raise RuntimeError('Ground bands require the pinned galerkin development wheel providing '
                           'solve_grounded_corner_rectangle_ground_bands') from exc
    if not {*_CONTROLS, 'extrapolation_stages', 'ground_breaks'} <= set(signature(solver).parameters):
        raise RuntimeError('Ground bands require explicit shared resolution controls')
    return solver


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


def _solver():
    try:
        solver = import_module('galerkin.panel_electrostatics').solve_grounded_corner_rectangle_edges
    except (ImportError, AttributeError) as exc:
        raise RuntimeError('Bottom-ground corner currents require the pinned galerkin development '
                           'wheel providing solve_grounded_corner_rectangle_edges') from exc
    if not {*_CONTROLS, 'extrapolation_stages'} <= set(signature(solver).parameters):
        raise RuntimeError('Bottom-ground corner currents require explicit shared resolution controls')
    return solver


def _stages(extrapolation_stages, extrapolate, panels_per_edge):
    """The engine's extrapolation level count, checked before any field work."""
    if isinstance(extrapolation_stages, (bool, np.bool_)) or extrapolation_stages not in (2, 3):
        raise ValueError('extrapolation_stages must be 2 or 3')
    if extrapolate and extrapolation_stages == 3 and (panels_per_edge < 32 or panels_per_edge % 4):
        raise ValueError('three extrapolation stages need panels_per_edge a multiple of 4 in 32..256')
    return int(extrapolation_stages)


def _options(section, panels_per_edge, ground_modes, interpolation_degree, extrapolate):
    """Field-free admission of the section and controls, with the engine's limits.

    Returns the checked section, its polygons in box coordinates and the
    normalized controls. The panel-budget rule repeats the engine's so that a
    saved document is refused before any field work. Traces closer to the side
    walls or the top than their own extent are resolved by the engine's
    wall-scaled boxes; a cluster needing more than 256 of them is refused by
    the engine in the field solve.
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
    return checked, polygons, dict(panels_per_edge=count, ground_modes=modes,
                                   interpolation_degree=degree, extrapolate=extrapolate)


def grounded_corner_face_current_factors(section, *, panels_per_edge=64, ground_modes=512,
                                         interpolation_degree=24, extrapolate=True, extrapolation_stages=2,
                                         ground_half_widths=None):
    """Four straight-face current factors per Trace from the bottom-ground corner solve.

    The record is ``GroundedFaceCurrentFactors``: four faces per signal, the
    bottom plane, then four faces per ground trace; ``base`` holds the
    whole-conductor factors of the same (extrapolated) result, and the faces
    sum back to it at relative 1e-10. Dielectric metadata does not enter this
    vacuum solve. A missing shared capability raises RuntimeError without
    fallback. ``extrapolation_stages`` is the engine's level count (module
    docstring); it is not one of the saved panel controls.

    ``ground_half_widths`` (m, strictly increasing), if given, splits the
    bottom plane into bands about the signals' centre (``ground_breaks``) with
    one ``solve_grounded_corner_rectangle_ground_bands`` call, whose edges
    result is that of the unsplit solve bit for bit: the bottom becomes the
    labels 'reference:bottom:band:1'..k (inner to outer, each joining its two
    mirror intervals) and then 'reference:bottom' for the bottom beyond.
    """
    checked, polygons, options = _options(section, panels_per_edge, ground_modes,
                                          interpolation_degree, extrapolate)
    stages = _stages(extrapolation_stages, options['extrapolate'], options['panels_per_edge'])
    if ground_half_widths is None:
        shared = _solver()(polygons, box_size=(checked.width, checked.height), **options,
                           extrapolation_stages=stages)
        return _face_factors(checked, polygons, shared)
    breaks = ground_breaks(checked, ground_half_widths)
    result = _band_solver()(polygons, box_size=(checked.width, checked.height), **options,
                            extrapolation_stages=stages, ground_breaks=breaks)
    return _face_factors(checked, polygons, result.edges, bands=(result, len(breaks)//2))


def grounded_corner_conductor_loss_by_face(section, frequency, *, conductors, reference, ground_thickness,
                                           panels_per_edge=64, ground_modes=512, interpolation_degree=24,
                                           extrapolate=True, extrapolation_stages=2):
    """``grounded_conductor_loss_by_face`` with the corner-power face currents.

    Metals, frequency, skin-depth, coating and roughness admission run before
    the field solve, as in the constant-panel path. This perturbative surface
    model does not resolve finite-metal diffusion.
    """
    checked = _section(section)
    traces, _, f, metals, depth, correction, zs, surfaces = _face_samples(
        checked, frequency, conductors, _expand(reference), ground_thickness)
    bands = reference.half_widths if isinstance(reference, GroundBandMetals) else None
    factors = grounded_corner_face_current_factors(checked, panels_per_edge=panels_per_edge,
        ground_modes=ground_modes, interpolation_degree=interpolation_degree, extrapolate=extrapolate,
        extrapolation_stages=extrapolation_stages, ground_half_widths=bands)
    if factors.names != tuple(t.name for t in traces) or factors.reference_labels != tuple(s[0] for s in surfaces):
        raise ValueError('bottom-ground corner extraction changed face order')
    resistance = np.einsum('fb,bij->fij', zs.real, factors.parts)
    internal = np.einsum('fb,bij->fij', zs.imag/(2*np.pi*f[:, None]), factors.parts)
    return FaceConductorLoss(f, resistance, internal, depth, correction, zs, metals, factors)
