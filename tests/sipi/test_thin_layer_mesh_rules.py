# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0

"""Mesh rules for thin metal and thin dielectric layers.

metal_size from the skin depth, the refusal text of the skin-depth gate, the
plate share in the conductor point-limit message and the one-time rebuild of a
default cross-section mesh whose edge_size a thin layer set.
"""

import math
import warnings

import numpy as np
import pytest
from meshine import MeshSizeLimitError

import sipi
from sipi import CrossSection, Layer, Trace, ThinLayerMeshWarning, conductor_mesh, crosssection
from sipi.conductor_mesh import SKIN_DEPTH_FRACTION, mesh_conductor_section, skin_depth_metal_size
from sipi.constants import mu_0

UM = 1e-6
SIGMA, F = 4e7, 100e9


def _cpw(t=0.3 * UM, bottom='open'):
    w, g, p = 10 * UM, 2 * UM, 10 * UM
    off = w / 2 + g + p / 2
    layers = ([Layer('below', 100 * UM, 1.), Layer('sub', 100 * UM, 1.), Layer('air', 200 * UM, 1.)]
              if bottom == 'open' else [Layer('sub', 200 * UM, 1.), Layer('air', 200 * UM, 1.)])
    return CrossSection(layers, [Trace('s', 0, w, 200 * UM, t), Trace('gl', -off, p, 200 * UM, t, ground=True),
                                 Trace('gr', off, p, 200 * UM, t, ground=True)],
                        width=400 * UM, bottom=bottom, top='open')


def test_skin_depth_metal_size_is_the_fraction_of_the_thinnest_skin_depth():
    depth = math.sqrt(2 / (2 * math.pi * F * mu_0 * SIGMA))
    assert skin_depth_metal_size(F, SIGMA) == pytest.approx(SKIN_DEPTH_FRACTION * depth, rel=1e-14)
    assert SKIN_DEPTH_FRACTION == 0.6
    # Arrays: the largest conductivity and permeability give the thinnest depth.
    assert skin_depth_metal_size(F, [SIGMA / 2, SIGMA], [1.0, 1.0]) == skin_depth_metal_size(F, SIGMA)
    assert skin_depth_metal_size(F, SIGMA, 4.0, fraction=1.0) == pytest.approx(depth / 2, rel=1e-14)
    for bad in (dict(max_frequency=0.), dict(conductivity=-1.), dict(relative_permeability=0.),
                dict(fraction=1.5), dict(conductivity=[])):
        kwargs = dict(max_frequency=F, conductivity=SIGMA) | bad
        with pytest.raises(ValueError):
            skin_depth_metal_size(**kwargs)


def test_metal_size_none_is_the_same_mesh_as_the_explicit_size_and_passes_the_gate():
    common = dict(ground_thickness=UM, padding=200 * UM, far_size=50 * UM, grade=.2)
    auto = mesh_conductor_section(_cpw(), metal_size=None, max_frequency=F, conductivity=SIGMA, **common)
    explicit = mesh_conductor_section(_cpw(), metal_size=skin_depth_metal_size(F, SIGMA), **common)
    np.testing.assert_array_equal(auto.mesh.nodes, explicit.mesh.nodes)
    np.testing.assert_array_equal(auto.mesh.triangles, explicit.mesh.triangles)
    assert dict(auto.settings['metal_size_rule']) == dict(max_frequency=F, fraction=0.6)
    assert 'metal_size_rule' not in explicit.settings
    result = auto.impedance([1e9, F], conductivity=SIGMA)
    assert np.all(result.max_edge_over_skin_depth <= 1)
    np.testing.assert_array_equal(result.R, explicit.impedance([1e9, F], conductivity=SIGMA).R)


def test_metal_size_rule_inputs_are_refused_when_ambiguous_or_missing():
    common = dict(ground_thickness=UM, padding=200 * UM, far_size=50 * UM)
    with pytest.raises(ValueError, match='metal_size=None with max_frequency and conductivity'):
        mesh_conductor_section(_cpw(), max_frequency=F, **common)
    with pytest.raises(ValueError, match='not with an explicit metal_size'):
        mesh_conductor_section(_cpw(), metal_size=UM, max_frequency=F, conductivity=SIGMA, **common)
    with pytest.raises(ValueError, match='not with an explicit metal_size'):
        mesh_conductor_section(_cpw(), metal_size=UM, relative_permeability=2.0, **common)


