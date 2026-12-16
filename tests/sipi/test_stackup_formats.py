# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Workbook (.xlsx) form of sipi tables and the IPC-2581 stackup draft reader."""
import io
import json
import os
import re
import sys

import pytest

from sipi import cli
from sipi.execution import execute_saved
from sipi.stackup_formats import (json_to_stackup_xlsx, read_ipc2581_stackup, stackup_xlsx_to_json,
                                  table_to_xlsx, xlsx_to_table)
from sipi.table_exchange import (TableError, json_to_stackup_table, receipt_to_result_table,
                                 stackup_table_to_json)
from test_execution import cross
from test_table_exchange import round_trip_documents


def openpyxl():
    # A test dependency (sipi[test]); CI requires it like the reference tools.
    if os.environ.get('OPENPHYSICS_REQUIRE_CROSSCHECK') == '1':
        import openpyxl as module
        return module
    return pytest.importorskip('openpyxl')


@pytest.mark.parametrize('index', range(14))
def test_csv_workbook_csv_is_identical_for_every_exported_document(index):
    openpyxl()
    doc = round_trip_documents()[index]
    for unit in ('m', 'mm', 'um', 'mil', 'in'):
        for frequency in ('Hz', 'GHz'):
            text = json_to_stackup_table(doc.dumps(), length_unit=unit, frequency_unit=frequency)
            book = table_to_xlsx(text)
            assert xlsx_to_table(book) == text
            assert stackup_xlsx_to_json(book) == doc.dumps()
    assert stackup_xlsx_to_json(json_to_stackup_xlsx(doc.dumps(), length_unit='mil')) == doc.dumps()


def test_result_tables_and_sheet_layout():
    xl = openpyxl()
    text = receipt_to_result_table(json.dumps(execute_saved(cross().dumps())))
    book = table_to_xlsx(text)
    assert xlsx_to_table(book) == text
    loaded = xl.load_workbook(io.BytesIO(book))
    assert loaded.sheetnames == ['sipi', 'matrices', 'modes']
    assert [c.value for c in loaded['sipi'][1]] == ['#sipi-table', 'result/1']
    # Short numbers are spreadsheet numbers; 17-digit values stay text so no digit is lost.
    layers = xl.load_workbook(io.BytesIO(table_to_xlsx(json_to_stackup_table(cross().dumps(), length_unit='um'))))['layers']
    assert [c.value for c in layers[2]] == ['air', 500, '1.0', '0.0']  # '1.0' would read back as '1'
    mil = xl.load_workbook(io.BytesIO(table_to_xlsx(json_to_stackup_table(cross().dumps(), length_unit='mil'))))['layers']
    assert mil['B2'].value == '19.68503937007874' and isinstance(mil['B2'].value, str)


def hand_book(xl, *, formula=False, bad_thickness=False):
    book = xl.Workbook()
    first = book.active
    first.title = 'sipi'
    first.append(['#sipi-table', 'stackup/1'])
    first.append(['# typed in a spreadsheet'])
    layers = book.create_sheet('layers')
    layers.append(['name', 'thickness[um]', 'eps_r', 'tan_delta'])
    layers.append(['air', 500, 1, 0])
    layers.append(['substrate', 0 if bad_thickness else 500, 4, 0.02])
    traces = book.create_sheet('traces')
    traces.append(['name', 'x[mm]', 'width[um]', 'layer', 'face', 'thickness[um]', 'ground'])
    traces.append(['signal', 0, '=200*2' if formula else 400, 'substrate', 'top', 100, False])
    box = book.create_sheet('box')
    for row in (['key', 'value', 'unit'], ['width', 2, 'mm'], ['bottom', 'ground'], ['top', 'open'],
                ['sides', 'open'], ['layer_order', 'top-down']):
        box.append(row)
    mesh = book.create_sheet('mesh')
    for row in (['key', 'value', 'unit'], ['edge_size', 20, 'um'], ['far_size', 0.2, 'mm'], ['grade', 0.2]):
        mesh.append(row)
    stream = io.BytesIO(); book.save(stream)
    return stream.getvalue()


