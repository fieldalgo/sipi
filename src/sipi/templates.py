# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""PCB cross-section templates with rectangular or tapered signal conductors. All lengths are in metres."""

from __future__ import annotations

import math
import textwrap
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import replace
from functools import wraps
from inspect import cleandoc, signature
from numbers import Real

import numpy as np

from .crosssection import CrossSection, Layer, Trace

#: Default-box rules. 'v1' is the box of every template before 2026-11-28.
#: 'v2' multiplies each default box term and the default air by 4 for surface
#: templates with a ground plane, and the width, air and lower air by 2 for
#: unbacked templates; stripline families are the same as in v1.
BOX_RULES = ('v1', 'v2')
DEFAULT_BOX_RULE = 'v2'
_BOX_RULE = ContextVar('sipi_template_box_rule', default=DEFAULT_BOX_RULE)
_BOX_SCALE = ContextVar('sipi_template_box_scale', default=4)
_DEFAULTS = ContextVar('sipi_template_box_defaults', default=None)


@contextmanager
def box_rule(rule):
    """Use one default-box rule for template calls made in this context.

    'v1' (the earlier boxes): a surface template is max(20 h, 4 w) wide with
    10 h + t of air (pair and coplanar templates widen it to their own extent
    terms), unbacked templates add 10 h of lower air, stripline families are
    max(12 b, 4 w) wide. 'v2' (the default): surface templates with a ground
    plane use 4 times every v1 term and 4 times the air; unbacked templates use
    2 times the width, air and lower air; stripline families are unchanged.
    Explicit box_width, air_height and lower_air_height are used as given under
    both rules. Saved documents that rebuild templates keep the rule of their
    schema version, whatever this context says.
    """
    if rule not in BOX_RULES:
        raise ValueError(f'box rule must be one of {BOX_RULES}')
    token = _BOX_RULE.set(rule)
    try:
        yield rule
    finally:
        _BOX_RULE.reset(token)


def current_box_rule():
    """The default-box rule template calls use here: 'v1' or 'v2'."""
    return _BOX_RULE.get()


def _k():
    """Multiplier on default box terms: 1 under v1, else 4 (2 for unbacked)."""
    return 1 if _BOX_RULE.get() == 'v1' else _BOX_SCALE.get()


def _note(key, value):
    defaults = _DEFAULTS.get()
    if defaults is not None:
        defaults[key] = value
    return value

__all__ = ['split_gap_broadside_stripline', 'tapered_layered_broadside_stripline', 'asymmetric_layered_broadside_stripline', 'layered_conformal_coated_grounded_coplanar', 'coupled_layered_conformal_coated_grounded_coplanar', 'asymmetric_coupled_layered_conformal_coated_grounded_coplanar', 'layered_conformal_coated_unbacked_coplanar', 'coupled_layered_conformal_coated_unbacked_coplanar', 'asymmetric_coupled_layered_conformal_coated_unbacked_coplanar', 'layered_conformal_coated_microstrip', 'coupled_layered_conformal_coated_microstrip', 'asymmetric_coupled_layered_conformal_coated_microstrip', 'layered_coated_grounded_coplanar', 'coupled_layered_coated_grounded_coplanar', 'asymmetric_coupled_layered_coated_grounded_coplanar', 'layered_coated_unbacked_coplanar', 'coupled_layered_coated_unbacked_coplanar', 'asymmetric_coupled_layered_coated_unbacked_coplanar', 'layered_coated_microstrip', 'coupled_layered_coated_microstrip', 'asymmetric_coupled_layered_coated_microstrip', 'layered_unbacked_coplanar', 'coupled_layered_unbacked_coplanar', 'asymmetric_coupled_layered_unbacked_coplanar', 'layered_grounded_coplanar', 'coupled_layered_grounded_coplanar', 'asymmetric_coupled_layered_grounded_coplanar', 'microstrip', 'stripline', 'coupled_microstrip', 'grounded_coplanar', 'coated_microstrip',
           'layered_microstrip', 'coupled_layered_microstrip', 'asymmetric_coupled_layered_microstrip',
           'asymmetric_coupled_microstrip', 'asymmetric_coupled_stripline',
           'asymmetric_coupled_layered_stripline',
           'asymmetric_coupled_grounded_coplanar',
           'asymmetric_coupled_unbacked_coplanar',
           'asymmetric_coupled_coated_grounded_coplanar',
           'asymmetric_coupled_coated_unbacked_coplanar',
           'asymmetric_coupled_coated_microstrip',
           'asymmetric_coupled_conformal_coated_microstrip',
           'asymmetric_coupled_conformal_coated_grounded_coplanar',
           'asymmetric_coupled_conformal_coated_unbacked_coplanar',
           'coplanar_stripline', 'coupled_coplanar_stripline',
           'asymmetric_coupled_coplanar_stripline', 'asymmetric_coupled_layered_coplanar_stripline',
           'offset_stripline', 'coupled_stripline', 'broadside_stripline',
           'coupled_grounded_coplanar', 'layered_stripline', 'coupled_layered_stripline',
           'layered_broadside_stripline',
           'layered_coplanar_stripline', 'coupled_layered_coplanar_stripline',
           'coupled_coated_microstrip',
           'coated_grounded_coplanar', 'coupled_coated_grounded_coplanar',
           'unbacked_coplanar', 'coupled_unbacked_coplanar',
           'coated_unbacked_coplanar', 'coupled_coated_unbacked_coplanar',
           'conformal_coated_microstrip', 'coupled_conformal_coated_microstrip',
           'conformal_coated_grounded_coplanar', 'coupled_conformal_coated_grounded_coplanar',
           'conformal_coated_unbacked_coplanar', 'coupled_conformal_coated_unbacked_coplanar',
           'dual_stripline', 'coupled_dual_stripline', 'cutout_reference_microstrip',
           'one_sided_grounded_coplanar',
           'with_surface_mask']


def _positive(name, value, *, zero=False):
    if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
        raise ValueError(f'{name} must be a finite real number')
    if value < 0 or (value == 0 and not zero):
        raise ValueError(f'{name} must be {">= 0" if zero else "> 0"}')
    return float(value)


def _surface(width, substrate_height, eps_r, thickness, tan_delta, air_height, box_width):
    w = _positive('width', width)
    h = _positive('substrate_height', substrate_height)
    t = _positive('thickness', thickness, zero=True)
    air = _note('air_height', _k()*(10*h + t)) if air_height is None else _positive('air_height', air_height)
    box = _k()*max(20*h, 4*w) if box_width is None else _positive('box_width', box_width)
    layers = [Layer('substrate', h, _positive('eps_r', eps_r),
                    _positive('tan_delta', tan_delta, zero=True)), Layer('air', air)]
    return w, h, t, box, layers


def microstrip(*, width, substrate_height, eps_r, thickness=0.0, tan_delta=0.0,
               air_height=None, box_width=None, top_width=None):
    """One surface trace above a grounded substrate; open top and side walls."""
    w, h, t, box, layers = _surface(width, substrate_height, eps_r, thickness,
                                   tan_delta, air_height, box_width)
    return CrossSection(layers, [Trace('signal', 0.0, w, h, t, top_width=top_width)], box)


def stripline(*, width, plane_spacing, eps_r, thickness=0.0, tan_delta=0.0,
              box_width=None, top_width=None):
    """Trace centred between two ground planes in a homogeneous dielectric.

    plane_spacing is the full distance between the planes, including copper.
    """
    w = _positive('width', width)
    b = _positive('plane_spacing', plane_spacing)
    t = _positive('thickness', thickness, zero=True)
    box = max(12*b, 4*w) if box_width is None else _positive('box_width', box_width)
    return CrossSection([Layer('dielectric', b, _positive('eps_r', eps_r),
                               _positive('tan_delta', tan_delta, zero=True))],
                        [Trace('signal', 0.0, w, (b-t)/2, t, top_width=top_width)], box, top='ground')


def coupled_microstrip(*, width, gap, substrate_height, eps_r, thickness=0.0,
                       tan_delta=0.0, air_height=None, box_width=None, top_width=None):
    """Equal-width surface pair with edge-to-edge gap and a bottom ground."""
    gap = _positive('gap', gap)
    w, h, t, box, layers = _surface(width, substrate_height, eps_r, thickness,
                                   tan_delta, air_height, box_width)
    if box_width is None:
        box = max(box, _k()*(4*(2*w+gap)))
    offset = (w+gap)/2
    return CrossSection(layers, [Trace('positive', -offset, w, h, t, top_width=top_width),
                                Trace('negative', offset, w, h, t, top_width=top_width)], box)


def _layered_surface(factory, *, lower_height, upper_height, lower_eps_r, upper_eps_r,
                     lower_tan_delta, upper_tan_delta, **geometry):
    low = Layer('lower', _positive('lower_height', lower_height),
                _positive('lower_eps_r', lower_eps_r),
                _positive('lower_tan_delta', lower_tan_delta, zero=True))
    high = Layer('upper', _positive('upper_height', upper_height),
                 _positive('upper_eps_r', upper_eps_r),
                 _positive('upper_tan_delta', upper_tan_delta, zero=True))
    base = factory(substrate_height=low.thickness+high.thickness,
                   eps_r=high.eps_r, tan_delta=high.tan_delta, **geometry)
    return CrossSection([low, high, base.layers[-1]], base.traces, base.width,
                        top=base.top, bottom=base.bottom, sides=base.sides)


def layered_microstrip(*, width, lower_height, upper_height, lower_eps_r, upper_eps_r,
                       thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0,
                       air_height=None, box_width=None, top_width=None):
    """One surface trace above two substrate layers and a bottom ground.

    Both heights exclude copper: the trace bottom is at their sum. Air height
    is the full layer above that surface, including copper. The top and sides
    are open. Permittivity and loss tangent are independent in each substrate.
    """
    return _layered_surface(microstrip, width=width, lower_height=lower_height,
        upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r,
        thickness=thickness, lower_tan_delta=lower_tan_delta,
        upper_tan_delta=upper_tan_delta, air_height=air_height,
        box_width=box_width, top_width=top_width)


def coupled_layered_microstrip(*, width, gap, lower_height, upper_height,
                               lower_eps_r, upper_eps_r, thickness=0.0,
                               lower_tan_delta=0.0, upper_tan_delta=0.0,
                               air_height=None, box_width=None, top_width=None):
    """Equal surface pair above two substrate layers; gap is between bottom edges.

    Both traces start at lower_height + upper_height and extend into air.
    Substrate heights exclude copper. Positive is left, negative is right.
    """
    return _layered_surface(coupled_microstrip, width=width, gap=gap,
        lower_height=lower_height, upper_height=upper_height,
        lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, thickness=thickness,
        lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta,
        air_height=air_height, box_width=box_width, top_width=top_width)


def asymmetric_coupled_layered_microstrip(*, left_width, right_width, gap,
                                        lower_height, upper_height, lower_eps_r, upper_eps_r,
                                        left_thickness=0.0, right_thickness=0.0,
                                        lower_tan_delta=0.0, upper_tan_delta=0.0,
                                        air_height=None, box_width=None,
                                        left_top_width=None, right_top_width=None):
    """Unequal surface pair above two independently specified substrate layers.

    Both substrate heights exclude copper. Signal bottoms meet the top substrate
    surface; widths, thicknesses and optional centred tapers are independent.
    The complete bottom span is centred, positive left and negative right.
    Gap is between bottom edges. Only the lower plane is grounded; air height
    includes both signals. No exchange symmetry or independent modes are assumed.
    """
    return _layered_surface(asymmetric_coupled_microstrip,
        left_width=left_width, right_width=right_width, gap=gap,
        lower_height=lower_height, upper_height=upper_height,
        lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r,
        left_thickness=left_thickness, right_thickness=right_thickness,
        lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta,
        air_height=air_height, box_width=box_width,
        left_top_width=left_top_width, right_top_width=right_top_width)


def asymmetric_coupled_microstrip(*, left_width, right_width, gap, substrate_height, eps_r,
                                 left_thickness=0.0, right_thickness=0.0, tan_delta=0.0,
                                 air_height=None, box_width=None,
                                 left_top_width=None, right_top_width=None):
    """Unequal surface traces over a ground plane, positive left and negative right.

    gap separates bottom edges. Both traces start at the substrate surface;
    the entire bottom-width span is centred at x=0. Top widths and thicknesses
    are independent. Default air is 10 substrate heights plus the larger
    thickness; default box is max(20 heights, 4 total spans). Geometry guards
    reject overlaps and clipping. No exchange symmetry or eigenmodes are assumed.
    """
    left = _positive('left_width', left_width)
    right = _positive('right_width', right_width)
    gap = _positive('gap', gap)
    lt = _positive('left_thickness', left_thickness, zero=True)
    rt = _positive('right_thickness', right_thickness, zero=True)
    _, h, _, box, layers = _surface(max(left, right), substrate_height, eps_r,
                                    max(lt, rt), tan_delta, air_height, box_width)
    if box_width is None:
        box = max(box, _k()*(4*(left+gap+right)))
    return CrossSection(layers,
        [Trace('positive', -(gap+right)/2, left, h, lt, top_width=left_top_width),
         Trace('negative', (gap+left)/2, right, h, rt, top_width=right_top_width)], box)


def layered_grounded_coplanar(*, width, gap, ground_width, lower_height, upper_height,
                             lower_eps_r, upper_eps_r, thickness=0.0,
                             lower_tan_delta=0.0, upper_tan_delta=0.0,
                             air_height=None, box_width=None, top_width=None):
    """Surface signal and finite side grounds above two substrate layers.

    Both heights exclude copper. gap separates signal and ground bottom edges.
    Signal and rectangular grounds share thickness; only the signal can taper.
    The lower plane is grounded, while the upper and side boundaries are open.
    """
    return _layered_surface(grounded_coplanar, width=width, gap=gap,
        ground_width=ground_width, lower_height=lower_height, upper_height=upper_height,
        lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, thickness=thickness,
        lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta,
        air_height=air_height, box_width=box_width, top_width=top_width)


def coupled_layered_grounded_coplanar(*, width, gap, ground_gap, ground_width,
                                     lower_height, upper_height, lower_eps_r, upper_eps_r,
                                     thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0,
                                     air_height=None, box_width=None, top_width=None):
    """Equal surface pair between finite grounds above two substrate layers.

    gap is between signal bottom edges; ground_gap is the outer signal-ground
    bottom gap. Both substrate heights exclude all copper. Rectangular grounds
    share signal thickness; optional centred tapers apply only to signals.
    """
    return _layered_surface(coupled_grounded_coplanar, width=width, gap=gap,
        ground_gap=ground_gap, ground_width=ground_width,
        lower_height=lower_height, upper_height=upper_height,
        lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, thickness=thickness,
        lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta,
        air_height=air_height, box_width=box_width, top_width=top_width)


