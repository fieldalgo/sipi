"""`sipi table` (CSV) and IBIS reading through the web adapter, against the native CLI and
sipi.ibis (cases in ibis_table_cases.py). About 3 s; one small field solve for the receipt.

Preregistered: table texts byte-identical to `sipi table` (T1-T4), import -> export -> import
gives the same document (T5); IBIS edge times, output resistance and the tx draft equal the
native functions (I1), the package draft is the canonical sipi.network-assembly/1 that
`sipi validate` writes (I2).
"""
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from engine import execute  # noqa: E402
import ibis_table_cases as cases  # noqa: E402

TABLE = cases.table_cases()
IBIS = cases.ibis_cases()


def test_the_frozen_inputs_equal_the_test_modules():
    # ibis_table_inputs.json holds the inputs so the generator runs without pytest; if a test
    # module changes them, refreeze: python workbench/tests/ibis_table_cases.py --freeze
    assert cases.frozen_inputs() == cases.live_inputs()


@pytest.mark.parametrize('case', TABLE['imports'], ids=lambda c: c['text'].splitlines()[1][:30])
def test_t1_import_equals_the_cli(case):
    assert execute(dict(action='table-import', text=case['text']))['document_text'] + '\n' == case['cli']


@pytest.mark.parametrize('case', TABLE['exports'], ids=lambda c: json.loads(c['text'])['schema'])
def test_t2_export_equals_the_cli(case):
    assert execute(dict(action='table-export', text=case['text'], **case['options']))['table_text'] == case['cli']


@pytest.mark.parametrize('case', TABLE['results'], ids=lambda c: str(c['section']))
def test_t3_results_equal_the_cli(case):
    reply = execute(dict(action='table-results', text=case['text'], **({'section': case['section']} if case['section'] else {})))
    assert reply['table_text'] == case['cli']
    if case['section'] is None:
        assert 'propagation' in reply['sections']


@pytest.mark.parametrize('case', TABLE['ipc2581'], ids=lambda c: c['length_unit'])
def test_t4_ipc2581_draft_equals_the_cli(case):
    reply = execute(dict(action='table-ipc2581', text=case['text'], length_unit=case['length_unit']))
    assert reply['table_text'] == case['cli']
    assert 'CORE1: tan_delta' in reply['missing'] and any('CadData/Step' in u for u in reply['unsupported'])


@pytest.mark.parametrize('case', TABLE['exports'], ids=lambda c: json.loads(c['text'])['schema'])
def test_t5_import_export_import_keeps_the_document(case):
    table = execute(dict(action='table-export', text=case['text'], **case['options']))['table_text']
    first = execute(dict(action='table-import', text=table))['document_text']
    again = execute(dict(action='table-import', text=execute(dict(action='table-export', text=first, **case['options']))['table_text']))
    assert first == case['text'] and again['document_text'] == first


@pytest.mark.parametrize('case', IBIS, ids=lambda c: c['name'])
def test_i1_ibis_summary_equals_sipi_ibis(case):
    reply = execute(dict(action='ibis-open', text=case['text']))
    assert json.loads(json.dumps(reply, allow_nan=False)) == reply
    for name, want in case['models'].items():
        got = reply['models'][name]['corners']
        for corner, row in want['corners'].items():
            edges = got[corner].get('edges', {})
            if 'ramp_rise_s' in row:
                assert edges['ramp_rise_s'] == row['ramp_rise_s'] and edges['ramp_fall_s'] == row['ramp_fall_s']
                assert [w['t20_80_s'] for w in edges['waveforms']] == row['waveforms']
            for key in ('pulldown_ohm', 'pullup_ohm'):
                if key in row:
                    assert got[corner][key] == row[key]
        for source, value in want['tx_typ_rise'].items():
            if value is None:
                with pytest.raises(ValueError):
                    execute(dict(action='ibis-tx', text=case['text'], model=name, corner='typ', source=source, edge='rise'))
            else:
                tx = execute(dict(action='ibis-tx', text=case['text'], model=name, corner='typ', source=source, edge='rise'))['tx']
                assert tx == dict(model='builtin', rise=dict(kind='gaussian', t20_80_s=value), ffe=None)
    assert reply['components'][case['component']]['pins'][0]['pin'] == case['pin']


@pytest.mark.parametrize('case', IBIS, ids=lambda c: c['name'])
def test_i2_package_draft_is_the_validated_canonical_document(case):
    reply = execute(dict(action='ibis-package', text=case['text'], component=case['component'], pin=case['pin'],
                         frequency_hz=case['frequency_hz']))
    assert reply['status'] == 'draft-needs-review' and reply['review']
    assert reply['document_text'] == case['package_text']
    assert reply['document_text'] + '\n' == case['package_validate']


@pytest.mark.parametrize('request_, message', [
    (dict(action='table-import', text='a;b\n'), ''),
    (dict(action='table-import', text=' ' * (262144 + 1)), '256 KiB'),
    (dict(action='table-import', text=cases.DOC_TABLE, extra=1), 'raw text'),
    (dict(action='table-export', text='{}', length_unit='furlong'), ''),
    (dict(action='table-results', text='{}', section=3), ''),
    (dict(action='ibis-open', text='[IBIS Ver] 7.1\n'), ''),
    (dict(action='ibis-tx', text=cases.DOC_IBIS, model='none'), "no model 'none'"),
    (dict(action='ibis-package', text=cases.DOC_IBIS, component='DEMO', frequency_hz=[]), '1 to 5001'),
    (dict(action='ibis-package', text=cases.DOC_IBIS, component='NONE', frequency_hz=[1e9]), "no component 'NONE'"),
    (dict(action='ibis-other', text='x'), 'Unknown calculation action'),
])
def test_refusals(request_, message):
    with pytest.raises((ValueError, TypeError), match=message or None):
        execute(request_)
