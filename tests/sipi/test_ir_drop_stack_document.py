# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Saved multilayer DC voltage drop (sipi.ir-drop/2): one layer = sipi.ir-drop/1, closed forms, CLI."""
import json
import math

import pytest

from sipi import cli
from sipi.execution import execute_saved
from sipi.ir_drop_document import IRDropDocument, IRDropStackDocument
from sipi.plane_stack import barrel_resistance

SIGMA = 5.8e7


def rect(x0, y0, x1, y1):
    return dict(polygon=[[x0, y0], [x1, y0], [x1, y1], [x0, y1]])


def disc(x, y, r, n=32):
    return dict(circle=dict(center=[x, y], radius_m=r, segments=n))


MESH = dict(edge_size_m=None, far_size_m=None, grade=0.2, min_angle_deg=28.0)


def guide_one_layer(field=False):
    """The plane of docs/power-plane-drop.md as a one-layer sipi.ir-drop/2 document."""
    return dict(schema='sipi.ir-drop/2',
                layers=[dict(name='plane', outline=rect(0, 0, 60e-3, 40e-3), holes=[rect(25e-3, 10e-3, 32e-3, 32e-3)],
                             thickness_m=35e-6, conductivity_s_per_m=SIGMA, z_m=0.0)],
                sources=[dict(name='vrm', layer='plane', contact=disc(6e-3, 6e-3, 2e-3), voltage_v=1.0)],
                loads=[dict(name='cpu', current_a=10.0, supply=dict(layer='plane', contact=disc(48e-3, 26e-3, 3e-3)), **{'return': None}),
                       dict(name='mem', current_a=3.0, supply=dict(layer='plane', contact=disc(50e-3, 8e-3, 1.5e-3)), **{'return': None})],
                vias=[], mesh=MESH, output=dict(field=field))


def guide_v1(field=False):
    return dict(schema='sipi.ir-drop/1',
                plane=dict(outline=rect(0, 0, 60e-3, 40e-3), holes=[rect(25e-3, 10e-3, 32e-3, 32e-3)],
                           thickness_m=35e-6, conductivity_s_per_m=SIGMA),
                terminals=[dict(name='vrm', role='source', contact=disc(6e-3, 6e-3, 2e-3), voltage_v=1.0),
                           dict(name='cpu', role='sink', contact=disc(48e-3, 26e-3, 3e-3), current_a=10.0),
                           dict(name='mem', role='sink', contact=disc(50e-3, 8e-3, 1.5e-3), current_a=3.0)],
                mesh=MESH, output=dict(field=field))


def test_one_layer_gives_the_numbers_of_sipi_ir_drop_1():
    old = execute_saved(IRDropDocument.from_dict(guide_v1(True)).dumps())['result']
    new = execute_saved(IRDropStackDocument.from_dict(guide_one_layer(True)).dumps())['result']
    layer, = new['layers']
    contacts = {c['name']: c for c in layer['contacts']}
    for row in old['terminals']:
        got = contacts[row['name']]
        assert (got['mean_v'], got['min_v'], got['max_v'], got['current_a']) == (row['mean_v'], row['min_v'], row['max_v'], row['current_a'])
    assert [l['drop_v'] for l in new['loads']] == [s['drop_v'] for s in old['sinks']]
    assert new['power_loss_w'] == old['power_loss_w'] == layer['power_loss_w']
    assert layer['max_current_density_a_per_m2'] == old['max_current_density_a_per_m2']
    assert layer['mesh'] == old['mesh']
    assert new['field'][0]['potential_v'] == old['field']['potential_v']
    assert new['field'][0]['current_density_a_per_m2'] == old['field']['current_density_a_per_m2']
    assert new['vias'] == []


def two_strips(**via):
    via = dict(dict(name='v1', contact=dict(edge=[[.02, 0], [.02, .002]]), layers=['top', 'bottom'],
                    barrel=dict(drill_m=3e-4, plating_m=25e-6, conductivity_s_per_m=SIGMA), resistances_ohms=None), **via)
    return dict(schema='sipi.ir-drop/2',
                layers=[dict(name='top', outline=rect(0, 0, .02, .002), holes=[], thickness_m=35e-6, conductivity_s_per_m=SIGMA, z_m=0.0),
                        dict(name='bottom', outline=rect(.02, 0, .05, .002), holes=[], thickness_m=70e-6, conductivity_s_per_m=4e7, z_m=1.6e-3)],
                sources=[dict(name='vrm', layer='top', contact=dict(edge=[[0, 0], [0, .002]]), voltage_v=1.0)],
                loads=[dict(name='load', current_a=2.0, supply=dict(layer='bottom', contact=dict(edge=[[.05, 0], [.05, .002]])), **{'return': None})],
                vias=[via], mesh=MESH, output=dict(field=False))


@pytest.mark.parametrize('via, r_via', [(dict(), barrel_resistance(1.6e-3, 3e-4, 25e-6)),
                                        (dict(barrel=None, resistances_ohms=[1e-3]), 1e-3)])
