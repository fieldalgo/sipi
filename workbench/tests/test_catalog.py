"""Adapter catalog: every registered template, documents and single calculations."""
import json
from inspect import signature
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import (execute, TEMPLATES, PAIR_TEMPLATES, FORWARD_PAIR_TEMPLATES, ASYMMETRIC_PAIR_TEMPLATES,  # noqa: E402
                    CATALOG_TOOLS, catalog_quantity, serialize_line)
from sipi._template_registry import _TEMPLATES as REGISTRY  # noqa: E402
from sipi.template_document import TemplateSectionDocument  # noqa: E402


def test_catalog_lists_every_registered_template_with_its_signature():
    reply = execute({'action': 'catalog'})
    assert reply['schema'] == 'sipi.workbench-catalog/1'
    rows = {row['template']: row for row in reply['templates']}
    assert set(rows) == set(REGISTRY)
    for name, row in rows.items():
        params = signature(REGISTRY[name]).parameters
        assert [p['name'] for p in row['parameters']] == list(params)
        for p in row['parameters']:
            default = params[p['name']].default
            assert p['required'] is (default is params[p['name']].empty)
            assert p['nullable'] is (not p['required'] and default is None)
            assert p['kind'] == ('relative_permittivity' if p['name'].endswith('eps_r') else 'loss_tangent'
                                 if p['name'].endswith('tan_delta') else 'signed_length' if p['name'] == 'offset' else 'length')
        assert row['form'] is (name in TEMPLATES)
        if not row['form'] and name not in CATALOG_TOOLS:
            assert row['search_variables'] == [] and row['study_variables'] == []
        elif not row['form']:
            assert row['search_variables'] and set(row['study_variables']) <= set(params) and row['study_variables']
        else:
            assert row['search_variables'] == (['left_width', 'right_width'] if name in ASYMMETRIC_PAIR_TEMPLATES else ['width'])
            assert set(row['study_variables']) <= set(params) and row['study_variables']
        assert row['summary']
    json.dumps(reply, allow_nan=False)
    with pytest.raises(ValueError):
        execute({'action': 'catalog', 'extra': 1})


def test_catalog_quantity_matches_the_forms_for_every_form_template():
    for name in TEMPLATES:
        expected = 'z_diff_forward' if name in FORWARD_PAIR_TEMPLATES else 'z_diff' if name in PAIR_TEMPLATES else 'z0'
        assert catalog_quantity(name) == expected, name


def _parameters(name):
    # Resolved parameters of the frozen template-section reference fixtures, where available.
    root = Path(__file__).resolve().parents[2] / 'tests/sipi/reference_data'
    for path in root.glob('*/inputs.json'):
        for row in json.loads(path.read_text()).get('cases', []):
            if row.get('template') == name and 'resolved_parameters' in row:
                return row['resolved_parameters']
    data = json.loads((root / 'template_section/reference.json').read_text())
    return next((row['resolved_parameters'] for row in data['cases'] if row['template'] == name), None)


@pytest.mark.parametrize('name', [n for n in sorted(REGISTRY) if _parameters(n) is not None])
@pytest.mark.parametrize('schema', ['sipi.template-section/1', 'sipi.template-section/2'])
def test_catalog_document_and_open_match_the_core_document(name, schema):
    p = _parameters(name)
    direct = TemplateSectionDocument(name, p, schema=schema)
    saved = execute({'action': 'catalog-document', 'template': name, 'parameters': p, 'schema': schema})
    assert saved['document_text'] == direct.dumps()
    assert saved['schema'] == schema and saved['quantity'] == catalog_quantity(name)
    assert execute({'action': 'catalog-open', 'text': saved['document_text']}) == saved


def test_catalog_analyze_uses_the_saved_document_section():
    p = dict(width=.3e-3, gap=.2e-3, substrate_height=.2e-3, thickness=.035e-3, eps_r=4.0)
    for schema in ('sipi.template-section/1', 'sipi.template-section/2'):
        reply = execute({'action': 'catalog-analyze', 'template': 'coupled_microstrip', 'parameters': p, 'schema': schema})
        doc = TemplateSectionDocument('coupled_microstrip', p, schema=schema)
        assert reply['document'] == doc.cross_section.to_dict(), 'automatic boxes follow the document version'
        assert reply['line'] == serialize_line(doc.analyze())
        assert reply['line']['z_diff'] > 0


def test_catalog_requests_refuse_unknown_templates_options_and_versions():
    p = dict(width=.3e-3, plane_spacing=1e-3, eps_r=4.0)
    for request in [dict(action='catalog-document', template='no_such_template', parameters=p),
                    dict(action='catalog-document', template='stripline', parameters=p, schema='sipi.template-section/3'),
                    dict(action='catalog-document', template='stripline', parameters=p, extra=True),
                    dict(action='catalog-analyze', template='stripline', parameters=[]),
                    dict(action='catalog-open', text='{}', extra=1)]:
        with pytest.raises(ValueError):
            execute(request)
    # Version 2 is the catalog default.
    assert execute(dict(action='catalog-document', template='stripline', parameters=p))['schema'] == 'sipi.template-section/2'
