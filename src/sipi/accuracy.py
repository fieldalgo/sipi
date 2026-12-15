# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Optional accuracy estimate for a quasi-static cross-section result.

``estimate_accuracy`` solves the section once more on a refined mesh (edge_size,
far_size and grade halved together, the refinement the documentation uses) and
reports, for each impedance quantity, the change and a Richardson-type error
estimate under a stated convergence order. For template sections whose box is
the default of their box rule it also reports the open-wall truncation bound
recorded in the template box study. Nothing here changes a result: it is an
extra, opt-in report (``execute_saved(..., diagnostics=('accuracy',))`` or
``sipi run --diagnostic accuracy``) that costs one more, larger solve; the
execution path reuses its base solve instead of solving the base again.
"""
from __future__ import annotations

import math

import numpy as np

from ._mesh_input import INHERIT, check_max_points, point_limit
from .document import CrossSectionDocument

__all__ = ['estimate_accuracy', 'ASSUMED_ORDER', 'SAFETY_FACTORS', 'SAFETY_FACTOR',
           'PERMITTIVITY_SIGN_FACTORS', 'QUANTITY_KINDS', 'BOX_TRUNCATION_BOUNDS']

#: Convergence order assumed for the Richardson estimate when the mesh is
#: refined by 2. With p = 1 the estimated error of the base result is twice the
#: base-to-refined change. Measured on Cohn's zero-thickness striplines the
#: actual error of the default mesh was 1.47-1.67 times that change (an
#: independent comparison found 1.4-1.8), so p = 1 is a deliberate, slightly
#: conservative choice, not a measured order.
ASSUMED_ORDER = 1.0

#: Factor applied to the order-p estimate, by quantity kind. The order check in
#: tools/accuracy_order (twelve template sections, levels 0-3, criteria fixed
#: before the run) found Z0, Zdiff and Zcommon covered by the order-1 estimate
#: with estimate/actual 1.25-1.48 (observed order 1.25-1.95), but eps_eff
#: quantities converge irregularly (observed order 0.11-2.09) and five of
#: eleven, in four of eight families, were under-estimated, by up to 2.10
#: times (zero-thickness microstrip eps_eff, 0.020 % actual against 0.009 %).
#: Its registered rule set one factor of 1.25 times the worst ratio, rounded up
#: to 0.05: 2.65, kept for the permittivity kind. On the same rule the impedance
#: kind gets 1.05 (worst 0.80); two later studies on 13 template sections each
#: that the first did not use covered every impedance quantity with it, at
#: estimate/actual 1.31-1.56 and, registered before its run, 1.26-1.56 (2.65
#: gave 3.2-3.9).
SAFETY_FACTORS = {'impedance': 1.05, 'permittivity': 2.65}

#: Factor of a permittivity quantity by the sign of its refinement change:
#: 'rising' when the refined value is above the base value, 'other' when it is
#: equal or below. Same rule over the runs of the first three studies (worst
#: actual/estimate 0.897 rising, 2.097 otherwise). Two later studies, registered
#: before their runs, on 13 and 17 template sections no earlier study used,
#: covered every judged permittivity quantity with these factors; the second met
#: its registered criteria (5 rising and 18 other quantities, estimate/actual
#: 1.70-1.97 and 1.89-3.17, at most 3.17 at actual errors of 0.01 % or more).
#: Every coated section rose; so did some layered sections and, in the 13-section
#: study, three plain sections on eps_r 2.2-3.0. The 'other' factor is
#: SAFETY_FACTORS['permittivity'].
PERMITTIVITY_SIGN_FACTORS = {'rising': 1.15, 'other': SAFETY_FACTORS['permittivity']}

#: The permittivity factor, which was the single factor for every quantity
#: before the impedance kind got its own; kept for code that imports it.
SAFETY_FACTOR = SAFETY_FACTORS['permittivity']

#: Kind of each reported quantity.
QUANTITY_KINDS = {'z0': 'impedance', 'z_diff': 'impedance', 'z_common': 'impedance',
                  'eps_eff': 'permittivity', 'eps_eff_odd': 'permittivity', 'eps_eff_even': 'permittivity'}

# Open-wall truncation recorded by the template box study (2026-11-28): the
# largest relative error, in percent, against an extrapolated unbounded box over
# h = 0.2 mm, t = 0 and 35 um, three w/h each (microstrip 0.25/1/4, others
# 0.5/1/2; stripline w/b 0.25/0.5/1), eps_r 4.3 (stripline 4.0). Open walls
# bias Z0, eps_eff and the common/even mode high; the differential/odd mode is
# within about the mesh noise of those runs (0.03 %). v1 is the default box
# before 2026-11-28 (x1), v2 the current default (x4 surface, x2 unbacked).
BOX_TRUNCATION_BOUNDS = {
    'microstrip': {'v1': dict(z0=1.201, eps_eff=1.606), 'v2': dict(z0=0.075, eps_eff=0.100)},
    'coupled_microstrip': {
        'v1': dict(z_diff=0.071, z_common=1.386, eps_eff_odd=0.085, eps_eff_even=1.835),
        'v2': dict(z_diff=0.027, z_common=0.086, eps_eff_odd=0.019, eps_eff_even=0.115)},
    'grounded_coplanar': {'v1': dict(z0=0.313, eps_eff=0.332), 'v2': dict(z0=0.024, eps_eff=0.023)},
    'coupled_grounded_coplanar': {
        'v1': dict(z_diff=0.025, z_common=0.676, eps_eff_odd=0.020, eps_eff_even=0.751),
        'v2': dict(z_diff=0.029, z_common=0.046, eps_eff_odd=0.023, eps_eff_even=0.052)},
    'unbacked_coplanar': {'v1': dict(z0=0.224, eps_eff=0.023), 'v2': dict(z0=0.034, eps_eff=0.024)},
    'coated_microstrip': {'v1': dict(z0=0.802, eps_eff=1.097), 'v2': dict(z0=0.050, eps_eff=0.070)},
    'conformal_coated_microstrip': {'v1': dict(z0=0.810, eps_eff=1.081), 'v2': dict(z0=0.052, eps_eff=0.070)},
    'stripline': {'v1': dict(z0=0.072), 'v2': dict(z0=0.072)},
    'coupled_stripline': {'v1': dict(z_diff=0.016, z_common=0.018), 'v2': dict(z_diff=0.016, z_common=0.018)},
}
# Template names measured directly in the study; other names map to a studied
# family below and are reported as such.
_STUDIED = set(BOX_TRUNCATION_BOUNDS)


def _family(template):
    """(studied family, exact) for a template name, or (None, False)."""
    if template in _STUDIED:
        return template, True
    pair = template.startswith(('coupled_', 'asymmetric_coupled_'))
    if 'stripline' in template:
        return None, False      # offset, broadside, layered and coplanar striplines were not studied
    if 'unbacked' in template:
        return 'unbacked_coplanar', False
    if 'grounded_coplanar' in template:
        return ('coupled_grounded_coplanar' if pair else 'grounded_coplanar'), False
    if 'microstrip' in template:
        if pair:
            return 'coupled_microstrip', False
        if 'conformal' in template:
            return 'conformal_coated_microstrip', False
        if 'coated' in template:
            return 'coated_microstrip', False
        return 'microstrip', False
    return None, False


def _quantities(result):
    """Impedance quantities of a result: single line or symmetric pair."""
    names = list(result.names)
    if len(names) == 1:
        return dict(z0=float(result.z0), eps_eff=float(result.eps_eff))
    if len(names) == 2:
        try:
            eo = result.even_odd()
        except ValueError:
            return {}
        return {k: float(eo[k]) for k in ('z_diff', 'z_common', 'eps_eff_odd', 'eps_eff_even')}
    return {}


def _matrix_change(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.max(np.abs(b - a)) / np.max(np.abs(a)))


def _box_truncation(document, quantities):
    """Recorded truncation bound for a template section with its rule's default box."""
    from .template_document import TemplateSectionDocument
    if not isinstance(document, TemplateSectionDocument):
        return dict(status='not-applicable',
                    reason='no template is recorded; check box truncation by enlarging the box')
    data = document.to_dict()
    rule = 'v2' if data['schema'] == 'sipi.template-section/2' else 'v1'
    family, exact = _family(data['template'])
    if family is None:
        return dict(status='not-studied', rule=rule, template=data['template'],
                    reason='this template family was not in the box study; enlarge the box to check')
    if not _default_box(data, rule):
        return dict(status='not-applicable', rule=rule, template=data['template'],
                    reason='the box differs from the rule default; enlarge it to check truncation')
    bounds = BOX_TRUNCATION_BOUNDS[family][rule]
    return dict(status='recorded-bound', rule=rule, template=data['template'], family=family,
                family_measured_directly=exact,
                bound_percent={k: bounds[k] for k in quantities if k in bounds},
                bias='high for z0, eps_eff and the common/even mode; differential/odd within mesh noise',
                basis=('largest error against an extrapolated unbounded box in the 2026-11-28 '
                       'template box study (h 0.2 mm, t 0 and 35 um, three w/h); not a bound '
                       'outside that range'))


