# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0

"""Saved DC voltage drop (sipi.ir-drop/1): strict loading, the same numbers as
PowerPlane.solve, the closed forms of test_sipi_plane.py through the document, and
save -> load -> rerun through `sipi validate` and `sipi run`.

Criteria registered before the results were seen (HQ piece sipi-ir-drop-document-web, R2, R3):
the document run equals PowerPlane.solve bit for bit on one platform; through the document
the strip is exact to 1e-9 and the two pads meet acosh(d / 2a) / (pi sigma t) to 1e-2, the
tolerances of test_sipi_plane.py; saving, reopening and running again gives the same bytes.
"""

import json

import numpy as np
import pytest

from sipi import COPPER_CONDUCTIVITY, PowerPlane, Sink, Source, circle, edge, rectangle_outline
from sipi import cli
from sipi.execution import execute_saved, normalize_saved
from sipi.execution_request import SavedExecutionRequest
from sipi.ir_drop_document import IRDropDocument

T = 35e-6
SIGMA = COPPER_CONDUCTIVITY


def rect(x0, y0, x1, y1):
    return dict(polygon=[[x0, y0], [x1, y0], [x1, y1], [x0, y1]])


def disc(x, y, r, n=32):
    return dict(circle=dict(center=[x, y], radius_m=r, segments=n))


def example(**changes):
    """The plane of docs/power-plane-drop.md as a saved document."""
    data = dict(
        schema='sipi.ir-drop/1',
        plane=dict(outline=rect(0, 0, 60e-3, 40e-3), holes=[rect(25e-3, 10e-3, 32e-3, 32e-3)],
                   thickness_m=35e-6, conductivity_s_per_m=SIGMA),
        terminals=[dict(name='vrm', role='source', contact=disc(6e-3, 6e-3, 2e-3), voltage_v=1.0),
                   dict(name='cpu', role='sink', contact=disc(48e-3, 26e-3, 3e-3), current_a=10.0),
                   dict(name='mem', role='sink', contact=disc(50e-3, 8e-3, 1.5e-3), current_a=3.0)],
        mesh=dict(edge_size_m=None, far_size_m=None, grade=0.2, min_angle_deg=28.0),
        output=dict(field=False))
    data.update(changes)
    return data


def test_the_document_run_is_powerplane_solve_bit_for_bit():
    doc = IRDropDocument.from_dict(example())
    result = execute_saved(doc.dumps())['result']
    direct = PowerPlane(rectangle_outline(0, 0, 60e-3, 40e-3), 35e-6,
                        holes=[rectangle_outline(25e-3, 10e-3, 32e-3, 32e-3)],
                        sources=[Source('vrm', circle((6e-3, 6e-3), 2e-3), voltage=1.0)],
                        sinks=[Sink('cpu', circle((48e-3, 26e-3), 3e-3), current=10.0),
                               Sink('mem', circle((50e-3, 8e-3), 1.5e-3), current=3.0)]).solve()
    for row in result['terminals']:
        got = direct.terminals[row['name']]
        assert (row['mean_v'], row['min_v'], row['max_v'], row['current_a']) == (
            got['mean'], got['min'], got['max'], got['current'])
    assert [s['drop_v'] for s in result['sinks']] == [direct.drop('cpu'), direct.drop('mem')]
    assert [s['resistance_ohms'] for s in result['sinks']] == [direct.resistance('cpu'), direct.resistance('mem')]
    assert result['power_loss_w'] == direct.power_loss
    assert result['max_current_density_a_per_m2'] == direct.max_current_density
    assert result['mesh'] == dict(nodes=direct.mesh.num_nodes, triangles=direct.mesh.num_triangles)
    assert 'field' not in result
    # The documented values (docs/power-plane-drop.md table, rounded there).
    assert round(result['sinks'][0]['drop_v'] * 1e3, 1) == 13.2 and round(result['sinks'][1]['drop_v'] * 1e3, 1) == 12.2


def test_the_field_output_holds_the_solution():
    doc = IRDropDocument.from_dict(example(output=dict(field=True)))
    direct = doc.analyze()
    field = execute_saved(doc.dumps(), max_input_bytes=10**6)['result']['field']
    assert np.array_equal(field['nodes'], direct.mesh.nodes)
    assert np.array_equal(field['triangles'], direct.mesh.triangles)
    assert np.array_equal(field['potential_v'], direct.potential)
    assert np.array_equal(field['current_density_a_per_m2'], np.hypot(*direct.current_density.T))


def test_the_strip_closed_form_through_the_document():
    length, width, current = 50e-3, 5e-3, 3.0
    doc = IRDropDocument(rect(0, 0, length, width), T, [
        dict(name='vrm', role='source', contact=dict(edge=[[0, 0], [0, width]]), voltage_v=1.0),
        dict(name='load', role='sink', contact=dict(edge=[[length, 0], [length, width]]), current_a=current)])
    result = execute_saved(doc.dumps())['result']
    resistance = length / (SIGMA * T * width)
    assert result['sinks'][0]['resistance_ohms'] == pytest.approx(resistance, rel=1e-9)
    assert result['sinks'][0]['drop_v'] == pytest.approx(current * resistance, rel=1e-9)
    assert result['terminals'][0]['current_a'] == pytest.approx(current, rel=1e-9)
    assert result['power_loss_w'] == pytest.approx(current ** 2 * resistance, rel=1e-9)
    assert result['max_current_density_a_per_m2'] == pytest.approx(current / (width * T), rel=1e-9)