def test_hand_made_workbook_imports_and_errors_name_sheet_and_row():
    xl = openpyxl()
    assert stackup_xlsx_to_json(hand_book(xl)) == cross().dumps()  # Excel FALSE is false
    with pytest.raises(TableError, match="sheet 'layers' row 3: \\[layers\\] layer 'substrate': thickness must be > 0"):
        stackup_xlsx_to_json(hand_book(xl, bad_thickness=True))
    with pytest.raises(TableError, match="sheet 'traces' row 2: formulas are not read"):
        stackup_xlsx_to_json(hand_book(xl, formula=True))
    renamed = xl.load_workbook(io.BytesIO(hand_book(xl)))
    renamed['sipi'].title = 'Sheet1'
    stream = io.BytesIO(); renamed.save(stream)
    with pytest.raises(TableError, match="first worksheet must be named 'sipi'"):
        stackup_xlsx_to_json(stream.getvalue())
    with pytest.raises(TableError, match='not an .xlsx workbook'):
        stackup_xlsx_to_json(b'#sipi-table,stackup/1\r\n')


def test_missing_openpyxl_gives_an_install_hint(monkeypatch):
    monkeypatch.setitem(sys.modules, 'openpyxl', None)
    with pytest.raises(ImportError, match=r"optional extra: pip install 'sipi\[xlsx\]'"):
        table_to_xlsx(json_to_stackup_table(cross().dumps()))
    source = json_to_stackup_table(cross().dumps())
    assert stackup_table_to_json(source) == cross().dumps()  # CSV needs nothing extra


def test_cli_xlsx_import_export_and_results(tmp_path, capsys):
    openpyxl()
    source = tmp_path / 'line.json'
    source.write_text(cross().dumps(), encoding='utf-8')
    book = tmp_path / 'stackup.xlsx'
    assert cli.main(['table', 'export', str(source), '--length-unit', 'um', '--output', str(book)]) == 0
    assert book.read_bytes()[:2] == b'PK'
    back = tmp_path / 'back.json'
    assert cli.main(['table', 'import', str(book), '--output', str(back)]) == 0
    assert back.read_text(encoding='utf-8') == cross().dumps() + '\n'
    receipt = tmp_path / 'receipt.json'
    assert cli.main(['run', str(source), '--output', str(receipt)]) == 0
    assert cli.main(['table', 'results', str(receipt), '--format', 'xlsx', '--output', str(tmp_path / 'r.bin')]) == 0
    assert xlsx_to_table((tmp_path / 'r.bin').read_bytes()).startswith('#sipi-table,result/1')
    assert cli.main(['table', 'results', str(receipt), '--section', 'modes', '--output', str(tmp_path / 'm.xlsx')]) == 2
    assert '--section writes one plain CSV table' in capsys.readouterr().err
    assert cli.main(['table', 'export', str(source), '--bom', '--output', str(tmp_path / 'b.xlsx')]) == 2
    assert '--bom applies to CSV output only' in capsys.readouterr().err


