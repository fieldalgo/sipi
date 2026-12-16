# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""CSV stackup/result exchange: exact JSON round trips, units and rejections."""
import json
import math

import numpy as np
import pytest

from sipi import (CrossSection, CrossSectionDocument, Layer, LumpedNetworkDocument, PolygonTrace,
                  Trace, coupled_microstrip)
from sipi import cli
from sipi.constants import SPEED_OF_LIGHT
from sipi.dielectric import ConstantDielectric
from sipi.execution import execute_saved
from sipi.execution_request import SavedExecutionRequest
from sipi.line_model import TransmissionLineDocument
from sipi.table_exchange import (TableError, json_to_stackup_table, read_result_table,
                                 receipt_to_result_table, stackup_table_to_json)
from sipi.template_document import TemplateSectionDocument
from test_execution import cross, line, studies

UNITS = ['m', 'mm', 'um', 'mil', 'in']
LOWER_AIR_TEMPLATE = 'unbacked_coplanar'
LOWER_AIR_PARAMETERS = dict(width=.3e-3, gap=.15e-3, ground_width=.6e-3, substrate_height=.2e-3,
                            eps_r=4.1, thickness=35e-6)


def surface_line(roughness):
    return TransmissionLineDocument(cross(), [1e8, 2.5e9, 1e10], materials={}, length=.0254,
        conductor=dict(kind='surface', conductivity=5.8e7, relative_permeability=1.,
                       ground_thickness=35e-6, roughness=roughness),
        schema='sipi.transmission-line/2')


def tapered():
    data = cross().to_dict(); data['schema'] = 'sipi.cross-section/2'
    for trace in data['traces']:
        trace['top_width'] = trace['width'] * .8
    return CrossSectionDocument.from_dict(data)


def untapered_v2():
    data = cross().to_dict(); data['schema'] = 'sipi.cross-section/2'
    for trace in data['traces']:
        trace['top_width'] = trace['width']
    return CrossSectionDocument.from_dict(data)


def round_trip_documents():
    return [cross(), tapered(), untapered_v2(), CrossSectionDocument(cross().section),
            surface_line(dict(kind='smooth')), surface_line(dict(kind='hammerstad', rms_m=1e-6)),
            surface_line(dict(kind='groiss', rms_m=.4e-6)),
            surface_line(dict(kind='cannonball-huray', rz_10point_m=3e-6)),
            TransmissionLineDocument(cross(), [1e3, 2e3], materials={}, conductor={'kind': 'perfect'},
                                     length=.1, schema='sipi.transmission-line/2'),
            TemplateSectionDocument('stripline', dict(width=.2e-3, plane_spacing=.5e-3, eps_r=3.7,
                                                      thickness=17.5e-6, tan_delta=.01),
                                    schema='sipi.template-section/1'),
            # Default /2: resolved box_width/air_height (and lower_air_height) and box_rule v2.
            TemplateSectionDocument('stripline', dict(width=.2e-3, plane_spacing=.5e-3, eps_r=3.7,
                                                      thickness=17.5e-6, tan_delta=.01)),
            TemplateSectionDocument('microstrip', dict(width=.3e-3, substrate_height=.17e-3, eps_r=4.1,
                                                       thickness=35e-6, tan_delta=.02)),
            TemplateSectionDocument('microstrip', dict(width=.3e-3, substrate_height=.17e-3, eps_r=4.1,
                                                       thickness=35e-6, tan_delta=.02),
                                    schema='sipi.template-section/1'),
            TemplateSectionDocument(LOWER_AIR_TEMPLATE, LOWER_AIR_PARAMETERS)]


@pytest.mark.parametrize('index', range(14))
@pytest.mark.parametrize('length_unit', UNITS)
def test_json_table_json_is_byte_identical(index, length_unit):
    doc = round_trip_documents()[index]
    for frequency_unit in ('Hz', 'kHz', 'MHz', 'GHz'):
        for order in ('top-down', 'bottom-up'):
            table = json_to_stackup_table(doc.dumps(), length_unit=length_unit,
                                          frequency_unit=frequency_unit, layer_order=order)
            assert table.startswith('#sipi-table,stackup/1\r\n')
            assert stackup_table_to_json(table) == doc.dumps()


