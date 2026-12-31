# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0

"""DC voltage drop on several copper layers joined by vias.

Every layer is the thin copper sheet of ``sipi.plane.PowerPlane`` (in-plane
``div(sigma t grad V) = 0``, galerkin steady 2D conduction), with its own outline,
cutouts, thickness, conductivity and height z (the middle of the copper, m).

A via is a DC resistance between the layers it joins. On each of those layers it
attaches as a finite contact: a hole (a ``circle`` of the barrel radius or a
polygon), or for test geometries a straight piece of the outline (``edge``). As
for a load, its current enters or leaves the sheet spread uniformly over the
contact edge and the contact voltage is the edge mean. A point contact is not
offered: its voltage grows like log(1 / radius) and depends on the mesh. A via
that joins layers in order L1, L2, ... has one barrel segment per neighbouring
pair, of resistance

    R = |z2 - z1| / (sigma_via * pi * (r_o**2 - r_i**2)),

r_o = drill / 2, r_i = r_o - plating (a filled via when plating >= r_o), or the
segment resistances can be given directly. Vias in parallel are separate vias.

Sources hold a contact on one layer at a voltage. A load draws its current from a
supply contact and, optionally, returns it to a return contact on another layer
(a ground plane); its voltage is the supply mean minus the return mean. Layers
joined by vias form a net; every net needs a source, and a layer of a net without
a source of its own floats on the via currents.

Solution: the problem is linear, so each layer is solved by the unchanged 2D
solver: once with its sources and loads, and once per via contact with a unit
current (a layer without a source puts each unit current in at one contact and
takes it out at its first via contact, with a reference node). The contact
voltages are then linear in the via currents; those and the floating layers'
voltage offsets follow from one small system (R i = V_a - V_b per segment and
zero net current per floating layer). A last solve per layer with the found via
currents gives every reported field. A single layer without vias is exactly the
solve of ``PowerPlane``.

Not modelled: AC, current spreading through the copper thickness or along the
barrel wall, temperature (vias and planes), and a pad's actual current
distribution (the uniform contact current, as for a load). A via that passes a
layer without joining it needs its clearance (antipad) given as a cutout.

Lengths in metres, conductivity S/m, voltage V, current A.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from galerkin.electric import solve_steady_electric
from meshine import Circle

from .plane import COPPER_CONDUCTIVITY, PowerPlane, Sink, Source, _is_edge, _is_outline

__all__ = ["Layer", "StackSource", "Load", "Via", "PlaneStack", "PlaneStackResult", "barrel_resistance"]

#: Most layers, contacts on one layer, and via segments of one stack.
MAX_LAYERS = 32
MAX_CONTACTS_PER_LAYER = 200
MAX_SEGMENTS = 400


def barrel_resistance(length: float, drill: float, plating: float,
                      conductivity: float = COPPER_CONDUCTIVITY) -> float:
    """DC resistance of a plated barrel: length / (sigma * pi * (r_o**2 - r_i**2)) (ohm).

    r_o = drill / 2 and r_i = r_o - plating; plating >= r_o is a filled via (r_i = 0).
    """
    for name, value in (("length", length), ("drill", drill), ("plating", plating), ("conductivity", conductivity)):
        if not (math.isfinite(value) and value > 0):
            raise ValueError(f"{name} must be > 0")
    r_o = drill / 2.0
    r_i = max(r_o - plating, 0.0)
    return length / (conductivity * math.pi * (r_o * r_o - r_i * r_i))


@dataclass(frozen=True)
class Layer:
    """One copper layer: outline, cutouts, thickness (m), height z of its middle (m), conductivity."""

    name: str
    outline: object
    thickness: float
    z: float = 0.0
    conductivity: float = COPPER_CONDUCTIVITY
    holes: tuple = ()


@dataclass(frozen=True)
class StackSource:
    """A contact on ``layer`` held at ``voltage`` (V); shape as for ``sipi.plane.Source``."""

    name: str
    layer: str
    shape: object
    voltage: float


@dataclass(frozen=True)
class Load:
    """A load drawing ``current`` (A > 0) from ``supply`` = (layer, shape), returning it to ``ret``.

    ret: (layer, shape) of the return contact (a ground plane), or None when the
    current leaves the copper (as for ``sipi.plane.Sink``).
    """

    name: str
    current: float
    supply: tuple
    ret: tuple | None = None


@dataclass(frozen=True)
class Via:
    """A via joining ``layers`` (in that order) with the same contact ``shape`` on each.

    Give drill and plating (m) and the barrel conductivity for the barrel formula
    (``barrel_resistance`` per neighbouring pair, length |dz|), or ``resistances``:
    one value (ohm) per neighbouring pair.
    """

    name: str
    shape: object
    layers: tuple
    drill: float | None = None
    plating: float | None = None
    conductivity: float = COPPER_CONDUCTIVITY
    resistances: tuple | None = None


@dataclass(frozen=True)
class PlaneStackResult:
    """Solution of a PlaneStack.

    layers:   {layer name: IRDropResult-like dict: mesh, potential (V), current_density
              (A/m^2), power_loss (W), min_v, max_v, contacts {name: {"mean", "min", "max",
              "current"}}} where a contact's current is the current into the layer (A):
              a source's reaction, a load's -current (supply) or +current (return), a via's
              net barrel current
    segments: list of dict(via, upper, lower, resistance, current, voltage, power): current
              flows from ``upper`` (the earlier layer of the via) to ``lower``
    loads:    {name: {"supply_v", "return_v", "voltage", "current"}}
    power_loss: copper loss of every layer plus every barrel (W)
    """

    layers: dict
    segments: list
    loads: dict
    power_loss: float
    order: tuple = field(default=())


def _mean(p, e, v):
    lengths = np.hypot(*(p[e[:, 1]] - p[e[:, 0]]).T)
    return float(np.sum(lengths * v[e].mean(axis=1)) / np.sum(lengths))


class PlaneStack:
    """Copper layers joined by vias, with sources and loads (see module docstring).

    Errors: ValueError for unknown layer names, repeated names, a via with fewer than
    two layers or a wrong number of resistances, a load without a positive current, a
    layer without a source and without vias, and a net (layers joined by vias) without
    a source; the mesher and PowerPlane errors pass on.
    """

    def __init__(self, layers, sources, loads=(), vias=()):
        self.layers = tuple(layers)
        self.sources = tuple(sources)
        self.loads = tuple(loads)
        self.vias = tuple(vias)
        if not 1 <= len(self.layers) <= MAX_LAYERS:
            raise ValueError(f"a stack needs 1..{MAX_LAYERS} layers")
        names = [layer.name for layer in self.layers]
        if not all(isinstance(n, str) and n for n in names):
            raise ValueError("layer names must be nonempty strings")
        if len(set(names)) != len(names):
            raise ValueError("layer names must be unique")
        known = set(names)

        def check(layer, where):
            if not isinstance(layer, str) or layer not in known:
                raise ValueError(f"{where}: unknown layer {layer!r}")
        terminal_names = [t.name for t in (*self.sources, *self.loads, *self.vias)]
        for kind, group in (("source", self.sources), ("load", self.loads), ("via", self.vias)):
            for t in group:
                # PowerPlane's own rule: these names tag the outline and cutout edges of the mesh, so
                # a contact with one of them would take those edges too.
                if not isinstance(t.name, str) or not t.name or t.name in ("outline", "cutout"):
                    raise ValueError(f"{kind} {t.name!r}: names must be nonempty strings other than 'outline' and 'cutout'")
        if len(set(terminal_names)) != len(terminal_names):
            raise ValueError("source, load and via names must be unique")
        for s in self.sources:
            check(s.layer, f"source {s.name!r}")
            if not math.isfinite(s.voltage):
                raise ValueError(f"source {s.name!r}: voltage must be finite")
        for load in self.loads:
            if not (math.isfinite(load.current) and load.current > 0):
                raise ValueError(f"load {load.name!r}: current must be > 0")
            for end in (load.supply, load.ret):
                if end is not None:
                    check(end[0], f"load {load.name!r}")
            if load.ret is not None and load.ret[0] == load.supply[0]:
                raise ValueError(f"load {load.name!r}: the return must be on another layer")
        self._segments = []
        for via in self.vias:
            layers = tuple(via.layers)
            for layer in layers:
                check(layer, f"via {via.name!r}")
            if len(layers) < 2 or len(set(layers)) != len(layers):
                raise ValueError(f"via {via.name!r}: give two or more different, known layers")
            if _is_outline(via.shape):
                raise ValueError(f"via {via.name!r}: a via contact cannot be the whole outline")
            z = {layer.name: layer.z for layer in self.layers}
            if via.resistances is not None:
                values = tuple(float(r) for r in via.resistances)
                if via.drill is not None or via.plating is not None:
                    raise ValueError(f"via {via.name!r}: give resistances or drill and plating, not both")
                if len(values) != len(layers) - 1 or not all(math.isfinite(r) and r > 0 for r in values):
                    raise ValueError(f"via {via.name!r}: give one resistance > 0 per neighbouring pair of layers")
            else:
                if via.drill is None or via.plating is None:
                    raise ValueError(f"via {via.name!r}: give drill and plating, or resistances")
                values = tuple(barrel_resistance(abs(z[b] - z[a]), via.drill, via.plating, via.conductivity)
                               for a, b in zip(layers, layers[1:]))
            for (a, b), r in zip(zip(layers, layers[1:]), values):
                self._segments.append((via.name, a, b, r))
        if len(self._segments) > MAX_SEGMENTS:
            raise ValueError(f"at most {MAX_SEGMENTS} via segments")
        # Nets: layers joined by vias; each needs a source.
        parent = {n: n for n in names}

        def root(n):
            while parent[n] != n:
                n = parent[n]
            return n
        for _, a, b, _ in self._segments:
            parent[root(a)] = root(b)
        sourced = {root(s.layer) for s in self.sources}
        for n in names:
            if root(n) not in sourced:
                raise ValueError(f"layer {n!r} is in a net without a source: add a source or join it by vias")
        self._planes = {}
        for layer in self.layers:
            sinks = []
            for load in self.loads:
                for end in (load.supply, load.ret):
                    if end is not None and end[0] == layer.name:
                        sinks.append(Sink(load.name, end[1], load.current))
            for via in self.vias:
                if layer.name in via.layers:
                    sinks.append(Sink(via.name, via.shape, 1.0))
            plane = PowerPlane.__new__(PowerPlane)
            plane.outline = layer.outline if isinstance(layer.outline, Circle) else np.asarray(layer.outline, dtype=float)
            if not isinstance(plane.outline, Circle) and (
                    plane.outline.ndim != 2 or plane.outline.shape[1] != 2 or len(plane.outline) < 3):
                raise ValueError(f"layer {layer.name!r}: outline must be a circle or a polygon of >= 3 (x, y) vertices")
            plane.thickness = float(layer.thickness)
            plane.conductivity = float(layer.conductivity)
            if not (math.isfinite(plane.thickness) and plane.thickness > 0):
                raise ValueError(f"layer {layer.name!r}: thickness must be > 0")
            if not (math.isfinite(plane.conductivity) and plane.conductivity > 0):
                raise ValueError(f"layer {layer.name!r}: conductivity must be > 0")
            plane.holes = tuple(layer.holes)
            plane.sources = tuple(Source(s.name, s.shape, s.voltage) for s in self.sources if s.layer == layer.name)
            plane.sinks = tuple(sinks)
            plane.thermal = None
            if sum(_is_outline(t.shape) for t in (*plane.sources, *plane.sinks)) > 1:
                raise ValueError(f"layer {layer.name!r}: only one contact can use the outline")
            vias_here = [v for v in self.vias if layer.name in v.layers]
            if not plane.sources and not vias_here:
                raise ValueError(f"layer {layer.name!r} has no source and no via")
            if len(vias_here) > MAX_CONTACTS_PER_LAYER:
                raise ValueError(f"layer {layer.name!r}: at most {MAX_CONTACTS_PER_LAYER} via contacts")
            self._planes[layer.name] = plane

    def plane(self, layer: str) -> PowerPlane:
        """The PowerPlane of one layer (its sources; loads and via contacts as terminals)."""
        return self._planes[layer]

    def _layer_solve(self, name, mesh, inward_currents, reference, homogeneous=False):
        """One 2D solve: sources fixed (at 0 V if homogeneous), contact currents (A into the layer) as uniform fluxes."""
        plane = self._planes[name]
        t = plane.thickness
        edges, p = mesh.boundary_edges, mesh.nodes
        dirichlet = {}
        for s in plane.sources:
            for node in np.unique(edges[s.name]):
                dirichlet[int(node)] = 0.0 if homogeneous else float(s.voltage)
        inward = {}
        for tag, current in inward_currents:
            length = float(np.sum(np.hypot(*(p[edges[tag][:, 1]] - p[edges[tag][:, 0]]).T)))
            # A drawn current keeps PowerPlane.solve's form 0.0 - I / (P t) bit for bit.
            inward[tag] = 0.0 - (-current) / (length * t) if current < 0 else current / (length * t)
        options = dict(electrical_conductivity=plane.conductivity, prescribed_electric_potential=dirichlet,
                       inward_current_density=inward)
        if not dirichlet:
            options["reference_electric_potential"] = {reference: 0.0}
        return solve_steady_electric(mesh, **options)

    def solve(self, **mesh_options) -> PlaneStackResult:
        """Mesh every layer (``PowerPlane.mesh`` options) and solve the stack."""
        meshes = {layer.name: self._planes[layer.name].mesh(**mesh_options) for layer in self.layers}
        loads_on = {layer.name: [] for layer in self.layers}
        for load in self.loads:
            loads_on[load.supply[0]].append((load.name, -float(load.current)))
            if load.ret is not None:
                loads_on[load.ret[0]].append((load.name, float(load.current)))
        contacts = {layer.name: [v.name for v in self.vias if layer.name in v.layers] for layer in self.layers}
        floating = [layer.name for layer in self.layers if not self._planes[layer.name].sources]
        reference = {}
        for name in floating:
            edges = meshes[name].boundary_edges[contacts[name][0]]
            reference[name] = int(np.min(edges))

        # Linear response of the contact means: V = base + sum_c Z[:, c] x_c (+ offset).
        response = {}
        for layer in self.layers:
            name, mesh = layer.name, meshes[layer.name]
            p, edges = mesh.nodes, mesh.boundary_edges
            names = contacts[name]
            fixed = list(loads_on[name])
            if name in reference:
                fixed.append((names[0], -sum(c for _, c in fixed)))
            base = self._layer_solve(name, mesh, fixed, reference.get(name))
            means = np.array([_mean(p, edges[c], base.electric_potential) for c in names])
            free = names[1:] if name in reference else names
            columns = []
            for c in free:
                pair = [(c, 1.0)] + ([(names[0], -1.0)] if name in reference else [])
                unit = self._layer_solve(name, mesh, pair, reference.get(name), homogeneous=True)
                columns.append([_mean(p, edges[k], unit.electric_potential) for k in names])
            response[name] = (means, np.array(columns).T if columns else np.zeros((len(names), 0)), free)

        # Unknowns: segment currents, then floating offsets.
        segments = self._segments
        s_count = len(segments)
        offsets = {name: s_count + k for k, name in enumerate(floating)}
        size = s_count + len(floating)
        matrix, rhs = np.zeros((size, size)), np.zeros(size)
        # x_c (current into the layer at contact c) = sum of +/- segment currents.
        incidence = {}
        for k, (via, a, b, _) in enumerate(segments):
            incidence.setdefault((a, via), []).append((k, -1.0))
            incidence.setdefault((b, via), []).append((k, 1.0))

        def voltage_row(layer, via):
            """(coefficients over the unknowns, constant) of a contact's mean voltage."""
            means, z, free = response[layer]
            names = contacts[layer]
            i = names.index(via)
            row = np.zeros(size)
            for j, c in enumerate(free):
                for k, sign in incidence.get((layer, c), []):
                    row[k] += z[i, j] * sign
            if layer in offsets:
                row[offsets[layer]] += 1.0
            return row, means[i]
        for k, (via, a, b, r) in enumerate(segments):
            ra, ca = voltage_row(a, via)
            rb, cb = voltage_row(b, via)
            matrix[k] = ra - rb
            matrix[k, k] -= r
            rhs[k] = cb - ca
        for name, row_index in offsets.items():
            for c in contacts[name]:
                for k, sign in incidence.get((name, c), []):
                    matrix[row_index, k] += sign
            rhs[row_index] = -sum(c for _, c in loads_on[name])
        unknown = np.linalg.solve(matrix, rhs) if size else np.zeros(0)
        currents = unknown[:s_count]

        # Last solve per layer with the found via currents.
        layers, total_loss = {}, 0.0
        for layer in self.layers:
            name, mesh = layer.name, meshes[layer.name]
            plane = self._planes[name]
            p, edges = mesh.nodes, mesh.boundary_edges
            injected = [(c, float(sum(currents[k] * sign for k, sign in incidence.get((name, c), []))))
                        for c in contacts[name]]
            if name in reference:
                # A floating layer must balance exactly: its first contact takes the rest.
                rest = sum(c for _, c in loads_on[name]) + sum(c for _, c in injected[1:])
                injected[0] = (injected[0][0], 0.0 - rest)
            r = self._layer_solve(name, mesh, list(loads_on[name]) + injected, reference.get(name))
            v = r.electric_potential + (unknown[offsets[name]] if name in offsets else 0.0)
            t = plane.thickness
            found = {}
            for s in plane.sources:
                e = edges[s.name]
                found[s.name] = {"kind": "source", "mean": _mean(p, e, v), "min": float(v[e].min()), "max": float(v[e].max()),
                                 "current": float(np.sum(r.reaction_current_per_depth[np.unique(e)]) * t)}
            for tag, current in list(loads_on[name]) + injected:
                e = edges[tag]
                kind = "via" if tag in contacts[name] else "load"
                found[tag] = {"kind": kind, "mean": _mean(p, e, v), "min": float(v[e].min()), "max": float(v[e].max()),
                              "current": float(current)}
            loss = float(r.joule_power_per_depth * t)
            total_loss += loss
            layers[name] = dict(mesh=r.mesh, potential=v, current_density=r.current_density, power_loss=loss,
                                min_v=float(v.min()), max_v=float(v.max()), contacts=found, thickness=t)
        out_segments = []
        for k, (via, a, b, res) in enumerate(segments):
            i = float(currents[k])
            out_segments.append(dict(via=via, upper=a, lower=b, resistance=res, current=i,
                                     voltage=layers[a]["contacts"][via]["mean"] - layers[b]["contacts"][via]["mean"],
                                     power=res * i * i))
            total_loss += res * i * i
        loads = {}
        for load in self.loads:
            supply = layers[load.supply[0]]["contacts"][load.name]["mean"]
            ret = None if load.ret is None else layers[load.ret[0]]["contacts"][load.name]["mean"]
            loads[load.name] = dict(supply_v=supply, return_v=ret, voltage=supply - (0.0 if ret is None else ret),
                                    current=float(load.current))
        return PlaneStackResult(layers=layers, segments=out_segments, loads=loads, power_loss=total_loss,
                                order=tuple(layer.name for layer in self.layers))
