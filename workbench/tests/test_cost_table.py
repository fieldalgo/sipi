"""The browser cost module is generated from the measured web cost table and kept current."""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'workbench/packaging'))
import cost_table  # noqa: E402


def embedded():
    text = cost_table.TARGET.read_text(encoding='utf-8')
    return json.loads(re.search(r'export const COST_TABLE = (\{.*\});', text).group(1))


def test_committed_module_is_current():
    assert cost_table.build() == cost_table.TARGET.read_text(encoding='utf-8'), 'run workbench/packaging/cost_table.py'


def test_rows_match_the_measured_table():
    source = json.loads(cost_table.SOURCE.read_text(encoding='utf-8'))
    rows = embedded()['rows']
    measured = [row for row in source['rows'] if 'browser_s_estimate' in row]
    assert len(rows) == len(measured)
    for row in measured:
        tier, estimate, upper, points, status, edge = rows[f"{row['template']}|{row['operation']}"]
        assert (tier, estimate, upper, points, status) == (
            cost_table.TIERS[row['tier']], row['browser_s_estimate'], row['browser_s_upper'], row['mesh_points_max'], row['status'])
        assert edge is None or edge > 0
    assert embedded()['tiers'] == source['tiers']
    assert embedded()['ratio'] == {'median': source['pyodide_ratio']['median'], 'max': source['pyodide_ratio']['max']}


def test_module_stays_small():
    assert len(cost_table.TARGET.read_bytes()) < 32 * 1024


def test_every_template_searches_to_half_the_tolerance_unless_the_request_names_one():
    """The adapter rule that ui/search-advice.js searchTolerances mirrors."""
    text = (ROOT / 'workbench/ui/search-advice.js').read_text(encoding='utf-8')
    assert 'search_tolerance: explicit ? design.search_tolerance : tolerance / 2' in text
    cost_table.default_edges(set())     # puts the adapter on the path
    import engine
    measure = cost_table.load_measure()
    seen = 0
    for row in engine.catalog()['templates']:
        if not row['search_variables']:
            continue
        request, _ = measure.requests(engine, row['template'], 'search')
        request = dict(request, design=dict(request['design'], tolerance=.2))
        # An automatic-mesh search also asks for the refined-mesh correction (REFINED_ROOT).
        assert engine.design_inputs(request, engine.document(request))[-1] == dict(search_tolerance=.1, refinement=engine.REFINED_ROOT), row['template']
        for named in (.2, .05):
            explicit = dict(request, design=dict(request['design'], search_tolerance=named))
            assert engine.design_inputs(explicit, engine.document(explicit))[-1] == dict(search_tolerance=named, refinement=engine.REFINED_ROOT), row['template']
        seen += 1
    assert seen >= 48


def test_the_time_limit_and_the_retry_templates_match_the_desktop_and_the_adapter():
    """ui/browser-transport.js limitSeconds mirrors desktop/main.py limit_seconds, and
    ui/cost.js RETRY_SEARCH_TEMPLATES mirrors the adapter's COARSER_ON_POINT_LIMIT."""
    browser = (ROOT / 'workbench/ui/browser-transport.js').read_text(encoding='utf-8')
    short, long = map(int, re.search(r'export const LIMIT_SECONDS = (\d+), LONG_LIMIT_SECONDS = (\d+);', browser).groups())
    actions = set(re.findall(r"'([a-z-]+)'", re.search(r'const LONG_ACTIONS = new Set\(\[(.*?)\]\)', browser).group(1)))
    saved = set(re.findall(r"'([a-z-]+)'", re.search(r'SAVED_ACTIONS = new Set\(\[(.*?)\]\)', browser).group(1)))
    schema = re.search(r'const LONG_SCHEMA = /\^(.*)\$/;', browser).group(1).replace('\\/', '/')
    sys.path.insert(0, str(ROOT / 'workbench/desktop'))
    import main
    assert (short, long) == (main.LIMIT_SECONDS, main.LONG_LIMIT_SECONDS) == (300, 900)
    assert actions == set(main.LONG_ACTIONS) and saved == set(main.SAVED_ACTIONS)
    assert schema == main.LONG_SCHEMA.pattern
    for name in sorted(saved):
        for doc, limit in (({'schema': 'sipi.impedance-design/6'}, 900), ({'schema': 'sipi.yield/1'}, 900),
                           ({'schema': 'sipi.template-section/2'}, 300), ([], 300)):
            assert main.limit_seconds({'action': name, 'text': json.dumps(doc)}) == limit, (name, doc)
        assert main.limit_seconds({'action': name, 'text': 'not json'}) == 300
    assert main.limit_seconds({'action': 'design'}) == main.limit_seconds({'action': 'study'}) == 900
    assert main.limit_seconds({'action': 'analyze'}) == main.limit_seconds(None) == 300
    assert main.limit_message(300) == 'Calculation exceeded the five-minute limit.'
    assert main.limit_message(900) == 'Calculation exceeded the fifteen-minute limit.'
    text = (ROOT / 'workbench/ui/cost.js').read_text(encoding='utf-8')
    templates = set(re.findall(r"'([a-z_]+)'", re.search(r'RETRY_SEARCH_TEMPLATES = new Set\(\[(.*?)\]\)', text).group(1)))
    cost_table.default_edges(set())     # puts the adapter on the path
    import engine
    assert templates == set(engine.COARSER_ON_POINT_LIMIT)