def asymmetric_coupled_layered_grounded_coplanar(*, left_width, right_width, gap,
                                               ground_gap, ground_width, lower_height,
                                               upper_height, lower_eps_r, upper_eps_r,
                                               left_thickness=0.0, right_thickness=0.0,
                                               ground_thickness=0.0, lower_tan_delta=0.0,
                                               upper_tan_delta=0.0, air_height=None,
                                               box_width=None, left_top_width=None,
                                               right_top_width=None):
    """Unequal surface pair and independently thick grounds over two substrates.

    All copper bottoms meet the substrate surface, above both dielectric layers.
    The whole bottom signal span is centred, positive left and negative right.
    gap and ground_gap measure bottom-edge separations. Ground thickness is
    explicit; no independent even/odd modes are assumed for the unequal pair.
    """
    return _layered_surface(asymmetric_coupled_grounded_coplanar,
        left_width=left_width, right_width=right_width, gap=gap,
        ground_gap=ground_gap, ground_width=ground_width,
        lower_height=lower_height, upper_height=upper_height,
        lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r,
        left_thickness=left_thickness, right_thickness=right_thickness,
        ground_thickness=ground_thickness, lower_tan_delta=lower_tan_delta,
        upper_tan_delta=upper_tan_delta, air_height=air_height, box_width=box_width,
        left_top_width=left_top_width, right_top_width=right_top_width)


def grounded_coplanar(*, width, gap, ground_width, substrate_height, eps_r,
                     thickness=0.0, tan_delta=0.0, air_height=None, box_width=None, top_width=None):
    """Surface signal with finite coplanar grounds and a bottom ground plane.

    gap is the edge-to-edge signal/ground spacing on each side. ground_width
    is finite and must be enlarged separately to check ground truncation.
    """
    gap = _positive('gap', gap)
    gw = _positive('ground_width', ground_width)
    w, h, t, box, layers = _surface(width, substrate_height, eps_r, thickness,
                                   tan_delta, air_height, box_width)
    if box_width is None:
        box = max(box, _k()*(w+2*gap+2*gw+4*h))
    offset = (w+gw)/2+gap
    return CrossSection(layers, [Trace('signal', 0.0, w, h, t, top_width=top_width),
                                Trace('ground_left', -offset, gw, h, t, ground=True),
                                Trace('ground_right', offset, gw, h, t, ground=True)], box)


def coupled_grounded_coplanar(*, width, gap, ground_gap, ground_width,
                             substrate_height, eps_r, thickness=0.0, tan_delta=0.0,
                             air_height=None, box_width=None, top_width=None):
    """Equal-width surface pair between finite coplanar grounds, over a ground plane.

    gap separates the two signal bottom edges. ground_gap separates each outer
    signal bottom edge from its adjacent ground. There is no central ground.
    Both grounds are rectangular and share the signals' thickness. Only the
    signals use top_width. All four conductors lie on the substrate surface.
    Ground width and open-domain size require separate convergence checks.
    """
    gap = _positive('gap', gap)
    gg = _positive('ground_gap', ground_gap)
    gw = _positive('ground_width', ground_width)
    w, h, t, box, layers = _surface(width, substrate_height, eps_r, thickness,
                                   tan_delta, air_height, box_width)
    if box_width is None:
        box = max(box, _k()*(2*w+gap+2*gg+2*gw+4*h))
    offset = (w+gap)/2
    ground_offset = w+gap/2+gg+gw/2
    return CrossSection(layers,
        [Trace('positive', -offset, w, h, t, top_width=top_width),
         Trace('negative', offset, w, h, t, top_width=top_width),
         Trace('ground_left', -ground_offset, gw, h, t, ground=True),
         Trace('ground_right', ground_offset, gw, h, t, ground=True)], box)


def asymmetric_coupled_grounded_coplanar(*, left_width, right_width, gap,
                                        ground_gap, ground_width, substrate_height, eps_r,
                                        left_thickness=0.0, right_thickness=0.0,
                                        ground_thickness=0.0, tan_delta=0.0,
                                        air_height=None, box_width=None,
                                        left_top_width=None, right_top_width=None):
    """Unequal surface pair between finite grounds and above a backing plane.

    All bottoms lie at the substrate surface. Signal widths, thicknesses and
    tapers are independent; both rectangular grounds share explicit dimensions.
    ground_thickness is never inferred from a signal. gap and ground_gap refer
    to horizontal bottom extents; there is no central ground. The complete
    signal bottom span is centred, positive left and negative right. Ground
    width, open-domain width and air height require separate sensitivity checks.
    """
    left = _positive('left_width', left_width)
    right = _positive('right_width', right_width)
    gap = _positive('gap', gap)
    gg = _positive('ground_gap', ground_gap)
    gw = _positive('ground_width', ground_width)
    lt = _positive('left_thickness', left_thickness, zero=True)
    rt = _positive('right_thickness', right_thickness, zero=True)
    gt = _positive('ground_thickness', ground_thickness, zero=True)
    _, h, _, box, layers = _surface(max(left, right), substrate_height, eps_r,
                                    max(lt, rt, gt), tan_delta, air_height, box_width)
    span = left+right+gap
    if box_width is None:
        box = max(box, _k()*(span+2*gg+2*gw+4*h))
    offset = (left+right)/2+gap/2+gg+gw/2
    return CrossSection(layers,
        [Trace('positive', -(gap+right)/2, left, h, lt, top_width=left_top_width),
         Trace('negative', (gap+left)/2, right, h, rt, top_width=right_top_width),
         Trace('ground_left', -offset, gw, h, gt, ground=True),
         Trace('ground_right', offset, gw, h, gt, ground=True)], box)


def _unbacked_coplanar(base, lower_air_height):
    lower = (_note('lower_air_height', _k()*(10*base.layers[0].thickness)) if lower_air_height is None else
             _positive('lower_air_height', lower_air_height))
    layers = [Layer('lower_air', lower), *base.layers]
    # Raise every height by lower. A height that is a layer interface, trace bottom
    # or trace top of base maps to the value the new section computes for it
    # (interfaces are a cumulative sum from the new bottom; a trace top is y plus
    # thickness). Adding lower afterwards can differ in the last bit, e.g.
    # (.1e-3 + .1e-3) + 2e-3 != (2e-3 + .1e-3) + .1e-3, and the mesher then sees two
    # vertices 1e-19 apart on one interface.
    lifted = dict(zip(base.interfaces().tolist(), np.cumsum([layer.thickness for layer in layers]).tolist()))
    traces = [replace(t, y=lifted.get(t.y, t.y+lower)) for t in base.traces]
    for old, new in zip(base.traces, traces):
        lifted.setdefault(old.y, new.y)
        lifted.setdefault(old.y+old.thickness, new.y+new.thickness)
    section = CrossSection(layers, traces, base.width, bottom='open',
                           dielectric_regions=[replace(r, vertices=tuple((x, lifted.get(y, y+lower))
                                                                         for x, y in r.vertices))
                                               for r in base.dielectric_regions])
    if section.dielectric_regions:
        _check_conformal_resolution(section)
    return section


def unbacked_coplanar(*, width, gap, ground_width, substrate_height, eps_r,
                     thickness=0.0, tan_delta=0.0, air_height=None,
                     lower_air_height=None, box_width=None, top_width=None):
    """Surface signal and finite coplanar grounds, with no backing ground plane.

    A finite substrate lies between lower and upper air regions. All outer
    boundaries are open; the two coplanar ground traces define the reference.
    gap separates signal bottom edges from grounds. Only the signal can taper.
    lower_air_height defaults to ten substrate heights and needs convergence.
    """
    base = grounded_coplanar(width=width, gap=gap, ground_width=ground_width,
        substrate_height=substrate_height, eps_r=eps_r, thickness=thickness,
        tan_delta=tan_delta, air_height=air_height, box_width=box_width, top_width=top_width)
    return _unbacked_coplanar(base, lower_air_height)


def coupled_unbacked_coplanar(*, width, gap, ground_gap, ground_width,
                             substrate_height, eps_r, thickness=0.0, tan_delta=0.0,
                             air_height=None, lower_air_height=None,
                             box_width=None, top_width=None):
    """Equal surface pair between finite coplanar grounds without a backing plane.

    gap separates signal bottom edges; ground_gap separates the outer signal
    edges from the grounds. No central ground. Lower air separates the finite
    substrate from the open bottom boundary. Grounds remain rectangular.
    """
    base = coupled_grounded_coplanar(width=width, gap=gap, ground_gap=ground_gap,
        ground_width=ground_width, substrate_height=substrate_height, eps_r=eps_r,
        thickness=thickness, tan_delta=tan_delta, air_height=air_height,
        box_width=box_width, top_width=top_width)
    return _unbacked_coplanar(base, lower_air_height)


def asymmetric_coupled_unbacked_coplanar(*, left_width, right_width, gap,
                                        ground_gap, ground_width, substrate_height,
                                        eps_r, left_thickness=0.0, right_thickness=0.0,
                                        ground_thickness=0.0, tan_delta=0.0,
                                        air_height=None, lower_air_height=None,
                                        box_width=None, left_top_width=None,
                                        right_top_width=None):
    """Unequal surface signals and finite grounds without a backing plane.

    Signals have independent widths, thicknesses and tapers; rectangular ground
    thickness is explicit and defaults to zero. The finite substrate has air
    below and above it. All outer boundaries are insulated; only the coplanar
    ground traces define the reference. Copper bottom faces lie at
    lower_air_height+substrate_height. Lower air defaults to ten substrate
    heights and requires a separate truncation check. No central ground or
    exchange symmetry is assumed; gaps refer to bottom-edge clearances.
    """
    base = asymmetric_coupled_grounded_coplanar(left_width=left_width,
        right_width=right_width, gap=gap, ground_gap=ground_gap, ground_width=ground_width,
        substrate_height=substrate_height, eps_r=eps_r, left_thickness=left_thickness,
        right_thickness=right_thickness, ground_thickness=ground_thickness,
        tan_delta=tan_delta, air_height=air_height, box_width=box_width,
        left_top_width=left_top_width, right_top_width=right_top_width)
    return _unbacked_coplanar(base, lower_air_height)


def _coated_coplanar(base, coating_height, coating_eps_r, coating_tan_delta, air_height):
    height = _positive('coating_height', coating_height)
    if height <= max(t.thickness for t in base.traces):
        raise ValueError('coating_height must exceed the conductor thickness')
    coating = Layer('coating', height, _positive('coating_eps_r', coating_eps_r),
                    _positive('coating_tan_delta', coating_tan_delta, zero=True))
    air = base.layers[1] if air_height is None else Layer('air', _positive('air_height', air_height))
    return CrossSection([base.layers[0], coating, air], base.traces, base.width)


def coated_grounded_coplanar(*, width, gap, ground_width, substrate_height, eps_r,
                            coating_height, coating_eps_r, thickness=0.0, tan_delta=0.0,
                            coating_tan_delta=0.0, air_height=None, box_width=None,
                            top_width=None):
    """One signal and finite coplanar grounds in a flat full-width coating.

    gap is signal-bottom-edge to ground-edge on each side. coating_height
    starts at the substrate, includes all metal and must exceed thickness.
    air_height starts above the coating. Only the signal has optional taper.
    """
    # Validate the uncoated scaffold with its automatic air clearance; the
    # requested air height belongs above the coating, not above the substrate.
    base = grounded_coplanar(width=width, gap=gap, ground_width=ground_width,
        substrate_height=substrate_height, eps_r=eps_r, thickness=thickness,
        tan_delta=tan_delta, air_height=None, box_width=box_width, top_width=top_width)
    return _coated_coplanar(base, coating_height, coating_eps_r, coating_tan_delta, air_height)


def coupled_coated_grounded_coplanar(*, width, gap, ground_gap, ground_width,
                                    substrate_height, eps_r, coating_height, coating_eps_r,
                                    thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0,
                                    air_height=None, box_width=None, top_width=None):
    """A surface pair between finite coplanar grounds, all in a planar coating.

    gap separates signal bottom edges; ground_gap separates outer signal
    bottom edges from the grounds. No central ground. Coating spans the whole
    box and includes copper height; air starts above it. Grounds stay rectangular.
    """
    base = coupled_grounded_coplanar(width=width, gap=gap, ground_gap=ground_gap,
        ground_width=ground_width, substrate_height=substrate_height, eps_r=eps_r,
        thickness=thickness, tan_delta=tan_delta, air_height=None,
        box_width=box_width, top_width=top_width)
    return _coated_coplanar(base, coating_height, coating_eps_r, coating_tan_delta, air_height)


def asymmetric_coupled_coated_grounded_coplanar(*, left_width, right_width, gap,
                                               ground_gap, ground_width, substrate_height,
                                               eps_r, coating_height, coating_eps_r,
                                               left_thickness=0.0, right_thickness=0.0,
                                               ground_thickness=0.0, tan_delta=0.0,
                                               coating_tan_delta=0.0, air_height=None,
                                               box_width=None, left_top_width=None,
                                               right_top_width=None):
    """Unequal surface pair and finite grounds under a full-width planar film.

    All bottom faces lie on the substrate. The coating starts there, includes
    all copper and must exceed every signal/ground thickness; air_height starts
    above the coating. Signal dimensions/tapers are independent and rectangular
    grounds have explicit thickness, default zero. No central ground, exchange
    symmetry, conformal film or meniscus is assumed. Both gap parameters refer
    to bottom-edge clearances; the backing plane remains grounded.
    """
    base = asymmetric_coupled_grounded_coplanar(left_width=left_width,
        right_width=right_width, gap=gap, ground_gap=ground_gap, ground_width=ground_width,
        substrate_height=substrate_height, eps_r=eps_r, left_thickness=left_thickness,
        right_thickness=right_thickness, ground_thickness=ground_thickness,
        tan_delta=tan_delta, air_height=None, box_width=box_width,
        left_top_width=left_top_width, right_top_width=right_top_width)
    return _coated_coplanar(base, coating_height, coating_eps_r, coating_tan_delta, air_height)


def coated_unbacked_coplanar(*, width, gap, ground_width, substrate_height, eps_r,
                            coating_height, coating_eps_r, thickness=0.0, tan_delta=0.0,
                            coating_tan_delta=0.0, air_height=None, lower_air_height=None,
                            box_width=None, top_width=None):
    """One coated signal between finite coplanar grounds, without a backing plane.

    A finite substrate separates lower air from the full-width planar coating.
    coating_height includes metal and exceeds thickness; upper air starts above
    it. All outer boundaries are open. Only the signal can taper.
    """
    base = coated_grounded_coplanar(width=width, gap=gap, ground_width=ground_width,
        substrate_height=substrate_height, eps_r=eps_r, coating_height=coating_height,
        coating_eps_r=coating_eps_r, thickness=thickness, tan_delta=tan_delta,
        coating_tan_delta=coating_tan_delta, air_height=air_height,
        box_width=box_width, top_width=top_width)
    return _unbacked_coplanar(base, lower_air_height)