def test_exported_values_are_short_decimal_text():
    table = json_to_stackup_table(cross().dumps(), length_unit='um')
    assert 'substrate,500,4.0,0.02' in table and 'signal,0,400,500,100,false' in table
    assert ',0.0001' not in table and 'e-' not in table.split('[mesh]')[0]
    table = json_to_stackup_table(surface_line(dict(kind='smooth')).dumps(), frequency_unit='GHz')
    assert '\r\n0.1\r\n2.5\r\n10\r\n' in table


def hand(**overrides):
    parts = dict(
        layers='[layers]\nname,thickness[um],eps_r,tan_delta\nair,500,1,0\nsubstrate,500,4,0.02\n',
        traces='[traces]\nname,x[mm],width[um],y[um],thickness[um],ground\nsignal,0,400,500,100,false\n',
        box='[box]\nkey,value,unit\nwidth,2,mm\nbottom,ground\ntop,open\nsides,open\nlayer_order,top-down\n',
        mesh='[mesh]\nkey,value,unit\nedge_size,20,um\nfar_size,0.2,mm\ngrade,0.2\n')
    parts.update(overrides)
    return '#sipi-table,stackup/1\n# fabricator sheet\n' + '\n'.join(v for v in parts.values() if v)


def test_hand_written_units_equal_the_si_document():
    assert stackup_table_to_json(hand()) == cross().dumps()
    # Spreadsheet BOM, trailing empty cells, comments and blank rows are accepted.
    spreadsheet = hand().replace('\n', ',,\n').replace('#sipi-table,stackup/1,,', '﻿#sipi-table,stackup/1')
    assert stackup_table_to_json(spreadsheet) == cross().dumps()
    # Layer-face placement gives the same y as the explicit coordinate.
    placed = hand(traces='[traces]\nname,x[mm],width[um],layer,face,thickness[um],ground\n'
                         'signal,0,400,substrate,top,100,false\n')
    assert stackup_table_to_json(placed) == cross().dumps()
    bottom_up = hand(layers='[layers]\nname,thickness[um],eps_r,tan_delta\nsubstrate,500,4,0.02\nair,500,1,0\n',
                     box='[box]\nkey,value,unit\nwidth,2000,um\nbottom,ground\ntop,open\nsides,open\nlayer_order,bottom-up\n')
    assert stackup_table_to_json(bottom_up) == cross().dumps()


def test_decimal_unit_conversion_is_correctly_rounded():
    data = json.loads(stackup_table_to_json(hand(
        layers='[layers]\nname,thickness[mil],eps_r,tan_delta\nair,2,1,0\nsubstrate,3,4,0.02\n',
        traces='[traces]\nname,x[in],width[um],y[um],thickness[um],ground\nsignal,0,100,76.2,35,false\n')))
    assert [l['thickness'] for l in data['layers']] == [7.62e-05, 5.08e-05]
    assert data['traces'][0]['width'] == 1e-4 and 100*1e-6 != 1e-4  # naive float scaling would differ
    assert data['traces'][0]['thickness'] == 3.5e-05


def test_transmission_line_and_template_tables_from_hand_text():
    text = hand() + ('[line]\nkey,value,unit\nlength,1,in\nreference,50,ohm\n'
                     '[frequencies]\nfrequency[GHz]\n0.1\n2.5\n10\n'
                     '[conductor]\nkey,value,unit\nkind,surface\nconductivity,58,MS/m\n'
                     'relative_permeability,1\nground_thickness,35,um\nroughness,groiss\nroughness_rms,0.4,um\n')
    assert stackup_table_to_json(text) == surface_line(dict(kind='groiss', rms_m=.4e-6)).dumps()
    template = ('#sipi-table,stackup/1\n[template]\nkey,value,unit\ntemplate,stripline\nbox_rule,{}\n'
                'width,200,um\nplane_spacing,0.5,mm\neps_r,3.7\nthickness,17.5,um\ntan_delta,0.01,-\n')
    parameters = dict(width=.2e-3, plane_spacing=.5e-3, eps_r=3.7, thickness=17.5e-6, tan_delta=.01)
    for rule, schema in (('v1', 'sipi.template-section/1'), ('v2', 'sipi.template-section/2')):
        expected = TemplateSectionDocument('stripline', parameters, schema=schema)
        assert stackup_table_to_json(template.format(rule)) == expected.dumps()
    # Unresolved v2 boxes resolve exactly as the document does; the table keeps them.
    data = json.loads(stackup_table_to_json(template.format('v2')))
    assert data['box_rule'] == 'v2' and data['parameters']['box_width'] is not None
    assert data['parameters'] == TemplateSectionDocument('stripline', parameters).to_dict()['parameters']
    exported = json_to_stackup_table(json.dumps(data))
    assert 'box_rule,v2' in exported and 'box_width,' + repr(data['parameters']['box_width']) in exported


