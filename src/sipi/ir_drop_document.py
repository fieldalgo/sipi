# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0

"""Saved DC voltage drop (IR drop) of one power plane: ``sipi.ir-drop/1``.

The document holds what ``sipi.PowerPlane`` takes, in SI units: the copper outline,
holes, thickness and conductivity, the terminals (sources at a fixed voltage, sinks
drawing a fixed current) and the mesh settings. ``analyze`` builds the plane and calls
``PowerPlane.solve`` with those settings and nothing else, so a saved run gives the
same numbers as the Python call (docs/power-plane-drop.md).

A shape is ``{"polygon": [[x, y], ...]}`` or ``{"circle": {"center": [x, y],
"radius_m": r, "segments": n}}``. A terminal's ``contact`` is such a shape (a hole
whose edge is the contact), ``{"edge": [[x0, y0], [x1, y1]]}`` (a straight piece of
the outline) or ``{"outline": true}`` (the whole outer edge).

The plane thermal model (``PlaneThermal``) is not part of this version.
"""

from __future__ import annotations

import json

import numpy as np

from ._validation import _integer, _json_copy, _keys, _number, _unique_object
from .plane import COPPER_CONDUCTIVITY, PowerPlane, Sink, Source, _is_edge, circle, edge

__all__ = ["IRDropDocument", "IRDropStackDocument", "SCHEMA", "SCHEMA_STACK"]

SCHEMA = "sipi.ir-drop/1"

#: Most terminals, holes and vertices of one polygon a document may hold.
MAX_TERMINALS = 100
MAX_HOLES = 1000
MAX_VERTICES = 4096

MESH_DEFAULTS = dict(edge_size_m=None, far_size_m=None, grade=0.2, min_angle_deg=28.0)


def _positive(name, value):
    value = _number(value, name)
    if value <= 0:
        raise ValueError(f"{name} must be > 0")
    return value


def _point(value, where):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{where} must be [x, y]")
    return [_number(c, f"{where} coordinate") for c in value]


def _shape(value, where):
    """Canonical shape dict and the object PowerPlane takes (polygon or circle)."""
    if not isinstance(value, dict) or len(value) != 1:
        raise ValueError(f"{where} must be an object with exactly one of polygon, circle")
    if "polygon" in value:
        points = value["polygon"]
        if not isinstance(points, list) or not 3 <= len(points) <= MAX_VERTICES:
            raise ValueError(f"{where} polygon must be a list of 3..{MAX_VERTICES} [x, y] points")
        points = [_point(p, f"{where} polygon point") for p in points]
        return dict(polygon=points), np.array(points, dtype=float)
    if "circle" in value:
        data = value["circle"]
        _keys(data, ("center", "radius_m", "segments"), where=f"{where} circle")
        center = _point(data["center"], f"{where} circle center")
        radius = _positive(f"{where} radius_m", data["radius_m"])
        segments = _integer(f"{where} segments", data["segments"], 8, 256)
        return (dict(circle=dict(center=center, radius_m=radius, segments=segments)),
                circle(center, radius, n=segments))
    raise ValueError(f"{where} must be an object with exactly one of polygon, circle")


def _contact(value, where):
    """Canonical contact dict and the shape a Source or Sink takes."""
    if isinstance(value, dict) and len(value) == 1 and "edge" in value:
        ends = value["edge"]
        if not isinstance(ends, list) or len(ends) != 2:
            raise ValueError(f"{where} edge must be [[x0, y0], [x1, y1]]")
        p0, p1 = (_point(p, f"{where} edge end") for p in ends)
        return dict(edge=[p0, p1]), edge(p0, p1)
    if isinstance(value, dict) and len(value) == 1 and "outline" in value:
        if value["outline"] is not True:
            raise ValueError(f'{where} outline must be true')
        return dict(outline=True), "outline"
    if not isinstance(value, dict) or len(value) != 1 or not ({"polygon", "circle"} & set(value)):
        raise ValueError(f"{where} must be an object with exactly one of polygon, circle, edge, outline")
    return _shape(value, where)


