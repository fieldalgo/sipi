"""Opening a `sipi run` receipt in the workbench without running it."""
import copy
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import execute  # noqa: E402
from sipi.execution_request import SavedExecutionRequest  # noqa: E402
from sipi.template_document import TemplateSectionDocument  # noqa: E402


def receipt(result=None, status='complete'):
    text = TemplateSectionDocument('stripline', dict(width=.0005, plane_spacing=.001, eps_r=4.0),
                                   schema='sipi.template-section/1').dumps()
    request = SavedExecutionRequest(text).to_dict()
    # A receipt shaped like SavedExecutionRequest.run(); the result itself is not re-checked.
    return dict(schema='sipi.execution-receipt/1', request=request,
                execution=dict(schema='sipi.execution/1', input=copy.deepcopy(request['input']), status=status,
                               result=result if result is not None else dict(z0_ohm=50.0), error=None))


def test_a_consistent_receipt_opens_with_its_result_and_identity():
    data = receipt()
    out = execute(dict(action='receipt-open', text=json.dumps(data)))
    assert out['consistent'] is True and all(out['checks'].values())
    assert out['request_id'] == data['request']['request_id']
    assert out['input_schema'] == 'sipi.template-section/1' and out['template'] == 'stripline'
    assert out['status'] == 'complete' and out['result'] == dict(z0_ohm=50.0)


def test_an_edited_input_no_longer_loads():
    data = receipt()
    data['request']['input']['parameters']['width'] = .0006
    with pytest.raises(ValueError, match='do not match'):
        execute(dict(action='receipt-open', text=json.dumps(data)))


@pytest.mark.parametrize('edit', ['controls', 'request_id', 'execution_input'])
def test_edited_receipts_are_reported_not_trusted(edit):
    data = receipt()
    changed = copy.deepcopy(data)
    if edit == 'controls':
        changed['request']['controls']['max_evaluations'] = 64
    elif edit == 'request_id':
        changed['request']['request_id'] = '0' * 64
    else:
        changed['execution']['input']['parameters']['width'] = .0006
    out = execute(dict(action='receipt-open', text=json.dumps(changed)))
    assert out['consistent'] is False
    assert not out['checks']['execution_input' if edit == 'execution_input' else 'request_id']


@pytest.mark.parametrize('text', ['{}', '{"schema":"sipi.execution/1"}', '{"schema":"sipi.execution-receipt/1"}',
                                  '{"schema":"sipi.execution-receipt/1","request":{},"execution":{"schema":"sipi.execution/1"}}',
                                  '{"a": NaN}', ' ' * (2 * 1024 * 1024 + 1)],
                         ids=['empty', 'bare-execution', 'no-parts', 'no-controls', 'nonfinite', 'oversized'])
def test_other_files_are_refused(text):
    with pytest.raises(ValueError):
        execute(dict(action='receipt-open', text=text))
    with pytest.raises(ValueError):
        execute(dict(action='receipt-open', text='{}', extra=1))
