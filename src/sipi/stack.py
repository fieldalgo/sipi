# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0

"""Power planes and dielectric layers from the layer stack of an OpenPhysics document.

One OpenPhysics format 0.3 document describes a layered part: its layers, their thicknesses, the footprint
and the materials, with units, ``physmat:`` records and temperature tables. ``simcase.stack.read_stack`` reads
it exactly as OpenPhysics solves it. This module builds sipi inputs from it, so that sipi uses the same doubles:

    from sipi.stack import plane_from_stack, section_layer
    plane = plane_from_stack("column.json", "plane", temperature=316.5,
                             sources=[...], sinks=[...])     # outline = footprint, thickness, sigma(T)
    layer = section_layer("column.json", "buildup", tan_delta=0.005)  # thickness, eps_r

- the plane's outline is the footprint rectangle, its thickness is the layer's thickness, and its
  ``conductivity`` is the layer material's ``electrical_conductivity`` at ``temperature`` (K). A temperature
  table is required to have a temperature and refuses one outside its range; nothing is extrapolated.
- a section layer's thickness is the layer's and its ``eps_r`` the material's ``relative_permittivity``. A
  complex permittivity with a nonzero imaginary part is refused: write the loss as ``tan_delta``, which stays a
  sipi input because OpenPhysics documents do not carry ``loss_tangent``.

The OpenPhysics ``simcase`` package (with ``simcase.stack``) is imported only when one of these functions is
called. ``document`` is a path, JSON text, a dict, a ``simcase.Document`` or a stack ``read_stack`` returned;
read the stack once with ``read`` when several layers are taken from it. Refusals of the document or the stack
are simcase's (``DocumentError``, ``simcase.stack.StackError``, both with a diagnostic ``code``); this module's
own checks raise ``ValueError``.

Units: metres, S/m, kelvin.
"""

from __future__ import annotations

from .crosssection import Layer
from .plane import PowerPlane, rectangle_outline

__all__ = ["read", "plane_from_stack", "section_layer"]


def read(document, component: str | None = None):
    """The ``simcase.stack.Stack`` of ``document`` (returned as is when it already is one)."""
    try:
        from simcase.stack import Stack, read_stack
    except ImportError as exc:      # pragma: no cover - depends on the installation
        raise ImportError("sipi.stack needs the OpenPhysics simcase package with simcase.stack") from exc
    if isinstance(document, Stack):
        if component is not None and component != document.component:
            raise ValueError(f"the stack is of component {document.component!r}, not {component!r}")
        return document
    return read_stack(document, component)


def plane_from_stack(document, layer: str, *, sources=(), sinks=(), holes=(), temperature=None,
                     component: str | None = None, thermal=None) -> PowerPlane:
    """A ``PowerPlane`` over the footprint, ``layer`` thick, of the layer material's conductivity.

    ``temperature`` (K, or a text such as ``"316.5 K"``) selects the conductivity of a temperature table; a
    constant conductivity ignores it after checking it. ``sources``, ``sinks``, ``holes`` and ``thermal`` are
    ``PowerPlane``'s.
    """
    stack = read(document, component)
    lay = stack.layer(layer)
    sigma = stack.value(layer, "electrical_conductivity", temperature=temperature)
    if isinstance(sigma, complex):
        raise ValueError(f"layer {layer!r}: electrical_conductivity {sigma!r} is complex; a plane takes a real one")
    (x0, x1), (y0, y1) = stack.footprint
    return PowerPlane(rectangle_outline(x0, y0, x1, y1), lay.thickness, conductivity=sigma, holes=holes,
                      sources=sources, sinks=sinks, thermal=thermal)


def section_layer(document, layer: str, *, tan_delta: float = 0.0, temperature=None,
                  component: str | None = None) -> Layer:
    """A cross-section ``Layer`` named ``layer``: the layer's thickness and its material's real permittivity."""
    stack = read(document, component)
    lay = stack.layer(layer)
    eps = stack.value(layer, "relative_permittivity", temperature=temperature)
    if isinstance(eps, complex):
        if eps.imag != 0:
            raise ValueError(f"layer {layer!r}: relative_permittivity {eps!r} has an imaginary part; give a real "
                             "permittivity and the loss as tan_delta")
        eps = eps.real
    return Layer(layer, lay.thickness, eps_r=float(eps), tan_delta=tan_delta)
