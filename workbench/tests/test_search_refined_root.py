"""Refined-mesh root correction of automatic-mesh width searches (REFINED_ROOT).

An automatic-mesh search asks seek_impedance for refinement policy 'root', so a refined
check that misses corrects the value on the refined mesh instead of failing. A request
with an explicit mesh (a reopened document) keeps the policy it names, 'check' when none.
The stand-in tests do not solve; one real-engine search runs the correction end to end.
"""
from pathlib import Path
import json
import sys

import pytest
import sipi
from sipi.design import DesignEvaluation
from sipi.design_document import ImpedanceDesignDocument

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
import engine  # noqa: E402
from engine import execute, document, design_inputs, REFINED_ROOT  # noqa: E402

PAIR = dict(width=.3e-3, gap=.2e-3, ground_gap=.2e-3, ground_width=1e-3, substrate_height=.2e-3, thickness=35e-6,
            eps_r=4., coating_height=.05e-3, coating_eps_r=3.5, plane_spacing=1e-3)
CATALOG = 'coupled_layered_conformal_coated_unbacked_coplanar'


def parameters(template):
    if template == CATALOG:
        return {k: v for k, v in dict(coating_thickness=20e-6, coating_eps_r=3.5, width=.3e-3, gap=.2e-3,
                                         ground_gap=.2e-3, ground_width=1e-3, lower_height=.2e-3, upper_height=.3e-3,
                                         lower_eps_r=4., upper_eps_r=4.).items()}
    names = {p['name'] for p in next(r for r in engine.catalog()['templates'] if r['template'] == template)['parameters']}
    return {k: v for k, v in PAIR.items() if k in names}


def request(template='coupled_coated_unbacked_coplanar', design=None, **extra):
    return dict(action='design', template=template, parameters=parameters(template),
                design=dict(bounds=[.1e-3, .6e-3], target=100., tolerance=.5, **(design or {})), **extra)


class Seek:
    """seek_impedance stand-in: records its keyword arguments, returns a refined-basis or plain result."""
    def __init__(self, basis=None):
        self.basis, self.calls = basis, []

    def __call__(self, make, bounds, target, *, mesh, **kw):
        self.calls.append(dict(kw, mesh=dict(mesh)))
        section = make(4e-4)
        rows = [DesignEvaluation(3.9e-4, 99.8, 'search'), DesignEvaluation(3.9e-4, 100.6, 'refinement')]
        if self.basis == 'refined':
            rows += [DesignEvaluation(4e-4, 100.01, 'root'), DesignEvaluation(4e-4, 99.7, 'root-search')]
        result = sipi.ImpedanceDesign(parameter=4e-4, target=target, impedance=99.7 if self.basis else 99.8,
                                      refined_impedance=100.01 if self.basis else 100.2, quantity='z_diff',
                                      document=sipi.CrossSectionDocument(section, mesh=section.mesh_settings(**mesh)),
                                      history=tuple(rows), basis=self.basis,
                                      search_parameter=3.9e-4 if self.basis else None)
        return result, object()


@pytest.fixture
def lines(monkeypatch):
    monkeypatch.setattr(engine, 'serialize_line', lambda line, forward_pair=False: {'z0': 0., 'z_diff': 100., 'z_common': 25.})


def search_options(req):
    return design_inputs(req, document(req))[-1]


@pytest.mark.parametrize('template', ['coupled_coated_unbacked_coplanar', 'coated_microstrip', 'stripline', CATALOG])
def test_an_automatic_mesh_search_asks_for_the_refined_root(template):
    options = search_options(request(template))
    assert options == dict(search_tolerance=.25, refinement=REFINED_ROOT)
    assert REFINED_ROOT == {'policy': 'root', 'max_refined_evaluations': 3}


def test_an_explicit_mesh_keeps_the_check_unless_the_request_names_a_policy():
    req = request()
    req['mesh'] = design_inputs(req, document(req))[-2]
    assert search_options(req) == dict(search_tolerance=.25)
    assert search_options(dict(req, design=dict(req['design'], refinement={'policy': 'root'})))['refinement'] == REFINED_ROOT
    assert search_options(dict(req, design=dict(req['design'], refinement={'policy': 'check'})))['refinement'] == {'policy': 'check'}