def coupled_coated_unbacked_coplanar(*, width, gap, ground_gap, ground_width,
                                    substrate_height, eps_r, coating_height, coating_eps_r,
                                    thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0,
                                    air_height=None, lower_air_height=None,
                                    box_width=None, top_width=None):
    """Coated equal pair between finite grounds, with air below the substrate.

    gap is signal-to-signal; ground_gap is outer-signal-to-ground clearance.
    Dimensions use bottom edges, only signals taper, and no central ground or
    backing plane is added. Upper air starts above the planar coating.
    """
    base = coupled_coated_grounded_coplanar(width=width, gap=gap, ground_gap=ground_gap,
        ground_width=ground_width, substrate_height=substrate_height, eps_r=eps_r,
        coating_height=coating_height, coating_eps_r=coating_eps_r,
        thickness=thickness, tan_delta=tan_delta, coating_tan_delta=coating_tan_delta,
        air_height=air_height, box_width=box_width, top_width=top_width)
    return _unbacked_coplanar(base, lower_air_height)


def asymmetric_coupled_coated_unbacked_coplanar(*, left_width, right_width, gap,
        ground_gap, ground_width, substrate_height, eps_r, coating_height, coating_eps_r,
        left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0,
        tan_delta=0.0, coating_tan_delta=0.0, air_height=None, lower_air_height=None,
        box_width=None, left_top_width=None, right_top_width=None):
    """Unequal coated surface pair and finite grounds without a backing plane.

    A finite substrate separates lower air from the full-width planar coating.
    The film includes all copper and exceeds each signal/ground thickness;
    air_height begins above the film. Independent signal tapers use bottom-edge
    clearances; ground thickness is explicit and defaults to zero. Only finite
    ground traces set the reference, with all outer boundaries insulated.
    Lower air defaults to ten substrate heights and requires truncation checks.
    No exchange symmetry, conformal film, central or backing ground is assumed.
    """
    base = asymmetric_coupled_coated_grounded_coplanar(left_width=left_width,
        right_width=right_width, gap=gap, ground_gap=ground_gap, ground_width=ground_width,
        substrate_height=substrate_height, eps_r=eps_r, coating_height=coating_height,
        coating_eps_r=coating_eps_r, left_thickness=left_thickness,
        right_thickness=right_thickness, ground_thickness=ground_thickness,
        tan_delta=tan_delta, coating_tan_delta=coating_tan_delta, air_height=air_height,
        box_width=box_width, left_top_width=left_top_width, right_top_width=right_top_width)
    return _unbacked_coplanar(base, lower_air_height)


def asymmetric_coupled_coated_microstrip(*, left_width, right_width, gap,
        substrate_height, eps_r, coating_height, coating_eps_r,
        left_thickness=0.0, right_thickness=0.0, tan_delta=0.0,
        coating_tan_delta=0.0, air_height=None, box_width=None,
        left_top_width=None, right_top_width=None):
    """Independent signal dimensions under a flat coating over a backing plane.

    Coating height starts at the substrate and exceeds both metal thicknesses.
    Upper air starts above the film and can be any positive height. The bottom
    signal span is centered, positive left and negative right; gap uses bottom
    edges. No lateral grounds, conformal film or exchange symmetry is assumed.
    """
    base = asymmetric_coupled_microstrip(left_width=left_width,
        right_width=right_width, gap=gap, substrate_height=substrate_height,
        eps_r=eps_r, left_thickness=left_thickness, right_thickness=right_thickness,
        tan_delta=tan_delta, air_height=None, box_width=box_width,
        left_top_width=left_top_width, right_top_width=right_top_width)
    return _coated_coplanar(base, coating_height, coating_eps_r, coating_tan_delta, air_height)


def asymmetric_coupled_conformal_coated_microstrip(*, left_width, right_width,
        gap, substrate_height, eps_r, coating_thickness, coating_eps_r,
        left_thickness=0.0, right_thickness=0.0, tan_delta=0.0,
        coating_tan_delta=0.0, air_height=None, box_width=None,
        left_top_width=None, right_top_width=None):
    """Unequal surface signals with a normal-thickness mitered dielectric film.

    Positive is left and negative is right; gap uses bottom edges. Metal widths,
    thicknesses and narrowing top widths are independent. The same normal film
    coats both signals and substrate; upper air starts above the highest film.
    Meeting envelopes unite, without clipping or enclosed air pockets. This
    is not a meniscus, rounded corner or measured deposition model.
    """
    base = asymmetric_coupled_microstrip(left_width=left_width,
        right_width=right_width, gap=gap, substrate_height=substrate_height,
        eps_r=eps_r, left_thickness=left_thickness, right_thickness=right_thickness,
        tan_delta=tan_delta, air_height=None, box_width=box_width,
        left_top_width=left_top_width, right_top_width=right_top_width)
    return _conformal_coated(base, coating_thickness, coating_eps_r, coating_tan_delta, air_height)


def asymmetric_coupled_conformal_coated_grounded_coplanar(*, left_width,
        right_width, gap, ground_gap, ground_width, substrate_height, eps_r,
        coating_thickness, coating_eps_r, left_thickness=0.0,
        right_thickness=0.0, ground_thickness=0.0, tan_delta=0.0,
        coating_tan_delta=0.0, air_height=None, box_width=None,
        left_top_width=None, right_top_width=None):
    """Unequal signals between finite grounds under a normal-thickness film.

    The backing plane remains; there is no central ground. Signal dimensions
    are independent, while both rectangular grounds share explicit dimensions.
    Ground thickness is not inferred from either signal. Bottom-edge gap and
    ground_gap are preserved. The same normal film covers substrate and all
    traces; upper air starts above the highest coated trace. Only narrowing
    tapers and mitered corners are supported, with no clipping or air pockets.
    """
    base = asymmetric_coupled_grounded_coplanar(left_width=left_width,
        right_width=right_width, gap=gap, ground_gap=ground_gap,
        ground_width=ground_width, substrate_height=substrate_height, eps_r=eps_r,
        left_thickness=left_thickness, right_thickness=right_thickness,
        ground_thickness=ground_thickness, tan_delta=tan_delta, air_height=None,
        box_width=box_width, left_top_width=left_top_width, right_top_width=right_top_width)
    return _conformal_coated(base, coating_thickness, coating_eps_r, coating_tan_delta, air_height)


def asymmetric_coupled_conformal_coated_unbacked_coplanar(*, left_width,
        right_width, gap, ground_gap, ground_width, substrate_height, eps_r,
        coating_thickness, coating_eps_r, left_thickness=0.0,
        right_thickness=0.0, ground_thickness=0.0, tan_delta=0.0,
        coating_tan_delta=0.0, air_height=None, lower_air_height=None,
        box_width=None, left_top_width=None, right_top_width=None):
    """Unequal coated signals and finite grounds without a backing plane.

    Normal-thickness mitered film covers the substrate and all four traces.
    Signal dimensions are independent; rectangular grounds share explicit
    dimensions and their thickness is never inferred from a signal. All outer
    boundaries are insulated and only finite grounds set the reference. Lower
    air translates metal and local coating together; upper air begins above
    the highest coated metal. No central ground, overhang or air pocket.
    """
    base = asymmetric_coupled_conformal_coated_grounded_coplanar(
        left_width=left_width, right_width=right_width, gap=gap,
        ground_gap=ground_gap, ground_width=ground_width,
        substrate_height=substrate_height, eps_r=eps_r,
        coating_thickness=coating_thickness, coating_eps_r=coating_eps_r,
        left_thickness=left_thickness, right_thickness=right_thickness,
        ground_thickness=ground_thickness, tan_delta=tan_delta,
        coating_tan_delta=coating_tan_delta, air_height=air_height,
        box_width=box_width, left_top_width=left_top_width, right_top_width=right_top_width)
    return _unbacked_coplanar(base, lower_air_height)


def _two_sum(x, y):
    s = x+y
    b = s-x
    return s, (x-(s-b))+(y-b)


def _two_product(x, y):
    p = x*y
    c = 134217729.0*x                 # Veltkamp split by 2**27+1
    xh = c-(c-x)
    c = 134217729.0*y
    yh = c-(c-y)
    xl, yl = x-xh, y-yh
    return p, ((xh*yh-p)+xh*yl+xl*yh)+xl*yl


def _conformal_offset(d, t, a):
    """Horizontal offset of a film of thickness d over a trace side of rise t and run a [m].

    The offset is d*tan(theta/2) for the side angle theta = atan2(t, a), written as
    d*t/(a+sqrt(a*a+t*t)), which has no cancellation. It is evaluated with error-free
    sums and products and one Newton step for the square root, using only IEEE
    +, -, *, / and sqrt in Python, so every platform gives the same bits (math.tan and
    math.atan2 come from the platform's C library and differ by an ulp between
    systems). Over 100000 inputs of the template range it is the correctly rounded value.
    """
    p, pe = _two_product(a, a)
    q, qe = _two_product(t, t)
    s, se = _two_sum(p, q)
    se += pe+qe                       # a*a+t*t = s+se
    r = math.sqrt(s)
    rr, re = _two_product(r, r)
    r_low = ((s-rr)-re+se)/(2*r)      # sqrt(s+se) = r+r_low
    u, ue = _two_sum(a, r)
    ue += r_low                       # a+sqrt(a*a+t*t) = u+ue
    n, ne = _two_product(d, t)        # d*t = n+ne
    quotient = n/u
    m, me = _two_product(quotient, u)
    return quotient+((n-m)-me+ne-quotient*ue)/u


def _check_conformal_resolution(section):
    """Reject unresolved features before automatic meshing; never snap a gap."""
    tolerance = 1e-12*max(section.width, section.height)
    features = [layer.thickness for layer in section.layers]
    features.extend(r.minimum_dimension for r in section.dielectric_regions)
    features.append(section.height-max(r._shape.bounds[3] for r in section.dielectric_regions))
    for trace in section.traces:
        features.extend((trace.width, trace.width if trace.top_width is None else trace.top_width))
        if trace.thickness > 0:
            features.append(trace.thickness)
    if min(features) <= tolerance:
        raise ValueError('conformal coating features must exceed 1e-12 times the box scale; '
                         'increase the unresolved film, gap, air or metal dimension')


def _conformal_coated(base, coating_thickness, coating_eps_r, coating_tan_delta, air_height):
    """Union a planar film and exact straight-side offset envelopes."""
    from shapely.geometry import Polygon, box
    from shapely.ops import unary_union
    from .polygons import DielectricRegion

    d = _positive('coating_thickness', coating_thickness)
    eps = _positive('coating_eps_r', coating_eps_r)
    loss = _positive('coating_tan_delta', coating_tan_delta, zero=True)
    h, half = base.layers[0].thickness, base.width/2
    thickness = max(trace.thickness for trace in base.traces)
    air = _note('air_height', base.layers[1].thickness) if air_height is None else _positive('air_height', air_height)
    if not (h+d > h and h+thickness+d > h+thickness):
        raise ValueError('coating_thickness cannot be resolved at the substrate/trace height')
    shapes = [box(-half, h, half, h+d)]
    for trace in base.traces:
        top = trace.width if trace.top_width is None else trace.top_width
        if top > trace.width:
            raise ValueError('conformal coating requires top_width <= width; overhangs are unsupported')
        if trace.thickness == 0:
            continue  # A thin strip has no raised surface; the film is planar.
        delta = _conformal_offset(d, trace.thickness, (trace.width-top)/2)
        left, right = trace.x-trace.width/2-delta, trace.x+trace.width/2+delta
        if left < -half or right > half:
            raise ValueError('conformal coating extends outside box_width; increase the box')
        shapes.append(Polygon([(left,h+d), (right,h+d),
            (trace.x+top/2+delta,h+trace.thickness+d),
            (trace.x-top/2-delta,h+trace.thickness+d)]))
    # Remove exactly collinear seam vertices after unions. Positive-width air
    # slits remain intact; no tolerance-based simplification or snapping.
    coating = unary_union(shapes).simplify(0, preserve_topology=True)
    if coating.geom_type != 'Polygon' or coating.interiors or coating.is_empty or not coating.is_valid:
        raise ValueError('conformal coating must form one simple region without enclosed air pockets')
    region = DielectricRegion('coating', tuple(coating.exterior.coords)[:-1], eps, loss)
    section = CrossSection([base.layers[0], Layer('air', thickness+d+air)],
                           base.traces, base.width, dielectric_regions=[region])
    if section.height <= coating.bounds[3]:
        raise ValueError('air_height cannot be resolved above the conformal coating')
    _check_conformal_resolution(section)
    return section


def conformal_coated_microstrip(*, width, substrate_height, eps_r,
                               coating_thickness, coating_eps_r, thickness=0.0,
                               tan_delta=0.0, coating_tan_delta=0.0,
                               air_height=None, box_width=None, top_width=None):
    """One trace with a straight-sided, mitered conformal dielectric film.

    coating_thickness is normal to the substrate, trace top and sloping sides;
    corner offsets meet at miters. Only rectangles or narrowing-top trapezoids
    are supported. Upper air starts above the highest coated trace. This is
    not a meniscus, rounded-corner or measured deposition model.
    """
    base = microstrip(width=width, substrate_height=substrate_height, eps_r=eps_r,
        thickness=thickness, tan_delta=tan_delta, air_height=None,
        box_width=box_width, top_width=top_width)
    return _conformal_coated(base, coating_thickness, coating_eps_r, coating_tan_delta, air_height)


def coupled_conformal_coated_microstrip(*, width, gap, substrate_height, eps_r,
                                       coating_thickness, coating_eps_r, thickness=0.0,
                                       tan_delta=0.0, coating_tan_delta=0.0,
                                       air_height=None, box_width=None, top_width=None):
    """Equal surface pair with a mitered normal-thickness dielectric film.

    gap is the signal bottom-edge spacing. Meeting coating envelopes are
    united as one material; no enclosed air pocket or implicit box clipping.
    Top widths may not exceed bottom widths. Upper air starts above the film.
    """
    base = coupled_microstrip(width=width, gap=gap, substrate_height=substrate_height,
        eps_r=eps_r, thickness=thickness, tan_delta=tan_delta, air_height=None,
        box_width=box_width, top_width=top_width)
    return _conformal_coated(base, coating_thickness, coating_eps_r, coating_tan_delta, air_height)


def conformal_coated_grounded_coplanar(*, width, gap, ground_width, substrate_height,
                                      eps_r, coating_thickness, coating_eps_r,
                                      thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0,
                                      air_height=None, box_width=None, top_width=None):
    """Normal-thickness mitered film over one signal and both finite grounds.

    A bottom ground plane remains. gap is signal-to-ground bottom-edge spacing;
    only the signal can taper. Upper air starts above the highest film surface.
    The film covers the substrate, signal and rectangular coplanar grounds.
    """
    base = grounded_coplanar(width=width, gap=gap, ground_width=ground_width,
        substrate_height=substrate_height, eps_r=eps_r, thickness=thickness,
        tan_delta=tan_delta, air_height=None, box_width=box_width, top_width=top_width)
    return _conformal_coated(base, coating_thickness, coating_eps_r, coating_tan_delta, air_height)