IPC = """<?xml version="1.0" encoding="UTF-8"?>
<IPC-2581 revision="C" xmlns="http://webstds.ipc.org/2581">
  <Content roleRef="Owner"><FunctionMode mode="FABRICATION"/></Content>
  <LogisticHeader/>
  <Ecad name="synthetic">
    <CadHeader units="MILLIMETER">
      <Spec name="PREPREG_1080">
        <General type="MATERIAL"><Property text="synthetic prepreg"/></General>
        <Dielectric type="DIELECTRIC_CONSTANT"><Property value="3.8"/></Dielectric>
        <Dielectric type="LOSS_TANGENT"><Property value="0.018"/></Dielectric>
      </Spec>
      <Spec name="CORE">
        <Dielectric type="DIELECTRIC_CONSTANT"><Property value="4.2"/></Dielectric>
      </Spec>
      <Spec name="COPPER">
        <Conductor type="CONDUCTIVITY"><Property value="5.8e7" unit="SIEMENS/M"/></Conductor>
        <SurfaceFinish/>
      </Spec>
    </CadHeader>
    <CadData>
      <Layer name="TOP" layerFunction="SIGNAL" side="TOP" polarity="POSITIVE"/>
      <Layer name="PP1" layerFunction="DIELPREG" side="INTERNAL" polarity="POSITIVE"/>
      <Layer name="GND" layerFunction="PLANE" side="INTERNAL" polarity="POSITIVE"/>
      <Layer name="CORE1" layerFunction="DIELCORE" side="INTERNAL" polarity="POSITIVE"/>
      <Layer name="BOT" layerFunction="SIGNAL" side="BOTTOM" polarity="POSITIVE"/>
      <Layer name="SMT" layerFunction="SOLDERMASK" side="TOP" polarity="POSITIVE"/>
      <Stackup name="main" overallThickness="0.3875" whereMeasured="METAL">
        <StackupGroup name="all" thickness="0.3875">
          <StackupLayer layerOrGroupRef="CORE1" thickness="0.2" sequence="4"><SpecRef id="CORE"/></StackupLayer>
          <StackupLayer layerOrGroupRef="SMT" thickness="0.02" sequence="1"/>
          <StackupLayer layerOrGroupRef="TOP" thickness="0.035" sequence="2"><SpecRef id="COPPER"/></StackupLayer>
          <StackupLayer layerOrGroupRef="PP1" thickness="0.1" sequence="3"><SpecRef id="PREPREG_1080"/></StackupLayer>
          <StackupLayer layerOrGroupRef="GND" thickness="0.0175" sequence="3.5"><SpecRef id="COPPER"/></StackupLayer>
          <StackupLayer layerOrGroupRef="BOT" thickness="0.035" sequence="5"><SpecRef id="COPPER"/><Impedance/></StackupLayer>
        </StackupGroup>
      </Stackup>
      <Step name="pcb"/>
    </CadData>
  </Ecad>
</IPC-2581>
"""


def test_ipc2581_stackup_layers_values_and_reported_gaps():
    stackup = read_ipc2581_stackup(IPC)
    assert stackup.revision == 'C' and stackup.units == 'MILLIMETER' and stackup.stackup_name == 'main'
    names = [layer['name'] for layer in stackup.layers]
    assert names == ['TOP', 'PP1', 'GND', 'CORE1', 'BOT']   # by sequence; soldermask reported, not used
    pp1 = stackup.layers[1]
    assert pp1['kind'] == 'dielectric' and pp1['thickness_m'] == 1e-4 and pp1['eps_r'] == 3.8 and pp1['tan_delta'] == .018
    assert stackup.layers[0]['kind'] == 'conductor' and stackup.layers[0]['thickness_m'] == 3.5e-5
    assert stackup.layers[0]['conductivity_s_per_m'] == 5.8e7 and stackup.layers[2]['thickness_m'] == 1.75e-5
    assert set(stackup.unsupported) >= {
        'Content (outside the stackup)', 'LogisticHeader (outside the stackup)', 'CadData/Step',
        "Spec 'PREPREG_1080'/General@type=MATERIAL", "Spec 'COPPER'/SurfaceFinish",
        "layer 'SMT' with layerFunction SOLDERMASK (not a dielectric or conductor)", 'StackupLayer/Impedance'}
    assert stackup.missing == ('CORE1: tan_delta',)
    assert json.loads(json.dumps(stackup.to_dict()))['layers'][3]['eps_r'] == 4.2


def test_ipc2581_draft_needs_user_traces_then_imports():
    draft = read_ipc2581_stackup(IPC).to_table(length_unit='um')
    assert 'PP1,100,3.8,0.018' in draft and 'CORE1,200,4.2,\r\n' in draft
    assert '# copper TOP (SIGNAL), thickness 35 um: layer=PP1, face=top; set x and width' in draft
    assert '# missing: CORE1: tan_delta' in draft and '# not used: CadData/Step' in draft
    with pytest.raises(TableError):
        stackup_table_to_json(draft)   # incomplete on purpose
    # The user adds the air above the outer layer, the trace and the box, as for any microstrip.
    completed = (draft.replace('CORE1,200,4.2,', 'CORE1,200,4.2,0.02')
                 .replace('tan_delta\r\nPP1', 'tan_delta\r\nair,500,1,0\r\nPP1')
                 .replace('[traces]\r\nname,x[um],width[um],layer,face,thickness[um],ground\r\n',
                          '[traces]\r\nname,x[um],width[um],layer,face,thickness[um],ground\r\n'
                          'signal,0,120,PP1,top,35,false\r\n')
                 .replace('layer_order,top-down', 'width,3000,um\r\nbottom,ground\r\ntop,open\r\n'
                          'sides,open\r\nlayer_order,top-down'))
    document = json.loads(stackup_table_to_json(completed))
    assert [l['name'] for l in document['layers']] == ['CORE1', 'PP1', 'air']
    assert document['traces'][0]['y'] == 2e-4 + 1e-4 and document['traces'][0]['thickness'] == 3.5e-5


