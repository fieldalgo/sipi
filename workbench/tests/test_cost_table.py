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


def test_half_search_tolerance_templates_match_the_adapter():
    """ui/search-advice.js names the templates the adapter searches to tolerance / 2."""
    text = (ROOT / 'workbench/ui/search-advice.js').read_text(encoding='utf-8')
    listed = set(re.findall(r"'([a-z_]+)'", re.search(r'HALF_SEARCH_TOLERANCE = new Set\(\[(.*?)\]\)', text, re.S).group(1)))
    cost_table.default_edges(set())     # puts the adapter on the path
    import engine
    measure = cost_table.load_measure()
    half = set()
    for row in engine.catalog()['templates']:
        if not row['search_variables']:
            continue
        request, _ = measure.requests(engine, row['template'], 'search')
        request = dict(request, design=dict(request['design'], tolerance=.2))
        options = engine.design_inputs(request, engine.document(request))[-1]
        if options.get('search_tolerance', .2) < .2:
            half.add(row['template'])
    assert listed == half
