# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""The Names paragraph of each surface template factory describes the geometry it builds.

Every microstrip and coplanar factory that gets a Names paragraph is built with distinct
values for its geometry arguments; each sentence of the paragraph is then checked
against the CrossSection: trace widths, top widths and thicknesses, the signal and
ground gaps measured between bottom edges, the substrate layers the copper sits on and
the coating layer or film. No field is solved.
"""
import inspect
import math

import pytest

from sipi import templates

VALUES = dict(width=1e-4, left_width=1e-4, right_width=1.2e-4, top_width=.8e-4,
              left_top_width=.8e-4, right_top_width=.9e-4, gap=1.1e-4, ground_gap=1.3e-4,
              ground_width=3e-4, thickness=3e-5, left_thickness=3e-5, right_thickness=3.5e-5,
              ground_thickness=2e-5, substrate_height=2e-4, lower_height=1e-4, upper_height=2e-4,
              eps_r=4., lower_eps_r=4.2, upper_eps_r=3.8, coating_height=6e-5,
              coating_thickness=5e-6, coating_eps_r=3.5)
NAMED = [name for name in templates.__all__ if callable(getattr(templates, name))
         and 'Names: ' in (getattr(templates, name).__doc__ or '')]


def close(a, b):
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-15)


def test_every_surface_factory_has_names():
    expected = [name for name in templates.__all__ if callable(getattr(templates, name))
                and ('microstrip' in name or 'coplanar' in name) and 'stripline' not in name
                and name not in ('cutout_reference_microstrip', 'one_sided_grounded_coplanar')]
    assert NAMED == expected and len(NAMED) == 54


@pytest.mark.parametrize('name', NAMED)
def test_names_describe_the_built_section(name):
    factory = getattr(templates, name)
    parameters = inspect.signature(factory).parameters
    doc = factory.__doc__
    names = doc[doc.index('Names: '):].split('\n\n')[0]
    for key in parameters:
        if key in VALUES and key not in ('eps_r',) and not key.endswith(('_eps_r', 'tan_delta')):
            assert key in names, key
    section = factory(**{k: v for k, v in VALUES.items() if k in parameters})
    signals = sorted((t for t in section.traces if not t.ground), key=lambda t: t.x)
    grounds = sorted((t for t in section.traces if t.ground), key=lambda t: t.x)
    layers = {layer.name: layer for layer in section.layers}
    base = 0.
    for layer in section.layers:
        base += layer.thickness
        if layer.name in ('substrate', 'upper'):
            break

    def edge(trace, side):
        return trace.x + side*trace.width/2

    assert len(signals) == (2 if 'coupled' in name else 1)
    if 'width' in parameters:
        assert all(close(t.width, VALUES['width']) for t in signals)
    if 'left_width' in parameters:
        assert close(signals[0].width, 1e-4) and close(signals[1].width, 1.2e-4)
    if 'top_width' in parameters:
        assert all(close(t.top_width, VALUES['top_width']) for t in signals)
    if 'left_top_width' in parameters:
        assert close(signals[0].top_width, .8e-4) and close(signals[1].top_width, .9e-4)
    if 'thickness' in parameters:
        assert all(close(t.thickness, VALUES['thickness']) for t in signals)
    if 'left_thickness' in parameters:
        assert close(signals[0].thickness, 3e-5) and close(signals[1].thickness, 3.5e-5)
    if 'ground_width' in parameters:
        assert len(grounds) == 2 and all(close(g.width, VALUES['ground_width']) for g in grounds)
        shared = 'ground_thickness' not in parameters
        assert (', shared by the finite grounds' in names) == shared
        expected = VALUES['thickness'] if shared else VALUES['ground_thickness']
        assert all(close(g.thickness, expected) for g in grounds)
    if 'gap' in parameters:
        if len(signals) == 2:
            assert close(edge(signals[1], -1) - edge(signals[0], 1), VALUES['gap'])
        else:
            assert close(edge(grounds[1], -1) - edge(signals[0], 1), VALUES['gap'])
            assert close(edge(signals[0], -1) - edge(grounds[0], 1), VALUES['gap'])
    if 'ground_gap' in parameters:
        assert close(edge(grounds[1], -1) - edge(signals[-1], 1), VALUES['ground_gap'])
        assert close(edge(signals[0], -1) - edge(grounds[0], 1), VALUES['ground_gap'])
    if 'substrate_height' in parameters:
        assert close(layers['substrate'].thickness, VALUES['substrate_height'])
        assert all(close(t.y, base) for t in signals)
    if 'lower_height' in parameters:
        assert close(layers['lower'].thickness, 1e-4) and close(layers['upper'].thickness, 2e-4)
        assert close(layers['lower'].eps_r, 4.2) and close(layers['upper'].eps_r, 3.8)
        assert all(close(t.y, base) for t in signals)
    if 'coating_height' in parameters:
        assert close(layers['coating'].thickness, 6e-5) and close(layers['coating'].eps_r, 3.5)
    if 'coating_thickness' in parameters:
        assert any(getattr(region, 'eps_r', None) == 3.5 for region in section.dielectric_regions)
