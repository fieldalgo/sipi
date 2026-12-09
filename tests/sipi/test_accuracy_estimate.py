# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Opt-in accuracy estimate: coverage of actual errors, refusal rules, off state unchanged."""
import json

import numpy as np
import pytest
from scipy.constants import epsilon_0, mu_0
from scipy.special import ellipk, ellipkm1

from sipi import CrossSection, CrossSectionDocument, Layer, Trace, cli, crosssection
from sipi.accuracy import (BOX_TRUNCATION_BOUNDS, PERMITTIVITY_SIGN_FACTORS, SAFETY_FACTOR, SAFETY_FACTORS,
                           estimate_accuracy)
from sipi.execution import execute_saved
from sipi.template_document import TemplateSectionDocument

ETA0 = np.sqrt(mu_0/epsilon_0)
MS = dict(width=.3e-3, substrate_height=.2e-3, eps_r=4., thickness=35e-6)
CMS = dict(width=.3e-3, gap=.2e-3, substrate_height=.2e-3, eps_r=4.)


def k_ratio(k):
    return ellipk(k*k)/ellipkm1(k*k)


def cohn_z0(w, b, eps_r):
    return ETA0/(4*np.sqrt(eps_r))*k_ratio(1/np.cosh(np.pi*w/(2*b)))


def cohn_odd_even(w, s, b, eps_r):
    t1, t2 = np.tanh(np.pi*w/(2*b)), np.tanh(np.pi*(w+s)/(2*b))
    scale = ETA0/(4*np.sqrt(eps_r))
    return scale/k_ratio(t1/t2), scale/k_ratio(t1*t2)


def stripline(traces, w_b_eps):
    b, eps_r = 1e-3, w_b_eps
    return CrossSection([Layer('lower', b/2, eps_r), Layer('upper', b/2, eps_r)], traces,
                        width=12*b, bottom='ground', top='ground')


@pytest.mark.parametrize('w', [.25e-3, .5e-3, 1e-3])
def test_estimate_covers_the_exact_error_of_a_cohn_stripline(w):
    # Default mesh, zero thickness: the actual error is 1.5-1.7 times the
    # refinement change, inside the order-1 estimate (2 times the change).
    doc = CrossSectionDocument(stripline([Trace('s', 0., w, .5e-3)], 4.))
    q = estimate_accuracy(doc)['discretization']['quantities']['z0']
    actual = abs(q['value']/cohn_z0(w, 1e-3, 4.)-1)
    assert q['difference_relative'] > 0          # refinement raises the low Z0
    assert actual <= q['estimated_error_relative']
    assert abs(q['extrapolated']/cohn_z0(w, 1e-3, 4.)-1) < actual


def test_estimate_covers_the_exact_odd_mode_error_of_a_coupled_stripline():
    w, s = .4e-3, .3e-3
    doc = CrossSectionDocument(stripline([Trace('p', -(w+s)/2, w, .5e-3), Trace('n', (w+s)/2, w, .5e-3)], 3.5))
    q = estimate_accuracy(doc)['discretization']['quantities']
    z_odd, z_even = cohn_odd_even(w, s, 1e-3, 3.5)
    assert abs(q['z_diff']['value']/(2*z_odd)-1) <= q['z_diff']['estimated_error_relative']
    assert abs(q['z_common']['value']/(z_even/2)-1) <= q['z_common']['estimated_error_relative']


@pytest.mark.parametrize('template,parameters', [
    ('microstrip', MS),
    ('coupled_microstrip', dict(width=.3e-3, gap=.2e-3, substrate_height=.2e-3, eps_r=4.)),
], ids=['microstrip', 'coupled'])
def test_estimate_covers_the_change_to_a_twice_refined_mesh(template, parameters):
    doc = TemplateSectionDocument(template, parameters)
    report = estimate_accuracy(doc)['discretization']
    settings = report['mesh']['base']
    finest = dict(settings, edge_size=settings['edge_size']/4, far_size=settings['far_size']/4,
                  grade=settings['grade']/4)
    reference = doc.section.analyze(**finest)
    exact = ({'z0': reference.z0, 'eps_eff': reference.eps_eff} if len(reference.names) == 1 else
             {k: reference.even_odd()[k] for k in ('z_diff', 'z_common', 'eps_eff_odd', 'eps_eff_even')})
    for key, q in report['quantities'].items():
        assert abs(q['value']/exact[key]-1) <= q['estimated_error_relative'] + 1e-5, key


