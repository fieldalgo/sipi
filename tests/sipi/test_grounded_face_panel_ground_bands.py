# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Metal bands of the bottom plane on constant panels: sipi.grounded-face-panel-transmission-line/2.

Version 2 is version 1 with ``ground_bands`` (the field of
sipi.grounded-corner-face-panel-transmission-line/3, same meaning). The engine
(galerkin ``solve_grounded_rectangle_ground_bands``) integrates its own constant-panel
bottom-current series over the bands and returns the edges result of the unsplit solve bit for
bit, so without bands version 2 equals version 1 exactly and with every band metal equal to the
bottom metal R and L equal version 1 to rounding. The volume comparison of the engine's band
values is the openphysics-lab study "ground-plane bands" (2026-12-08; constant panels at 128
agree with the corner solver to 2e-7 of the band scale there).
"""
import json

import numpy as np
import pytest

from sipi import CrossSection
from sipi.execution import normalize_saved, saved_schemas
from sipi.grounded_face_panel_line import GroundedFacePanelTransmissionLineDocument as Document
import sipi.grounded_face_conductor as current
from test_grounded_corner_face_panel_line import SECTIONS, document, metal

V1 = 'sipi.grounded-face-panel-transmission-line/1'
V2 = 'sipi.grounded-face-panel-transmission-line/2'
BOTTOM = 45e6
PANEL = dict(panels_per_edge=32)


def bands(*pairs):
    return [dict(half_width_m=w, metal=metal(s)) for w, s in pairs]


SAME = bands((.15e-3, BOTTOM), (.35e-3, BOTTOM), (.75e-3, BOTTOM))
SPLIT = bands((.15e-3, 10e6), (.35e-3, 20e6))


def constant(kind='single', **extra):
    return document(kind, cls=Document, **PANEL, **extra)


def forbidden(*args, **kwargs):
    pytest.fail('field solve reached during input admission')


def test_version_2_roundtrip_is_field_free(monkeypatch):
    monkeypatch.setattr(current, '_solver', forbidden)
    monkeypatch.setattr(current, '_band_solver', forbidden)
    monkeypatch.setattr(CrossSection, 'mesh', forbidden)
    assert V2 in saved_schemas()
    for kind in SECTIONS:
        doc = constant(kind, schema=V2, ground_bands=SPLIT)
        text = doc.dumps()
        data = json.loads(text)
        assert data['schema'] == V2 and data['ground_bands'] == SPLIT
        assert Document.loads(text).dumps() == text and normalize_saved(text) == text
        # the other fields are version 1's, unchanged
        plain = json.loads(constant(kind).dumps())
        assert {k: v for k, v in data.items() if k not in ('schema', 'ground_bands')} == \
            {k: v for k, v in plain.items() if k != 'schema'}
    assert json.loads(constant(schema=V2, ground_bands=[]).dumps())['ground_bands'] == []


@pytest.mark.parametrize('value, message', [
    ({}, 'ground_bands must be a list'),
    (bands(*[(1e-4 * (k + 1), BOTTOM) for k in range(17)]), 'at most 16 bands'),
    (bands((.35e-3, BOTTOM), (.15e-3, BOTTOM)), 'increase strictly'),
    (bands((0., BOTTOM)), 'half_width_m'),
    ([dict(half_width_m=1e-4)], 'missing or unknown fields'),
    (bands((3e-3, BOTTOM)), 'strictly inside the box'),
])
def test_version_2_refusals_before_any_solve(monkeypatch, value, message):
    monkeypatch.setattr(current, '_band_solver', forbidden)
    monkeypatch.setattr(CrossSection, 'mesh', forbidden)
    with pytest.raises(ValueError, match=message):
        constant(schema=V2, ground_bands=value)


def test_version_1_never_reads_the_field_and_version_2_requires_it():
    with pytest.raises(ValueError, match='missing or unknown fields'):
        constant(schema=V1, ground_bands=[])
    with pytest.raises(ValueError, match='missing or unknown fields'):
        constant(schema=V2)


def test_empty_bands_are_version_1_exactly():
    plain = constant().analyze()
    empty = constant(schema=V2, ground_bands=[]).analyze()
    for name in ('R', 'L', 'G', 'C'):
        assert np.array_equal(getattr(plain, name), getattr(empty, name)), name
    assert empty.current_factors.bottom_labels == ('reference:bottom',)


@pytest.mark.parametrize('kind', list(SECTIONS))
def test_equal_band_metals_reproduce_version_1(kind):
    plain = constant(kind).analyze()
    banded = constant(kind, schema=V2, ground_bands=SAME).analyze()
    for name in ('R', 'L', 'G', 'C'):
        a, b = getattr(plain, name), getattr(banded, name)
        assert np.max(abs(a - b)) <= 1e-12 * np.max(abs(a)), name
    factors = banded.current_factors
    assert factors.bottom_labels == ('reference:bottom:band:1', 'reference:bottom:band:2',
                                     'reference:bottom:band:3', 'reference:bottom')
    n = len(factors.names)
    assert banded.current_record()['labels'][4 * n:4 * n + 4] == list(factors.bottom_labels)
    whole_bottom = plain.current_factors.parts[4 * n]
    assert np.max(abs(factors.parts[4 * n:4 * n + 4].sum(axis=0) - whole_bottom)) <= \
        1e-12 * np.max(abs(whole_bottom))
    # the whole-conductor factors are those of the unsplit solve, bit for bit
    assert np.array_equal(factors.base.parts, plain.current_factors.base.parts)
    shares = np.trace(factors.parts[4 * n:4 * n + 4], axis1=1, axis2=2)
    assert np.argmax(shares) == (0 if kind == 'single' else 1)


def test_band_metals_weight_their_own_parts():
    plain = constant().analyze()
    banded = constant(schema=V2, ground_bands=SPLIT).analyze()
    factors = banded.current_factors
    expected = np.einsum('fb,bij->fij', banded.conductor.surface_impedance.real, factors.parts)
    assert np.max(abs(banded.R - expected)) <= 1e-12 * np.max(abs(expected))
    assert np.all(banded.R[:, 0, 0] > plain.R[:, 0, 0])      # lower conductivity under the strip
    assert np.array_equal(banded.C, plain.C) and np.array_equal(banded.G, plain.G)


def test_constant_bands_agree_with_the_corner_bands():
    # Far from the strip corners the two discretizations give the same bottom-band parts.
    from sipi.grounded_corner_face_panel_line import GroundedCornerFacePanelTransmissionLineDocument as Corner
    a = constant(schema=V2, ground_bands=SPLIT, ).analyze().current_factors
    b = document(cls=Corner, schema='sipi.grounded-corner-face-panel-transmission-line/3',
                 ground_bands=SPLIT).analyze().current_factors
    n = len(a.names)
    pa, pb = a.parts[4 * n:4 * n + 3], b.parts[4 * n:4 * n + 3]
    assert np.max(abs(pa - pb) / abs(pb)) <= 1e-3