class IRDropDocument:
    """Strict ``sipi.ir-drop/1``: one copper plane, its terminals and its mesh settings.

    plane:     dict(outline, holes, thickness_m, conductivity_s_per_m); outline is a
               polygon or circle shape and holes a list of them (insulated cutouts)
    terminals: list of dict(name, role, contact, voltage_v) for role "source" or
               dict(name, role, contact, current_a) for role "sink" (current > 0, drawn
               from the plane); at least one source, at most 100 terminals
    mesh:      dict(edge_size_m, far_size_m, grade, min_angle_deg); null sizes take
               ``PowerPlane.mesh``'s defaults (smallest terminal size / 12, outline
               extent / 30)
    output:    dict(field): true adds the mesh nodes (m), triangles and nodal potential
               (V) and the element |J| (A/m^2) to the result

    Loading validates the fields and builds the ``PowerPlane`` (which checks names,
    currents and the single outline terminal) but no mesh. ``analyze`` meshes and
    solves and returns the ``IRDropResult``; ``result_record`` turns it into the
    saved result.

    Errors: ValueError for a field that is missing, unknown or out of range, and the
    PowerPlane checks; analyze passes on PowerPlane.mesh errors.

    Example: docs/power-plane-drop.md saves and runs the plane of its first example.
    """

    def __init__(self, outline, thickness, terminals, *, holes=(), conductivity=COPPER_CONDUCTIVITY,
                 mesh=None, output=None):
        self._assign(dict(
            schema=SCHEMA,
            plane=dict(outline=outline, holes=list(holes), thickness_m=thickness,
                       conductivity_s_per_m=conductivity),
            terminals=list(terminals), mesh=dict(MESH_DEFAULTS, **(mesh or {})),
            output=dict(dict(field=False), **(output or {}))))

    def _assign(self, data):
        data = _json_copy(data)
        _keys(data, ("schema", "plane", "terminals", "mesh", "output"), where="ir-drop")
        if data["schema"] != SCHEMA:
            raise ValueError("unsupported ir-drop schema")

        plane = data["plane"]
        _keys(plane, ("outline", "holes", "thickness_m", "conductivity_s_per_m"), where="ir-drop plane")
        outline, outline_object = _shape(plane["outline"], "outline")
        if not isinstance(plane["holes"], list) or len(plane["holes"]) > MAX_HOLES:
            raise ValueError(f"holes must be a list of at most {MAX_HOLES} shapes")
        holes = [_shape(h, f"hole {k}") for k, h in enumerate(plane["holes"])]
        thickness = _positive("thickness_m", plane["thickness_m"])
        conductivity = _positive("conductivity_s_per_m", plane["conductivity_s_per_m"])

        terminals = data["terminals"]
        if not isinstance(terminals, list) or not 1 <= len(terminals) <= MAX_TERMINALS:
            raise ValueError(f"terminals must hold 1..{MAX_TERMINALS} entries")
        canonical, sources, sinks = [], [], []
        for k, terminal in enumerate(terminals):
            if not isinstance(terminal, dict) or terminal.get("role") not in ("source", "sink"):
                raise ValueError(f'terminal {k} needs role "source" or "sink"')
            value_key = "voltage_v" if terminal["role"] == "source" else "current_a"
            _keys(terminal, ("name", "role", "contact", value_key), where=f"terminal {k}")
            name = terminal["name"]
            if not isinstance(name, str) or not name or len(name) > 64:
                raise ValueError(f"terminal {k} name must be a string of 1..64 characters")
            contact, shape = _contact(terminal["contact"], f"terminal {name!r} contact")
            value = _number(terminal[value_key], f"terminal {name!r} {value_key}")
            canonical.append({"name": name, "role": terminal["role"], "contact": contact, value_key: value})
            if terminal["role"] == "source":
                sources.append(Source(name, shape, value))
            else:
                sinks.append(Sink(name, shape, value))

        mesh = data["mesh"]
        _keys(mesh, tuple(MESH_DEFAULTS), where="ir-drop mesh")
        mesh = dict(
            edge_size_m=None if mesh["edge_size_m"] is None else _positive("edge_size_m", mesh["edge_size_m"]),
            far_size_m=None if mesh["far_size_m"] is None else _positive("far_size_m", mesh["far_size_m"]),
            grade=_positive("grade", mesh["grade"]),
            min_angle_deg=_number(mesh["min_angle_deg"], "min_angle_deg"))
        if not 0 < mesh["min_angle_deg"] <= 33:
            raise ValueError("min_angle_deg must be in (0, 33]")
        if (mesh["edge_size_m"] is not None and mesh["far_size_m"] is not None
                and mesh["edge_size_m"] > mesh["far_size_m"]):
            raise ValueError("mesh edge_size_m must not exceed far_size_m")

        output = data["output"]
        _keys(output, ("field",), where="ir-drop output")
        if not isinstance(output["field"], bool):
            raise ValueError("output field must be true or false")

        # PowerPlane's own checks: a source, unique names, positive currents, one outline terminal.
        self._plane = PowerPlane(outline_object, thickness, conductivity=conductivity,
                                 holes=[h[1] for h in holes], sources=sources, sinks=sinks)
        if any(_is_edge(t.shape) for t in (*sources, *sinks)) and not isinstance(outline_object, np.ndarray):
            raise ValueError("edge contacts need a polygon outline")
        self._data = dict(
            schema=SCHEMA,
            plane=dict(outline=outline, holes=[h[0] for h in holes], thickness_m=thickness,
                       conductivity_s_per_m=conductivity),
            terminals=canonical, mesh=mesh, output=dict(field=output["field"]))

    @classmethod
    def from_dict(cls, data):
        out = cls.__new__(cls)
        out._assign(data)
        return out

    @classmethod
    def loads(cls, text):
        def reject(value):
            raise ValueError(f"nonfinite JSON number: {value}")
        return cls.from_dict(json.loads(text, object_pairs_hook=_unique_object, parse_constant=reject))

    def dumps(self):
        return json.dumps(self._data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)

    def to_dict(self):
        return json.loads(self.dumps())

    @property
    def plane(self) -> PowerPlane:
        """The ``PowerPlane`` this document describes."""
        return self._plane

    def mesh_options(self) -> dict:
        """The keyword arguments ``analyze`` hands to ``PowerPlane.solve``."""
        mesh = self._data["mesh"]
        return dict(edge_size=mesh["edge_size_m"], far_size=mesh["far_size_m"], grade=mesh["grade"],
                    min_angle=mesh["min_angle_deg"])

    def analyze(self):
        """Mesh and solve: the ``IRDropResult`` of ``PowerPlane.solve(**mesh_options())``."""
        return self._plane.solve(**self.mesh_options())

    def result_record(self, result) -> dict:
        """The saved result of ``analyze``'s IRDropResult (finite JSON values, SI units).

        terminals: per terminal in document order, name, role, mean_v, min_v and max_v
                   on its contact, and current_a into the plane (a sink's is negative)
        sinks:     per sink, drop_v (source voltage minus its mean contact voltage) and
                   resistance_ohms (drop / current); both null when the plane has more
                   than one source, which leaves "the" source voltage undefined
        power_loss_w, max_current_density_a_per_m2, and mesh (nodes, triangles)
        field:     with output field, nodes [[x, y]] (m), triangles [[i, j, k]],
                   potential_v per node and current_density_a_per_m2 (|J|) per triangle
        """
        sources = [t["name"] for t in self._data["terminals"] if t["role"] == "source"]
        terminals = []
        for t in self._data["terminals"]:
            got = result.terminals[t["name"]]
            terminals.append(dict(name=t["name"], role=t["role"], mean_v=got["mean"], min_v=got["min"],
                                  max_v=got["max"], current_a=got["current"]))
        sinks = []
        for t in self._data["terminals"]:
            if t["role"] == "sink":
                single = len(sources) == 1
                sinks.append(dict(name=t["name"],
                                  drop_v=result.drop(t["name"]) if single else None,
                                  resistance_ohms=result.resistance(t["name"]) if single else None))
        mesh = result.mesh
        out = dict(model="power-plane-ir-drop", terminals=terminals, sinks=sinks,
                   power_loss_w=float(result.power_loss),
                   max_current_density_a_per_m2=float(result.max_current_density),
                   mesh=dict(nodes=int(mesh.num_nodes), triangles=int(mesh.num_triangles)))
        if self._data["output"]["field"]:
            out["field"] = dict(
                nodes=np.asarray(mesh.nodes, dtype=float).tolist(),
                triangles=np.asarray(mesh.triangles, dtype=int).tolist(),
                potential_v=np.asarray(result.potential, dtype=float).tolist(),
                current_density_a_per_m2=np.hypot(*np.asarray(result.current_density, dtype=float).T).tolist())
        return out


