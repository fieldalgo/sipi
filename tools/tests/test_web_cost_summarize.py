"""tools/web_cost/summarize.py: the committed cost table is rebuilt from the recorded
measurements, and --replace swaps rows of any operation."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / 'tools' / 'web_cost' / 'results'
spec = importlib.util.spec_from_file_location('web_cost_summarize', ROOT / 'tools' / 'web_cost' / 'summarize.py')
summarize = importlib.util.module_from_spec(spec)
spec.loader.exec_module(summarize)

# The command in docs/packages/sipi/web_cost.md (Reproduce).
COMMITTED = ['--native', str(RESULTS / 'native-main.json'), str(RESULTS / 'native-batch-1d0b647.json'),
             '--pyodide', str(RESULTS / 'pyodide.json'),
             '--replace-search', str(RESULTS / 'native-search-web-defaults-part-a.json'),
             str(RESULTS / 'native-search-web-defaults-part-b.json'),
             str(RESULTS / 'native-search-refined-root.json'),
             '--replace', str(RESULTS / 'native-cutout-catalog-2871637.json')]


def rows(path):
    return {(r['template'], r['operation']): r for r in json.loads(Path(path).read_text(encoding='utf-8'))['rows']}


def test_the_committed_table_is_rebuilt_from_the_recorded_measurements(tmp_path, capsys):
    out = tmp_path / 'cost-table.json'
    assert summarize.main(COMMITTED + ['--out', str(out)]) == 0
    capsys.readouterr()
    assert out.read_bytes() == (RESULTS / 'cost-table.json').read_bytes()


def test_replace_swaps_only_the_rows_it_names(tmp_path, capsys):
    before, after = tmp_path / 'before.json', tmp_path / 'after.json'
    summarize.main(COMMITTED[:-2] + ['--out', str(before)])
    summarize.main(COMMITTED + ['--out', str(after)])
    capsys.readouterr()
    old, new = rows(before), rows(after)
    assert set(old) == set(new)
    changed = {key for key in new if old[key] != new[key]}
    assert changed == {('cutout_reference_microstrip', op) for op in ('analyze', 'lossy', 'search')}
    assert old['cutout_reference_microstrip', 'analyze']['status'] == 'error'
    analyze = new['cutout_reference_microstrip', 'analyze']
    assert analyze['status'] == 'complete' and analyze['tier'] == 'moderate' and analyze['mesh_points_max'] == 30098
    assert new['cutout_reference_microstrip', 'lossy']['status'] == 'error'
    assert new['cutout_reference_microstrip', 'search']['status'] == 'not offered'


def test_replace_takes_one_record_per_template_and_operation_in_each_file(tmp_path):
    data = json.loads((RESULTS / 'native-cutout-catalog-2871637.json').read_text(encoding='utf-8'))
    data['records'].append(dict(data['records'][0]))
    twice = tmp_path / 'twice.json'
    twice.write_text(json.dumps(data), encoding='utf-8')
    with pytest.raises(SystemExit, match='one record per template and operation'):
        summarize.main(COMMITTED[:-1] + [str(twice), '--out', str(tmp_path / 'x.json')])