def test_two_strips_through_one_via_are_the_series_resistance(via, r_via):
    result = execute_saved(IRDropStackDocument.from_dict(two_strips(**via)).dumps())['result']
    total = .02 / (SIGMA * .002 * 35e-6) + r_via + .03 / (4e7 * .002 * 70e-6)
    load, = result['loads']
    assert abs(load['drop_v'] - 2.0 * total) <= 1e-9 * load['drop_v']
    segment, = result['vias']
    assert (segment['via'], segment['upper'], segment['lower']) == ('v1', 'top', 'bottom')
    assert abs(segment['resistance_ohms'] - r_via) <= 1e-12 * r_via and abs(segment['current_a'] - 2.0) <= 1e-12
    assert result['model'] == 'plane-stack-ir-drop'


def test_a_ground_return_and_the_load_voltage():
    data = two_strips()
    data['layers'].append(dict(name='gnd', outline=rect(0, -.001, .05, .003), holes=[], thickness_m=35e-6,
                               conductivity_s_per_m=SIGMA, z_m=3.2e-3))
    data['sources'].append(dict(name='vrm_gnd', layer='gnd', contact=dict(edge=[[0, -.001], [0, .003]]), voltage_v=0.0))
    data['loads'][0]['return'] = dict(layer='gnd', contact=dict(edge=[[.05, -.001], [.05, .003]]))
    load, = execute_saved(IRDropStackDocument.from_dict(data).dumps())['result']['loads']
    assert load['voltage_v'] == load['supply_v'] - load['return_v']
    ground = .05 / (SIGMA * .004 * 35e-6)          # the return strip carries 2 A back to the regulator
    assert abs(load['return_v'] - 2.0 * ground) <= 1e-9 * load['return_v']
    assert abs(load['drop_v'] - (1.0 - load['voltage_v'])) <= 1e-15


def test_save_validate_and_run_twice(tmp_path):
    path = tmp_path / 'stack.json'
    path.write_text(IRDropStackDocument.from_dict(two_strips()).dumps(), encoding='utf-8')
    assert cli.main(['validate', str(path)]) == 0
    texts = []
    for k in range(2):
        out = tmp_path / f'r{k}.json'
        assert cli.main(['run', str(path), '--output', str(out)]) == 0
        texts.append(json.dumps(json.loads(out.read_text(encoding='utf-8'))['execution']['result'], sort_keys=True))
    assert texts[0] == texts[1]
    doc = IRDropStackDocument.from_dict(two_strips())
    assert IRDropStackDocument.loads(doc.dumps()).dumps() == doc.dumps()


@pytest.mark.parametrize('change, message', [
    (lambda d: d['vias'][0].update(resistances_ohms=[1e-3]), 'not both'),
    (lambda d: d['vias'][0].update(barrel=None), 'not both'),
    (lambda d: d['vias'][0].update(layers=['top']), 'two or more different'),
    (lambda d: d['vias'][0].update(layers=['top', 'nowhere']), "via 'v1' layer must name a layer"),
    (lambda d: d['vias'][0].update(layers=['top', ['bottom']]), "via 'v1' layer must name a layer"),
    (lambda d: d['sources'][0].update(layer=['top']), "source 'vrm' layer must name a layer"),
    (lambda d: d['loads'][0]['supply'].update(layer=['bottom']), "load 'load' supply layer must name a layer"),
    (lambda d: d['loads'][0].update(**{'return': dict(layer=7, contact=dict(edge=[[.05, 0], [.05, .002]]))}), "load 'load' return layer must name a layer"),
    (lambda d: d['layers'][1].update(name='top'), 'layer names must be unique'),
    (lambda d: d['loads'][0].update(name='cutout'), "other than 'outline' and 'cutout'"),
    (lambda d: d['vias'][0].update(name='outline'), "other than 'outline' and 'cutout'"),
    (lambda d: d['vias'][0].update(contact=dict(outline=True)), 'cannot be the whole outline'),
    (lambda d: d['loads'][0].update(current_a=-1.0), 'current must be > 0'),
    (lambda d: d['layers'][1].update(thickness_m=0.0), 'thickness_m must be > 0'),
    (lambda d: d.update(vias=[]), "layer 'bottom' is in a net without a source"),
    (lambda d: d['layers'][0].update(extra=1), 'missing or unknown'),
    (lambda d: d.update(schema='sipi.ir-drop/3'), 'unsupported ir-drop schema'),
])
def test_refusals(change, message):
    data = two_strips()
    change(data)
    with pytest.raises(ValueError, match=message):
        IRDropStackDocument.from_dict(data)


def test_sipi_ir_drop_1_still_loads_as_before():
    from sipi.execution import _REGISTRY
    assert _REGISTRY['sipi.ir-drop/1'] is IRDropDocument and _REGISTRY['sipi.ir-drop/2'] is IRDropStackDocument