def test_the_skin_depth_refusal_names_the_frequency_ratio_and_the_remedy():
    volume = mesh_conductor_section(_cpw(), ground_thickness=UM, padding=200 * UM, metal_size=1 * UM,
                                    far_size=50 * UM)
    with pytest.raises(ValueError) as caught:
        volume.impedance([1e9, F], conductivity=SIGMA)
    message = str(caught.value)
    assert message.startswith('metal mesh edge exceeds skin depth; refine the metal volume mesh')
    assert 'At 1e+11 Hz the longest metal edge is' in message and 'times the skin depth' in message
    assert 'metal_size=None with max_frequency' in message and 'skin_depth_metal_size' in message


def test_the_conductor_point_limit_message_names_the_plate_share(monkeypatch):
    original = conductor_mesh.generate

    def bounded(*args, **kwargs):
        kwargs['max_points'] = 200
        return original(*args, **kwargs)
    monkeypatch.setattr(conductor_mesh, 'generate', bounded)
    with pytest.raises(MeshSizeLimitError) as caught:
        mesh_conductor_section(_cpw(bottom='ground'), ground_thickness=20 * UM, padding=200 * UM,
                               metal_size=None, max_frequency=F, conductivity=SIGMA, far_size=50 * UM)
    message = str(caught.value)
    assert 'The box-ground plates are' in message and 'ground_thickness' in message
    assert 'metal_size is 0.6 skin depths at max_frequency 1e+11 Hz' in message
    # Without plates (open bottom) the message stays the general one.
    with pytest.raises(MeshSizeLimitError) as caught:
        mesh_conductor_section(_cpw(), ground_thickness=UM, padding=200 * UM, metal_size=.05 * UM,
                               far_size=50 * UM)
    assert 'box-ground plates' not in str(caught.value) and 'max_frequency' not in str(caught.value)


H = 1e-3


def _film(film):
    return CrossSection([Layer('sub', H, 4.3), Layer('film', film, 3.0), Layer('air', 10 * H)],
                        [Trace('s', 0.0, 0.3 * H, H + film, 0.0)], 20 * H)


def _limit(monkeypatch, points):
    original = crosssection.generate

    def bounded(*args, **kwargs):
        kwargs['max_points'] = points if kwargs.get('max_points', 300_000) is not None else None
        return original(*args, **kwargs)
    monkeypatch.setattr(crosssection, 'generate', bounded)


def test_a_thin_layer_default_refused_at_the_limit_is_rebuilt_once_with_a_warning(monkeypatch):
    section = _film(20 * UM)
    first = section.mesh_settings()['edge_size']
    thin = section._thin_layer_edge()
    assert first == pytest.approx(20 * UM / 100) and thin == pytest.approx(20 * UM / 10)
    _limit(monkeypatch, 20_000)
    with pytest.warns(ThinLayerMeshWarning, match=r"layer 'film' thickness .* / 100 .*thickness / 10"):
        rebuilt = section.mesh()
    expected = section.mesh(edge_size=thin)
    np.testing.assert_array_equal(rebuilt.mesh.nodes, expected.mesh.nodes)
    # An explicit edge_size or a lower explicit limit refuses as before.
    with pytest.raises(MeshSizeLimitError, match='edge_size was given explicitly'):
        section.mesh(edge_size=first)
    with pytest.raises(MeshSizeLimitError, match="layer 'film' thickness"):
        section.mesh(max_points=150_000)


def test_a_mesh_that_fits_is_unchanged_and_no_warning_is_issued():
    section = _film(20 * UM)
    with warnings.catch_warnings():
        warnings.simplefilter('error', ThinLayerMeshWarning)
        plain = section.mesh()
    explicit = section.mesh(edge_size=section.mesh_settings()['edge_size'])
    np.testing.assert_array_equal(plain.mesh.nodes, explicit.mesh.nodes)


def test_a_section_whose_edge_is_not_set_by_a_layer_is_not_rebuilt(monkeypatch):
    section = CrossSection([Layer('sub', H, 4.3), Layer('air', 10 * H)],
                           [Trace('s', 0.0, 0.3 * H, H, 0.0), Trace('g', 0.5 * H, 0.5 * H, H, 0.0, ground=True)],
                           20 * H)
    assert section._thin_layer_edge() is None
    _limit(monkeypatch, 50)
    with pytest.raises(MeshSizeLimitError, match="gap between traces 's' and 'g'"):
        section.mesh()


def test_the_rebuild_keeps_the_first_refusal_when_it_does_not_fit_either(monkeypatch):
    _limit(monkeypatch, 50)
    with pytest.raises(MeshSizeLimitError) as caught:
        _film(20 * UM).mesh()
    assert str(caught.value).startswith('more than 50 points')
    assert "layer 'film' thickness (2e-05 m) / 100" in str(caught.value)
    assert type(caught.value.__cause__) is MeshSizeLimitError


def test_the_warning_is_public():
    assert sipi.ThinLayerMeshWarning is ThinLayerMeshWarning and issubclass(ThinLayerMeshWarning, UserWarning)