def _default_box(data, rule):
    """True when the saved box equals the default box of the rule."""
    from ._template_registry import _factory
    parameters = dict(data['parameters'])
    keys = [k for k in ('box_width', 'air_height', 'lower_air_height') if k in parameters]
    if rule == 'v1':
        return all(parameters[k] is None for k in keys)
    defaults = dict(parameters, **{k: None for k in keys})
    factory = _factory({'template': data['template'], 'box_rule': 'v2'})
    saved = CrossSectionDocument(factory(**parameters)).dumps()
    return saved == CrossSectionDocument(factory(**defaults)).dumps()


def estimate_accuracy(document, *, assumed_order=ASSUMED_ORDER, max_points=INHERIT):
    """Return a JSON-ready accuracy report for a cross-section or template document.

    The base result is solved on the document's own mesh (deterministic, so it
    equals the document's ``analyze()`` result) and once more with edge_size,
    far_size and grade halved. For each quantity: ``difference_relative`` is
    (refined - base) / base, ``estimated_error_relative`` is
    |difference| * 2**p / (2**p - 1) * safety_factor with the assumed order p and
    the factor of the quantity's kind (SAFETY_FACTORS; for permittivity
    quantities by the sign of the change, PERMITTIVITY_SIGN_FACTORS), and
    ``extrapolated`` is refined + (refined - base) / (2**p - 1). Matrices report
    the largest entry change relative to the largest entry. Box truncation is a
    recorded one-sided bound for default template boxes, or says why it is not
    available. Raises MeshSizeLimitError when the refined mesh passes the mesher
    limit; the caller decides how to report it. max_points sets that limit for
    both meshes: an integer >= 1, or None for no limit. Without it meshine's
    300,000 points apply (see CrossSection.mesh); when given, the report records
    it under discretization.mesh.max_points.
    """
    if not (isinstance(assumed_order, (int, float)) and math.isfinite(assumed_order) and assumed_order > 0):
        raise ValueError('assumed_order must be a positive finite number')
    max_points = check_max_points(max_points)
    cross = document.cross_section if hasattr(document, 'cross_section') else document
    with point_limit(max_points):
        settings = cross.section.mesh_settings(**cross.mesh_options)
        base_meshed = cross.section.mesh(**settings)
        return _estimate(document, settings, base_meshed, base_meshed.line_parameters(), assumed_order,
                         max_points=max_points)


