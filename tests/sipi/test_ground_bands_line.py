# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Metal bands of the bottom plane: sipi.grounded-corner-face-panel-transmission-line/3 and transmission-line/14.

Version 3 of the corner face line is version 2 with ``ground_bands``: band k is the bottom plane
within half width w_k of the signals' centre (beyond w_(k-1)), on both sides, with its own metal;
beyond the last band the bottom keeps ``reference.bottom``. The engine
(galerkin ``solve_grounded_corner_rectangle_ground_bands``) splits its own bottom-current series at
c -+ w_k and returns the edges result of the unsplit solve bit for bit, so with every band metal
equal to the bottom metal R and L equal version 2 to rounding. Its volume comparison is the
openphysics-lab study "ground-plane bands" (2026-12-08; verdict withheld, see the engine's panel
electrostatics page). transmission-line/14 without ``ground_bands`` runs what version 13 runs.
"""
import json

import numpy as np
import pytest

from sipi import CrossSection, CrossSectionDocument
from sipi.circuit_document import CircuitDocument
from sipi.default_line import DefaultPanelTransmissionLineDocument as Line
from sipi.execution import normalize_saved, saved_schemas
from sipi.face_conductor import GroundBandMetals
from sipi.grounded_corner_conductor import ground_breaks
from sipi.grounded_corner_face_panel_line import GroundedCornerFacePanelTransmissionLineDocument as Document
from sipi.templates import stripline
import sipi.grounded_corner_conductor as current
from test_grounded_corner_face_panel_line import MESH, SECTIONS, document, faces, metal

V2 = 'sipi.grounded-corner-face-panel-transmission-line/2'
V3 = 'sipi.grounded-corner-face-panel-transmission-line/3'
BOTTOM = 45e6


def bands(*pairs):
    return [dict(half_width_m=w, metal=metal(s)) for w, s in pairs]


SAME = bands((.15e-3, BOTTOM), (.35e-3, BOTTOM), (.75e-3, BOTTOM))
SPLIT = bands((.15e-3, 10e6), (.35e-3, 20e6))


def forbidden(*args, **kwargs):
    pytest.fail('field solve reached during input admission')


def test_version_3_roundtrip_is_field_free(monkeypatch):
    monkeypatch.setattr(current, '_solver', forbidden)
    monkeypatch.setattr(current, '_band_solver', forbidden)
    monkeypatch.setattr(CrossSection, 'mesh', forbidden)
    assert V3 in saved_schemas()
    for kind in SECTIONS:
        doc = document(kind, schema=V3, ground_bands=SPLIT)
        text = doc.dumps()
        data = json.loads(text)
        assert data['schema'] == V3 and data['ground_bands'] == SPLIT
        assert Document.loads(text).dumps() == text and normalize_saved(text) == text
    empty = document(schema=V3, ground_bands=[])
    assert json.loads(empty.dumps())['ground_bands'] == []


@pytest.mark.parametrize('value, message', [
    ({}, 'ground_bands must be a list'),
    (bands(*[(1e-4 * (k + 1), BOTTOM) for k in range(17)]), 'at most 16 bands'),
    (bands((.35e-3, BOTTOM), (.15e-3, BOTTOM)), 'increase strictly'),
    (bands((.15e-3, BOTTOM), (.15e-3, BOTTOM)), 'increase strictly'),
    (bands((0., BOTTOM)), 'half_width_m'),
    (bands((-1e-4, BOTTOM)), 'half_width_m'),
    ([dict(half_width_m=1e-4)], 'missing or unknown fields'),
    ([dict(half_width_m=1e-4, metal=metal(BOTTOM), extra=1)], 'missing or unknown fields'),
    (bands((3e-3, BOTTOM)), 'strictly inside the box'),
])
def test_version_3_refusals_before_any_solve(monkeypatch, value, message):
    monkeypatch.setattr(current, '_band_solver', forbidden)
    monkeypatch.setattr(CrossSection, 'mesh', forbidden)
    with pytest.raises(ValueError, match=message):
        document(schema=V3, ground_bands=value)


def test_versions_1_and_2_never_read_the_field():
    for schema in ('sipi.grounded-corner-face-panel-transmission-line/1', V2):
        with pytest.raises(ValueError, match='missing or unknown fields'):
            document(schema=schema, ground_bands=[])


def test_breaks_are_the_signals_centre_plus_minus_the_half_widths():
    single, pair = SECTIONS['single'](), SECTIONS['pair']()
    assert np.allclose(ground_breaks(single, (.15e-3, .35e-3)), np.array([2.65, 2.85, 3.15, 3.35]) * 1e-3,
                       rtol=0, atol=1e-15)
    # the pair spans 2.6..3.4 mm in box coordinates: its centre is the box centre
    assert np.allclose(ground_breaks(pair, (.4e-3,)), np.array([2.6, 3.4]) * 1e-3, rtol=0, atol=1e-15)


@pytest.mark.parametrize('kind', list(SECTIONS))
def test_equal_band_metals_reproduce_version_2(kind):
    plain = document(kind, schema=V2).analyze()
    banded = document(kind, schema=V3, ground_bands=SAME).analyze()
    for name in ('R', 'L', 'G', 'C'):
        a, b = getattr(plain, name), getattr(banded, name)
        assert np.max(abs(a - b)) <= 1e-12 * np.max(abs(a)), name
    factors = banded.current_factors
    assert factors.bottom_labels == ('reference:bottom:band:1', 'reference:bottom:band:2',
                                     'reference:bottom:band:3', 'reference:bottom')
    n = len(factors.names)
    record = banded.current_record()
    assert record['labels'][4 * n:4 * n + 4] == list(factors.bottom_labels)
    # the bottom-plane parts sum to version 2's single bottom part, and its signed currents to -1
    whole_bottom = plain.current_factors.parts[4 * n]
    assert np.max(abs(factors.parts[4 * n:4 * n + 4].sum(axis=0) - whole_bottom)) <= 1e-12 * np.max(abs(whole_bottom))
    # under the single strip the central band carries the largest share of the bottom loss;
    # under the pair the band holding the two strips (0.15..0.35 mm from the centre) does
    shares = np.trace(factors.parts[4 * n:4 * n + 4], axis1=1, axis2=2)
    assert np.argmax(shares) == (0 if kind == 'single' else 1)


def test_band_metals_weight_their_own_parts():
    plain = document(schema=V2).analyze()
    banded = document(schema=V3, ground_bands=SPLIT).analyze()
    loss = banded.conductor
    factors = banded.current_factors
    expected = np.einsum('fb,bij->fij', loss.surface_impedance.real, factors.parts)
    assert np.max(abs(banded.R - expected)) <= 1e-12 * np.max(abs(expected))
    assert np.all(banded.R[:, 0, 0] > plain.R[:, 0, 0])      # lower conductivity under the strip
    assert np.array_equal(banded.C, plain.C) and np.array_equal(banded.G, plain.G)


def test_ground_band_metals_need_a_bottom_and_increasing_widths():
    from sipi.boundary_conductor import SurfaceMetal
    from sipi.face_conductor import ReferenceSurfaceMetals
    reference = ReferenceSurfaceMetals(SurfaceMetal(BOTTOM), None, None, {})
    with pytest.raises(ValueError, match='bottom metal'):
        GroundBandMetals(ReferenceSurfaceMetals(None, SurfaceMetal(1e7), None, {}), (1e-4,), (SurfaceMetal(1e7),))
    with pytest.raises(ValueError, match='strictly increasing'):
        GroundBandMetals(reference, (2e-4, 1e-4), (SurfaceMetal(1e7),) * 2)
    with pytest.raises(ValueError, match='one SurfaceMetal'):
        GroundBandMetals(reference, (1e-4, 2e-4), (SurfaceMetal(1e7),))


# transmission-line/14 ------------------------------------------------------------------------------

def line(schema='sipi.transmission-line/14', section=None, **extra):
    section = section or SECTIONS['single']()
    conductor = dict(kind='surface-faces', conductors={t.name: faces() for t in section.traces if not t.ground},
                     reference=dict(kind='surfaces', bottom=metal(BOTTOM), top=None, sides=None, conductors={}),
                     ground_thickness=35e-6)
    return Line(CrossSectionDocument(section, mesh=MESH), (1e9, 1e10), materials={}, conductor=conductor,
                length=.02, schema=schema, **extra)


def test_line_14_without_bands_runs_what_13_runs():
    plain = line()
    assert 'ground_bands' not in json.loads(plain.dumps())
    assert plain.equivalent_document().dumps() == line('sipi.transmission-line/13').equivalent_document().dumps()
    a, b = plain.analyze(), line('sipi.transmission-line/13').analyze()
    for name in ('R', 'L', 'G', 'C'):
        assert np.array_equal(getattr(a, name), getattr(b, name)), name


def test_line_14_with_bands_runs_version_3(monkeypatch):
    monkeypatch.setattr(current, '_band_solver', forbidden)
    doc = line(ground_bands=SPLIT)
    text = doc.dumps()
    assert json.loads(text)['ground_bands'] == SPLIT and normalize_saved(text) == text
    equivalent = doc.equivalent_document().to_dict()
    assert equivalent['schema'] == V3 and equivalent['ground_bands'] == SPLIT
    assert doc.method_document().to_dict()['ground_bands'] == SPLIT


def test_line_bands_are_refused_where_they_do_not_apply():
    where = 'ground_bands requires the panel method with surface-faces under a bottom ground'
    with pytest.raises(ValueError, match=where):
        line(ground_bands=SPLIT, current_method='volume-p1')
    with pytest.raises(ValueError, match='missing or unknown fields'):
        line('sipi.transmission-line/13', ground_bands=SPLIT)
    strip = stripline(width=.3e-3, plane_spacing=.5e-3, eps_r=4., thickness=35e-6, box_width=6e-3)
    conductor = dict(kind='surface-faces', conductors={t.name: faces() for t in strip.traces if not t.ground},
                     reference=dict(kind='surfaces', bottom=metal(BOTTOM), top=metal(BOTTOM), sides=None,
                                    conductors={}), ground_thickness=35e-6)
    with pytest.raises(ValueError, match=where):
        Line(CrossSectionDocument(strip, mesh=MESH), (1e9,), materials={}, conductor=conductor, length=.02,
             schema='sipi.transmission-line/14', ground_bands=SPLIT)


def test_only_the_new_containers_admit_line_14():
    network = dict(kind='transmission-line', document=line(ground_bands=SPLIT).to_dict())
    kwargs = dict(excitation=dict(kind='sources', voltages={'near:signal': 1}), terminations={})
    with pytest.raises(ValueError, match='nested transmission-line/14 requires circuit/8, network-assembly/9'):
        CircuitDocument(network, schema='sipi.circuit/7', **kwargs)
    assert CircuitDocument(network, schema='sipi.circuit/8', **kwargs).to_dict()['schema'] == 'sipi.circuit/8'