def coupled_conformal_coated_grounded_coplanar(*, width, gap, ground_gap, ground_width,
                                              substrate_height, eps_r, coating_thickness,
                                              coating_eps_r, thickness=0.0, tan_delta=0.0,
                                              coating_tan_delta=0.0, air_height=None,
                                              box_width=None, top_width=None):
    """Coated equal signal pair between finite grounds above a backing plane.

    gap is signal-to-signal and ground_gap outer-signal-to-ground clearance.
    All bottom-edge dimensions are preserved; there is no central ground.
    Normal-thickness mitered film covers signals and both rectangular grounds.
    """
    base = coupled_grounded_coplanar(width=width, gap=gap, ground_gap=ground_gap,
        ground_width=ground_width, substrate_height=substrate_height, eps_r=eps_r,
        thickness=thickness, tan_delta=tan_delta, air_height=None,
        box_width=box_width, top_width=top_width)
    return _conformal_coated(base, coating_thickness, coating_eps_r, coating_tan_delta, air_height)


def conformal_coated_unbacked_coplanar(*, width, gap, ground_width, substrate_height,
                                      eps_r, coating_thickness, coating_eps_r,
                                      thickness=0.0, tan_delta=0.0, coating_tan_delta=0.0,
                                      air_height=None, lower_air_height=None,
                                      box_width=None, top_width=None):
    """Coated signal and finite grounds, with air below the substrate.

    The mitered film covers every trace and the substrate top. All outer
    boundaries are open; only the coplanar grounds define the reference.
    Lower air defaults to ten substrate heights. No backing plane is added.
    """
    base = conformal_coated_grounded_coplanar(width=width, gap=gap,
        ground_width=ground_width, substrate_height=substrate_height, eps_r=eps_r,
        coating_thickness=coating_thickness, coating_eps_r=coating_eps_r,
        thickness=thickness, tan_delta=tan_delta, coating_tan_delta=coating_tan_delta,
        air_height=air_height, box_width=box_width, top_width=top_width)
    return _unbacked_coplanar(base, lower_air_height)


def coupled_conformal_coated_unbacked_coplanar(*, width, gap, ground_gap, ground_width,
                                              substrate_height, eps_r, coating_thickness,
                                              coating_eps_r, thickness=0.0, tan_delta=0.0,
                                              coating_tan_delta=0.0, air_height=None,
                                              lower_air_height=None, box_width=None,
                                              top_width=None):
    """Coated signal pair and finite grounds without a backing plane.

    gap is signal-to-signal, ground_gap outer-signal-to-ground. All signals
    and rectangular grounds receive the same normal-thickness mitered film.
    Lower air translates the substrate, conductors and local film together.
    """
    base = coupled_conformal_coated_grounded_coplanar(width=width, gap=gap,
        ground_gap=ground_gap, ground_width=ground_width, substrate_height=substrate_height,
        eps_r=eps_r, coating_thickness=coating_thickness, coating_eps_r=coating_eps_r,
        thickness=thickness, tan_delta=tan_delta, coating_tan_delta=coating_tan_delta,
        air_height=air_height, box_width=box_width, top_width=top_width)
    return _unbacked_coplanar(base, lower_air_height)


def coated_microstrip(*, width, substrate_height, eps_r, coating_height,
                      coating_eps_r, thickness=0.0, tan_delta=0.0,
                      coating_tan_delta=0.0, air_height=None, box_width=None,
                      top_width=None):
    """Surface trace in a planar dielectric coating, with air above it.

    coating_height is measured from the substrate surface and must exceed the
    conductor thickness. Thus the coating fills both sides and the space above
    the trace up to a flat surface. It is not a conformal or meniscus mask model.
    """
    w, h, t, box, layers = _surface(width, substrate_height, eps_r, thickness,
                                   tan_delta, air_height, box_width)
    height = _positive('coating_height', coating_height)
    if height <= t:
        raise ValueError('coating_height must exceed the conductor thickness')
    coating = Layer('coating', height, _positive('coating_eps_r', coating_eps_r),
                    _positive('coating_tan_delta', coating_tan_delta, zero=True))
    return CrossSection([layers[0], coating, layers[1]],
                        [Trace('signal', 0.0, w, h, t, top_width=top_width)], box)


def coupled_coated_microstrip(*, width, gap, substrate_height, eps_r, coating_height,
                              coating_eps_r, thickness=0.0, tan_delta=0.0,
                              coating_tan_delta=0.0, air_height=None, box_width=None,
                              top_width=None):
    """Equal-width surface pair embedded in a flat, full-width coating layer.

    gap separates signal bottom edges. coating_height starts at the substrate
    surface and includes copper; it must exceed thickness. air_height starts
    above the coating, not the substrate. This is not a conformal mask model.
    """
    gap = _positive('gap', gap)
    base = coated_microstrip(width=width, substrate_height=substrate_height, eps_r=eps_r,
        coating_height=coating_height, coating_eps_r=coating_eps_r, thickness=thickness,
        tan_delta=tan_delta, coating_tan_delta=coating_tan_delta, air_height=air_height,
        box_width=box_width, top_width=top_width)
    trace = base.traces[0]
    offset = (trace.width+gap)/2
    box = max(base.width,_k()*(4*(2*trace.width+gap))) if box_width is None else base.width
    return CrossSection(base.layers,
        [Trace('positive',-offset,trace.width,trace.y,trace.thickness,top_width=top_width),
         Trace('negative',offset,trace.width,trace.y,trace.thickness,top_width=top_width)], box)


def offset_stripline(*, width, plane_spacing, trace_height, eps_r, thickness=0.0,
                     tan_delta=0.0, box_width=None, top_width=None):
    """One trace between ground planes, with explicit bottom-face height."""
    base = stripline(width=width, plane_spacing=plane_spacing, eps_r=eps_r,
                    thickness=thickness, tan_delta=tan_delta, box_width=box_width,
                    top_width=top_width)
    y = _positive('trace_height', trace_height)
    return CrossSection(base.layers, [Trace('signal', 0, width, y, thickness, top_width=top_width)],
                        base.width, top='ground')


def coupled_stripline(*, width, gap, plane_spacing, eps_r, thickness=0.0,
                     tan_delta=0.0, box_width=None, top_width=None, trace_height=None):
    """Edge-coupled equal-width pair between two planes; gap is at the bottom face."""
    gap = _positive('gap', gap)
    base = stripline(width=width, plane_spacing=plane_spacing, eps_r=eps_r,
                    thickness=thickness, tan_delta=tan_delta, box_width=box_width,
                    top_width=top_width)
    y = base.traces[0].y if trace_height is None else _positive('trace_height', trace_height)
    offset = (width+gap)/2
    box_width = max(base.width, 4*(2*width+gap)) if box_width is None else base.width
    return CrossSection(base.layers,
        [Trace('positive', -offset, width, y, thickness, top_width=top_width),
         Trace('negative', offset, width, y, thickness, top_width=top_width)], box_width, top='ground')


def asymmetric_coupled_stripline(*, left_width, right_width, gap, plane_spacing, eps_r,
                                left_thickness=0.0, right_thickness=0.0, tan_delta=0.0,
                                box_width=None, left_top_width=None, right_top_width=None):
    """Unequal buried pair, each conductor's vertical midpoint halfway between planes.

    Positive is left, negative right; the total bottom-width span is centred at
    x=0. Gap separates the horizontal bottom-width extents. Individual bottom
    heights are (plane_spacing-thickness)/2, so unequal thicknesses do not share
    a bottom face. Top widths are independent. No exchange/eigenmode symmetry is
    assumed. The homogeneous dielectric touches both grounded planes; sides are
    insulated. Geometry guards reject contact, overlap or clipping.
    """
    left = _positive('left_width', left_width)
    right = _positive('right_width', right_width)
    gap = _positive('gap', gap)
    lt = _positive('left_thickness', left_thickness, zero=True)
    rt = _positive('right_thickness', right_thickness, zero=True)
    base = stripline(width=max(left, right), plane_spacing=plane_spacing, eps_r=eps_r,
                    thickness=max(lt, rt), tan_delta=tan_delta, box_width=box_width)
    box = max(base.width, 4*(left+gap+right)) if box_width is None else base.width
    height = base.height
    return CrossSection(base.layers,
        [Trace('positive', -(gap+right)/2, left, (height-lt)/2, lt, top_width=left_top_width),
         Trace('negative', (gap+left)/2, right, (height-rt)/2, rt, top_width=right_top_width)],
        box, top='ground')


def coplanar_stripline(*, width, gap, ground_width, plane_spacing, trace_height, eps_r,
                      thickness=0.0, tan_delta=0.0, box_width=None, top_width=None):
    """One buried trace with finite side grounds between two reference planes.

    Uniform dielectric; planes at y=0 and plane_spacing; open side boundaries.
    trace_height is the bottom-face height, excluding copper thickness. gap is
    signal-to-ground bottom-edge clearance. Both rectangular grounds share the
    signal's height and thickness. top_width affects only the signal. Ground
    width is a physical dimension; box width is a separate outer-domain choice.
    """
    gap = _positive('gap', gap); gw = _positive('ground_width', ground_width)
    base = offset_stripline(width=width, plane_spacing=plane_spacing, trace_height=trace_height,
        eps_r=eps_r, thickness=thickness, tan_delta=tan_delta, box_width=box_width, top_width=top_width)
    trace = base.traces[0]; offset = (trace.width+gw)/2+gap
    box = max(base.width, trace.width+2*gap+2*gw+4*base.height) if box_width is None else base.width
    return CrossSection(base.layers,
        [trace, Trace('ground_left', -offset, gw, trace.y, trace.thickness, ground=True),
         Trace('ground_right', offset, gw, trace.y, trace.thickness, ground=True)], box, top='ground')


def coupled_coplanar_stripline(*, width, gap, ground_gap, ground_width, plane_spacing,
                              trace_height, eps_r, thickness=0.0, tan_delta=0.0,
                              box_width=None, top_width=None):
    """Equal buried signal pair and finite outer grounds between two planes.

    gap separates signal bottom edges; ground_gap separates each outer signal
    bottom edge from its adjacent ground. No central ground is inserted. All
    four traces share the explicit bottom-face trace_height and thickness.
    Uniform dielectric, grounded top/bottom and open sides. Signal top_width
    may taper; grounds stay rectangular and all grounds share one PEC potential.
    """
    gg = _positive('ground_gap', ground_gap); gw = _positive('ground_width', ground_width)
    y = _positive('trace_height', trace_height)
    base = coupled_stripline(width=width, gap=gap, plane_spacing=plane_spacing, eps_r=eps_r,
        thickness=thickness, tan_delta=tan_delta, box_width=box_width, top_width=top_width, trace_height=y)
    left, right = base.traces
    offset = right.x+right.width/2+gg+gw/2
    box = max(base.width, 2*(offset+gw/2)+4*base.height) if box_width is None else base.width
    return CrossSection(base.layers,
        [left, right, Trace('ground_left', -offset, gw, y, left.thickness, ground=True),
         Trace('ground_right', offset, gw, y, left.thickness, ground=True)], box, top='ground')


def asymmetric_coupled_coplanar_stripline(*, left_width, right_width, gap,
                                         ground_gap, ground_width, plane_spacing,
                                         trace_height, eps_r, left_thickness=0.0,
                                         right_thickness=0.0, ground_thickness=0.0,
                                         tan_delta=0.0, box_width=None,
                                         left_top_width=None, right_top_width=None):
    """Unequal buried pair and finite side grounds with a shared bottom height.

    Uniform dielectric between grounded planes; sides are insulated. All four
    bottom faces lie at explicit trace_height. Signal widths/thicknesses/tapers
    are independent; rectangular grounds share explicit width/thickness, never
    inferred from a signal. gap and ground_gap are bottom-edge clearances. The
    complete signal bottom span is centred, positive left and negative right.
    No central ground or exchange/eigenmode symmetry is assumed. Ground width
    is physical; box width is a separate outer-domain parameter.
    """
    left = _positive('left_width', left_width)
    right = _positive('right_width', right_width)
    gap = _positive('gap', gap)
    gg = _positive('ground_gap', ground_gap)
    gw = _positive('ground_width', ground_width)
    lt = _positive('left_thickness', left_thickness, zero=True)
    rt = _positive('right_thickness', right_thickness, zero=True)
    gt = _positive('ground_thickness', ground_thickness, zero=True)
    y = _positive('trace_height', trace_height)
    base = offset_stripline(width=max(left, right), plane_spacing=plane_spacing,
        trace_height=y, eps_r=eps_r, thickness=max(lt, rt, gt),
        tan_delta=tan_delta, box_width=box_width)
    x_left, x_right = -(gap+right)/2, (gap+left)/2
    offset = x_right+right/2+gg+gw/2
    box = (max(base.width, 4*(left+right+gap), 2*(offset+gw/2)+4*base.height)
           if box_width is None else base.width)
    return CrossSection(base.layers,
        [Trace('positive', x_left, left, y, lt, top_width=left_top_width),
         Trace('negative', x_right, right, y, rt, top_width=right_top_width),
         Trace('ground_left', -offset, gw, y, gt, ground=True),
         Trace('ground_right', offset, gw, y, gt, ground=True)], box, top='ground')


def broadside_stripline(*, width, gap, plane_spacing, eps_r, thickness,
                       offset=0.0, tan_delta=0.0, box_width=None):
    """Vertical pair centred between planes; gap is metal-to-metal, offset is signed.

    The lower/upper traces are named positive/negative. Rectangular conductors
    have equal positive thickness. The entire box has one homogeneous dielectric.
    """
    gap = _positive('gap', gap)
    t = _positive('thickness', thickness)
    if isinstance(offset, bool) or not isinstance(offset, Real) or not math.isfinite(offset):
        raise ValueError('offset must be a finite real number')
    base = stripline(width=width, plane_spacing=plane_spacing, eps_r=eps_r,
                    thickness=t, tan_delta=tan_delta, box_width=box_width)
    box_width = max(base.width, 4*(width+abs(offset))) if box_width is None else base.width
    return CrossSection(base.layers,
        [Trace('positive', -offset/2, width, plane_spacing/2-gap/2-t, t),
         Trace('negative', offset/2, width, plane_spacing/2+gap/2, t)], box_width, top='ground')


