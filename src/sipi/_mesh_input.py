# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Shared input-coordinate rules and error messages for SIPI's meshine calls.

meshine merges two input vertices when both coordinates differ by no more
than its merge distance, 1e-9 of the diagonal of the bounding box of every
input vertex, and then refuses a loop with a zero-length edge
(``MeshInputError``). It also stops before passing ``max_points``
(``MeshSizeLimitError``). Every SIPI path that calls ``meshine.generate``
uses these helpers so that the coordinate rule, the coordinate report and
the point-limit report read the same way. Errors keep their type and chain
the original exception; the original text comes first.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from numbers import Integral
import warnings

import numpy as np
from meshine import MeshInputError, MeshSizeLimitError

__all__ = ['MERGE_EPS', 'merge_distance', 'snap', 'close_coordinates',
           'close_vertices', 'coincidence_message', 'explained',
           'DEFAULT_MAX_POINTS', 'MeshPointLimitWarning', 'ThinLayerMeshWarning', 'INHERIT',
           'check_max_points', 'point_limit', 'max_points_option']

#: meshine's default point limit, which SIPI keeps unless a caller passes max_points.
DEFAULT_MAX_POINTS = 300_000


class _Inherit:
    """Default of ``max_points`` arguments: the limit of the enclosing call, else meshine's."""
    __slots__ = ()

    def __repr__(self):
        return 'INHERIT'


#: Sentinel default of ``max_points``: no explicit limit at this call.
INHERIT = _Inherit()

# Limit set by an enclosing Python call (estimate_accuracy, seek_impedance,
# execute_saved); INHERIT leaves meshine's own default in force.
_MAX_POINTS = ContextVar('sipi_max_points', default=INHERIT)


class MeshPointLimitWarning(UserWarning):
    """A cross-section mesh may pass the default 300,000-point limit (max_points None or larger).

    Example: docs/packages/sipi/default-mesh.md describes when CrossSection.mesh
    issues it.
    """


MeshPointLimitWarning.__module__ = 'sipi'   # public as sipi.MeshPointLimitWarning


class ThinLayerMeshWarning(UserWarning):
    """A default cross-section mesh was built again with the thin-layer edge rule.

    CrossSection.mesh issues it when a layer thickness / 100 set the default
    edge_size and that mesh passed a point limit of at least 300,000; the
    message names both edge sizes (m).
    Example: docs/packages/sipi/default-mesh.md describes when CrossSection.mesh
    issues it.
    """


ThinLayerMeshWarning.__module__ = 'sipi'   # public as sipi.ThinLayerMeshWarning


def check_max_points(value):
    """Validate a ``max_points`` argument and return it.

    An integer >= 1 or None (no limit). A value above DEFAULT_MAX_POINTS or None
    issues MeshPointLimitWarning, because memory and time grow with the point
    count. INHERIT is returned unchanged.
    """
    if value is INHERIT:
        return value
    if value is not None:
        if isinstance(value, bool) or not isinstance(value, Integral):
            raise TypeError('max_points must be an integer >= 1 or None')
        value = int(value)
        if value < 1:
            raise ValueError('max_points must be an integer >= 1 or None')
        if value <= DEFAULT_MAX_POINTS:
            return value
    shown = 'None (no limit)' if value is None else f'{value:,}'
    warnings.warn(
        f'max_points={shown} lets a cross-section mesh pass the default '
        f'{DEFAULT_MAX_POINTS:,}-point limit; memory and time grow with the point count. '
        'In a 2026-12-15 comparison of the templates (catalog v1 boxes), meshes refined with '
        'edge_size, far_size and grade divided by 4 reached up to 1.55 million points, '
        '367 s and 4.3 GiB in one Linux process; larger boxes need more.',
        MeshPointLimitWarning, stacklevel=3)
    return value


@contextmanager
def point_limit(value):
    """Use ``value`` (already checked) for cross-section meshes inside the block."""
    if value is INHERIT:
        yield
        return
    token = _MAX_POINTS.set(value)
    try:
        yield
    finally:
        _MAX_POINTS.reset(token)


