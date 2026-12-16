# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""The Names paragraph of each template factory describes the geometry it builds.

Every microstrip, coplanar, stripline and broadside factory gets a Names paragraph. Each
is built with distinct values for its geometry arguments, and each sentence of the
paragraph is then checked against the CrossSection: trace widths, top widths and
thicknesses, the signal and ground gaps measured between bottom edges (between facing
faces for broadside pairs), the substrate or dielectric layers relative to the copper,
the plane spacing and trace height, the broadside offset, and the coating layer or film.
The Returns paragraph is checked too: each factory returns a CrossSection, and a
relative permittivity below 1 raises ValueError. No field is solved.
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
              coating_thickness=5e-6, coating_eps_r=3.5, plane_spacing=1e-3, trace_height=3e-4,
              middle_height=2.5e-4, middle_eps_r=3.9, lower_width=1e-4, upper_width=1.2e-4,
              lower_top_width=.8e-4, upper_top_width=1.3e-4, lower_thickness=3e-5,
              upper_thickness=3.5e-5, gap_lower_height=4e-5, offset=5e-5, gap_eps_r=3.3,
              gap_lower_eps_r=3.3, gap_upper_eps_r=3.6, cutout_width=4e-4, plane_width=3e-4)
NAMED = [name for name in templates.__all__ if callable(getattr(templates, name))
         and 'Names: ' in (getattr(templates, name).__doc__ or '')]


def close(a, b):
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-15)


def test_every_geometry_factory_has_names():
    expected = [name for name in templates.__all__ if callable(getattr(templates, name))
                and ('microstrip' in name or 'coplanar' in name or 'stripline' in name)]
    assert NAMED == expected and len(NAMED) == 76


def named(factory):
    doc = factory.__doc__
    return doc[doc.index('Names: '):].split('\n\n')[0]


def built(factory):
    parameters = inspect.signature(factory).parameters
    return parameters, factory(**{k: v for k, v in VALUES.items() if k in parameters})


@pytest.mark.parametrize('name', [n for n in NAMED if 'broadside' in n])
def test_broadside_names_describe_the_built_section(name):
    factory = getattr(templates, name)
    parameters, section = built(factory)
    names = named(factory)
    for key in parameters:
        if key in VALUES and key != 'eps_r' and not key.endswith(('_eps_r', 'tan_delta')):
            assert key in names, key
    lower, upper = sorted(section.traces, key=lambda t: t.y)
    assert (lower.name, upper.name) == ('positive', 'negative') and section.top == 'ground'
    layers = {layer.name: layer for layer in section.layers}
    widths = ((VALUES['width'],)*2 if 'width' in parameters
              else (VALUES['lower_width'], VALUES['upper_width']))
    assert close(lower.width, widths[0]) and close(upper.width, widths[1])
    if 'lower_top_width' in parameters:
        assert close(lower.top_width, .8e-4) and close(upper.top_width, 1.3e-4)
    thick = ((VALUES['thickness'],)*2 if 'thickness' in parameters
             else (VALUES['lower_thickness'], VALUES['upper_thickness']))
    assert close(lower.thickness, thick[0]) and close(upper.thickness, thick[1])
    assert close(upper.y - (lower.y + lower.thickness), VALUES['gap'])
    if 'offset' in parameters:
        assert close(lower.x, -VALUES['offset']/2) and close(upper.x, VALUES['offset']/2)
    total = sum(layer.thickness for layer in section.layers)
    if 'plane_spacing' in parameters:
        assert close(total, VALUES['plane_spacing'])
    if 'lower_height' in parameters:
        assert close(lower.y, VALUES['lower_height'])
        assert close(total - (upper.y + upper.thickness), VALUES['upper_height'])
        assert close(layers['lower'].eps_r, 4.2) and close(layers['upper'].eps_r, 3.8)
    if 'gap_eps_r' in parameters:
        assert close(layers['gap'].eps_r, 3.3) and close(layers['gap'].thickness, VALUES['gap'])
    if 'gap_lower_height' in parameters:
        assert close(layers['gap_lower'].thickness, 4e-5) and close(layers['gap_lower'].eps_r, 3.3)
        assert close(layers['gap_upper'].eps_r, 3.6)
        assert close(layers['lower'].thickness, lower.y + lower.thickness)