BAD = [
    ('', 'first row must be #sipi-table,stackup/1'),
    ('#sipi-table;stackup/1\n', 'semicolon CSV is not accepted'),
    ('#sipi-table,stackup/2\n[layers]\n', "unsupported table version 'stackup/2'"),
    (hand().replace('thickness[um],eps_r', 'thickness[oz],eps_r'), "line 4: [layers] thickness: unsupported unit 'oz' for length; allowed: m, mm, um, mil, in (oz is a copper weight"),
    (hand().replace('thickness[um],eps_r', 'thickness[μm],eps_r'), 'write um for micrometres'),
    (hand().replace('thickness[um],eps_r', 'thickness,eps_r'), "unsupported unit '' for length"),
    (hand().replace('air,500,1,0', 'air,"500,5",1,0'), "line 5: [layers] thickness: '500,5' is not a finite decimal number (use . as decimal point"),
    (hand().replace('air,500,1,0', 'air,nan,1,0'), "'nan' is not a finite decimal number"),
    (hand().replace('air,500,1,0', 'air,1e999,1,0'), 'value is out of range'),
    (hand().replace('air,500,1,0', 'air,0,1,0'), "line 5: [layers] layer 'air': thickness must be > 0"),
    (hand().replace('air,500,1,0', 'air,500,0.5,0'), "layer 'air': eps_r must be >= 1"),
    (hand().replace('tan_delta\n', 'tan_delta,dk\n'), "[layers] has unknown column 'dk'"),
    (hand().replace(',eps_r,tan_delta', ',eps_r'), '[layers] is missing column(s): tan_delta'),
    (hand().replace('air,500,1,0', 'air,500,1,0,7'), 'row has more cells than the header'),
    (hand().replace('signal,0,400,500,100,false', 'signal,0,400,500,100,no'), "expected true or false, not 'no'"),
    (hand().replace('layer_order,top-down\n', ''), '[box] is missing key(s): layer_order'),
    (hand().replace('layer_order,top-down', 'layer_order,top'), 'layer_order must be top-down or bottom-up'),
    (hand().replace('sides,open', 'sides,open\nsides,ground'), "[box] duplicate key 'sides'"),
    (hand().replace('sides,open', 'side,open'), "[box] unknown key 'side'"),
    (hand(traces='[traces]\nname,x[mm],width[um],thickness[um],ground\nsignal,0,400,100,false\n'), 'each trace needs y, or layer and face'),
    (hand(traces='[traces]\nname,x[mm],width[um],y[um],layer,face,thickness[um],ground\nsignal,0,400,500,air,top,100,false\n'), 'give either y or layer+face, not both'),
    (hand(traces='[traces]\nname,x[mm],width[um],layer,face,thickness[um],ground\nsignal,0,400,core,top,100,false\n'), "unknown layer 'core'"),
    (hand(traces='[traces]\nname,x[mm],width[um],y[um],thickness[um],ground\nsignal,0.9,400,500,100,false\n'), 'must lie strictly inside the side walls'),
    (hand(traces=''), 'missing [traces]'),
    (hand() + '[vias]\nkey,value\n', 'unknown section [vias]'),
    (hand() + '[layers]\n', 'duplicate section [layers]'),
    (hand() + '[line]\nkey,value,unit\nlength,1,in\nreference,50,ohm\n', 'missing [frequencies], [conductor]'),
    (hand() + '[line]\nkey,value,unit\nlength,1,in\nreference,50,ohm\n[frequencies]\nfrequency[GHz]\n1\n'
     '[conductor]\nkey,value,unit\nkind,perfect\nconductivity,58,MS/m\n', 'kind perfect takes no other keys'),
    (hand() + '[line]\nkey,value,unit\nlength,1,in\nreference,50,ohm\n[frequencies]\nfrequency[GHz]\n1\n'
     '[conductor]\nkey,value,unit\nkind,surface\nconductivity,58,MS/m\nrelative_permeability,1\n'
     'ground_thickness,35,um\nroughness,causal-huray\n', 'causal-huray lists: use JSON'),
    (hand() + '[line]\nkey,value,unit\nlength,1,in\nreference,50,ohm\n[frequencies]\nfrequency[ghz]\n1\n'
     '[conductor]\nkey,value,unit\nkind,perfect\n', 'unit names are case-sensitive: GHz'),
    (hand() + '[line]\nkey,value,unit\nlength,1,in\nreference,50,ohm\n[frequencies]\nfrequency[GHz]\n1\n'
     '[conductor]\nkey,value,unit\nkind,surface\nconductivity,58,MS/m\nrelative_permeability,1\n'
     'ground_thickness,35,um\nroughness,smooth\nroughness_rms,1,um\n', 'do not apply to roughness smooth'),
    ('#sipi-table,stackup/1\n[template]\nkey,value,unit\ntemplate,stripline\nwidth,200,um\n' + hand(), '[template] cannot be combined with [layers]'),
    ('#sipi-table,stackup/1\n[template]\nkey,value,unit\ntemplate,nonesuch\nbox_rule,v2\n', 'rejected by the template-section document: unsupported section template'),
    ('#sipi-table,stackup/1\n[template]\nkey,value,unit\ntemplate,stripline\nbox_rule,v2\nwidth,200,ohm\n', "unsupported unit 'ohm' for unitless"),
    ('#sipi-table,stackup/1\n[template]\nkey,value,unit\ntemplate,stripline\nwidth,200,um\n', 'needs a box_rule row: v1 (template-section/1) or v2'),
    ('#sipi-table,stackup/1\n[template]\nkey,value,unit\ntemplate,stripline\nbox_rule,v3\n', 'box_rule must be v1 or v2'),
    ('#sipi-table,stackup/1\nname,thickness\n', 'line 2: data before the first [section]'),
]