def max_points_option(explicit=INHERIT) -> dict:
    """Keyword for meshine.generate: {} keeps meshine's default call unchanged."""
    value = _MAX_POINTS.get() if explicit is INHERIT else explicit
    return {} if value is INHERIT else {'max_points': value}

#: meshine's dimensionless vertex merge distance (a fraction of the input diagonal).
MERGE_EPS = 1e-9

#: Close vertex pairs listed in one message before the rest are counted.
_LISTED = 5


def merge_distance(diagonal: float) -> float:
    """meshine's vertex merge distance for an input with this bounding-box diagonal."""
    return MERGE_EPS * float(diagonal)


def snap(value: float, targets, tol: float) -> float:
    """Return value, or the first target it lies strictly within tol of.

    A face strictly within the merge distance of a slab boundary leaves a slab
    thinner than that distance, which meshine always refuses; a value that
    meshes today is never moved.
    """
    for target in targets:
        if 0.0 < abs(value - target) < tol:
            return float(target)
    return value


def close_coordinates(named, tol: float) -> list[str]:
    """Pairs of distinct same-axis coordinates no more than tol apart.

    named holds (label, axis, value in m) rows; the result is one sentence
    fragment per pair, in input order.
    """
    found = []
    for i, (a, axis_a, va) in enumerate(named):
        for b, axis_b, vb in named[i + 1:]:
            if axis_a == axis_b and 0.0 < abs(va - vb) <= tol:
                found.append(f"{a} ({axis_a} = {va!r} m) and {b} ({axis_b} = {vb!r} m) "
                             f"differ by {abs(va - vb):.3g} m")
    return found


def close_vertices(named_loops, tol: float, scale: float = 1.0) -> list[str]:
    """Pairs of distinct vertices whose x and y both differ by no more than tol.

    named_loops holds (label, vertices) rows; vertices are an (n, 2) array in
    the mesher's units, and scale converts them to metres for the message.
    """
    from scipy.spatial import cKDTree
    labels, points = [], []
    for label, vertices in named_loops:
        vertices = np.asarray(vertices, dtype=float).reshape(-1, 2)
        labels += [f"{label} vertex {k}" for k in range(len(vertices))]
        points.append(vertices)
    if not points:
        return []
    p = np.concatenate(points)
    pairs = sorted(cKDTree(p).query_pairs(tol, p=np.inf))
    found = []
    for i, j in pairs:
        d = np.abs(p[i] - p[j])
        if not d.any():
            continue
        a, b = (tuple(float(v) * scale for v in p[k]) for k in (i, j))
        found.append(f"{labels[i]} ({a[0]!r}, {a[1]!r}) m and {labels[j]} ({b[0]!r}, {b[1]!r}) m "
                     f"differ by {float(d[0]) * scale:.3g} m in x and {float(d[1]) * scale:.3g} m in y")
    if len(found) > _LISTED:
        found = found[:_LISTED] + [f"{len(found) - _LISTED} more pairs"]
    return found


def coincidence_message(found, tol: float, diagonal: str, fix: str, rule: str = "") -> str:
    """The SIPI addition to a MeshInputError for coordinates closer than the merge distance."""
    if not found:
        return ""
    text = ("SIPI: " + "; ".join(found) + f". Coordinates closer than the mesher's merge "
            f"distance {tol:.3g} m (1e-9 of {diagonal}) become one point and leave a "
            f"zero-length edge. {fix}")
    return f"{text} {rule}" if rule else text


@contextmanager
def explained(coincidences=None, point_limit=None):
    """Re-raise meshine input and point-limit errors with SIPI's explanation.

    coincidences() returns the text added to a MeshInputError, or '' to leave
    the error untouched; point_limit() returns the text added to a
    MeshSizeLimitError. Both are called only on failure. The new exception has
    the same type, starts with meshine's text and is chained to it.
    """
    try:
        yield
    except MeshInputError as error:
        hint = coincidences() if coincidences is not None else ""
        if not hint:
            raise
        raise MeshInputError(f"{error} {hint}") from error
    except MeshSizeLimitError as error:
        if point_limit is None:
            raise
        raise MeshSizeLimitError(f"{error}. {point_limit()}") from error
