"""Write the design documents the adapter saved before the search defaults changed.

Run once with the adapter of commit faeccb8 (the last one that searched most templates
to the full tolerance and used the earlier automatic search mesh everywhere):

    PYTHONPATH=src:<engine packages> python workbench/tests/saved_design_search_default_cases.py OUT.json

For every template with a guided form it saves the width search the form sent then:
the catalog starting values, no explicit mesh, no search tolerance, tolerance 0.1 ohm.
Each record keeps the saved text and its request identity. test_saved_controls.py
reopens these texts with the current adapter; do not regenerate the file with a later
adapter, because its purpose is to hold what the earlier one wrote.
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'workbench/desktop'))


def main(out):
    import engine
    from sipi.execution_request import SavedExecutionRequest
    spec = importlib.util.spec_from_file_location('web_cost_measure', ROOT / 'tools/web_cost/measure.py')
    measure = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(measure)
    records = []
    for row in engine.catalog()['templates']:
        name = row['template']
        if name not in engine.TEMPLATES or not row['search_variables']:
            continue
        request, _ = measure.requests(engine, name, 'search', target=100. if name in engine.PAIR_TEMPLATES else 50.)
        request = {key: value for key, value in request.items() if key in ('template', 'parameters', 'design')}
        text = engine.execute(dict(request, action='design-document'))['document_text']
        records.append(dict(template=name, request_id=SavedExecutionRequest(text).request_id, text=text))
    Path(out).write_text(json.dumps(dict(adapter='workbench/desktop/engine.py at faeccb8', records=records),
                                    ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return len(records)


if __name__ == '__main__':
    print(main(sys.argv[1]))