@pytest.mark.parametrize('text,message', BAD)
def test_rejections_name_the_problem(text, message):
    with pytest.raises(TableError) as info:
        stackup_table_to_json(text)
    assert message in str(info.value)


def test_export_rejects_documents_without_a_table_form():
    polygon = CrossSectionDocument(CrossSection([Layer('d', 1e-3, 4)],
        [PolygonTrace('p', [(-.1e-3, .5e-3), (.1e-3, .5e-3), (0, .6e-3)])], 2e-3))
    material = TransmissionLineDocument(cross(), [1e9], materials={'substrate': ConstantDielectric(4)},
        conductor={'kind': 'perfect'}, length=.1, schema='sipi.transmission-line/2')
    for doc, message in [(polygon, 'sipi.cross-section/3 has no stackup table form'),
                         (line(), 'sipi.transmission-line/1 has no stackup table form'),
                         (material, 'dispersive materials have no table form'),
                         (LumpedNetworkDocument([0, 1e9], resistance=10.), 'lumped-network/1 has no stackup table form')]:
        with pytest.raises(ValueError, match=message):
            json_to_stackup_table(doc.dumps())
    for option in (dict(length_unit='oz'), dict(frequency_unit='THz'), dict(layer_order='up')):
        with pytest.raises(ValueError):
            json_to_stackup_table(cross().dumps(), **option)


def floats(rows, column):
    return np.array([float(row[column]) for row in rows])