def test_box_truncation_bound_follows_the_document_rule_and_box():
    v1 = TemplateSectionDocument('microstrip', MS, schema='sipi.template-section/1')
    v2 = TemplateSectionDocument('microstrip', MS)
    b1, b2 = (estimate_accuracy(d)['box_truncation'] for d in (v1, v2))
    assert (b1['status'], b1['rule'], b2['status'], b2['rule']) == ('recorded-bound', 'v1', 'recorded-bound', 'v2')
    assert b1['bound_percent'] == {'z0': 1.201, 'eps_eff': 1.606}
    assert b2['bound_percent'] == {'z0': .075, 'eps_eff': .100}
    wider = TemplateSectionDocument('microstrip', dict(MS, box_width=30e-3))
    assert estimate_accuracy(wider)['box_truncation']['status'] == 'not-applicable'
    explicit = estimate_accuracy(CrossSectionDocument(v2.section))
    assert explicit['box_truncation']['status'] == 'not-applicable'
    offset = TemplateSectionDocument('offset_stripline', dict(width=.2e-3, plane_spacing=1e-3, eps_r=4.,
                                                             trace_height=.4e-3))
    assert estimate_accuracy(offset)['box_truncation']['status'] == 'not-studied'
    layered = TemplateSectionDocument('layered_microstrip', dict(width=.3e-3, lower_height=.1e-3, upper_height=.1e-3,
                                                                 lower_eps_r=4., upper_eps_r=3.5))
    bound = estimate_accuracy(layered)['box_truncation']
    assert bound['family'] == 'microstrip' and bound['family_measured_directly'] is False
    assert all(set(rules) == {'v1', 'v2'} for rules in BOX_TRUNCATION_BOUNDS.values())


def test_execution_adds_accuracy_only_when_requested():
    text = TemplateSectionDocument('microstrip', MS).dumps()
    plain = execute_saved(text)
    assert 'accuracy' not in plain['result'] and plain == execute_saved(text, diagnostics=[])
    out = execute_saved(text, diagnostics=['accuracy'])
    accuracy = out['result'].pop('accuracy')
    assert out == plain                       # the base result is unchanged
    assert accuracy['status'] == 'complete'
    assert accuracy['discretization']['quantities']['z0']['value'] == plain['result']['z0_ohm']
    json.dumps(accuracy, allow_nan=False)
    with pytest.raises(ValueError, match='accuracy'):
        execute_saved(text, diagnostics=['accuracy', 'modes'])
    from sipi import LumpedNetworkDocument
    with pytest.raises(ValueError, match='accuracy'):
        execute_saved(LumpedNetworkDocument([0], port_names=('a', 'b')).dumps(), diagnostics=['accuracy'])


def test_refined_mesh_limit_keeps_the_base_result(monkeypatch):
    text = TemplateSectionDocument('microstrip', MS).dumps()
    plain = execute_saved(text)
    original, calls = crosssection.generate, []
    def bounded(*args, **kwargs):
        calls.append(1)
        if len(calls) > 1:            # the shared base solve, then the refined mesh
            kwargs['max_points'] = 50
        return original(*args, **kwargs)
    monkeypatch.setattr(crosssection, 'generate', bounded)
    out = execute_saved(text, diagnostics=['accuracy'])
    accuracy = out['result'].pop('accuracy')
    assert out == plain and accuracy['status'] == 'failed'
    assert accuracy['error']['type'] == 'MeshSizeLimitError'
    assert len(calls) == 2            # the base is meshed once, not again for the estimate


def test_cli_run_with_accuracy(tmp_path, capsys):
    source = tmp_path/'input.json'
    source.write_text(TemplateSectionDocument('microstrip', MS).dumps(), encoding='utf-8')
    assert cli.main(['run', str(source), '--diagnostic', 'accuracy']) == 0
    receipt = json.loads(capsys.readouterr().out)
    assert receipt['execution']['result']['accuracy']['box_truncation']['rule'] == 'v2'
    assert receipt['request']['controls']['diagnostics'] == ['accuracy']


def test_estimate_applies_the_order_check_safety_factor_per_kind_and_sign():
    # tools/accuracy_order: impedance 1.05 (Study 3), permittivity 1.15 when the refined value is
    # above the base and 2.65 otherwise (Study 5); each registered before its validation run.
    assert SAFETY_FACTORS == {'impedance': 1.05, 'permittivity': 2.65}
    assert PERMITTIVITY_SIGN_FACTORS == {'rising': 1.15, 'other': 2.65}
    assert SAFETY_FACTOR == SAFETY_FACTORS['permittivity']
    groups = set()
    for doc, keys in ((TemplateSectionDocument('microstrip', MS), {'z0', 'eps_eff'}),
                      (TemplateSectionDocument('coupled_microstrip', CMS),
                       {'z_diff', 'z_common', 'eps_eff_odd', 'eps_eff_even'})):
        report = estimate_accuracy(doc)['discretization']
        assert report['safety_factors'] == SAFETY_FACTORS and 'safety_factor' not in report
        assert report['permittivity_sign_factors'] == PERMITTIVITY_SIGN_FACTORS
        assert set(report['quantities']) == keys
        for key, q in report['quantities'].items():
            if key.startswith('eps_eff'):
                group = 'rising' if q['refined'] > q['value'] else 'other'
                assert q['kind'] == 'permittivity' and q['sign_group'] == group
                expected = PERMITTIVITY_SIGN_FACTORS[group]
                groups.add(group)
            else:
                assert q['kind'] == 'impedance' and 'sign_group' not in q
                expected = SAFETY_FACTORS['impedance']
            assert q['safety_factor'] == expected
            assert q['estimated_error_relative'] == pytest.approx(
                abs(q['difference_relative']) * 2 * expected, rel=1e-12)
            assert q['extrapolated'] == pytest.approx(2 * q['refined'] - q['value'], rel=1e-12)
    assert groups == {'rising', 'other'}    # the coupled microstrip's odd mode rises, its even mode falls