def _estimate(document, settings, base_meshed, base, assumed_order=ASSUMED_ORDER, max_points=INHERIT):
    """Report from a base already solved on ``settings``; adds the refined solve."""
    cross = document.cross_section if hasattr(document, 'cross_section') else document
    section = cross.section
    refined_settings = dict(settings, edge_size=settings['edge_size'] / 2,
                            far_size=settings['far_size'] / 2, grade=settings['grade'] / 2)
    if 'corner_size' in settings:
        refined_settings['corner_size'] = settings['corner_size'] / 2
    refined_meshed = section.mesh(**refined_settings)
    refined = refined_meshed.line_parameters()
    factor = 2.0 ** assumed_order
    quantities = {}
    q0, q1 = _quantities(base), _quantities(refined)
    for key, value in q0.items():
        change = (q1[key] - value) / value
        kind = QUANTITY_KINDS[key]
        entry = dict(value=value, refined=q1[key], difference_relative=change, kind=kind)
        if kind == 'permittivity':
            entry['sign_group'] = 'rising' if q1[key] > value else 'other'
            safety = PERMITTIVITY_SIGN_FACTORS[entry['sign_group']]
        else:
            safety = SAFETY_FACTORS[kind]
        quantities[key] = dict(entry, safety_factor=safety,
                               estimated_error_relative=abs(change) * factor / (factor - 1) * safety,
                               extrapolated=q1[key] + (q1[key] - value) / (factor - 1))
    return dict(
        status='complete',
        discretization=dict(
            method='one refinement: edge_size, far_size and grade halved together',
            assumed_order=float(assumed_order),
            safety_factors=dict(SAFETY_FACTORS),
            permittivity_sign_factors=dict(PERMITTIVITY_SIGN_FACTORS),
            note=('estimated_error_relative is the order-p estimate times the safety_factor of the '
                  "quantity's kind, and for eps_eff quantities of its sign_group (rising when the "
                  'refined value is above the base value); in the order checks impedance estimates '
                  'were 1.3-1.6 times the actual error and eps_eff estimates 1.7-3.2 times; the '
                  'default mesh was low in Z0 in every case'),
            mesh=dict(base=settings, refined=refined_settings,
                      base_nodes=int(base_meshed.mesh.num_nodes),
                      refined_nodes=int(refined_meshed.mesh.num_nodes),
                      **({} if max_points is INHERIT else dict(max_points=max_points))),
            quantities=quantities,
            matrices=dict(C=_matrix_change(base.C, refined.C), L=_matrix_change(base.L, refined.L))),
        box_truncation=_box_truncation(document, quantities))