SCHEMA_STACK = "sipi.ir-drop/2"
#: Most layers and vias a sipi.ir-drop/2 document may hold.
MAX_LAYERS = 32
MAX_VIAS = 400


def _name(value, where):
    if not isinstance(value, str) or not value or len(value) > 64:
        raise ValueError(f"{where} name must be a string of 1..64 characters")
    return value


class IRDropStackDocument:
    """Strict ``sipi.ir-drop/2``: copper layers joined by vias (``sipi.plane_stack``).

    layers:  list of dict(name, outline, holes, thickness_m, conductivity_s_per_m, z_m);
             outline and holes as in sipi.ir-drop/1, z_m the height of the copper middle
    sources: list of dict(name, layer, contact, voltage_v)
    loads:   list of dict(name, current_a, supply, return): supply = dict(layer, contact),
             return = null or dict(layer, contact) on another layer (a ground plane)
    vias:    list of dict(name, contact, layers, barrel, resistances_ohms): the contact as
             for a terminal (not the whole outline), layers in order (two or more), and
             either barrel = dict(drill_m, plating_m, conductivity_s_per_m) with
             resistances_ohms null, or barrel null with one resistance per neighbouring pair
    mesh:    as sipi.ir-drop/1, applied to every layer
    output:  dict(field): true adds every layer's mesh, potential and |J|

    Loading validates the fields and builds the ``PlaneStack`` (which checks layer names,
    nets with a source and the via segments) but no mesh. ``analyze`` solves;
    ``result_record`` turns the PlaneStackResult into the saved result. A one-layer document
    without vias gives the numbers of the same plane in sipi.ir-drop/1.

    Example: docs/power-plane-drop.md (several layers and vias).
    """

    def __init__(self, layers, sources, loads=(), vias=(), *, mesh=None, output=None):
        self._assign(dict(schema=SCHEMA_STACK, layers=list(layers), sources=list(sources), loads=list(loads),
                          vias=list(vias), mesh=dict(MESH_DEFAULTS, **(mesh or {})),
                          output=dict(dict(field=False), **(output or {}))))

    def _assign(self, data):
        from .plane_stack import Layer, Load, PlaneStack, StackSource, Via
        data = _json_copy(data)
        _keys(data, ("schema", "layers", "sources", "loads", "vias", "mesh", "output"), where="ir-drop")
        if data["schema"] != SCHEMA_STACK:
            raise ValueError("unsupported ir-drop schema")
        if not isinstance(data["layers"], list) or not 1 <= len(data["layers"]) <= MAX_LAYERS:
            raise ValueError(f"layers must hold 1..{MAX_LAYERS} entries")
        layers, layer_objects = [], []
        for k, layer in enumerate(data["layers"]):
            _keys(layer, ("name", "outline", "holes", "thickness_m", "conductivity_s_per_m", "z_m"), where=f"layer {k}")
            name = _name(layer["name"], f"layer {k}")
            outline, outline_object = _shape(layer["outline"], f"layer {name!r} outline")
            if not isinstance(layer["holes"], list) or len(layer["holes"]) > MAX_HOLES:
                raise ValueError(f"layer {name!r} holes must be a list of at most {MAX_HOLES} shapes")
            holes = [_shape(h, f"layer {name!r} hole {j}") for j, h in enumerate(layer["holes"])]
            thickness = _positive(f"layer {name!r} thickness_m", layer["thickness_m"])
            conductivity = _positive(f"layer {name!r} conductivity_s_per_m", layer["conductivity_s_per_m"])
            z = _number(layer["z_m"], f"layer {name!r} z_m")
            layers.append(dict(name=name, outline=outline, holes=[h[0] for h in holes], thickness_m=thickness,
                               conductivity_s_per_m=conductivity, z_m=z))
            layer_objects.append(Layer(name, outline_object, thickness, z=z, conductivity=conductivity,
                                       holes=tuple(h[1] for h in holes)))
        polygon_layers = {l["name"] for l in layers if "polygon" in l["outline"]}
        layer_names = [l["name"] for l in layers]
        if len(set(layer_names)) != len(layer_names):
            raise ValueError("layer names must be unique")

        def layer_of(value, where):
            if not isinstance(value, str) or value not in layer_names:
                raise ValueError(f"{where} layer must name a layer of the document")
            return value

        def contact(value, where, layer):
            canonical, shape = _contact(value, where)
            if "edge" in canonical and layer not in polygon_layers:
                raise ValueError(f"{where}: edge contacts need a polygon outline")
            return canonical, shape

        if not isinstance(data["sources"], list) or not 1 <= len(data["sources"]) <= MAX_TERMINALS:
            raise ValueError(f"sources must hold 1..{MAX_TERMINALS} entries")
        sources, source_objects = [], []
        for k, s in enumerate(data["sources"]):
            _keys(s, ("name", "layer", "contact", "voltage_v"), where=f"source {k}")
            name = _name(s["name"], f"source {k}")
            layer_of(s["layer"], f"source {name!r}")
            canonical, shape = contact(s["contact"], f"source {name!r} contact", s["layer"])
            voltage = _number(s["voltage_v"], f"source {name!r} voltage_v")
            sources.append(dict(name=name, layer=s["layer"], contact=canonical, voltage_v=voltage))
            source_objects.append(StackSource(name, s["layer"], shape, voltage))
        if not isinstance(data["loads"], list) or len(data["loads"]) > MAX_TERMINALS:
            raise ValueError(f"loads must be a list of at most {MAX_TERMINALS} entries")
        loads, load_objects = [], []
        for k, load in enumerate(data["loads"]):
            _keys(load, ("name", "current_a", "supply", "return"), where=f"load {k}")
            name = _name(load["name"], f"load {k}")
            current = _number(load["current_a"], f"load {name!r} current_a")
            ends = []
            for key in ("supply", "return"):
                end = load[key]
                if end is None and key == "return":
                    ends.append((None, None))
                    continue
                _keys(end, ("layer", "contact"), where=f"load {name!r} {key}")
                layer_of(end["layer"], f"load {name!r} {key}")
                canonical, shape = contact(end["contact"], f"load {name!r} {key} contact", end["layer"])
                ends.append((dict(layer=end["layer"], contact=canonical), (end["layer"], shape)))
            loads.append(dict(name=name, current_a=current, supply=ends[0][0], **{"return": ends[1][0]}))
            load_objects.append(Load(name, current, ends[0][1], ends[1][1]))
        if not isinstance(data["vias"], list) or len(data["vias"]) > MAX_VIAS:
            raise ValueError(f"vias must be a list of at most {MAX_VIAS} entries")
        vias, via_objects = [], []
        for k, via in enumerate(data["vias"]):
            _keys(via, ("name", "contact", "layers", "barrel", "resistances_ohms"), where=f"via {k}")
            name = _name(via["name"], f"via {k}")
            if not isinstance(via["layers"], list):
                raise ValueError(f"via {name!r} layers must be a list of layer names")
            for n in via["layers"]:
                layer_of(n, f"via {name!r}")
            canonical, shape = None, None
            for n in via["layers"]:
                canonical, shape = contact(via["contact"], f"via {name!r} contact", n)
            if canonical is None:
                canonical, shape = _contact(via["contact"], f"via {name!r} contact")
            barrel, resistances = via["barrel"], via["resistances_ohms"]
            if (barrel is None) == (resistances is None):
                raise ValueError(f"via {name!r}: give a barrel or resistances_ohms, not both")
            if barrel is not None:
                _keys(barrel, ("drill_m", "plating_m", "conductivity_s_per_m"), where=f"via {name!r} barrel")
                barrel = dict(drill_m=_positive(f"via {name!r} drill_m", barrel["drill_m"]),
                              plating_m=_positive(f"via {name!r} plating_m", barrel["plating_m"]),
                              conductivity_s_per_m=_positive(f"via {name!r} conductivity_s_per_m", barrel["conductivity_s_per_m"]))
                obj = Via(name, shape, tuple(via["layers"]), drill=barrel["drill_m"], plating=barrel["plating_m"],
                          conductivity=barrel["conductivity_s_per_m"])
            else:
                if not isinstance(resistances, list):
                    raise ValueError(f"via {name!r} resistances_ohms must be a list")
                resistances = [_positive(f"via {name!r} resistance", r) for r in resistances]
                obj = Via(name, shape, tuple(via["layers"]), resistances=tuple(resistances))
            vias.append(dict(name=name, contact=canonical, layers=list(via["layers"]), barrel=barrel, resistances_ohms=resistances))
            via_objects.append(obj)

        mesh = data["mesh"]
        _keys(mesh, tuple(MESH_DEFAULTS), where="ir-drop mesh")
        mesh = dict(
            edge_size_m=None if mesh["edge_size_m"] is None else _positive("edge_size_m", mesh["edge_size_m"]),
            far_size_m=None if mesh["far_size_m"] is None else _positive("far_size_m", mesh["far_size_m"]),
            grade=_positive("grade", mesh["grade"]), min_angle_deg=_number(mesh["min_angle_deg"], "min_angle_deg"))
        if not 0 < mesh["min_angle_deg"] <= 33:
            raise ValueError("min_angle_deg must be in (0, 33]")
        if (mesh["edge_size_m"] is not None and mesh["far_size_m"] is not None
                and mesh["edge_size_m"] > mesh["far_size_m"]):
            raise ValueError("mesh edge_size_m must not exceed far_size_m")
        output = data["output"]
        _keys(output, ("field",), where="ir-drop output")
        if not isinstance(output["field"], bool):
            raise ValueError("output field must be true or false")

        self._stack = PlaneStack(layer_objects, source_objects, load_objects, via_objects)
        self._data = dict(schema=SCHEMA_STACK, layers=layers, sources=sources, loads=loads, vias=vias, mesh=mesh,
                          output=dict(field=output["field"]))

    @classmethod
    def from_dict(cls, data):
        out = cls.__new__(cls)
        out._assign(data)
        return out

    @classmethod
    def loads(cls, text):
        def reject(value):
            raise ValueError(f"nonfinite JSON number: {value}")
        return cls.from_dict(json.loads(text, object_pairs_hook=_unique_object, parse_constant=reject))

    def dumps(self):
        return json.dumps(self._data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)

    def to_dict(self):
        return json.loads(self.dumps())

    @property
    def stack(self):
        """The ``sipi.plane_stack.PlaneStack`` this document describes."""
        return self._stack

    def mesh_options(self) -> dict:
        mesh = self._data["mesh"]
        return dict(edge_size=mesh["edge_size_m"], far_size=mesh["far_size_m"], grade=mesh["grade"],
                    min_angle=mesh["min_angle_deg"])

    def analyze(self):
        """Mesh every layer and solve: the PlaneStackResult of ``PlaneStack.solve(**mesh_options())``."""
        return self._stack.solve(**self.mesh_options())

    def result_record(self, result) -> dict:
        """The saved result (finite JSON values, SI units).

        loads:    per load in document order: name, current_a, supply_v, return_v (null
                  without a return), voltage_v (supply minus return) and drop_v: the source
                  voltage difference of the supply and return nets minus voltage_v, null when
                  either net has more than one source
        layers:   per layer: name, min_v, max_v, power_loss_w, max_current_density_a_per_m2,
                  mesh (nodes, triangles) and contacts: per source, load end and via contact
                  name, kind (source, load, via), mean_v, min_v, max_v, current_a (into the layer)
        vias:     per barrel segment: via, upper, lower, resistance_ohms, current_a (upper to
                  lower), voltage_v, power_w
        power_loss_w: every layer plus every barrel; field (with output field): per layer
                  name, nodes, triangles, potential_v, current_density_a_per_m2
        """
        net = {}
        for layer in self._data["layers"]:
            net[layer["name"]] = layer["name"]

        def root(n):
            while net[n] != n:
                n = net[n]
            return n
        for v in self._data["vias"]:
            for a, b in zip(v["layers"], v["layers"][1:]):
                net[root(a)] = root(b)
        sources = {}
        for s in self._data["sources"]:
            sources.setdefault(root(s["layer"]), []).append(s["voltage_v"])

        def net_voltage(layer):
            found = sources.get(root(layer), [])
            return found[0] if len(found) == 1 else None
        loads = []
        for load in self._data["loads"]:
            got = result.loads[load["name"]]
            high = net_voltage(load["supply"]["layer"])
            low = 0.0 if load["return"] is None else net_voltage(load["return"]["layer"])
            drop = None if high is None or low is None else (high - low) - got["voltage"]
            loads.append(dict(name=load["name"], current_a=got["current"], supply_v=got["supply_v"],
                              return_v=got["return_v"], voltage_v=got["voltage"], drop_v=drop))
        layers, field = [], []
        for layer in self._data["layers"]:
            got = result.layers[layer["name"]]
            mesh = got["mesh"]
            j = np.hypot(*np.asarray(got["current_density"], dtype=float).T)
            contacts = [dict(name=n, kind=c["kind"], mean_v=c["mean"], min_v=c["min"], max_v=c["max"], current_a=c["current"])
                        for n, c in got["contacts"].items()]
            layers.append(dict(name=layer["name"], min_v=got["min_v"], max_v=got["max_v"], power_loss_w=got["power_loss"],
                               max_current_density_a_per_m2=float(np.max(j)),
                               mesh=dict(nodes=int(mesh.num_nodes), triangles=int(mesh.num_triangles)), contacts=contacts))
            if self._data["output"]["field"]:
                field.append(dict(name=layer["name"], nodes=np.asarray(mesh.nodes, dtype=float).tolist(),
                                  triangles=np.asarray(mesh.triangles, dtype=int).tolist(),
                                  potential_v=np.asarray(got["potential"], dtype=float).tolist(), current_density_a_per_m2=j.tolist()))
        vias = [dict(via=s["via"], upper=s["upper"], lower=s["lower"], resistance_ohms=s["resistance"],
                     current_a=s["current"], voltage_v=s["voltage"], power_w=s["power"]) for s in result.segments]
        out = dict(model="plane-stack-ir-drop", loads=loads, layers=layers, vias=vias, power_loss_w=float(result.power_loss))
        if self._data["output"]["field"]:
            out["field"] = field
        return out