def test_single_section_result_tables_match_receipt_and_propagation_check():
    receipt = SavedExecutionRequest(cross().dumps()).run()
    result = receipt['execution']['result']
    tables = read_result_table(receipt_to_result_table(json.dumps(receipt)))
    assert set(tables) == {'matrices', 'modes'}
    for column, key in (('C[F/m]', 'C_f_per_m'), ('C0[F/m]', 'C0_f_per_m'), ('L[H/m]', 'L_h_per_m')):
        assert floats(tables['matrices'], column).tolist() == np.ravel(result[key]).tolist()
    mode = tables['modes'][0]
    assert mode['mode'] == 'single' and float(mode['z[ohm]']) == result['z0_ohm']
    assert float(mode['eps_eff']) == result['eps_eff'] and float(mode['delay[s/m]']) == result['delay_s_per_m']
    # Independent closed form from the same per-length matrices.
    L, C = result['L_h_per_m'][0][0], result['C_f_per_m'][0][0]
    assert math.isclose(math.sqrt(L / C), result['z0_ohm'], rel_tol=1e-12)
    assert math.isclose(math.sqrt(L * C), result['delay_s_per_m'], rel_tol=1e-12)


def test_pair_modes_follow_the_documented_differential_normalization():
    # Exchange-symmetric per-length matrices of a 100-ohm-class pair, in SI.
    L = [[4.1e-7, 1.3e-7], [1.3e-7, 4.1e-7]]
    C = [[1.1e-10, -2.4e-11], [-2.4e-11, 1.1e-10]]
    execution = dict(schema='sipi.execution/1', status='complete', error=None,
        input=dict(schema='sipi.cross-section/1'),
        result=dict(names=['p', 'n'], C_f_per_m=C, C0_f_per_m=C, C_loss_f_per_m=[[0, 0], [0, 0]], L_h_per_m=L))
    table = receipt_to_result_table(json.dumps(execution), section='modes')
    header, *rows = [line.split(',') for line in table.strip().split('\r\n')]
    assert header == ['mode', 'z[ohm]', 'eps_eff', 'delay[s/m]']
    modes = {row[0]: [float(x) for x in row[1:]] for row in rows}
    lo, co = L[0][0] - L[0][1], C[0][0] - C[0][1]
    le, ce = L[0][0] + L[0][1], C[0][0] + C[0][1]
    assert math.isclose(modes['differential'][0], 2 * math.sqrt(lo / co), rel_tol=1e-12)
    assert math.isclose(modes['common'][0], .5 * math.sqrt(le / ce), rel_tol=1e-12)
    assert math.isclose(modes['differential'][2], math.sqrt(lo * co), rel_tol=1e-12)
    assert math.isclose(modes['common'][1], (SPEED_OF_LIGHT * math.sqrt(le * ce)) ** 2, rel_tol=1e-12)


def test_real_pair_receipt_keeps_matrices_and_explains_omitted_modes():
    doc = CrossSectionDocument(coupled_microstrip(width=.3e-3, gap=.2e-3, substrate_height=.2e-3,
        eps_r=4.2, box_width=3e-3, air_height=1e-3), mesh=dict(edge_size=20e-6, far_size=.2e-3, grade=.2))
    execution = execute_saved(doc.dumps())
    text = receipt_to_result_table(json.dumps(execution))
    tables = read_result_table(text)
    assert len(tables['matrices']) == 4
    L = np.asarray(execution['result']['L_h_per_m'])
    if abs(L[0, 0] - L[1, 1]) > 1e-12 * abs(L).max():
        # The existing propagation contract allows no approximate symmetrization.
        assert '# omitted: L must be exchange-symmetric' in text and tables['modes'] == []
    else:
        assert [r['mode'] for r in tables['modes']] == ['differential', 'common']


