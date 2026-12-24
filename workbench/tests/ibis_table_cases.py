"""Inputs and native outputs for the web IBIS and table checks (test_ibis_table_adapter.py and
the browser drivers ibis-browser.mjs and table-browser.mjs).

Preregistered criteria: the web texts equal the native `sipi table` CLI output byte for byte
(import: the CLI output is the document text and a newline); IBIS summaries and drafts equal
the native sipi.ibis functions. Inputs: the stackup documents of tests/sipi/test_table_exchange.py,
the hand-written table of docs/packages/sipi/table_exchange.md, one `sipi run` receipt, the
IPC-2581 example of tests/sipi/test_stackup_formats.py and the synthetic IBIS files of
tests/sipi/test_ibis.py and docs/packages/sipi/ibis.md (no vendor files: they are licensed).

  python workbench/tests/ibis_table_cases.py OUT.json    writes the cases for the browser drivers
"""
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests' / 'sipi'))
sys.path.insert(0, str(ROOT / 'tests' / 'docs'))

from sipi import cli  # noqa: E402

DOC_TABLE = """#sipi-table,stackup/1
# 2-layer microstrip, values from the laminate datasheet

[layers]
name,thickness[um],eps_r,tan_delta
air,500,1,0
substrate,500,4,0.02

[traces]
name,x[mm],width[um],layer,face,thickness[um],ground
signal,0,400,substrate,top,35,false

[box]
key,value,unit
width,2,mm
bottom,ground
top,open
sides,open
layer_order,top-down
"""

DOC_IBIS = """[IBIS Ver] 7.1
[File Name] demo.ibs
[Component] DEMO
[Package]
R_pkg 0.25 0.2 0.3
L_pkg 2.0nH 1.5nH 2.5nH
C_pkg 0.5pF 0.4pF 0.6pF
[Pin] signal_name model_name R_pin L_pin C_pin
1 DQ0 drv NA NA NA
[Model] drv
Model_type Output
C_comp 1.5pF 1.2pF 1.8pF
[Voltage Range] 1.8V 1.7V 1.9V
[Pulldown]
-0.5 -25mA -20mA -30mA
 0.0   0     0      0
 0.5  25mA  20mA   30mA
[Ramp]
dV/dt_r 1.08/0.12n 1.0/0.15n 1.2/0.1n
dV/dt_f 1.08/0.11n 1.0/0.14n 1.2/0.1n
R_load = 50
[End]
"""

EXPORT_OPTIONS = [dict(), dict(length_unit='um', frequency_unit='GHz'), dict(length_unit='mil', layer_order='bottom-up')]


def _cli(args, data, binary=False):
    """Run `sipi table ...` in this process on data and return its output text."""
    with tempfile.TemporaryDirectory() as folder:
        source, target = Path(folder, 'in'), Path(folder, 'out')
        source.write_bytes(data.encode('utf-8'))
        code = cli.main([*args[:2], str(source), *args[2:], '--output', str(target)])
        if code != 0:
            raise RuntimeError(f'sipi {" ".join(args)} exited {code}')
        return target.read_bytes().decode('utf-8')


def table_cases():
    from test_table_exchange import round_trip_documents
    documents = [d.dumps() for d in round_trip_documents()]
    cases = dict(imports=[], exports=[], results=[], ipc2581=[])
    tables = [DOC_TABLE] + [_cli(['table', 'export', '--length-unit', 'mm'], d) for d in documents]
    for text in tables:
        cases['imports'].append(dict(text=text, cli=_cli(['table', 'import'], text)))
    for i, doc in enumerate(documents):
        options = EXPORT_OPTIONS[i % len(EXPORT_OPTIONS)]
        args = ['table', 'export'] + [x for k, v in options.items() for x in (f'--{k.replace("_", "-")}', v)]
        cases['exports'].append(dict(text=doc, options=options, cli=_cli(args, doc)))
    receipt = _receipt()
    cases['results'].append(dict(text=receipt, section=None, cli=_cli(['table', 'results'], receipt)))
    cases['results'].append(dict(text=receipt, section='propagation',
                                 cli=_cli(['table', 'results', '--section', 'propagation'], receipt)))
    from test_stackup_formats import IPC
    cases['ipc2581'].append(dict(text=IPC, length_unit='um', cli=_cli(['table', 'ipc2581'], IPC)))
    cases['ipc2581'].append(dict(text=IPC, length_unit='mm', cli=_cli(['table', 'ipc2581', '--length-unit', 'mm'], IPC)))
    return cases


def _receipt():
    """The `sipi run` receipt of a small perfect-conductor line (one field solve, about a second)."""
    from test_table_exchange import round_trip_documents
    from sipi.execution_request import SavedExecutionRequest
    line = next(d for d in round_trip_documents() if d.to_dict().get('conductor') == {'kind': 'perfect'})
    receipt = SavedExecutionRequest(line.dumps(), max_input_bytes=262144, max_evaluations=128, diagnostics=[]).run()
    return json.dumps(receipt, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + '\n'


def ibis_cases():
    from test_ibis import synthetic
    from sipi.ibis import edge_times, eye_tx_draft, loads_ibis, output_resistance, package_draft
    from sipi.assembly_document import NetworkAssemblyDocument
    out = []
    for name, text, component, pin in [('synthetic', synthetic(), 'SYNTH', '1'), ('synthetic-comment', synthetic('!'), 'SYNTH', '1'),
                                       ('ibis.md', DOC_IBIS, 'DEMO', '1')]:
        data = loads_ibis(text)
        models = {}
        for model_name, model in data.models.items():
            corners = {}
            for corner in ('typ', 'min', 'max'):
                row = {}
                try:
                    times = edge_times(model, corner)
                    row['ramp_rise_s'], row['ramp_fall_s'] = times['ramp']['rise'], times['ramp']['fall']
                    row['waveforms'] = [w['t20_80_s'] for w in times['waveforms']]
                except ValueError:
                    pass
                for table in ('Pulldown', 'Pullup'):
                    if table in model.vi:
                        try:
                            row[f'{table.lower()}_ohm'] = output_resistance(model, table, corner)
                        except ValueError:
                            pass
                corners[corner] = row
            tx = {}
            for source in ('ramp', 'waveform'):
                try:
                    tx[source] = eye_tx_draft(model, 'typ', source, 'rise')['tx']['rise']['t20_80_s']
                except ValueError:
                    tx[source] = None
            models[model_name] = dict(corners=corners, tx_typ_rise=tx)
        frequency = [0., 1e9, 5e9]
        draft = package_draft(data, component, frequency, pin=pin)
        package = NetworkAssemblyDocument.from_dict(draft['document']).dumps()
        out.append(dict(name=name, text=text, component=component, pin=pin, frequency_hz=frequency,
                        models=models, package_text=package, package_validate=_validate(package)))
    return out


def _validate(text):
    with tempfile.TemporaryDirectory() as folder:
        source, target = Path(folder, 'in.json'), Path(folder, 'out.json')
        source.write_text(text, encoding='utf-8')
        assert cli.main(['validate', str(source), '--output', str(target)]) == 0
        return target.read_text(encoding='utf-8')


def all_cases():
    return dict(table=table_cases(), ibis=ibis_cases())


if __name__ == '__main__':
    Path(sys.argv[1]).write_text(json.dumps(all_cases(), allow_nan=False), encoding='utf-8')
    print(sys.argv[1])
