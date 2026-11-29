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
