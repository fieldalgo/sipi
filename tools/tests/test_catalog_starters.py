"""The measurement tools build every template with the catalog view's starting values, read
from workbench/ui/catalog.js itself through tools/catalog_starters.py (no copied values)."""
import importlib.util
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[2]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


shared = load('catalog_starters', 'tools/catalog_starters.py')


def parameter(name, kind='length', default=None, nullable=False):
    return dict(name=name, kind=kind, default=default, nullable=nullable)


def test_the_literals_are_read_from_catalog_js():
    starters, template_starters = shared.catalog_starters()
    source = (ROOT / 'workbench' / 'ui' / 'catalog.js').read_text(encoding='utf-8')
    # Every key the JavaScript declares, and only those, with its text value.
    declared = re.search(r'const STARTERS = \{(.*?)\};', source, re.S).group(1)
    assert starters == dict(re.findall(r"(\w+): '([^']*)'", declared))
    assert starters['width'] == '0.3' and starters['coating_thickness'] == '0.02'
    assert template_starters['cutout_reference_microstrip'] == dict(
        cutout_width='0.6', plane_width='1', plane_thickness='0.018')


def test_a_missing_literal_fails_loudly(tmp_path):
    path = tmp_path / 'catalog.js'
    path.write_text("const STARTERS = {width: '0.3'};\n", encoding='utf-8')
    with pytest.raises(ValueError, match='TEMPLATE_STARTERS not found'):
        shared.catalog_starters(path)


def test_starter_follows_the_catalog_order_and_request_units():
    starters = dict(width='0.3', thickness='0.035')
    own = dict(cutout_reference_microstrip=dict(plane_width='1', eps_r='4.4'))
    value = lambda p, template='microstrip': shared.starter(p, template, starters, own)
    # A template's own value comes first, even over a default or an automatic argument.
    assert value(parameter('plane_width', default=2e-3), 'cutout_reference_microstrip') == pytest.approx(1e-3)
    assert value(parameter('eps_r', kind='relative_permittivity', nullable=True), 'cutout_reference_microstrip') == 4.4
    assert value(parameter('plane_width', default=2e-3)) == pytest.approx(2e-3)          # other templates
    assert value(parameter('box_width', nullable=True)) is None                           # automatic
    assert value(parameter('width')) == pytest.approx(0.3e-3)                              # mm -> m
    assert value(parameter('coating_eps_r', kind='relative_permittivity')) == 3.5
    assert value(parameter('eps_r', kind='relative_permittivity')) == 4.0
    assert value(parameter('tan_delta', kind='loss_tangent')) == 0.0
    assert value(parameter('unknown_length')) == pytest.approx(0.1e-3)
    assert value(parameter('count', kind='count')) == 1.0
    # A length default is sent as catalogRequest() would: 12 significant digits in mm, then m.
    assert value(parameter('height', default=0.000123456789012345)) == float('%.12g' % 0.123456789012345) * 1e-3


@pytest.mark.parametrize('relative', ['tools/point_limit/measure.py', 'tools/web_cost/measure.py',
                                      'tools/width_search/drift.py', 'tools/cutout_panel/ground_modes_rule.py',
                                      'tools/design_refined_root/study.py'])
def test_each_tool_uses_the_shared_reader_and_keeps_no_copy(relative):
    source = (ROOT / relative).read_text(encoding='utf-8')
    assert 'from catalog_starters import' in source
    assert not re.search(r'^STARTERS\s*=', source, re.M) and 'def starter(' not in source
    assert 'CATALOG_OVERRIDES' not in source and "cutout_width=" not in source
    tool = load(relative.replace('/', '_').removesuffix('.py'), relative)
    assert tool.catalog_parameters.__module__ == 'catalog_starters'


def test_the_ground_mode_rule_keeps_only_its_stated_override():
    rule = load('tools_cutout_panel_ground_modes_rule', 'tools/cutout_panel/ground_modes_rule.py')
    row = dict(template='cutout_reference_microstrip', parameters=[
        parameter('width'), parameter('ground_thickness', default=0.0), parameter('plane_thickness'),
        parameter('cutout_width'), parameter('plane_width'), parameter('coating_thickness', default=0.0),
        parameter('box_width', nullable=True)])
    values = rule.starting_values(row)
    # The catalog's own cutout values, read from catalog.js (no copy in the study).
    assert values['cutout_width'] == pytest.approx(0.6e-3) and values['plane_width'] == pytest.approx(1e-3)
    assert values['plane_thickness'] == pytest.approx(18e-6)
    assert values['width'] == pytest.approx(0.3e-3)
    # The study's deliberate override: a conductor thickness that starts at 0 is 35 um
    # (surface loss needs finite conductors); a coating is dielectric and keeps its value.
    assert values['ground_thickness'] == pytest.approx(35e-6) and values['coating_thickness'] == 0.0
    assert 'box_width' not in values                                                       # automatic


def test_the_pyodide_runner_mounts_the_shared_reader():
    source = (ROOT / 'tools' / 'web_cost' / 'pyodide_measure.mjs').read_text(encoding='utf-8')
    assert "'/mnt/repo'" in source and "'/mnt/repo/tools'" in source