def test_line_result_tables_match_receipt_and_direct_propagation():
    doc = TransmissionLineDocument(cross(), [1e8, 1e9], materials={}, conductor={'kind': 'perfect'},
                                   length=.1, schema='sipi.transmission-line/2')
    execution = execute_saved(doc.dumps())
    tables = read_result_table(receipt_to_result_table(json.dumps(execution)))
    result = execution['result']
    for column, key in (('R[ohm/m]', 'R_ohm_per_m'), ('L[H/m]', 'L_h_per_m'),
                        ('G[S/m]', 'G_s_per_m'), ('C[F/m]', 'C_f_per_m')):
        assert floats(tables['rlgc'], column).tolist() == np.ravel(result[key]).tolist()
    direct = doc.analyze().propagation()
    rows = tables['propagation']
    assert [r['mode'] for r in rows] == ['single', 'single']
    np.testing.assert_array_equal(floats(rows, 'z_real[ohm]'), direct.z_characteristic[:, 0].real)
    np.testing.assert_array_equal(floats(rows, 'alpha[Np/m]'), direct.alpha[:, 0])
    np.testing.assert_array_equal(floats(rows, 'loss[dB/m]'), direct.attenuation_db_per_m[:, 0])
    beta_over_omega = direct.beta[:, 0] / (2 * np.pi * direct.frequency)
    np.testing.assert_allclose(floats(rows, 'delay[s/m]'), beta_over_omega, rtol=0, atol=0)
    assert np.all(floats(rows, 'conductor_loss[dB/m]') == 0)


def test_study_design_and_rejected_receipts():
    study = execute_saved(studies()[0].dumps(), max_evaluations=128)
    rows = read_result_table(receipt_to_result_table(json.dumps(study)))['study']
    assert len(rows) == len(study['result']['rows'])
    assert [float(r['impedance[ohm]']) for r in rows] == [r['value'] for r in study['result']['rows']]
    assert rows[0]['parameter:box_width'] == '' and float(rows[0]['parameter:width']) == 5e-4
    summary = {r['key']: r['value'] for r in read_result_table(receipt_to_result_table(json.dumps(study)))['summary']}
    assert float(summary['mean']) == study['result']['summary']['mean']
    from sipi import ImpedanceDesignDocument
    design = execute_saved(ImpedanceDesignDocument('stripline', dict(width=.5e-3, plane_spacing=1e-3, eps_r=4.),
        variable='width', bounds=[.3e-3, .8e-3], target=50., tolerance=.5, max_evaluations=20,
        mesh=dict(edge_size=5e-6, far_size=.125e-3, grade=.075)).dumps())
    assert design['status'] == 'complete'
    tables = read_result_table(receipt_to_result_table(json.dumps(design)))
    values = {row['key']: row['value'] for row in tables['design']}
    assert float(values['refined_value']) == design['result']['refined_value'] and float(values['parameter']) == design['result']['parameter']
    assert len(tables['history']) == len(design['result']['history'])
    lumped = execute_saved(LumpedNetworkDocument([0, 1e9], resistance=10.).dumps())
    with pytest.raises(ValueError, match='no result table for sipi.lumped-network/1'):
        receipt_to_result_table(json.dumps(lumped))
    failed = dict(lumped, status='failed', result=None)
    with pytest.raises(ValueError, match="receipt status is 'failed'"):
        receipt_to_result_table(json.dumps(failed))
    with pytest.raises(ValueError, match='sipi run receipts'):
        receipt_to_result_table(cross().dumps())
    with pytest.raises(ValueError, match=r'no \[rlgc\] table; available: matrices, modes'):
        receipt_to_result_table(json.dumps(execute_saved(cross().dumps())), section='rlgc')


def test_cli_table_commands_keep_the_existing_io_contract(tmp_path, capsys):
    source = tmp_path / '단면.json'
    source.write_text(cross().dumps(), encoding='utf-8')
    table = tmp_path / '적층.csv'
    assert cli.main(['table', 'export', str(source), '--length-unit', 'um', '--bom', '--output', str(table)]) == 0
    assert table.read_bytes().startswith(b'\xef\xbb\xbf#sipi-table,stackup/1')
    back = tmp_path / 'back.json'
    assert cli.main(['table', 'import', str(table), '--output', str(back)]) == 0
    assert back.read_text(encoding='utf-8') == cross().dumps() + '\n'
    assert cli.main(['validate', str(back)]) == 0
    assert capsys.readouterr().out == cross().dumps() + '\n'
    # Existing paths are never overwritten; invalid tables exit 2 without output.
    assert cli.main(['table', 'import', str(table), '--output', str(back)]) == 3
    bad = tmp_path / 'bad.csv'
    bad.write_text(hand().replace('air,500,1,0', 'air,0,1,0'), encoding='utf-8')
    assert cli.main(['table', 'import', str(bad), '--output', str(tmp_path / 'x.json')]) == 2
    assert "line 5: [layers] layer 'air': thickness must be > 0" in capsys.readouterr().err
    assert not (tmp_path / 'x.json').exists()
    receipt = tmp_path / 'receipt.json'
    assert cli.main(['run', str(source), '--output', str(receipt)]) == 0
    assert cli.main(['table', 'results', str(receipt), '--section', 'modes']) == 0
    out = capsys.readouterr().out
    assert out.startswith('mode,z[ohm],eps_eff,delay[s/m]\r\nsingle,')
    assert cli.main(['table', 'results', str(source)]) == 2
    with pytest.raises(SystemExit):
        cli.main(['table'])