@pytest.mark.parametrize('text,message', [
    (IPC.replace('<?xml version="1.0" encoding="UTF-8"?>', '<?xml version="1.0"?>\n<!DOCTYPE x [<!ENTITY a "b">]>'), 'DTD or entity'),
    (IPC.replace('</IPC-2581>', ''), 'not well-formed'),
    (IPC.replace('IPC-2581 revision', 'Other revision').replace('</IPC-2581>', '</Other>'), 'root element must be IPC-2581'),
    (IPC.replace('units="MILLIMETER"', 'units="FURLONG"'), "units 'FURLONG' not supported"),
    (IPC.replace('<Step name="pcb"/>', '<Stackup name="alt"><StackupGroup/></Stackup>'), 'select one Stackup by name'),
    (IPC.replace('thickness="0.1"', 'thickness="-0.1"'), 'thickness must be positive'),
    (IPC.replace('value="3.8"', 'value="high"'), 'value is not a number'),
])
def test_ipc2581_rejections(text, message):
    with pytest.raises(ValueError, match=message):
        read_ipc2581_stackup(text)


def test_ipc2581_named_stackup_inch_units_and_cli(tmp_path, capsys):
    two = IPC.replace('<Step name="pcb"/>', '<Stackup name="alt"><StackupGroup/></Stackup>')
    assert read_ipc2581_stackup(two, stackup='main').stackup_name == 'main'
    inch = read_ipc2581_stackup(IPC.replace('units="MILLIMETER"', 'units="INCH"'))
    assert inch.layers[1]['thickness_m'] == 0.1*0.0254
    source = tmp_path / 'board.xml'
    source.write_text(IPC, encoding='utf-8')
    target = tmp_path / 'draft.csv'
    assert cli.main(['table', 'ipc2581', str(source), '--output', str(target)]) == 0
    err = capsys.readouterr().err
    assert 'sipi: ipc2581: missing: CORE1: tan_delta' in err and 'not used: CadData/Step' in err
    assert target.read_text(encoding='utf-8').startswith('#sipi-table,stackup/1')


@pytest.mark.parametrize('text,message', [
    (IPC.replace('<Ecad name="synthetic">', '<Ecad name="other"/><Ecad name="synthetic">'),
     'expected exactly one Ecad element'),
    (IPC.replace('<CadData>', '<CadHeader units="MILLIMETER"/><CadData>'),
     'expected one CadHeader and one CadData in Ecad'),
    (IPC.replace('value="3.8"', 'value="inf"'), "Spec 'PREPREG_1080' DIELECTRIC_CONSTANT: value must be finite"),
    (IPC.replace('<StackupGroup name="all" thickness="0.3875">', '<StackupGroup name="all">')
        .replace(re.search(r'<StackupGroup name="all" thickness="0.3875">(.*?)</StackupGroup>', IPC, re.S).group(1), ''),
     'the Stackup has no StackupLayer elements'),
    (IPC.replace('layerOrGroupRef="SMT"', 'layerOrGroupRef=""'), 'StackupLayer needs layerOrGroupRef'),
    (IPC.replace('thickness="0.1"', 'thickness="0,1"'), "layer 'PP1': thickness '0,1' is not a number"),
])
def test_ipc2581_more_rejections(text, message):
    with pytest.raises(ValueError, match=message):
        read_ipc2581_stackup(text)