def layered_broadside_stripline(*, width, gap, lower_height, upper_height,
                               lower_eps_r, gap_eps_r, upper_eps_r, thickness,
                               offset=0.0, lower_tan_delta=0.0, gap_tan_delta=0.0,
                               upper_tan_delta=0.0, box_width=None):
    """Broadside rectangular pair with three explicit dielectric layers.

    lower_height/upper_height are metal-to-outer-plane clearances, excluding
    copper. gap is the inner metal-face separation. Both traces have the same
    positive width/thickness. The layer interfaces meet the inner metal faces;
    the lower/upper layers include the corresponding copper thickness. The
    lower positive trace is centred at -offset/2, the upper negative at +offset/2.
    No symmetry or independent differential/common mode is assumed.
    """
    w = _positive('width', width)
    g = _positive('gap', gap)
    lower = _positive('lower_height', lower_height)
    upper = _positive('upper_height', upper_height)
    t = _positive('thickness', thickness)
    if isinstance(offset, bool) or not isinstance(offset, Real) or not math.isfinite(offset):
        raise ValueError('offset must be a finite real number')
    offset = float(offset)
    total = lower+upper+g+2*t
    box = max(12*total, 4*(w+abs(offset))) if box_width is None else _positive('box_width', box_width)
    layers = [Layer('lower', lower+t, _positive('lower_eps_r', lower_eps_r),
                    _positive('lower_tan_delta', lower_tan_delta, zero=True)),
              Layer('gap', g, _positive('gap_eps_r', gap_eps_r),
                    _positive('gap_tan_delta', gap_tan_delta, zero=True)),
              Layer('upper', upper+t, _positive('upper_eps_r', upper_eps_r),
                    _positive('upper_tan_delta', upper_tan_delta, zero=True))]
    return CrossSection(layers,
        [Trace('positive', -offset/2, w, lower, t),
         Trace('negative', offset/2, w, lower+t+g, t)], box, top='ground')


def asymmetric_layered_broadside_stripline(*, lower_width, upper_width, gap,
                                         lower_height, upper_height, lower_eps_r,
                                         gap_eps_r, upper_eps_r, lower_thickness,
                                         upper_thickness, offset=0.0,
                                         lower_tan_delta=0.0, gap_tan_delta=0.0,
                                         upper_tan_delta=0.0, box_width=None):
    """Unequal rectangular broadside conductors in three explicit dielectrics.

    Widths and positive copper thicknesses are independent. lower_height and
    upper_height exclude copper and measure metal-to-ground-plane clearances;
    gap separates the facing metal surfaces. Layer interfaces meet those
    inner metal faces. The lower positive and upper negative conductors are
    centred at -offset/2 and +offset/2. offset is signed, not a horizontal gap.
    Both planes are grounded; side walls are open and need domain convergence.
    No exchange symmetry, taper or independent even/odd modes are inferred.
    """
    lw = _positive('lower_width', lower_width)
    uw = _positive('upper_width', upper_width)
    g = _positive('gap', gap)
    lower = _positive('lower_height', lower_height)
    upper = _positive('upper_height', upper_height)
    lt = _positive('lower_thickness', lower_thickness)
    ut = _positive('upper_thickness', upper_thickness)
    if isinstance(offset, bool) or not isinstance(offset, Real) or not math.isfinite(offset):
        raise ValueError('offset must be a finite real number')
    offset = float(offset)
    total = lower+upper+g+(lt+ut)
    box = (max(12*total, 4*(max(lw, uw)+abs(offset))) if box_width is None
           else _positive('box_width', box_width))
    layers = [Layer('lower', lower+lt, _positive('lower_eps_r', lower_eps_r),
                    _positive('lower_tan_delta', lower_tan_delta, zero=True)),
              Layer('gap', g, _positive('gap_eps_r', gap_eps_r),
                    _positive('gap_tan_delta', gap_tan_delta, zero=True)),
              Layer('upper', upper+ut, _positive('upper_eps_r', upper_eps_r),
                    _positive('upper_tan_delta', upper_tan_delta, zero=True))]
    return CrossSection(layers,
        [Trace('positive', -offset/2, lw, lower, lt),
         Trace('negative', offset/2, uw, lower+lt+g, ut)], box, top='ground')


def tapered_layered_broadside_stripline(*, lower_width, upper_width,
                                      lower_top_width, upper_top_width, gap,
                                      lower_height, upper_height, lower_eps_r,
                                      gap_eps_r, upper_eps_r, lower_thickness,
                                      upper_thickness, offset=0.0,
                                      lower_tan_delta=0.0, gap_tan_delta=0.0,
                                      upper_tan_delta=0.0, box_width=None):
    """Two trapezoidal broadside conductors in three explicit dielectrics.

    Each width is measured at its conductor's bottom (-y) face; top_width
    is measured at its top (+y) face, including for the upper conductor.
    Both narrowing and widening trapezoids are supported. Clearances, gap,
    signal order and material interfaces follow the rectangular factory.
    """
    low_top = _positive('lower_top_width', lower_top_width)
    high_top = _positive('upper_top_width', upper_top_width)
    base = asymmetric_layered_broadside_stripline(
        lower_width=lower_width, upper_width=upper_width, gap=gap,
        lower_height=lower_height, upper_height=upper_height,
        lower_eps_r=lower_eps_r, gap_eps_r=gap_eps_r, upper_eps_r=upper_eps_r,
        lower_thickness=lower_thickness, upper_thickness=upper_thickness,
        offset=offset, lower_tan_delta=lower_tan_delta,
        gap_tan_delta=gap_tan_delta, upper_tan_delta=upper_tan_delta,
        box_width=box_width)
    width = (max(base.width, 4*(max(low_top, high_top)+abs(float(offset))))
             if box_width is None else base.width)
    traces = [replace(t, top_width=None if top == t.width else top)
              for t, top in zip(base.traces, (low_top, high_top))]
    return CrossSection(base.layers, traces, width, top='ground')


def split_gap_broadside_stripline(*, lower_width, upper_width,
                                 lower_top_width, upper_top_width, gap,
                                 gap_lower_height, lower_height, upper_height,
                                 lower_eps_r, gap_lower_eps_r, gap_upper_eps_r,
                                 upper_eps_r, lower_thickness, upper_thickness,
                                 offset=0.0, lower_tan_delta=0.0,
                                 gap_lower_tan_delta=0.0, gap_upper_tan_delta=0.0,
                                 upper_tan_delta=0.0, box_width=None):
    """Trapezoidal broadside pair with two explicit materials in the gap.

    gap_lower_height locates the horizontal interface above the lower copper's
    inner (+y) face and must be strictly between zero and gap. The remaining
    gap belongs to gap_upper. Outer clearances exclude copper; bottom/top
    widths refer to geometric -y/+y faces for both conductors. Both planes
    are grounded, sides open. No exchange symmetry or even/odd modes are
    assumed. The four dielectric regions retain their identities even when
    adjacent material values match.
    """
    split = _positive('gap_lower_height', gap_lower_height)
    g = _positive('gap', gap)
    if split >= g:
        raise ValueError('gap_lower_height must be strictly less than gap')
    base = tapered_layered_broadside_stripline(
        lower_width=lower_width, upper_width=upper_width,
        lower_top_width=lower_top_width, upper_top_width=upper_top_width,
        gap=g, lower_height=lower_height, upper_height=upper_height,
        lower_eps_r=lower_eps_r, gap_eps_r=gap_lower_eps_r,
        upper_eps_r=upper_eps_r, lower_thickness=lower_thickness,
        upper_thickness=upper_thickness, offset=offset,
        lower_tan_delta=lower_tan_delta, gap_tan_delta=gap_lower_tan_delta,
        upper_tan_delta=upper_tan_delta, box_width=box_width)
    layers = [base.layers[0],
              Layer('gap_lower', split, base.layers[1].eps_r, base.layers[1].tan_delta),
              Layer('gap_upper', g-split, _positive('gap_upper_eps_r', gap_upper_eps_r),
                    _positive('gap_upper_tan_delta', gap_upper_tan_delta, zero=True)),
              base.layers[2]]
    return CrossSection(layers, base.traces, base.width, top='ground')


def layered_stripline(*, width, lower_height, upper_height, lower_eps_r, upper_eps_r,
                      thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0,
                      box_width=None, top_width=None):
    """Trace at a two-dielectric interface between two grounded planes.

    lower_height is the bottom-plane to interface/trace-bottom distance.
    upper_height is the interface to top-plane distance, INCLUDING copper.
    Copper extends into the upper dielectric; its top clearance is
    upper_height - thickness. Each dielectric has its own permittivity/loss.
    """
    w = _positive('width', width)
    low = _positive('lower_height', lower_height)
    high = _positive('upper_height', upper_height)
    t = _positive('thickness', thickness, zero=True)
    if t >= high:
        raise ValueError('thickness must be below upper_height to clear the top ground')
    box = max(12*(low+high), 4*w) if box_width is None else _positive('box_width', box_width)
    layers = [Layer('lower', low, _positive('lower_eps_r', lower_eps_r),
                    _positive('lower_tan_delta', lower_tan_delta, zero=True)),
              Layer('upper', high, _positive('upper_eps_r', upper_eps_r),
                    _positive('upper_tan_delta', upper_tan_delta, zero=True))]
    return CrossSection(layers, [Trace('signal', 0.0, w, low, t, top_width=top_width)],
                        box, top='ground')


def coupled_layered_stripline(*, width, gap, lower_height, upper_height, lower_eps_r,
                              upper_eps_r, thickness=0.0, lower_tan_delta=0.0,
                              upper_tan_delta=0.0, box_width=None, top_width=None):
    """Equal-width edge-coupled pair at the layered_stripline dielectric interface.

    gap is between signal bottom edges. Both traces extend into the upper
    dielectric. There is no averaging of permittivities or layer thicknesses.
    """
    gap = _positive('gap', gap)
    base = layered_stripline(width=width, lower_height=lower_height, upper_height=upper_height,
        lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, thickness=thickness,
        lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta,
        box_width=box_width, top_width=top_width)
    trace = base.traces[0]
    offset = (trace.width+gap)/2
    box = max(base.width, 4*(2*trace.width+gap)) if box_width is None else base.width
    return CrossSection(base.layers,
        [Trace('positive', -offset, trace.width, trace.y, trace.thickness, top_width=top_width),
         Trace('negative', offset, trace.width, trace.y, trace.thickness, top_width=top_width)],
        box, top='ground')


def asymmetric_coupled_layered_stripline(*, left_width, right_width, gap,
                                        lower_height, upper_height, lower_eps_r, upper_eps_r,
                                        left_thickness=0.0, right_thickness=0.0,
                                        lower_tan_delta=0.0, upper_tan_delta=0.0,
                                        box_width=None, left_top_width=None, right_top_width=None):
    """Unequal pair with both bottom faces at a two-dielectric interface.

    Copper extends into the upper layer; upper_height includes copper and each
    thickness must be smaller than it. Positive is left, negative right. The
    full bottom-width span is centred horizontally and gap is between those
    horizontal extents. Materials are not averaged; exchange symmetry and
    independent even/odd modes are not assumed. Both outer planes are grounded.
    """
    left = _positive('left_width', left_width)
    right = _positive('right_width', right_width)
    gap = _positive('gap', gap)
    lt = _positive('left_thickness', left_thickness, zero=True)
    rt = _positive('right_thickness', right_thickness, zero=True)
    base = layered_stripline(width=max(left, right), lower_height=lower_height,
        upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r,
        thickness=max(lt, rt), lower_tan_delta=lower_tan_delta,
        upper_tan_delta=upper_tan_delta, box_width=box_width)
    y = base.traces[0].y
    box = max(base.width, 4*(left+gap+right)) if box_width is None else base.width
    return CrossSection(base.layers,
        [Trace('positive', -(gap+right)/2, left, y, lt, top_width=left_top_width),
         Trace('negative', (gap+left)/2, right, y, rt, top_width=right_top_width)], box, top='ground')


def layered_coplanar_stripline(*, width, gap, ground_width, lower_height, upper_height,
                              lower_eps_r, upper_eps_r, thickness=0.0,
                              lower_tan_delta=0.0, upper_tan_delta=0.0,
                              box_width=None, top_width=None):
    """Single buried coplanar signal at a two-dielectric interface.

    lower_height ends at the metal bottom face; upper_height includes copper.
    gap is the signal-to-ground bottom-edge clearance. Finite rectangular side
    grounds share the signal height/thickness and the plane reference potential.
    Signal top_width may taper. Physical ground width and open-side box width
    are independent dimensions; the two dielectric coefficients are not averaged.
    """
    gap = _positive('gap', gap); gw = _positive('ground_width', ground_width)
    base = layered_stripline(width=width, lower_height=lower_height, upper_height=upper_height,
        lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, thickness=thickness,
        lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta,
        box_width=box_width, top_width=top_width)
    trace = base.traces[0]; offset = (trace.width+gw)/2+gap
    box = max(base.width, 2*(offset+gw/2)+4*base.height) if box_width is None else base.width
    return CrossSection(base.layers,
        [trace, Trace('ground_left', -offset, gw, trace.y, trace.thickness, ground=True),
         Trace('ground_right', offset, gw, trace.y, trace.thickness, ground=True)], box, top='ground')


def coupled_layered_coplanar_stripline(*, width, gap, ground_gap, ground_width,
                                      lower_height, upper_height, lower_eps_r, upper_eps_r,
                                      thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0,
                                      box_width=None, top_width=None):
    """Equal buried coplanar pair at a two-dielectric interface.

    gap separates signal bottom edges; ground_gap is each outer signal-to-ground
    bottom-edge clearance. No central ground is inserted. Copper extends from
    lower_height into the upper dielectric; upper_height includes that copper.
    All traces share height/thickness; side grounds are rectangular, signal
    top_width may taper, and both planes and side grounds share one PEC potential.
    """
    gg = _positive('ground_gap', ground_gap); gw = _positive('ground_width', ground_width)
    base = coupled_layered_stripline(width=width, gap=gap, lower_height=lower_height,
        upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r,
        thickness=thickness, lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta,
        box_width=box_width, top_width=top_width)
    left, right = base.traces; offset = right.x+right.width/2+gg+gw/2
    box = max(base.width, 2*(offset+gw/2)+4*base.height) if box_width is None else base.width
    return CrossSection(base.layers,
        [left, right, Trace('ground_left', -offset, gw, left.y, left.thickness, ground=True),
         Trace('ground_right', offset, gw, left.y, left.thickness, ground=True)], box, top='ground')


