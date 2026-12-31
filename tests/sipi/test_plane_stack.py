# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Copper layers joined by vias (sipi.plane_stack): closed forms, conservation, one layer = PowerPlane.

The pre-registered study (V1-V7) is in sipi-lab notes/ir-drop-multilayer-2026-12-31; these
tests keep its exact checks.
"""
import math

import numpy as np
import pytest

from sipi.plane import PowerPlane, Sink, Source, circle, edge, rectangle_outline
from sipi.plane_stack import Layer, Load, PlaneStack, StackSource, Via, barrel_resistance

L1, L2, W = 0.02, 0.03, 0.002
T1, T2, S1, S2 = 35e-6, 70e-6, 5.8e7, 4.0e7


def series(via, current=2.0):
    """Strip A (source at its left end) -> via at x = L1 -> strip B (load at its right end)."""
    layers = [Layer('A', rectangle_outline(0, 0, L1, W), T1, z=0.0, conductivity=S1),
              Layer('B', rectangle_outline(L1, 0, L1 + L2, W), T2, z=1.6e-3, conductivity=S2)]
    return PlaneStack(layers, [StackSource('vrm', 'A', edge((0, 0), (0, W)), 1.0)],
                      [Load('load', current, ('B', edge((L1 + L2, 0), (L1 + L2, W))))], [via])


def strip_resistance(via_resistance):
    return L1 / (S1 * W * T1) + via_resistance + L2 / (S2 * W * T2)


def test_barrel_resistance_formula():
    r_o = 1.5e-4
    assert barrel_resistance(1.6e-3, 3e-4, 25e-6) == 1.6e-3 / (5.8e7 * math.pi * (r_o ** 2 - (r_o - 25e-6) ** 2))
    assert barrel_resistance(1e-3, 3e-4, 1e-3, 5e7) == 1e-3 / (5e7 * math.pi * r_o ** 2)   # filled
    with pytest.raises(ValueError, match='drill must be > 0'):
        barrel_resistance(1e-3, 0.0, 1e-5)


@pytest.mark.parametrize('via', [Via('v', edge((L1, 0), (L1, W)), ('A', 'B'), resistances=(1e-3,)),
                                 Via('v', edge((L1, 0), (L1, W)), ('A', 'B'), drill=3e-4, plating=25e-6)])
def test_two_strips_through_one_via_are_the_series_resistance(via):
    result = series(via).solve()
    segment, = result.segments
    expected = barrel_resistance(1.6e-3, 3e-4, 25e-6) if via.resistances is None else 1e-3
    assert abs(segment['resistance'] - expected) <= 1e-12 * expected
    drop = 1.0 - result.loads['load']['voltage']
    assert abs(drop - 2.0 * strip_resistance(expected)) <= 1e-9 * drop
    assert abs(segment['current'] - 2.0) <= 1e-12
    assert abs(segment['voltage'] - expected * segment['current']) <= 1e-9 * segment['voltage']


def test_a_via_through_three_layers_adds_its_segments():
    stack = PlaneStack(
        [Layer('A', rectangle_outline(0, 0, L1, W), T1, z=0.0, conductivity=S1),
         Layer('M', rectangle_outline(L1, 0, L1 + 0.01, W), 35e-6, z=0.8e-3),
         Layer('B', rectangle_outline(L1, 0, L1 + L2, W), T2, z=1.6e-3, conductivity=S2)],
        [StackSource('vrm', 'A', edge((0, 0), (0, W)), 1.0)],
        [Load('load', 2.0, ('B', edge((L1 + L2, 0), (L1 + L2, W))))],
        [Via('v', edge((L1, 0), (L1, W)), ('A', 'M', 'B'), drill=3e-4, plating=25e-6)])
    result = stack.solve()
    first, second = result.segments
    assert (first['upper'], first['lower'], second['upper'], second['lower']) == ('A', 'M', 'M', 'B')
    total = first['resistance'] + second['resistance']
    assert abs(total - barrel_resistance(1.6e-3, 3e-4, 25e-6)) <= 1e-12 * total
    drop = 1.0 - result.loads['load']['voltage']
    assert abs(drop - 2.0 * strip_resistance(total)) <= 1e-9 * drop
    # The middle layer only passes the current on: nothing flows into its copper.
    assert abs(result.layers['M']['contacts']['v']['current']) <= 1e-12


def planes(sigma, vias, current=1.0):
    outline = rectangle_outline(0, 0, 0.02, 0.01)
    return PlaneStack([Layer('A', outline, 35e-6, z=0.0, conductivity=sigma),
                       Layer('B', outline, 35e-6, z=1e-3, conductivity=sigma)],
                      [StackSource('s', 'A', edge((0, 0), (0, 0.01)), 1.0)],
                      [Load('ld', current, ('B', edge((0.02, 0), (0.02, 0.01))))], vias)


@pytest.mark.parametrize('resistances', [(2e-3,), (2e-3, 2e-3), (1e-3, 2e-3, 3e-3, 4e-3)])
def test_parallel_vias_between_nearly_ideal_planes(resistances):
    vias = [Via(f'v{k}', circle((0.006 + 0.003 * k, 0.005), 2e-4, 32), ('A', 'B'), resistances=(r,))
            for k, r in enumerate(resistances)]
    result = planes(1e15, vias).solve()
    expected = 1.0 / sum(1.0 / r for r in resistances)
    assert abs((1.0 - result.loads['ld']['voltage']) - expected) <= 1e-6 * expected


def test_symmetric_vias_share_the_current():
    vias = [Via(n, circle((0.01, y), 2e-4, 32), ('A', 'B'), resistances=(2e-3,)) for n, y in (('a', 0.003), ('b', 0.007))]
    a, b = planes(5.8e7, vias).solve().segments
    assert abs(a['current'] + b['current'] - 1.0) <= 1e-12
    # The meshes are not mirror images, so the split is equal to discretisation accuracy only.
    assert abs(a['current'] - b['current']) <= 1e-4 * a['current']


def three_layers():
    out = rectangle_outline(0, 0, .06, .04)
    pad = lambda x, y, r: circle((x, y), r, 32)  # noqa: E731
    vias = [Via(f'v{k}', pad(x, y, 1.5e-4), ('top', 'inner'), drill=3e-4, plating=25e-6)
            for k, (x, y) in enumerate([(.040, .020), (.044, .020), (.040, .032), (.044, .032)])]
    return PlaneStack(
        [Layer('top', out, 35e-6, z=0.0, holes=(rectangle_outline(.025, .01, .032, .032),)),
         Layer('inner', out, 35e-6, z=0.2e-3), Layer('gnd', out, 35e-6, z=0.4e-3)],
        [StackSource('vrm', 'top', pad(.006, .006, .002), 1.0), StackSource('vrm_gnd', 'gnd', pad(.006, .012, .002), 0.0)],
        [Load('cpu', 10., ('inner', pad(.048, .026, .003)), ('gnd', pad(.048, .026, .003))),
         Load('mem', 3., ('top', pad(.05, .008, .0015)))], vias)


def test_current_is_conserved_on_every_layer_and_via():
    result = three_layers().solve()
    for name, layer in result.layers.items():
        currents = [c['current'] for c in layer['contacts'].values()]
        assert abs(sum(currents)) <= 1e-9 * sum(abs(c) for c in currents), name
    # The inner layer has no source: the via currents feed its load.
    assert abs(sum(s['current'] for s in result.segments) - 10.0) <= 1e-9 * 10.0
    for s in result.segments:
        assert abs(s['voltage'] - s['resistance'] * s['current']) <= 1e-9 * abs(s['voltage'])
    cpu = result.loads['cpu']
    assert cpu['voltage'] == cpu['supply_v'] - cpu['return_v'] and 0.95 < cpu['voltage'] < 1.0
    assert result.loads['mem']['return_v'] is None
    loss = 0.0                                   # the solver's order: every layer, then every segment
    for layer in result.layers.values():
        loss += layer['power_loss']
    for s in result.segments:
        loss += s['power']
    assert result.power_loss == loss


def test_one_layer_is_the_power_plane_solve():
    out, hole = rectangle_outline(0, 0, .06, .04), rectangle_outline(.025, .01, .032, .032)
    pad = lambda x, y, r: circle((x, y), r, 32)  # noqa: E731
    plane = PowerPlane(out, 35e-6, holes=[hole], sources=[Source('vrm', pad(.006, .006, .002), 1.0)],
                       sinks=[Sink('cpu', pad(.048, .026, .003), 10.), Sink('mem', pad(.05, .008, .0015), 3.)])
    expected = plane.solve()
    result = PlaneStack([Layer('L', out, 35e-6, holes=(hole,))], [StackSource('vrm', 'L', pad(.006, .006, .002), 1.0)],
                        [Load('cpu', 10., ('L', pad(.048, .026, .003))), Load('mem', 3., ('L', pad(.05, .008, .0015)))]).solve()
    layer = result.layers['L']
    assert np.array_equal(layer['potential'], expected.potential)
    assert np.array_equal(layer['current_density'], expected.current_density)
    assert layer['power_loss'] == expected.power_loss == result.power_loss
    for name in ('vrm', 'cpu', 'mem'):
        for key in ('mean', 'min', 'max', 'current'):
            assert layer['contacts'][name][key] == expected.terminals[name][key]


def reserved(load='cpu', via='v1'):
    """Two 40 x 20 mm layers with a 4 mm cutout each, one via, a 5 A load on the lower layer."""
    out = rectangle_outline(0, 0, .04, .02)
    cut = circle((.03, .01), .004, 32)
    return PlaneStack([Layer('A', out, 35e-6, z=0, holes=(cut,)), Layer('B', out, 35e-6, z=1e-3, holes=(cut,))],
                      [StackSource('s', 'A', edge((0, 0), (0, .02)), 1.0)], [Load(load, 5.0, ('B', circle((.02, .01), .001, 32)))],
                      [Via(via, circle((.01, .01), 2e-4, 32), ('A', 'B'), resistances=(1e-3,))])


@pytest.mark.parametrize('names', [dict(load='outline'), dict(load='cutout'), dict(via='outline'), dict(via='cutout')])
def test_names_that_tag_the_outline_or_a_cutout_are_refused(names):
    # A contact with such a name would also take the outline or cutout edges (PowerPlane refuses them too).
    with pytest.raises(ValueError, match="names must be nonempty strings other than 'outline' and 'cutout'"):
        reserved(**names)
    with pytest.raises(ValueError, match="other than 'outline'"):
        PlaneStack([Layer('A', rectangle_outline(0, 0, 1, 1), 35e-6)], [StackSource('outline', 'A', edge((0, 0), (0, 1)), 1.0)])


@pytest.mark.parametrize('build, message', [
    (lambda: PlaneStack([Layer('A', rectangle_outline(0, 0, 1, 1), 35e-6), Layer('A', rectangle_outline(0, 0, 1, 1), 35e-6)],
                        [StackSource('s', 'A', edge((0, 0), (0, 1)), 1.0)]), 'layer names must be unique'),
    (lambda: PlaneStack([Layer('A', rectangle_outline(0, 0, 1, 1), 35e-6), Layer('B', rectangle_outline(0, 0, 1, 1), 35e-6)],
                        [StackSource('s', 'A', edge((0, 0), (0, 1)), 1.0)]), "layer 'B' is in a net without a source"),
    (lambda: planes(5.8e7, [Via('v', circle((.01, .005), 2e-4), ('A',), resistances=())]), 'two or more different'),
    (lambda: planes(5.8e7, [Via('v', circle((.01, .005), 2e-4), ('A', 'B'))]), 'give drill and plating, or resistances'),
    (lambda: planes(5.8e7, [Via('v', circle((.01, .005), 2e-4), ('A', 'B'), resistances=(1e-3, 1e-3))]), 'one resistance > 0 per'),
    (lambda: planes(5.8e7, [Via('v', 'outline', ('A', 'B'), resistances=(1e-3,))]), 'cannot be the whole outline'),
    (lambda: planes(5.8e7, [], current=0.0), 'current must be > 0'),
    (lambda: PlaneStack([Layer('A', [[0, 0], [1, 0]], 35e-6)], [StackSource('s', 'A', edge((0, 0), (0, 1)), 1.0)]),
     'outline must be a circle or a polygon'),
    (lambda: PlaneStack([Layer(['A'], rectangle_outline(0, 0, 1, 1), 35e-6)], [StackSource('s', 'A', edge((0, 0), (0, 1)), 1.0)]),
     'layer names must be nonempty strings'),
    (lambda: planes(5.8e7, [Via('v', circle((.01, .005), 2e-4), ('A', ['B']), resistances=(1e-3,))]), "via 'v': unknown layer"),
    (lambda: PlaneStack([Layer('A', rectangle_outline(0, 0, 1, 1), 35e-6)], [StackSource('s', ['A'], edge((0, 0), (0, 1)), 1.0)]),
     "source 's': unknown layer"),
    (lambda: PlaneStack([Layer('A', rectangle_outline(0, 0, 1, 1), 35e-6)], [StackSource('s', 'A', edge((0, 0), (0, 1)), 1.0)],
                        [Load('l', 1.0, ('A', circle((.5, .5), .1)), ('A', circle((.2, .2), .1)))]), 'return must be on another layer'),
])
def test_refusals(build, message):
    with pytest.raises(ValueError, match=message):
        build()
