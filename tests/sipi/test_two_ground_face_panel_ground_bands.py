# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Metal bands of both grounded planes: two-ground face panel lines version 2 (constant and corner).

Version 2 of ``sipi.two-ground-face-panel-transmission-line`` and of
``sipi.two-ground-corner-face-panel-transmission-line`` is version 1 with ``ground_bands``: band k
is each plane within half width w_k of the signals' centre (beyond w_(k-1)), on both sides, with its
own bottom and top metal; beyond the last band the planes keep their reference metals. The engine
(galerkin ``solve_two_ground_rectangle_ground_bands`` / ``solve_two_ground_corner_rectangle_ground_bands``)
splits both planes and returns the edges result of the unsplit solve bit for bit. These tests are the
pre-registered closed criteria of HQ ``sipi-two-ground-face-panel-ground-bands`` (1-4, 6). The volume
comparison of the engine's band values is openphysics-lab ``ground-bands-two-ground-2026-12-09``
(#188): every decided entry passed, verdict withheld because the reference missed its own self-checks.
"""
import json

import numpy as np
import pytest

from sipi import CrossSection
from sipi.execution import normalize_saved, saved_schemas
from sipi.two_ground_corner_face_panel_line import TwoGroundCornerFacePanelTransmissionLineDocument as Corner
from sipi.two_ground_face_panel_line import TwoGroundFacePanelTransmissionLineDocument as Constant
import sipi.two_ground_corner_conductor as corner_current
import sipi.two_ground_face_conductor as constant_current
from test_two_ground_corner_face_panel_line import document as corner_document
from test_two_ground_face_panel_line import document as constant_document, metal

V1, V2 = 'sipi.two-ground-face-panel-transmission-line/1', 'sipi.two-ground-face-panel-transmission-line/2'
C1, C2 = 'sipi.two-ground-corner-face-panel-transmission-line/1', 'sipi.two-ground-corner-face-panel-transmission-line/2'
BOTTOM, TOP = 45e6, 21e6


def bands(*rows):
    return [dict(half_width_m=w, bottom=metal(b), top=metal(t)) for w, b, t in rows]


SAME = bands((.3e-3, BOTTOM, TOP), (.7e-3, BOTTOM, TOP), (1.5e-3, BOTTOM, TOP))
SPLIT = bands((.3e-3, 10e6, 30e6), (.7e-3, 20e6, 15e6))


def constant(kind='scalar', schema=V1, ground_bands=None):
    data = constant_document(kind).to_dict()
    data['schema'] = schema
    if ground_bands is not None:
        data['ground_bands'] = ground_bands
    return Constant.from_dict(data)


def corner(index=0, schema=C1, ground_bands=None, ground_modes=512):
    data = corner_document(index).to_dict()
    data['schema'] = schema
    data['panel'] = dict(data['panel'], panels_per_edge=64, ground_modes=ground_modes)
    if ground_bands is not None:
        data['ground_bands'] = ground_bands
    return Corner.from_dict(data)


CASES = {'constant scalar': lambda **k: constant('scalar', **{**k, 'schema': V2 if 'ground_bands' in k else V1}),
         'constant pair': lambda **k: constant('pair', **{**k, 'schema': V2 if 'ground_bands' in k else V1}),
         'constant guard': lambda **k: constant('guard', **{**k, 'schema': V2 if 'ground_bands' in k else V1}),
         'corner single': lambda **k: corner(0, **{**k, 'schema': C2 if 'ground_bands' in k else C1}),
         'corner pair': lambda **k: corner(1, **{**k, 'schema': C2 if 'ground_bands' in k else C1})}


def forbidden(*args, **kwargs):
    pytest.fail('field solve reached during input admission')


def test_version_2_roundtrip_is_field_free(monkeypatch):
    for module in (constant_current, corner_current):
        monkeypatch.setattr(module, '_solver', forbidden)
        monkeypatch.setattr(module, '_band_solver', forbidden)
    monkeypatch.setattr(CrossSection, 'mesh', forbidden)
    assert {V2, C2} <= set(saved_schemas())
    for make in CASES.values():
        doc = make(ground_bands=SPLIT)
        text = doc.dumps()
        data = json.loads(text)
        assert data['schema'] in (V2, C2) and data['ground_bands'] == SPLIT
        assert type(doc).loads(text).dumps() == text and normalize_saved(text) == text
        plain = json.loads(make().dumps())
        assert {k: v for k, v in data.items() if k not in ('schema', 'ground_bands')} == \
            {k: v for k, v in plain.items() if k != 'schema'}


@pytest.mark.parametrize('value, message', [
    ({}, 'ground_bands must be a list'),
    (bands(*[(1e-4 * (k + 1), BOTTOM, TOP) for k in range(17)]), 'at most 16 bands'),
    (bands((.7e-3, BOTTOM, TOP), (.3e-3, BOTTOM, TOP)), 'increase strictly'),
    (bands((.3e-3, BOTTOM, TOP), (.3e-3, BOTTOM, TOP)), 'increase strictly'),
    (bands((0., BOTTOM, TOP)), 'half_width_m'),
    ([dict(half_width_m=1e-4, bottom=metal(BOTTOM))], 'missing or unknown fields'),
    ([dict(half_width_m=1e-4, metal=metal(BOTTOM))], 'missing or unknown fields'),
    (bands((5e-3, BOTTOM, TOP)), 'strictly inside the box'),
])
@pytest.mark.parametrize('name', ['constant scalar', 'corner single'])
def test_version_2_refusals_before_any_solve(monkeypatch, name, value, message):
    for module in (constant_current, corner_current):
        monkeypatch.setattr(module, '_band_solver', forbidden)
    monkeypatch.setattr(CrossSection, 'mesh', forbidden)
    with pytest.raises(ValueError, match=message):
        CASES[name](ground_bands=value)


def test_version_1_never_reads_the_field_and_version_2_requires_it():
    for make, one, two in ((constant, V1, V2), (corner, C1, C2)):
        with pytest.raises(ValueError, match='missing or unknown fields'):
            make(schema=one, ground_bands=[])
        with pytest.raises(ValueError, match='missing or unknown fields'):
            make(schema=two)


@pytest.mark.parametrize('name', ['constant scalar', 'corner single'])
def test_empty_bands_are_version_1_exactly(name):
    plain = CASES[name]().analyze()
    empty = CASES[name](ground_bands=[]).analyze()
    for key in ('R', 'L', 'G', 'C'):
        assert np.array_equal(getattr(plain, key), getattr(empty, key)), key
    assert empty.current_factors.band_count == 0


@pytest.mark.parametrize('name', list(CASES))
def test_equal_band_metals_reproduce_version_1_and_bands_sum_to_each_plane(name):
    plain = CASES[name]().analyze()
    banded = CASES[name](ground_bands=SAME).analyze()
    for key in ('R', 'L'):
        a, b = getattr(plain, key), getattr(banded, key)
        assert np.max(abs(a - b)) <= 1e-12 * np.max(abs(a)), key
    for key in ('G', 'C'):
        assert np.array_equal(getattr(plain, key), getattr(banded, key)), key
    factors, whole = banded.current_factors, plain.current_factors
    n = len(factors.names)
    labels = list(factors.reference_labels)
    assert labels[:8] == ['reference:bottom:band:1', 'reference:bottom:band:2', 'reference:bottom:band:3',
                          'reference:bottom', 'reference:top:band:1', 'reference:top:band:2',
                          'reference:top:band:3', 'reference:top']
    assert banded.current_record()['labels'][4 * n:4 * n + 8] == labels[:8]
    for plane in range(2):
        rows = factors.parts[4 * n + 4 * plane:4 * n + 4 * plane + 4]
        part = whole.parts[4 * n + plane]
        assert np.max(abs(rows.sum(axis=0) - part)) <= 1e-12 * np.max(abs(part))
        currents = factors.current_integrals[4 * n + 4 * plane:4 * n + 4 * plane + 4]
        assert np.max(abs(currents.sum(axis=0) - whole.current_integrals[4 * n + plane])) <= 1e-12
    # the whole-conductor factors are those of the unsplit solve, bit for bit
    assert np.array_equal(factors.base.boundary_parts, whole.base.boundary_parts)


@pytest.mark.parametrize('name', ['constant scalar', 'corner single'])
def test_band_metals_weight_their_own_parts(name):
    plain = CASES[name]().analyze()
    banded = CASES[name](ground_bands=SPLIT).analyze()
    expected = np.einsum('fb,bij->fij', banded.conductor.surface_impedance.real, banded.current_factors.parts)
    assert np.max(abs(banded.R - expected)) <= 1e-12 * np.max(abs(expected))
    assert np.all(banded.R[:, 0, 0] > plain.R[:, 0, 0])   # lower bottom conductivity under the strip
    assert np.array_equal(banded.C, plain.C) and np.array_equal(banded.G, plain.G)


def test_corner_refusal_at_the_default_modes_is_reported():
    # Criterion 6: 256 modes checked against 128 can miss the engine's 1e-10 band check. Whatever
    # the engine decides for this strip, the document never substitutes another result.
    doc = corner(0, schema=C2, ground_bands=SPLIT, ground_modes=256)
    try:
        result = doc.analyze()
    except ValueError as error:
        assert 'refinement did not converge' in str(error)
    else:
        assert result.current_factors.band_count == 2