@pytest.mark.parametrize('name', [n for n in NAMED if 'broadside' not in n])
def test_names_describe_the_built_section(name):
    factory = getattr(templates, name)
    parameters = inspect.signature(factory).parameters
    doc = factory.__doc__
    names = doc[doc.index('Names: '):].split('\n\n')[0]
    for key in parameters:
        if key in VALUES and key not in ('eps_r',) and not key.endswith(('_eps_r', 'tan_delta')):
            # cutout_width and plane_width are named in the docstring body.
            assert key in (doc if key in ('cutout_width', 'plane_width') else names), key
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
    one_sided = name == 'one_sided_grounded_coplanar'
    if one_sided:
        grounds = [grounds[0]]*2  # the single ground on the right; the signal stays at x=0
        assert grounds[0].x > 0 and close(signals[0].x, 0.)
    if 'ground_width' in parameters:
        assert all(close(g.width, VALUES['ground_width']) for g in grounds)
        assert len({g.name for g in grounds}) == (1 if one_sided else 2)
        shared = 'ground_thickness' not in parameters
        assert (', shared by the finite ground' in names) == shared
        expected = VALUES['thickness'] if shared else VALUES['ground_thickness']
        assert all(close(g.thickness, expected) for g in grounds)
    if 'gap' in parameters:
        if len(signals) == 2:
            assert close(edge(signals[1], -1) - edge(signals[0], 1), VALUES['gap'])
        elif one_sided:
            assert close(edge(grounds[1], -1) - edge(signals[0], 1), VALUES['gap'])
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
        if 'stripline' in name:
            # Buried: the copper bottom face is at lower_height; the layer above it
            # (middle or upper) contains the copper.
            assert section.top == 'ground'
            assert all(close(t.y, 1e-4) for t in signals)
            above = layers['middle' if 'middle_height' in parameters else 'upper']
            assert all(t.thickness < above.thickness for t in signals)
        else:
            assert all(close(t.y, base) for t in signals)
        if name == 'cutout_reference_microstrip':
            # The inner-plane strips sit on lower_height; upper_height ends at the trace.
            assert [g.name for g in grounds] == ['plane_left', 'plane_right']
            assert all(close(g.y, 1e-4) for g in grounds)
            assert all(close(t.y - 1e-4, 2e-4) for t in signals)
    if 'middle_height' in parameters:
        assert close(layers['middle'].thickness, 2.5e-4) and close(layers['middle'].eps_r, 3.9)
        assert [layer.name for layer in section.layers] == ['lower', 'middle', 'upper']
    if 'plane_spacing' in parameters:
        assert section.top == 'ground' and close(sum(l.thickness for l in section.layers), 1e-3)
    if 'trace_height' in parameters:
        assert all(close(t.y, VALUES['trace_height']) for t in signals)
    if 'coating_height' in parameters:
        assert close(layers['coating'].thickness, 6e-5) and close(layers['coating'].eps_r, 3.5)
    if 'coating_thickness' in parameters:
        assert any(getattr(region, 'eps_r', None) == 3.5 for region in section.dielectric_regions)


@pytest.mark.parametrize('name', NAMED)
def test_returns_paragraph_holds(name):
    # Returns a CrossSection; a permittivity below 1 raises ValueError.
    from sipi import CrossSection
    factory = getattr(templates, name)
    assert 'Returns: a CrossSection, without meshing or solving.' in factory.__doc__
    parameters, section = built(factory)
    assert isinstance(section, CrossSection)
    key = next(k for k in parameters if k.endswith('eps_r') and k in VALUES)
    values = {k: v for k, v in VALUES.items() if k in parameters}
    with pytest.raises(ValueError):
        factory(**{**values, key: .5})