MORE_BAD = [
    (hand().replace('air,500,1,0', '"air"x,500,1,0'), 'malformed CSV:'),
    (hand().replace('[layers]\n', '[layers],x\n'), 'line 3: a section row must contain only [name]'),
    (hand(mesh='[mesh]\n'), 'section [mesh] has no header row'),
    (hand().replace('thickness[um],eps_r', 'thickness[um,eps_r'), "invalid column header 'thickness[um'"),
    (hand().replace('name,thickness[um]', 'name[mm],thickness[um]'), "[layers] column 'name' takes no unit"),
    (hand().replace('eps_r,tan_delta\n', 'eps_r,tan_delta,eps_r\n'), '[layers] has a duplicate column'),
    (hand(traces='[traces]\nname,x[mm],width[um],y[um],thickness[um],ground\n'), '[traces] has no data rows'),
    (hand().replace('[box]\nkey,value,unit', '[box]\nkey,val'), '[box] header must be key,value,unit'),
    (hand().replace('width,2,mm', 'width,2,mm,wide'), '[box] rows are key,value[,unit]'),
    (hand().replace('bottom,ground', 'bottom,ground,mm'), '[box] bottom takes no unit'),
    (hand().replace('air,500,1,0', 'air,,1,0'), '[layers] row is missing thickness'),
    (hand().replace('signal,0,400,500,100,false', 'signal,0,,500,100,false'), '[traces] row is missing width'),
    (hand(traces='[traces]\nname,x[mm],width[um],layer,face,thickness[um],ground\n'
                 'signal,0,400,substrate,side,100,false\n'), '[traces] face must be bottom or top'),
    (hand().replace('signal,0,400,500,100,false', 'signal,0,-400,500,100,false'),
     "[traces] trace 'signal': width must be > 0"),
    (hand(mesh='[mesh]\nkey,value,unit\nedge_size,0.3,mm\nfar_size,0.2,mm\n'),
     'cross-section document rejected: need 0 < edge_size <= far_size'),
    (hand() + '[line]\nkey,value,unit\nlength,1,in\nreference,50,ohm\n[frequencies]\nfrequency[GHz]\n1\n'
     '[conductor]\nkey,value,unit\nkind,volume\n', '[conductor] kind must be perfect or surface'),
    ('#sipi-table,stackup/1\n[template]\nkey,value,unit\nbox_rule,v2\n',
     '[template] needs a template row naming the section template'),
    ('#sipi-table,stackup/1\n[template]\nkey,value,unit\ntemplate,stripline,mm\nbox_rule,v2\n',
     '[template] template takes no unit'),
]


@pytest.mark.parametrize('text,message', MORE_BAD)
def test_more_rejections_name_the_problem(text, message):
    with pytest.raises(TableError) as info:
        stackup_table_to_json(text)
    assert message in str(info.value)


def test_table_text_must_be_str():
    with pytest.raises(TypeError, match='table text must be str'):
        stackup_table_to_json(hand().encode())


def test_mesh_row_errors_keep_their_own_line_and_one_prefix():
    # A [mesh] row error names its CSV line once, like every other row error;
    # it is not wrapped again as a cross-section document rejection.
    text = hand(mesh='[mesh]\nkey,value,unit\nmin_angle,40\n')
    with pytest.raises(TableError) as info:
        stackup_table_to_json(text)
    message = str(info.value)
    row = text.splitlines().index('min_angle,40') + 1
    assert message == f"line {row}: [mesh] min_angle: unsupported unit '' for degree; allowed: deg"
