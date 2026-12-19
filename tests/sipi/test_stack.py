# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0

"""sipi.stack: sipi takes the dimensions and material values of an OpenPhysics document exactly as simcase reads
them. Identity checks compare doubles by ``float.hex``, never by a tolerance.

``data/layered_column.json`` is the same file, byte for byte, as OpenPhysics' ``tests/simcase/data/
layered_column.json`` (sha256 below): a five-layer package column with assumed dimensions and values.
"""

import copy
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

simcase = pytest.importorskip("simcase.stack", reason="needs the OpenPhysics simcase package with simcase.stack")
import physmat  # noqa: E402  (installed with simcase)

from sipi import CrossSection, Layer, PowerPlane, Sink, Source, Trace, circle, edge, rectangle_outline  # noqa: E402
from sipi.stack import plane_from_stack, read, section_layer  # noqa: E402

COLUMN = Path(__file__).parent / "data" / "layered_column.json"
COLUMN_SHA256 = "fa3756b7f088ad02dc57d2325b6ac855e3e8fcdd97f9ee022f20f2d46dc8c511"
TEMPERATURES = (150.0, 293.15, 316.5, 319.01, 330.26, 1357.6)
V, I = 1.1, 10.0 / 1.1
PADS = [(3.5e-3, 2.5e-3), (3.5e-3, 5.1e-3), (8.0e-3, 2.5e-3), (8.0e-3, 5.1e-3)]


def terminals():
    return ([Source("vrm", edge((0, 0), (0, 7.6e-3)), voltage=V)],
            [Sink(f"s{i}", circle(c, 0.4e-3), current=I / 4) for i, c in enumerate(PADS)])


def column() -> dict:
    return json.loads(COLUMN.read_text(encoding="utf-8"))


def same(a, b) -> bool:
    return type(a) is type(b) and (a.hex() == b.hex() if isinstance(a, float) else a == b)


@pytest.fixture(scope="module")
def stack():
    return read(COLUMN)


def test_the_document_is_the_shared_one():
    assert hashlib.sha256(COLUMN.read_bytes()).hexdigest() == COLUMN_SHA256


def test_g3_the_plane_takes_the_stack_dimensions(stack):
    sources, sinks = terminals()
    plane = plane_from_stack(stack, "plane", temperature=316.5, sources=sources, sinks=sinks)
    assert same(float(plane.thickness), stack.layer("plane").thickness)
    (x0, x1), (y0, y1) = stack.footprint
    assert np.array_equal(plane.outline, np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]]))
    assert plane.outline.dtype == np.float64
    layer = section_layer(stack, "buildup", tan_delta=0.005)
    assert same(float(layer.thickness), stack.layer("buildup").thickness)


def test_g3_levels_are_the_ones_simcase_meshes(stack):
    from simcase import run
    z = set(np.unique(np.asarray(run(stack.document, verbose=False).node_coordinates)[:, 2]).tolist())
    plane, buildup = stack.layer("plane"), stack.layer("buildup")
    for level in (plane.z0, plane.z1, buildup.z1):
        assert level in z


def test_m1_constants_are_the_values_simcase_holds(stack):
    held = stack.document.si["materials"]["buildup"]["relative_permittivity"]
    layer = section_layer(COLUMN, "buildup", tan_delta=0.005)
    assert same(layer.eps_r, held.real) and held.imag == 0.0
    assert layer.tan_delta == 0.005 and layer.name == "buildup"


def test_m2_the_plane_conductivity_is_physmats_table(stack):
    sigma = physmat.material("copper_vs_temperature").properties["electrical_conductivity"].value
    for t in TEMPERATURES:
        sources, sinks = terminals()
        plane = plane_from_stack(stack, "plane", temperature=t, sources=sources, sinks=sinks)
        assert same(float(plane.conductivity), float(sigma(t)))
        assert same(float(plane.conductivity), stack.value("plane", "electrical_conductivity", temperature=t))


def test_h1_h3_a_constant_conductivity_gives_the_hand_built_plane_bit_for_bit():
    doc = column()
    doc["materials"]["cu"] = {"thermal_conductivity": "400 W/(m K)", "electrical_conductivity": "58 MS/m"}
    doc["geometry"]["components"]["column"]["features"][0]["layers"][1]["material"] = "cu"
    sources, sinks = terminals()
    from_doc = plane_from_stack(doc, "plane", sources=sources, sinks=sinks).solve(edge_size=0.2e-3)
    sources, sinks = terminals()
    by_hand = PowerPlane(rectangle_outline(0, 0, 11.5e-3, 7.6e-3), 15e-6, conductivity=5.8e7,
                         sources=sources, sinks=sinks).solve(edge_size=0.2e-3)
    assert same(float(from_doc.power_loss), float(by_hand.power_loss))
    for i in range(4):
        assert same(float(from_doc.drop(f"s{i}")), float(by_hand.drop(f"s{i}")))


def test_h1_both_products_read_the_one_document(stack):
    from simcase import run
    summary = run(stack.document, verbose=False).summary()
    assert abs(summary["heat_rate_imbalance"]["value"]) <= 1e-9
    sources, sinks = terminals()
    plane = plane_from_stack(COLUMN, "plane", temperature=316.5, sources=sources, sinks=sinks)
    result = plane.solve(edge_size=0.2e-3)
    assert result.power_loss > 0
    assert float(result.terminals["vrm"]["current"]) == pytest.approx(I, rel=1e-9)
    h, t = stack.layer("buildup").thickness, stack.layer("plane").thickness
    section = CrossSection([section_layer(stack, "buildup", tan_delta=0.005), Layer("air", 0.6e-3)],
                           [Trace("sig", 0.0, 25e-6, h, t)], width=1.2e-3)
    line = section.analyze()
    assert 40 < float(line.z0) < 120


@pytest.mark.parametrize("call, code", [
    (lambda s: plane_from_stack(s, "plane"), "E-KEY-MISSING"),
    (lambda s: plane_from_stack(s, "plane", temperature=149.9), "E-DOMAIN"),
    (lambda s: plane_from_stack(s, "plane", temperature=1357.7), "E-DOMAIN"),
    (lambda s: plane_from_stack(s, "lid", temperature=300), "E-KEY-UNKNOWN"),
    (lambda s: plane_from_stack(s, "core", temperature=300), "E-PROPERTY-MISSING"),
    (lambda s: section_layer(s, "core"), "E-PROPERTY-MISSING"),
])
def test_r1_refusals_come_with_their_code(stack, call, code):
    from simcase.stack import StackError
    with pytest.raises(StackError) as e:
        call(stack)
    assert e.value.code == code


def test_r1_a_lossy_complex_permittivity_is_refused():
    doc = column()
    doc["materials"]["buildup"]["relative_permittivity"] = {"re": 3.3, "im": 0.01}
    with pytest.raises(ValueError, match="imaginary part"):
        section_layer(doc, "buildup")


def test_r1_a_document_simcase_refuses_is_refused():
    from simcase import DocumentError
    doc = column()
    doc["materials"]["buildup"]["loss_tangent"] = 0.005
    with pytest.raises(DocumentError) as e:
        section_layer(doc, "buildup")
    assert "E-CONTRACT" in {d.code for d in e.value.diagnostics if d.severity == "error"}


def test_a_stack_of_another_component_is_refused(stack):
    with pytest.raises(ValueError, match="component"):
        read(stack, "other")


def test_reading_does_not_change_the_document():
    doc = column()
    before = copy.deepcopy(doc)
    section_layer(doc, "buildup")
    assert doc == before