def test_an_automatic_request_that_names_check_is_not_changed():
    assert search_options(request(design=dict(refinement={'policy': 'check'})))['refinement'] == {'policy': 'check'}


@pytest.mark.parametrize('bad', [{'policy': 'root', 'max_refined_evaluations': 9}, {'policy': 'other'}, 'root'])
def test_an_unknown_refinement_is_refused(bad):
    with pytest.raises(ValueError):
        search_options(request(design=dict(refinement=bad)))


def test_the_reply_names_a_refined_basis_and_the_search_value(monkeypatch, lines):
    seek = Seek('refined')
    monkeypatch.setattr(sipi, 'seek_impedance', seek)
    design = execute(request())['design']
    assert seek.calls[0]['refinement'] == REFINED_ROOT and design['refinement'] == REFINED_ROOT
    assert design['basis'] == 'refined' and design['search_parameter'] == 3.9e-4 and design['width'] == 4e-4
    assert design['refined_impedance'] == 100.01 and design['impedance'] == 99.7
    assert [row['stage'] for row in design['history']] == ['search', 'refinement', 'root', 'root-search']


def test_a_search_whose_check_passes_reports_the_search_basis(monkeypatch, lines):
    monkeypatch.setattr(sipi, 'seek_impedance', Seek())
    design = execute(request())['design']
    assert design['basis'] == 'search' and 'search_parameter' not in design


def test_an_automatic_save_writes_version_5_with_the_root_and_reopens_it(monkeypatch):
    monkeypatch.setattr(sipi.CrossSection, 'mesh', lambda *a, **k: pytest.fail('Save/open meshed'))
    req = dict(request('stripline'), action='design-document')
    text = execute(req)['document_text']
    saved = json.loads(text)
    assert saved['schema'] == 'sipi.impedance-design/5' and saved['refinement'] == REFINED_ROOT
    assert ImpedanceDesignDocument.loads(text).to_dict()['refinement'] == REFINED_ROOT
    opened = execute(dict(action='design-open', text=text))
    assert opened['design']['refinement'] == REFINED_ROOT
    form = dict(template='stripline', parameters=opened['parameters'], mesh=opened['document']['mesh'], design=opened['design'])
    assert execute(dict(form, action='design-document'))['document_text'] == text
    # The reopened (explicit-mesh) search keeps the saved policy.
    assert search_options(dict(form, action='design'))['refinement'] == REFINED_ROOT


def test_an_explicit_mesh_save_without_a_policy_stays_version_4():
    req = dict(request('stripline'), action='design-document')
    req['mesh'] = design_inputs(dict(req, action='design'), document(req))[-2]
    saved = json.loads(execute(req)['document_text'])
    assert saved['schema'] == 'sipi.impedance-design/4' and 'refinement' not in saved


def test_real_engine_corrects_a_coarse_pair_search_on_the_refined_mesh():
    """coupled_stripline on a coarse explicit mesh misses its refined check at 0.5 ohm
    (test_coupled_stripline); naming the root policy corrects it within the tolerance."""
    from test_coupled_stripline import PARAMETERS, MESH
    target = execute(dict(action='analyze', template='coupled_stripline', parameters=PARAMETERS, mesh=MESH))['line']['z_diff']
    base = dict(action='design', template='coupled_stripline', parameters=PARAMETERS, mesh=MESH,
                design=dict(bounds=[.0004, .0006], target=target, tolerance=.5))
    with pytest.raises(sipi.GoalSeekError, match='refined mesh misses target'):
        execute(base)
    out = execute(dict(base, design=dict(base['design'], refinement={'policy': 'root'})))['design']
    stages = [row['stage'] for row in out['history']]
    assert out['basis'] == 'refined' and stages[-1] == 'root-search' and 'root' in stages
    assert abs(out['refined_residual']) <= .5
    assert out['history'][-1]['parameter'] == out['width'] != out['search_parameter']