def test_ipc2581_reports_what_it_did_not_use_or_find():
    # Each change is reported and the rest of the stackup is still read.
    text = (IPC.replace('revision="C"', 'revision="A"')
            .replace('<CadData>', '<CadData><Profile/>')
            .replace('<CadHeader units="MILLIMETER">', '<CadHeader units="MILLIMETER"><Color/>')
            .replace('</CadHeader>', '</CadHeader><Bom/>')
            .replace('<StackupGroup name="all"', '<StackupImpedance/><StackupGroup name="all"')
            .replace('<StackupLayer layerOrGroupRef="SMT"', '<Drill/><StackupLayer layerOrGroupRef="SMT"')
            .replace('<Layer name="CORE1" layerFunction="DIELCORE" side="INTERNAL" polarity="POSITIVE"/>', '')
            .replace('<SpecRef id="PREPREG_1080"/>', '<SpecRef id="PREPREG_2116"/>'))
    stackup = read_ipc2581_stackup(text.encode('utf-8'))
    assert {"revision 'A' (read as B/C)", 'CadHeader/Color', 'Ecad/Bom', 'CadData/Profile',
            'Stackup/StackupImpedance', 'StackupGroup/Drill',
            "layer 'CORE1' with layerFunction ? (not a dielectric or conductor)"} <= set(stackup.unsupported)
    assert {'CORE1: Layer layerFunction', "PP1: Spec 'PREPREG_2116'", 'PP1: eps_r',
            'PP1: tan_delta'} <= set(stackup.missing)
    assert [layer['name'] for layer in stackup.layers] == ['TOP', 'PP1', 'GND', 'BOT']
    with pytest.raises(TypeError, match='IPC-2581 input must be text or UTF-8 bytes'):
        read_ipc2581_stackup(None)
    with pytest.raises(ValueError, match='length_unit must be one of'):
        stackup.to_table(length_unit='furlong')


def test_ipc2581_draft_leaves_a_missing_thickness_empty():
    # The reader reports a StackupLayer without thickness in `missing`; the
    # draft then leaves the cell empty, as it does for a missing Dk or Df,
    # instead of failing to write. Import refuses the row until it is filled.
    no_dielectric = read_ipc2581_stackup(IPC.replace(' thickness="0.1" sequence="3"', ' sequence="3"'))
    assert "layer 'PP1': thickness" in no_dielectric.missing
    draft = no_dielectric.to_table(length_unit='um')
    assert 'PP1,,3.8,0.018\r\n' in draft and "# missing: layer 'PP1': thickness" in draft
    with pytest.raises(TableError, match=r'\[layers\] row is missing thickness'):
        stackup_table_to_json(draft.replace('CORE1,200,4.2,', 'CORE1,200,4.2,0.02')
                              .replace('layer_order,top-down', 'width,3000,um\r\nbottom,ground\r\n'
                                       'top,open\r\nsides,open\r\nlayer_order,top-down'))
    no_copper = read_ipc2581_stackup(IPC.replace(' thickness="0.035" sequence="2"', ' sequence="2"'))
    draft = no_copper.to_table(length_unit='um')
    assert '# copper TOP (SIGNAL), thickness missing: layer=PP1, face=top; set x and width' in draft


@pytest.mark.parametrize('value', ['x', '', '3,5', 'nan'])
def test_ipc2581_sequence_must_be_a_number_naming_the_layer(value):
    # A sequence that is not a number (NaN included: it has no order) is refused
    # with the layer and the value, instead of float()'s bare "could not convert
    # string to float" or a silently undefined order.
    text = IPC.replace('sequence="3.5"', f'sequence="{value}"')
    with pytest.raises(ValueError) as info:
        read_ipc2581_stackup(text)
    assert str(info.value) == f"StackupLayer 'GND': sequence {value!r} is not a number"


def test_ipc2581_infinite_sequence_still_orders_last():
    # Unchanged behaviour: an infinite sequence is a number and sorts after the others.
    names = [layer['name'] for layer in read_ipc2581_stackup(IPC.replace('sequence="3.5"', 'sequence="inf"')).layers]
    assert names == ['TOP', 'PP1', 'CORE1', 'BOT', 'GND']