def asymmetric_coupled_layered_coplanar_stripline(*, left_width, right_width, gap,
                                         ground_gap, ground_width, lower_height, upper_height,
                                         lower_eps_r, upper_eps_r, left_thickness=0.0,
                                         right_thickness=0.0, ground_thickness=0.0,
                                         lower_tan_delta=0.0, upper_tan_delta=0.0, box_width=None,
                                         left_top_width=None, right_top_width=None):
    """Unequal buried coplanar pair at a two-dielectric interface.

    All four bottom faces lie at lower_height; copper extends into the upper
    dielectric and upper_height includes copper. Each thickness must be smaller
    than upper_height. Signal widths/thicknesses/tapers are independent; finite
    rectangular grounds have explicit thickness (default zero). gap and
    ground_gap are bottom-edge clearances, with no central ground. The complete
    signal bottom span is centred, positive left and negative right. Both outer
    planes are grounded and lateral sides are insulated. Materials are kept
    separate; no exchange symmetry or general effective-permittivity average
    is assumed. Ground width is physical; box width controls the outer domain.
    """
    left = _positive('left_width', left_width)
    right = _positive('right_width', right_width)
    gap = _positive('gap', gap)
    gg = _positive('ground_gap', ground_gap)
    gw = _positive('ground_width', ground_width)
    lt = _positive('left_thickness', left_thickness, zero=True)
    rt = _positive('right_thickness', right_thickness, zero=True)
    gt = _positive('ground_thickness', ground_thickness, zero=True)
    base = layered_stripline(width=max(left, right), lower_height=lower_height,
        upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r,
        thickness=max(lt, rt, gt), lower_tan_delta=lower_tan_delta,
        upper_tan_delta=upper_tan_delta, box_width=box_width)
    y = base.traces[0].y
    x_left, x_right = -(gap+right)/2, (gap+left)/2
    offset = x_right+right/2+gg+gw/2
    box = (max(base.width, 4*(left+right+gap), 2*(offset+gw/2)+4*base.height)
           if box_width is None else base.width)
    return CrossSection(base.layers,
        [Trace('positive', x_left, left, y, lt, top_width=left_top_width),
         Trace('negative', x_right, right, y, rt, top_width=right_top_width),
         Trace('ground_left', -offset, gw, y, gt, ground=True),
         Trace('ground_right', offset, gw, y, gt, ground=True)], box, top='ground')


def dual_stripline(*, width, lower_height, middle_height, upper_height,
                   lower_eps_r, middle_eps_r, upper_eps_r, thickness=0.0,
                   lower_tan_delta=0.0, middle_tan_delta=0.0, upper_tan_delta=0.0,
                   box_width=None, top_width=None):
    """One trace in a three-dielectric stack between two grounded planes.

    This is one signal layer of a dual stripline (plane / core / signal /
    prepreg / signal / core / plane) with the other signal layer's traces
    left out. lower_height is the bottom-plane to trace-bottom distance
    (lower core). middle_height runs from the trace bottom to the
    middle/upper interface and INCLUDES copper (prepreg); thickness must be
    smaller than it. upper_height is the interface to top-plane distance
    (upper core). Materials are independent and not averaged. Sides are
    insulated; the default box is max(12 b, 4 w) for plane spacing b under
    both box rules, as for the other stripline families.
    """
    w = _positive('width', width)
    low = _positive('lower_height', lower_height)
    mid = _positive('middle_height', middle_height)
    high = _positive('upper_height', upper_height)
    t = _positive('thickness', thickness, zero=True)
    if t >= mid:
        raise ValueError('thickness must be below middle_height to clear the upper interface')
    box = max(12*(low+mid+high), 4*w) if box_width is None else _positive('box_width', box_width)
    layers = [Layer('lower', low, _positive('lower_eps_r', lower_eps_r),
                    _positive('lower_tan_delta', lower_tan_delta, zero=True)),
              Layer('middle', mid, _positive('middle_eps_r', middle_eps_r),
                    _positive('middle_tan_delta', middle_tan_delta, zero=True)),
              Layer('upper', high, _positive('upper_eps_r', upper_eps_r),
                    _positive('upper_tan_delta', upper_tan_delta, zero=True))]
    return CrossSection(layers, [Trace('signal', 0.0, w, low, t, top_width=top_width)],
                        box, top='ground')


def coupled_dual_stripline(*, width, gap, lower_height, middle_height, upper_height,
                           lower_eps_r, middle_eps_r, upper_eps_r, thickness=0.0,
                           lower_tan_delta=0.0, middle_tan_delta=0.0, upper_tan_delta=0.0,
                           box_width=None, top_width=None):
    """Equal-width edge-coupled pair on the dual_stripline trace layer.

    gap is between signal bottom edges; positive is left, negative right.
    Both traces start at lower_height and extend into the middle dielectric.
    The default box is the single-trace box widened to 4 (2 w + gap).
    """
    gap = _positive('gap', gap)
    base = dual_stripline(width=width, lower_height=lower_height,
        middle_height=middle_height, upper_height=upper_height,
        lower_eps_r=lower_eps_r, middle_eps_r=middle_eps_r, upper_eps_r=upper_eps_r,
        thickness=thickness, lower_tan_delta=lower_tan_delta,
        middle_tan_delta=middle_tan_delta, upper_tan_delta=upper_tan_delta,
        box_width=box_width, top_width=top_width)
    trace = base.traces[0]
    offset = (trace.width+gap)/2
    box = max(base.width, 4*(2*trace.width+gap)) if box_width is None else base.width
    return CrossSection(base.layers,
        [Trace('positive', -offset, trace.width, trace.y, trace.thickness, top_width=top_width),
         Trace('negative', offset, trace.width, trace.y, trace.thickness, top_width=top_width)],
        box, top='ground')


def cutout_reference_microstrip(*, width, cutout_width, plane_width, lower_height,
                                upper_height, lower_eps_r, upper_eps_r, thickness=0.0,
                                plane_thickness=0.0, lower_tan_delta=0.0,
                                upper_tan_delta=0.0, air_height=None, box_width=None,
                                top_width=None):
    """Surface trace over a cut-out inner plane, referenced to the plane below.

    The bottom boundary is the deeper reference plane (for example L3). The
    inner plane (L2) lies at lower_height with a centred cutout of
    cutout_width; its remaining copper is two finite grounded strips,
    plane_left and plane_right, each plane_width wide and plane_thickness
    thick. upper_height runs from the inner plane's bottom face to the trace
    bottom and INCLUDES the plane copper, so plane_thickness must be below
    it. A very wide cutout approaches layered_microstrip; plane_width and the
    open box need separate truncation checks. The default box is the
    layered_microstrip box widened to cover cutout_width + 2 plane_width + 4 h.
    """
    cw = _positive('cutout_width', cutout_width)
    pw = _positive('plane_width', plane_width)
    pt = _positive('plane_thickness', plane_thickness, zero=True)
    base = _layered_surface(microstrip, width=width, lower_height=lower_height,
        upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r,
        thickness=thickness, lower_tan_delta=lower_tan_delta,
        upper_tan_delta=upper_tan_delta, air_height=air_height,
        box_width=box_width, top_width=top_width)
    low, high = base.layers[0].thickness, base.layers[1].thickness
    if pt >= high:
        raise ValueError('plane_thickness must be below upper_height to clear the trace')
    box = base.width if box_width is not None else max(base.width, _k()*(cw+2*pw+4*(low+high)))
    offset = (cw+pw)/2
    # A strip edge cannot always equal a trace edge exactly (centre and width
    # are stored), and the mesher refuses edges closer than its merge distance.
    # Both strip edges count: the inner edge at cutout_width/2 and the outer edge
    # at cutout_width/2 + plane_width (for example width 0.3, cutout 0.1 and plane
    # 0.1 mm put the outer edge under the trace edge, about 1e-20 m apart).
    tol = 1e-9*math.hypot(box, base.height)
    signal = base.traces[0]
    edges = {signal.width/2, (signal.top_width or signal.width)/2}
    for name, strip_edge, change in (('inner', offset-pw/2, 'cutout_width'),
                                     ('outer', offset+pw/2, 'cutout_width or plane_width')):
        if any(0 < abs(strip_edge-edge) <= 2*tol for edge in edges):
            raise ValueError(
                f'the {name} edge of the inner-plane strips ({strip_edge:.6g} m from the centre) '
                f'lies within {2*tol:.3g} m (2e-9 of the box diagonal) of a trace face half-width '
                f'({min(edges, key=lambda e: abs(strip_edge-e)):.6g} m), so the mesher cannot '
                f'separate them; change {change} by more than {2*tol:.3g} m')
    return CrossSection(base.layers,
        [*base.traces, Trace('plane_left', -offset, pw, low, pt, ground=True),
         Trace('plane_right', offset, pw, low, pt, ground=True)], box)


def one_sided_grounded_coplanar(*, width, gap, ground_width, substrate_height, eps_r,
                                thickness=0.0, tan_delta=0.0, air_height=None,
                                box_width=None, top_width=None):
    """Surface signal with one finite coplanar ground on its right, over a ground plane.

    As at a board edge or beside a one-sided ground pour: gap is the
    bottom-edge clearance to the single rectangular ground, ground_right,
    which shares the signal thickness; only the signal can taper. The signal
    stays centred at x=0 and the default box is the grounded_coplanar box, so
    the two sections share their outer domain. For a ground on the left,
    mirror the result. Ground width and the open box need separate checks.
    """
    base = grounded_coplanar(width=width, gap=gap, ground_width=ground_width,
        substrate_height=substrate_height, eps_r=eps_r, thickness=thickness,
        tan_delta=tan_delta, air_height=air_height, box_width=box_width, top_width=top_width)
    signal, _, right = base.traces
    return CrossSection(base.layers, [signal, right], base.width)


def with_surface_mask(section, *, thickness, eps_r, tan_delta=0.0, gap_fill_height=0.0):
    """Add a polygonal mask to coplanar finite rectangular/tapered surface traces.

    Offset top and side faces by thickness, with straight mitred corners (mitre
    limit 5). Clip only below the common bottom face. Optional gap_fill_height
    fills the whole box width from that face upwards. No curvature, meniscus or
    manufacturing prediction is implied. Regions are named mask, or mask_1,...
    ordered left to right when disconnected. Ground traces are coated too.
    Existing local regions are preserved and must not overlap the new mask.
    """
    from shapely.geometry import box
    from shapely.ops import unary_union
    from .polygons import DielectricRegion, trace_shape, _pieces
    if not isinstance(section, CrossSection):
        raise TypeError('section must be a CrossSection')
    t = _positive('thickness', thickness)
    fill = _positive('gap_fill_height', gap_fill_height, zero=True)
    if any(not isinstance(trace, Trace) or trace.thickness <= 0 for trace in section.traces):
        raise ValueError('surface mask requires finite rectangular or tapered traces')
    y = section.traces[0].y
    if any(trace.y != y for trace in section.traces):
        raise ValueError('surface mask traces must share one bottom face height')
    if y not in section.interfaces():
        raise ValueError('surface mask requires a layer interface at the trace bottom')
    half = section.width/2
    coatings = [trace_shape(trace).buffer(t, join_style='mitre', mitre_limit=5)
                for trace in section.traces]
    if fill > 0:
        coatings.append(box(-half, y, half, y+fill))
    shape = unary_union(coatings)
    # Retain the entire lateral/top extent so the section validator rejects
    # out-of-box coatings instead of silently cutting their physical thickness.
    xmin, _, xmax, ymax = shape.bounds
    shape = shape.intersection(box(xmin, y, xmax, ymax))
    parts = sorted(_pieces(shape), key=lambda p:p.bounds)
    if any(part.interiors for part in parts):
        raise ValueError('mask topology contains holes; supply explicit simple regions')
    regions = [DielectricRegion('mask' if len(parts)==1 else f'mask_{i+1}',
                                list(part.exterior.coords)[:-1], eps_r, tan_delta)
               for i,part in enumerate(parts)]
    return CrossSection(section.layers, section.traces, section.width,
                        bottom=section.bottom, top=section.top, sides=section.sides,
                        dielectric_regions=(*section.dielectric_regions, *regions))



def _unbacked_layered_surface(base, lower_air_height):
    # _unbacked_coplanar's legacy default uses its first substrate layer.
    # This family has two substrate layers; preserve their total thickness.
    lower = (_note('lower_air_height', _k()*(10*sum(layer.thickness for layer in base.layers[:2])))
             if lower_air_height is None else lower_air_height)
    return _unbacked_coplanar(base, lower)


def layered_unbacked_coplanar(*, width, gap, ground_width, lower_height, upper_height,
                             lower_eps_r, upper_eps_r, thickness=0.0,
                             lower_tan_delta=0.0, upper_tan_delta=0.0,
                             air_height=None, lower_air_height=None,
                             box_width=None, top_width=None):
    """Finite coplanar grounds and one signal above two unbacked substrates.

    Both heights exclude copper. All outer boundaries are open; finite grounds
    alone define the reference. Lower air defaults to ten total substrate
    heights and translates the whole substrate/copper stack. Top air includes
    copper. gap measures signal-to-ground bottom-edge separation.
    """
    base = layered_grounded_coplanar(width=width, gap=gap, ground_width=ground_width,
        lower_height=lower_height, upper_height=upper_height,
        lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, thickness=thickness,
        lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta,
        air_height=air_height, box_width=box_width, top_width=top_width)
    return _unbacked_layered_surface(base, lower_air_height)


def coupled_layered_unbacked_coplanar(*, width, gap, ground_gap, ground_width,
                                     lower_height, upper_height, lower_eps_r, upper_eps_r,
                                     thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0,
                                     air_height=None, lower_air_height=None,
                                     box_width=None, top_width=None):
    """Equal pair and finite side grounds over two unbacked substrate layers.

    gap separates signals; ground_gap separates outside signal and ground
    bottom edges. All copper shares thickness and starts above both substrates.
    Only finite grounds set the reference; upper/lower air need separate checks.
    """
    base = coupled_layered_grounded_coplanar(width=width, gap=gap,
        ground_gap=ground_gap, ground_width=ground_width,
        lower_height=lower_height, upper_height=upper_height,
        lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, thickness=thickness,
        lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta,
        air_height=air_height, box_width=box_width, top_width=top_width)
    return _unbacked_layered_surface(base, lower_air_height)


def asymmetric_coupled_layered_unbacked_coplanar(*, left_width, right_width, gap,
        ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r,
        left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0,
        lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None,
        lower_air_height=None, box_width=None, left_top_width=None, right_top_width=None):
    """Unequal signals and independently thick grounds over two unbacked layers.

    Positive is left and negative right; the total bottom signal span is centred.
    Lower air translates both substrates and all copper. Both substrate heights
    exclude copper; all outer boundaries are open. The finite side grounds share
    a reference potential. No independent symmetric modes are assumed.
    """
    base = asymmetric_coupled_layered_grounded_coplanar(left_width=left_width,
        right_width=right_width, gap=gap, ground_gap=ground_gap, ground_width=ground_width,
        lower_height=lower_height, upper_height=upper_height,
        lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r,
        left_thickness=left_thickness, right_thickness=right_thickness,
        ground_thickness=ground_thickness, lower_tan_delta=lower_tan_delta,
        upper_tan_delta=upper_tan_delta, air_height=air_height, box_width=box_width,
        left_top_width=left_top_width, right_top_width=right_top_width)
    return _unbacked_layered_surface(base, lower_air_height)