def test_the_two_pads_closed_form_through_the_document():
    a, d, size = 0.5e-3, 10e-3, 100e-3
    doc = IRDropDocument(rect(-size / 2, -size / 2, size / 2, size / 2), T, [
        dict(name='vrm', role='source', contact=disc(-d / 2, 0, a), voltage_v=1.0),
        dict(name='load', role='sink', contact=disc(d / 2, 0, a), current_a=1.0)])
    exact = np.arccosh(d / (2 * a)) / (np.pi * SIGMA * T)
    assert execute_saved(doc.dumps())['result']['sinks'][0]['resistance_ohms'] == pytest.approx(exact, rel=1e-2)


def test_an_outline_contact_and_several_sources():
    doc = IRDropDocument(disc(0, 0, 10e-3, 64), T, [
        dict(name='vrm', role='source', contact=disc(0, 0, 1e-3), voltage_v=1.0),
        dict(name='edge', role='sink', contact=dict(outline=True), current_a=2.0)])
    result = execute_saved(doc.dumps())['result']
    exact = 2.0 * np.log(10) / (2 * np.pi * SIGMA * T)
    # The default mesh of test_d2_annulus_converges, whose first error is the coarsest.
    assert result['sinks'][0]['drop_v'] == pytest.approx(exact, rel=2e-2)
    two = IRDropDocument.from_dict(example(terminals=[*example()['terminals'],
        dict(name='aux', role='source', contact=disc(6e-3, 34e-3, 2e-3), voltage_v=1.0)]))
    sinks = execute_saved(two.dumps())['result']['sinks']
    assert all(s['drop_v'] is None and s['resistance_ohms'] is None for s in sinks)


def test_saving_reopening_and_running_again(tmp_path):
    text = IRDropDocument.from_dict(example()).dumps()
    assert IRDropDocument.loads(text).dumps() == text
    assert normalize_saved(text) == text
    source, canonical, receipt, again = (tmp_path / n for n in ('in.json', 'canonical.json', 'r1.json', 'r2.json'))
    # Keys out of order and extra whitespace: validate writes the canonical text.
    source.write_text(json.dumps(json.loads(text), indent=4), encoding='utf-8')
    assert cli.main(['validate', str(source), '--output', str(canonical)]) == 0
    assert canonical.read_text(encoding='utf-8').rstrip('\n') == text
    assert cli.main(['run', str(source), '--output', str(receipt)]) == 0
    assert cli.main(['run', str(canonical), '--output', str(again)]) == 0
    first = json.loads(receipt.read_text(encoding='utf-8'))
    second = json.loads(again.read_text(encoding='utf-8'))
    assert first == second
    assert first['execution']['result'] == execute_saved(text)['result']
    reopened = SavedExecutionRequest(json.dumps(first['request']['input']), max_input_bytes=262144,
                                     max_evaluations=128, diagnostics=[])
    assert reopened.input_json.rstrip('\n') == text


@pytest.mark.parametrize('change, message', [
    (dict(schema='sipi.ir-drop/2'), 'unsupported saved schema'),
    (dict(extra=1), 'missing or unknown'),
    (dict(terminals=[]), 'terminals must hold'),
    (dict(terminals=[dict(name='cpu', role='sink', contact=disc(.048, .026, .003), current_a=1.)]),
     'at least one Source'),
    (dict(terminals=[dict(name='vrm', role='source', contact=disc(.006, .006, .002), voltage_v=1., current_a=1.)]),
     'missing or unknown'),
    (dict(terminals=[dict(name='vrm', role='load', contact=disc(.006, .006, .002), voltage_v=1.)]), 'role'),
    (dict(terminals=[dict(name='vrm', role='source', contact=disc(.006, .006, .002), voltage_v=1.),
                     dict(name='vrm', role='sink', contact=disc(.048, .026, .003), current_a=1.)]), 'unique'),
    (dict(terminals=[dict(name='vrm', role='source', contact=disc(.006, .006, .002), voltage_v=1.),
                     dict(name='cpu', role='sink', contact=disc(.048, .026, .003), current_a=-1.)]), 'current must be > 0'),
    (dict(terminals=[dict(name='vrm', role='source', contact=dict(outline=False), voltage_v=1.)]), 'outline must be true'),
    (dict(mesh=dict(edge_size_m=1e-3, far_size_m=1e-4, grade=.2, min_angle_deg=28.)), 'must not exceed'),
    (dict(mesh=dict(edge_size_m=None, far_size_m=None, grade=.2, min_angle_deg=34.)), 'min_angle_deg'),
    (dict(output=dict(field=1)), 'true or false'),
])
def test_wrong_documents_are_refused(change, message):
    with pytest.raises(ValueError, match=message):
        normalize_saved(json.dumps(example(**change)))


def test_edge_contacts_need_a_polygon_outline_and_numbers_must_be_finite():
    with pytest.raises(ValueError, match='polygon outline'):
        IRDropDocument(disc(0, 0, 1e-2), T, [dict(name='v', role='source', contact=dict(edge=[[0, 0], [1e-3, 0]]),
                                                   voltage_v=1.)])
    with pytest.raises(ValueError, match='nonfinite'):
        IRDropDocument.loads(json.dumps(example()).replace('"thickness_m": 3.5e-05', '"thickness_m": NaN'))
    with pytest.raises(ValueError):
        IRDropDocument.from_dict(example(plane=dict(example()['plane'], thickness_m=0)))