def _layered_coated_surface(factory, *, lower_height, upper_height,
                            lower_eps_r, upper_eps_r, lower_tan_delta,
                            upper_tan_delta, **geometry):
    lower = Layer('lower', _positive('lower_height', lower_height),
                  _positive('lower_eps_r', lower_eps_r),
                  _positive('lower_tan_delta', lower_tan_delta, zero=True))
    upper = Layer('upper', _positive('upper_height', upper_height),
                  _positive('upper_eps_r', upper_eps_r),
                  _positive('upper_tan_delta', upper_tan_delta, zero=True))
    base = factory(substrate_height=lower.thickness+upper.thickness,
                   eps_r=upper.eps_r, tan_delta=upper.tan_delta, **geometry)
    # Retain both the planar coating and its air. The uncoated layered helper
    # only retains the last layer and must not be used for a coated scaffold.
    return CrossSection([lower, upper, *base.layers[1:]], base.traces, base.width,
                        bottom=base.bottom, top=base.top, sides=base.sides)


def layered_coated_microstrip(*, width, lower_height, upper_height,
        lower_eps_r, upper_eps_r, coating_height, coating_eps_r,
        thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0,
        coating_tan_delta=0.0, air_height=None, box_width=None, top_width=None):
    """Surface signal above two substrates, embedded in a full-width flat film.

    Substrate heights exclude copper. Coating height includes copper and must
    exceed its thickness; air height starts above the coating. The lower plane
    is ground and all other exterior boundaries are open. This is not a
    normal-thickness/conformal coating model.
    """
    return _layered_coated_surface(coated_microstrip, width=width,
        lower_height=lower_height, upper_height=upper_height,
        lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r,
        coating_height=coating_height, coating_eps_r=coating_eps_r,
        thickness=thickness, lower_tan_delta=lower_tan_delta,
        upper_tan_delta=upper_tan_delta, coating_tan_delta=coating_tan_delta,
        air_height=air_height, box_width=box_width, top_width=top_width)


def coupled_layered_coated_microstrip(*, width, gap, lower_height, upper_height,
        lower_eps_r, upper_eps_r, coating_height, coating_eps_r,
        thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0,
        coating_tan_delta=0.0, air_height=None, box_width=None, top_width=None):
    """Equal surface pair above two substrates inside a planar full-width film.

    Positive is left and negative is right. Gap separates bottom copper edges;
    both traces start at the sum of substrate heights. Air starts above the
    coating, whose height includes both conductors. Only the lower plane is ground.
    """
    return _layered_coated_surface(coupled_coated_microstrip, width=width, gap=gap,
        lower_height=lower_height, upper_height=upper_height,
        lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r,
        coating_height=coating_height, coating_eps_r=coating_eps_r,
        thickness=thickness, lower_tan_delta=lower_tan_delta,
        upper_tan_delta=upper_tan_delta, coating_tan_delta=coating_tan_delta,
        air_height=air_height, box_width=box_width, top_width=top_width)


def asymmetric_coupled_layered_coated_microstrip(*, left_width, right_width,
        gap, lower_height, upper_height, lower_eps_r, upper_eps_r,
        coating_height, coating_eps_r, left_thickness=0.0, right_thickness=0.0,
        lower_tan_delta=0.0, upper_tan_delta=0.0, coating_tan_delta=0.0,
        air_height=None, box_width=None, left_top_width=None, right_top_width=None):
    """Independent signal widths, thicknesses and tapers in a two-substrate film.

    Positive is left and negative is right; the complete bottom span is centered.
    Coating height starts at the substrate surface and exceeds both copper
    thicknesses. Air starts above the film. The lower plane alone is ground;
    exchange symmetry and independent even/odd modes are not assumed.
    """
    return _layered_coated_surface(asymmetric_coupled_coated_microstrip,
        left_width=left_width, right_width=right_width, gap=gap,
        lower_height=lower_height, upper_height=upper_height,
        lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r,
        coating_height=coating_height, coating_eps_r=coating_eps_r,
        left_thickness=left_thickness, right_thickness=right_thickness,
        lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta,
        coating_tan_delta=coating_tan_delta, air_height=air_height,
        box_width=box_width, left_top_width=left_top_width,
        right_top_width=right_top_width)


def layered_coated_grounded_coplanar(*, coating_height, coating_eps_r, coating_tan_delta=0.0, width, gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, top_width=None):
    """Finite side grounds and surface signals above two substrates in a planar film.

Substrate heights exclude copper. Full-width coating height starts at their
surface, includes every conductor and must exceed all copper thicknesses.
Air height starts above the film. Signal gap uses bottom edges; ground_gap
(for pairs) separates the outside signals from finite rectangular grounds.
The bottom plane is ground; top and side boundaries are open."""
    return _layered_coated_surface(coated_grounded_coplanar, width=width, gap=gap, ground_width=ground_width, lower_height=lower_height, upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, thickness=thickness, lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta, air_height=air_height, box_width=box_width, top_width=top_width, coating_height=coating_height, coating_eps_r=coating_eps_r, coating_tan_delta=coating_tan_delta)


def coupled_layered_coated_grounded_coplanar(*, coating_height, coating_eps_r, coating_tan_delta=0.0, width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, top_width=None):
    """Finite side grounds and surface signals above two substrates in a planar film.

Substrate heights exclude copper. Full-width coating height starts at their
surface, includes every conductor and must exceed all copper thicknesses.
Air height starts above the film. Signal gap uses bottom edges; ground_gap
(for pairs) separates the outside signals from finite rectangular grounds.
The bottom plane is ground; top and side boundaries are open."""
    return _layered_coated_surface(coupled_coated_grounded_coplanar, width=width, gap=gap, ground_gap=ground_gap, ground_width=ground_width, lower_height=lower_height, upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, thickness=thickness, lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta, air_height=air_height, box_width=box_width, top_width=top_width, coating_height=coating_height, coating_eps_r=coating_eps_r, coating_tan_delta=coating_tan_delta)


def asymmetric_coupled_layered_coated_grounded_coplanar(*, coating_height, coating_eps_r, coating_tan_delta=0.0, left_width, right_width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, left_top_width=None, right_top_width=None):
    """Finite side grounds and surface signals above two substrates in a planar film.

Substrate heights exclude copper. Full-width coating height starts at their
surface, includes every conductor and must exceed all copper thicknesses.
Air height starts above the film. Signal gap uses bottom edges; ground_gap
(for pairs) separates the outside signals from finite rectangular grounds.
The bottom plane is ground; top and side boundaries are open.
Signal widths, thicknesses and centered tapers are independent. Positive
is left and negative is right; no independent even/odd modes are assumed."""
    return _layered_coated_surface(asymmetric_coupled_coated_grounded_coplanar, left_width=left_width, right_width=right_width, gap=gap, ground_gap=ground_gap, ground_width=ground_width, lower_height=lower_height, upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, left_thickness=left_thickness, right_thickness=right_thickness, ground_thickness=ground_thickness, lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta, air_height=air_height, box_width=box_width, left_top_width=left_top_width, right_top_width=right_top_width, coating_height=coating_height, coating_eps_r=coating_eps_r, coating_tan_delta=coating_tan_delta)


def layered_coated_unbacked_coplanar(*, coating_height, coating_eps_r, coating_tan_delta=0.0, width, gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, top_width=None):
    """Finite side grounds and surface signals above two substrates in a planar film.

Substrate heights exclude copper. Full-width coating height starts at their
surface, includes every conductor and must exceed all copper thicknesses.
Air height starts above the film. Signal gap uses bottom edges; ground_gap
(for pairs) separates the outside signals from finite rectangular grounds.
All outer boundaries are open; only finite side grounds set the reference.
Lower air translates both substrates, coating and all copper; its default
is ten times the sum of the two substrate heights."""
    base = layered_coated_grounded_coplanar(width=width, gap=gap, ground_width=ground_width, lower_height=lower_height, upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, thickness=thickness, lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta, air_height=air_height, box_width=box_width, top_width=top_width, coating_height=coating_height, coating_eps_r=coating_eps_r, coating_tan_delta=coating_tan_delta)
    return _unbacked_layered_surface(base, lower_air_height)


def coupled_layered_coated_unbacked_coplanar(*, coating_height, coating_eps_r, coating_tan_delta=0.0, width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, top_width=None):
    """Finite side grounds and surface signals above two substrates in a planar film.

Substrate heights exclude copper. Full-width coating height starts at their
surface, includes every conductor and must exceed all copper thicknesses.
Air height starts above the film. Signal gap uses bottom edges; ground_gap
(for pairs) separates the outside signals from finite rectangular grounds.
All outer boundaries are open; only finite side grounds set the reference.
Lower air translates both substrates, coating and all copper; its default
is ten times the sum of the two substrate heights."""
    base = coupled_layered_coated_grounded_coplanar(width=width, gap=gap, ground_gap=ground_gap, ground_width=ground_width, lower_height=lower_height, upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, thickness=thickness, lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta, air_height=air_height, box_width=box_width, top_width=top_width, coating_height=coating_height, coating_eps_r=coating_eps_r, coating_tan_delta=coating_tan_delta)
    return _unbacked_layered_surface(base, lower_air_height)


def asymmetric_coupled_layered_coated_unbacked_coplanar(*, coating_height, coating_eps_r, coating_tan_delta=0.0, left_width, right_width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, left_top_width=None, right_top_width=None):
    """Finite side grounds and surface signals above two substrates in a planar film.

Substrate heights exclude copper. Full-width coating height starts at their
surface, includes every conductor and must exceed all copper thicknesses.
Air height starts above the film. Signal gap uses bottom edges; ground_gap
(for pairs) separates the outside signals from finite rectangular grounds.
All outer boundaries are open; only finite side grounds set the reference.
Lower air translates both substrates, coating and all copper; its default
is ten times the sum of the two substrate heights.
Signal widths, thicknesses and centered tapers are independent. Positive
is left and negative is right; no independent even/odd modes are assumed."""
    base = asymmetric_coupled_layered_coated_grounded_coplanar(left_width=left_width, right_width=right_width, gap=gap, ground_gap=ground_gap, ground_width=ground_width, lower_height=lower_height, upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, left_thickness=left_thickness, right_thickness=right_thickness, ground_thickness=ground_thickness, lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta, air_height=air_height, box_width=box_width, left_top_width=left_top_width, right_top_width=right_top_width, coating_height=coating_height, coating_eps_r=coating_eps_r, coating_tan_delta=coating_tan_delta)
    return _unbacked_layered_surface(base, lower_air_height)


def _layered_conformal_surface(factory, *, lower_height, upper_height, lower_eps_r, upper_eps_r, lower_tan_delta, upper_tan_delta, **geometry):
    lower = Layer('lower', _positive('lower_height', lower_height), _positive('lower_eps_r', lower_eps_r), _positive('lower_tan_delta', lower_tan_delta, zero=True))
    upper = Layer('upper', _positive('upper_height', upper_height), _positive('upper_eps_r', upper_eps_r), _positive('upper_tan_delta', upper_tan_delta, zero=True))
    base = factory(substrate_height=lower.thickness + upper.thickness, eps_r=upper.eps_r, tan_delta=upper.tan_delta, **geometry)
    return CrossSection([lower, upper, *base.layers[1:]], base.traces, base.width, bottom=base.bottom, top=base.top, sides=base.sides, dielectric_regions=base.dielectric_regions)


def layered_conformal_coated_microstrip(*, width, lower_height, upper_height, lower_eps_r, upper_eps_r, coating_thickness, coating_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, top_width=None):
    """Surface signal geometry with a normal-thickness film above two substrates.

Both substrate heights exclude copper. The polygon film is normal to the
substrate, trace tops and straight sides, with mitered corners. Air height
starts above the highest coated trace. Bottom ground and open top/sides
are explicit. Rectangular or narrowing-top copper is supported; no rounded
corner, meniscus, overhang or measured deposition model is inferred."""
    return _layered_conformal_surface(conformal_coated_microstrip, width=width, lower_height=lower_height, upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, coating_thickness=coating_thickness, coating_eps_r=coating_eps_r, thickness=thickness, lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta, coating_tan_delta=coating_tan_delta, air_height=air_height, box_width=box_width, top_width=top_width)


def coupled_layered_conformal_coated_microstrip(*, width, gap, lower_height, upper_height, lower_eps_r, upper_eps_r, coating_thickness, coating_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, top_width=None):
    """Surface signal geometry with a normal-thickness film above two substrates.

Both substrate heights exclude copper. The polygon film is normal to the
substrate, trace tops and straight sides, with mitered corners. Air height
starts above the highest coated trace. Bottom ground and open top/sides
are explicit. Rectangular or narrowing-top copper is supported; no rounded
corner, meniscus, overhang or measured deposition model is inferred."""
    return _layered_conformal_surface(coupled_conformal_coated_microstrip, width=width, gap=gap, lower_height=lower_height, upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, coating_thickness=coating_thickness, coating_eps_r=coating_eps_r, thickness=thickness, lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta, coating_tan_delta=coating_tan_delta, air_height=air_height, box_width=box_width, top_width=top_width)


def asymmetric_coupled_layered_conformal_coated_microstrip(*, left_width, right_width, gap, lower_height, upper_height, lower_eps_r, upper_eps_r, coating_thickness, coating_eps_r, left_thickness=0.0, right_thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, coating_tan_delta=0.0, air_height=None, box_width=None, left_top_width=None, right_top_width=None):
    """Surface signal geometry with a normal-thickness film above two substrates.

Both substrate heights exclude copper. The polygon film is normal to the
substrate, trace tops and straight sides, with mitered corners. Air height
starts above the highest coated trace. Bottom ground and open top/sides
are explicit. Rectangular or narrowing-top copper is supported; no rounded
corner, meniscus, overhang or measured deposition model is inferred."""
    return _layered_conformal_surface(asymmetric_coupled_conformal_coated_microstrip, left_width=left_width, right_width=right_width, gap=gap, lower_height=lower_height, upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, coating_thickness=coating_thickness, coating_eps_r=coating_eps_r, left_thickness=left_thickness, right_thickness=right_thickness, lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta, coating_tan_delta=coating_tan_delta, air_height=air_height, box_width=box_width, left_top_width=left_top_width, right_top_width=right_top_width)


def layered_conformal_coated_grounded_coplanar(*, coating_thickness, coating_eps_r, coating_tan_delta=0.0, width, gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, top_width=None):
    """Finite coplanar grounds and normal-thickness film above two substrates.

Substrate heights exclude copper. The polygon film follows the substrate,
copper tops and straight sides with normal offsets and mitered corners.
Air height starts above the highest coated conductor. Signal and ground
clearances use bottom edges; finite grounds share the reference potential.
Rectangles or narrowing-top trapezoids are supported; no implicit clipping,
rounded corners, meniscus or measured deposition model is inferred.
The backing plane is ground; top and sides are open."""
    return _layered_conformal_surface(conformal_coated_grounded_coplanar, width=width, gap=gap, ground_width=ground_width, lower_height=lower_height, upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, thickness=thickness, lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta, air_height=air_height, box_width=box_width, top_width=top_width, coating_thickness=coating_thickness, coating_eps_r=coating_eps_r, coating_tan_delta=coating_tan_delta)


def coupled_layered_conformal_coated_grounded_coplanar(*, coating_thickness, coating_eps_r, coating_tan_delta=0.0, width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, top_width=None):
    """Finite coplanar grounds and normal-thickness film above two substrates.

Substrate heights exclude copper. The polygon film follows the substrate,
copper tops and straight sides with normal offsets and mitered corners.
Air height starts above the highest coated conductor. Signal and ground
clearances use bottom edges; finite grounds share the reference potential.
Rectangles or narrowing-top trapezoids are supported; no implicit clipping,
rounded corners, meniscus or measured deposition model is inferred.
The backing plane is ground; top and sides are open."""
    return _layered_conformal_surface(coupled_conformal_coated_grounded_coplanar, width=width, gap=gap, ground_gap=ground_gap, ground_width=ground_width, lower_height=lower_height, upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, thickness=thickness, lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta, air_height=air_height, box_width=box_width, top_width=top_width, coating_thickness=coating_thickness, coating_eps_r=coating_eps_r, coating_tan_delta=coating_tan_delta)


def asymmetric_coupled_layered_conformal_coated_grounded_coplanar(*, coating_thickness, coating_eps_r, coating_tan_delta=0.0, left_width, right_width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, box_width=None, left_top_width=None, right_top_width=None):
    """Finite coplanar grounds and normal-thickness film above two substrates.

Substrate heights exclude copper. The polygon film follows the substrate,
copper tops and straight sides with normal offsets and mitered corners.
Air height starts above the highest coated conductor. Signal and ground
clearances use bottom edges; finite grounds share the reference potential.
Rectangles or narrowing-top trapezoids are supported; no implicit clipping,
rounded corners, meniscus or measured deposition model is inferred.
The backing plane is ground; top and sides are open.
Signal widths, thicknesses and tapers are independent; no symmetric modes
are assumed for the unequal pair."""
    return _layered_conformal_surface(asymmetric_coupled_conformal_coated_grounded_coplanar, left_width=left_width, right_width=right_width, gap=gap, ground_gap=ground_gap, ground_width=ground_width, lower_height=lower_height, upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, left_thickness=left_thickness, right_thickness=right_thickness, ground_thickness=ground_thickness, lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta, air_height=air_height, box_width=box_width, left_top_width=left_top_width, right_top_width=right_top_width, coating_thickness=coating_thickness, coating_eps_r=coating_eps_r, coating_tan_delta=coating_tan_delta)


def layered_conformal_coated_unbacked_coplanar(*, coating_thickness, coating_eps_r, coating_tan_delta=0.0, width, gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, top_width=None):
    """Finite coplanar grounds and normal-thickness film above two substrates.

Substrate heights exclude copper. The polygon film follows the substrate,
copper tops and straight sides with normal offsets and mitered corners.
Air height starts above the highest coated conductor. Signal and ground
clearances use bottom edges; finite grounds share the reference potential.
Rectangles or narrowing-top trapezoids are supported; no implicit clipping,
rounded corners, meniscus or measured deposition model is inferred.
All outer boundaries are open. Lower air translates both substrates, all
copper and the coating polygon; its default is ten total substrate heights."""
    base = layered_conformal_coated_grounded_coplanar(width=width, gap=gap, ground_width=ground_width, lower_height=lower_height, upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, thickness=thickness, lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta, air_height=air_height, box_width=box_width, top_width=top_width, coating_thickness=coating_thickness, coating_eps_r=coating_eps_r, coating_tan_delta=coating_tan_delta)
    return _unbacked_layered_surface(base, lower_air_height)


def coupled_layered_conformal_coated_unbacked_coplanar(*, coating_thickness, coating_eps_r, coating_tan_delta=0.0, width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, top_width=None):
    """Finite coplanar grounds and normal-thickness film above two substrates.

Substrate heights exclude copper. The polygon film follows the substrate,
copper tops and straight sides with normal offsets and mitered corners.
Air height starts above the highest coated conductor. Signal and ground
clearances use bottom edges; finite grounds share the reference potential.
Rectangles or narrowing-top trapezoids are supported; no implicit clipping,
rounded corners, meniscus or measured deposition model is inferred.
All outer boundaries are open. Lower air translates both substrates, all
copper and the coating polygon; its default is ten total substrate heights."""
    base = coupled_layered_conformal_coated_grounded_coplanar(width=width, gap=gap, ground_gap=ground_gap, ground_width=ground_width, lower_height=lower_height, upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, thickness=thickness, lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta, air_height=air_height, box_width=box_width, top_width=top_width, coating_thickness=coating_thickness, coating_eps_r=coating_eps_r, coating_tan_delta=coating_tan_delta)
    return _unbacked_layered_surface(base, lower_air_height)


def asymmetric_coupled_layered_conformal_coated_unbacked_coplanar(*, coating_thickness, coating_eps_r, coating_tan_delta=0.0, left_width, right_width, gap, ground_gap, ground_width, lower_height, upper_height, lower_eps_r, upper_eps_r, left_thickness=0.0, right_thickness=0.0, ground_thickness=0.0, lower_tan_delta=0.0, upper_tan_delta=0.0, air_height=None, lower_air_height=None, box_width=None, left_top_width=None, right_top_width=None):
    """Finite coplanar grounds and normal-thickness film above two substrates.

Substrate heights exclude copper. The polygon film follows the substrate,
copper tops and straight sides with normal offsets and mitered corners.
Air height starts above the highest coated conductor. Signal and ground
clearances use bottom edges; finite grounds share the reference potential.
Rectangles or narrowing-top trapezoids are supported; no implicit clipping,
rounded corners, meniscus or measured deposition model is inferred.
All outer boundaries are open. Lower air translates both substrates, all
copper and the coating polygon; its default is ten total substrate heights.
Signal widths, thicknesses and tapers are independent; no symmetric modes
are assumed for the unequal pair."""
    base = asymmetric_coupled_layered_conformal_coated_grounded_coplanar(left_width=left_width, right_width=right_width, gap=gap, ground_gap=ground_gap, ground_width=ground_width, lower_height=lower_height, upper_height=upper_height, lower_eps_r=lower_eps_r, upper_eps_r=upper_eps_r, left_thickness=left_thickness, right_thickness=right_thickness, ground_thickness=ground_thickness, lower_tan_delta=lower_tan_delta, upper_tan_delta=upper_tan_delta, air_height=air_height, box_width=box_width, left_top_width=left_top_width, right_top_width=right_top_width, coating_thickness=coating_thickness, coating_eps_r=coating_eps_r, coating_tan_delta=coating_tan_delta)
    return _unbacked_layered_surface(base, lower_air_height)


def _unbacked_scale(factory):
    """Run an unbacked factory (and the grounded base it builds) with v2 scale 2."""
    @wraps(factory)
    def unbacked(*args, **kwargs):
        token = _BOX_SCALE.set(2)
        try:
            return factory(*args, **kwargs)
        finally:
            _BOX_SCALE.reset(token)
    return unbacked


for _name in __all__:
    if 'lower_air_height' in signature(globals()[_name]).parameters:
        globals()[_name] = _unbacked_scale(globals()[_name])
# A names paragraph for each template factory (the microstrip, coplanar, stripline and
# broadside families): it names every geometry argument the factory takes, so that help() and
# the API reference say which argument is which. The texts follow the constructions above;
# tests/sipi/test_template_names.py checks them.
_RETURNS = ('Returns: a CrossSection, without meshing or solving. An invalid input raises\n'
            'ValueError, for example a length that is not positive and finite, eps_r below 1,\n'
            'or a thickness that does not fit the layer around it.')


def _broadside_names(parameters):
    texts = {
        'width': 'width is the width of both conductors',
        'lower_width': 'lower_width and upper_width are the bottom-face widths of the lower '
                       '(positive) and upper (negative) conductors',
        'lower_top_width': 'lower_top_width and upper_top_width are their top-face widths',
        'thickness': 'thickness is the copper thickness of both conductors',
        'lower_thickness': 'lower_thickness and upper_thickness are their copper thicknesses',
        'gap': "gap is the spacing between the conductors' facing faces",
        'gap_lower_height': ("gap_lower_height is the height of the interface inside the gap above "
                             "the lower conductor's top face"),
        'offset': ('offset is the signed horizontal offset: the lower conductor is centred at '
                   '-offset/2 and the upper at +offset/2'),
        'plane_spacing': 'plane_spacing is the full distance between the two ground planes, '
                         'including copper',
        'lower_height': ("lower_height and upper_height are the clearances from each conductor's "
                         "outer face to its ground plane, excluding copper"),
        'lower_eps_r': ('lower_eps_r, upper_eps_r, lower_tan_delta and upper_tan_delta belong to '
                        'the dielectrics outside the lower and upper conductors'),
        'gap_eps_r': 'gap_eps_r and gap_tan_delta belong to the dielectric in the gap',
        'gap_lower_eps_r': ('gap_lower_eps_r, gap_upper_eps_r, gap_lower_tan_delta and '
                            'gap_upper_tan_delta belong to the gap dielectrics below and above '
                            'that interface'),
    }
    found = [text for key, text in texts.items() if key in parameters]
    return 'Names: ' + '; '.join(found) + '.' if found else ''


def _geometry_names(name, parameters):
    pair = 'coupled' in name
    buried = 'stripline' in name
    signal = 'each signal' if pair else 'the signal'
    one_sided = name == 'one_sided_grounded_coplanar'
    if 'broadside' in name:
        return _broadside_names(parameters)
    if 'middle_height' in parameters:
        heights = ('lower_height is the distance from the bottom plane to the copper bottom face; '
                   'middle_height runs from there to the middle/upper interface and includes the '
                   'copper; upper_height runs from that interface to the top plane')
        materials = ('lower_eps_r, middle_eps_r, upper_eps_r, lower_tan_delta, middle_tan_delta '
                     'and upper_tan_delta belong to those three dielectrics')
    elif name == 'cutout_reference_microstrip':
        heights = ("lower_height is the distance from the bottom reference plane to the inner "
                   "plane's bottom face and upper_height the distance from there to the trace "
                   "bottom face, including the plane copper")
        materials = ("lower_eps_r, upper_eps_r, lower_tan_delta and upper_tan_delta belong to the "
                     "dielectrics below and above the inner plane's bottom face")
    elif buried:
        heights = ('lower_height is the distance from the bottom plane to the copper bottom face '
                   'and upper_height the distance from there to the top plane, including the '
                   'copper')
        materials = ('lower_eps_r, upper_eps_r, lower_tan_delta and upper_tan_delta belong to the '
                     'dielectrics below and above the copper bottom face')
    else:
        heights = ('lower_height and upper_height are the lower and upper substrate thicknesses, '
                   'excluding copper, and the copper sits on the upper one')
        materials = ('lower_eps_r, upper_eps_r, lower_tan_delta and upper_tan_delta belong to '
                     'those two substrates')
    texts = {
        'width': f'width is the bottom-face width of {signal}',
        'left_width': 'left_width and right_width are the bottom-face widths of the left (positive) '
                      'and right (negative) signals',
        'top_width': f'top_width is the optional top-face width of {signal} (None: a rectangle)',
        'left_top_width': 'left_top_width and right_top_width are their optional top-face widths '
                          '(None: a rectangle)',
        'thickness': 'thickness is the copper thickness' + (
            (', shared by the finite ground' if one_sided else ', shared by the finite grounds')
            if 'ground_width' in parameters
            and 'ground_thickness' not in parameters else ''),
        'left_thickness': 'left_thickness and right_thickness are the copper thicknesses of the left '
                          'and right signals',
        'ground_thickness': 'ground_thickness is the copper thickness of the finite grounds',
        'gap': ("gap is the spacing between the two signals' bottom edges" if pair else
                "gap is the spacing between the signal's and the ground's bottom edges" if one_sided
                else "gap is the spacing between the signal's and each ground's bottom edges"),
        'ground_gap': 'ground_gap is the spacing between each outer signal bottom edge and '
                      'its ground',
        'ground_width': ('ground_width is the width of the single finite ground on the right'
                         if one_sided else 'ground_width is the width of each finite side ground'),
        'plane_spacing': 'plane_spacing is the full distance between the two ground planes, '
                         'including copper',
        'trace_height': 'trace_height is the height of the copper bottom face above the bottom '
                        'plane' + (' (None: centred between the planes)'
                                   if 'trace_height' in parameters
                                   and parameters['trace_height'].default is None else ''),
        'substrate_height': 'substrate_height is the substrate thickness below the copper',
        'lower_height': heights,
        'lower_eps_r': materials,
        'coating_height': 'coating_height is the flat film thickness from the substrate surface, '
                          'including all copper',
        'coating_thickness': 'coating_thickness is the film thickness normal to the substrate and '
                             'copper surfaces',
        'coating_eps_r': 'coating_eps_r and coating_tan_delta belong to the coating film',
    }
    found = [text for key, text in texts.items() if key in parameters]
    return 'Names: ' + '; '.join(found) + '.' if found else ''


for _name in __all__:
    if 'microstrip' in _name or 'coplanar' in _name or 'stripline' in _name:
        _text = _geometry_names(_name, signature(globals()[_name]).parameters)
        if _text:
            globals()[_name].__doc__ = (cleandoc(globals()[_name].__doc__ or '') + '\n\n'
                                        + textwrap.fill(_text, 80) + '\n\n' + _RETURNS)
del _text
# One units paragraph, kept here, ends the docstring of every template factory so that
# help() and the API reference show it.
_UNITS = ('Units: every length argument (widths, gaps, heights, thicknesses, offsets\n'
          'and the box_width, air_height and lower_air_height box dimensions) is in\n'
          'metres. Every eps_r argument is a relative permittivity and every tan_delta\n'
          'argument a loss tangent, both dimensionless. Where a factory takes box\n'
          'dimensions, omitted ones follow the active box rule (see box_rule).')
for _name in __all__:
    globals()[_name].__doc__ = cleandoc(globals()[_name].__doc__ or '') + '\n\n' + _UNITS
del _name
__all__ += ['BOX_RULES', 'DEFAULT_BOX_RULE', 'box_rule', 'current_box_rule']


def _resolved_defaults(factory, kwargs):
    """Call factory and return (section, the default air and lower air it chose)."""
    token = _DEFAULTS.set({})
    try:
        section = factory(**kwargs)
        return section, dict(_DEFAULTS.get())
    finally:
        _DEFAULTS.reset(token)
