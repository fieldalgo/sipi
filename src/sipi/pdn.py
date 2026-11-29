# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0

"""Power distribution network on one plane pair (experimental; not exported from ``sipi``).

A ``sipi.plane_pair.PlanePair`` gives the bare planes' impedance matrix Z between
its ports. Here each port takes a role:

- ``load``:  where a device draws current; its impedance is the result;
- ``decap``: a decoupling capacitor, the series branch
             ESR + j omega (ESL + mounting inductance) + 1 / (j omega C) to the other plane;
- ``vrm``:   a regulator output, the series branch R + j omega L to the other plane
             (the regulator as an ideal source behind its output impedance);
- ``open``:  nothing connected.

Every component is a shunt between the planes at its port, so with y_p = 1 / z_p
at component ports and 0 elsewhere,

    Z_loaded = (Z^-1 + diag(y))^-1 = (1 + Z diag(y))^-1 Z.

The target impedance is Z_target = V ripple / dI (supply voltage, allowed ripple
as a fraction, load current step), or a value in ohm. A load passes where
|Z_loaded[load, load]| <= Z_target at every sample of the band.

Samples can miss a narrow peak between them. ``refine_frequencies`` adds samples
next to every local maximum of a load's |Z| until both neighbours are within a
tolerance of it, and at every crossing of the target; it is deterministic and
bounded by an explicit number of added samples.

``PdnDocument`` is the saved input ``sipi.pdn/1``.

exp(+j omega t); lengths in metres, frequencies in Hz, impedances in ohm.
"""

from __future__ import annotations

import json
import warnings
from dataclasses import dataclass

import numpy as np

from ._validation import _integer, _json_copy, _keys, _number, _unique_object
from .dielectric import dielectric_from_dict, dielectric_to_dict
from .network import LineNetwork, _frequencies, _references
from .plane import circle
from .plane_pair import PlaneImpedance, PlanePair, PlanePairWarning, PlanePort

__all__ = ["Decap", "Vrm", "connect_shunts", "target_impedance", "assess_target", "TargetCheck",
           "refine_frequencies", "PdnDocument", "PdnResult", "PdnBudgetError"]

SCHEMA = "sipi.pdn/1"
ROLES = ("load", "decap", "vrm", "open")
#: Largest values a document may ask for, and the defaults when it does not say.
BUDGET_LIMITS = {"max_nodes": 50000, "max_modes": 400, "max_ports": 100, "max_frequencies": 5000}
BUDGET_DEFAULTS = {"max_nodes": 30000, "max_modes": 400, "max_ports": 100, "max_frequencies": 5000}
#: A target crossing is located to this relative frequency width.
CROSSING_RESOLUTION = 1e-3
#: Carried in a result that lists violation details.
DETAILS_NOTE = ("Only the frequency samples are judged. Inside a violation band, a dip below the target "
                "that is narrower than the band's widest_gap and that no sample shows is not excluded, "
                'also when dips is "refined".')
#: Intervals narrower than this relative width are never split.
MINIMUM_SPLIT = 1e-6
#: Largest ports^2 x frequencies a run holds: 1.25e7 took 0.85 GB at its peak (100 ports at
#: 1000 frequencies, or 50 at 5000); 100 ports at 5000 frequencies took 3.4 GB.
MAX_WORK_VALUES = 12_500_000
#: Largest ports^2 x frequencies of a plane network in a result: 46 bytes of JSON per value.
MAX_NETWORK_VALUES = 500_000


class PdnBudgetError(ValueError):
    """The calculation would exceed a budget of its document."""


def _positive(name, value, *, zero=False):
    value = _number(value, name)
    if value < 0 or (value == 0 and not zero):
        raise ValueError(f"{name} must be {'>= 0' if zero else '> 0'}")
    return value


@dataclass(frozen=True)
class Decap:
    """A decoupling capacitor: ESR + j omega (ESL + mounting L) + 1 / (j omega C)."""

    capacitance: float
    esr: float = 0.0
    esl: float = 0.0
    mounting_inductance: float = 0.0

    def __post_init__(self):
        object.__setattr__(self, "capacitance", _positive("capacitance", self.capacitance))
        for name in ("esr", "esl", "mounting_inductance"):
            object.__setattr__(self, name, _positive(name, getattr(self, name), zero=True))

    def impedance(self, frequency):
        w = 2.0 * np.pi * np.asarray(frequency, dtype=float)
        return self.esr + 1j * (w * (self.esl + self.mounting_inductance) - 1.0 / (w * self.capacitance))


@dataclass(frozen=True)
class Vrm:
    """A regulator output seen from the planes: R + j omega L to an ideal source."""

    resistance: float
    inductance: float = 0.0

    def __post_init__(self):
        object.__setattr__(self, "resistance", _positive("resistance", self.resistance, zero=True))
        object.__setattr__(self, "inductance", _positive("inductance", self.inductance, zero=True))
        if self.resistance == 0 and self.inductance == 0:
            raise ValueError("a Vrm needs resistance or inductance: a short between the planes "
                             "is not a port model")

    def impedance(self, frequency):
        w = 2.0 * np.pi * np.asarray(frequency, dtype=float)
        return self.resistance + 1j * w * self.inductance


def connect_shunts(z, shunts):
    """Z with shunt impedances across some ports: (1 + Z diag(y))^-1 Z.

    z:      (F, P, P) open-circuit impedance
    shunts: {port index: (F,) impedance of the branch across that port}; several
            branches on one port are given as one parallel value
    Every port stays a port of the result.
    """
    z = np.asarray(z, dtype=complex)
    if z.ndim != 3 or z.shape[1] != z.shape[2]:
        raise ValueError("z must have shape (frequencies, ports, ports)")
    y = np.zeros(z.shape[:2], dtype=complex)
    for index, branch in shunts.items():
        branch = np.asarray(branch, dtype=complex)
        if branch.shape != z.shape[:1] or not np.all(np.isfinite(branch)) or np.any(branch == 0):
            raise ValueError("a shunt needs one finite nonzero impedance per frequency")
        y[:, index] += 1.0 / branch
    system = np.eye(z.shape[1])[None] + z * y[:, None, :]
    loaded = np.linalg.solve(system, z)
    if not np.all(np.isfinite(loaded)):
        raise ValueError("the loaded impedance is not finite")
    return loaded


def target_impedance(voltage: float, ripple: float, current_step: float) -> float:
    """Z_target = V ripple / dI: supply voltage (V), ripple fraction, load step (A)."""
    voltage = _positive("voltage", voltage)
    ripple = _positive("ripple", ripple)
    current_step = _positive("current_step", current_step)
    if ripple > 1:
        raise ValueError("ripple is a fraction of the voltage, at most 1")
    return voltage * ripple / current_step


@dataclass(frozen=True)
class TargetCheck:
    """One load's |Z| against the target on the samples of the band.

    violations: [f_first, f_last] of every run of consecutive samples above the target
    """

    port: str
    target: float
    maximum: float
    frequency_at_maximum: float
    violations: tuple
    #: per violation: dict(frequency_hz, samples, widest_gap, minimum_ohms): the number of
    #: samples in the run, the largest relative spacing f[k+1] / f[k] - 1 between them, and
    #: the smallest |Z| among them. A dip below the target narrower than widest_gap that no
    #: sample shows is not excluded.
    details: tuple = ()
    #: "refined" when local minima inside violations were refined to completion, else "unsearched"
    dips: str = "unsearched"

    @property
    def passed(self):
        return not self.violations

    def to_dict(self, details=False):
        out = dict(port=self.port, passed=self.passed, maximum_ohms=self.maximum,
                   frequency_at_maximum_hz=self.frequency_at_maximum,
                   margin_ohms=self.target - self.maximum,
                   violations_hz=[list(v) for v in self.violations])
        if details:
            out["violation_details"] = [dict(d, dips=self.dips) for d in self.details]
        return out


def _band(frequency, band):
    if band is None:
        return np.ones(len(frequency), dtype=bool)
    low, high = band
    selected = (frequency >= low) & (frequency <= high)
    if not np.any(selected):
        raise ValueError("the target band holds no frequency sample")
    return selected


def assess_target(frequency, magnitude, target, *, port="load", band=None,
                  dips="unsearched") -> TargetCheck:
    """Compare |Z| samples with ``target`` (ohm) inside ``band`` = (low, high) or everywhere.

    Only the samples are judged; nothing is interpolated between them.
    """
    frequency = np.asarray(frequency, dtype=float)
    magnitude = np.asarray(magnitude, dtype=float)
    selected = _band(frequency, band)
    f, m = frequency[selected], magnitude[selected]
    above = m > target
    runs, details, start = [], [], None
    for k, flag in enumerate(above):
        if flag and start is None:
            start = k
        if start is not None and (not flag or k == len(above) - 1):
            end = k if flag else k - 1
            runs.append((float(f[start]), float(f[end])))
            inside = f[start:end + 1]
            details.append(dict(frequency_hz=[float(f[start]), float(f[end])], samples=int(end - start + 1),
                                widest_gap=float(np.max(inside[1:] / inside[:-1] - 1.0)) if end > start else 0.0,
                                minimum_ohms=float(np.min(m[start:end + 1]))))
            start = None
    worst = int(np.argmax(m))
    return TargetCheck(port=port, target=float(target), maximum=float(m[worst]),
                       frequency_at_maximum=float(f[worst]), violations=tuple(runs),
                       details=tuple(details), dips=dips)


def refine_frequencies(frequency, magnitudes, *, tolerance=0.01, target=None, band=None, minima=False):
    """New frequencies that would resolve the peaks and target crossings of |Z| samples.

    frequency:  (F,) increasing
    magnitudes: (F,) or (F, L): |Z| of each load
    A sample is a local maximum when neither neighbour is larger. Where a neighbour
    is more than ``tolerance`` (relative) below such a maximum, the geometric
    midpoints of both adjacent intervals are proposed. With ``target``, the midpoint
    of every interval in ``band`` across which |Z| crosses it is proposed until the
    interval is narrower than 1e-3 relative. With ``minima`` (and a target), a sample in
    the band that is above the target and a local minimum is treated like a maximum: a dip
    that a sample hints at is followed down, and the crossing rule takes over if it goes
    below the target. Returns (new frequencies ascending,
    their priorities): the priority is the |Z| of the sample that asked.
    An empty result means the samples are resolved to these criteria.
    """
    f = np.asarray(frequency, dtype=float)
    mags = np.asarray(magnitudes, dtype=float).reshape(len(f), -1)
    selected = _band(f, band)
    proposals = {}

    def propose(i, priority):
        if f[i + 1] / f[i] - 1.0 > MINIMUM_SPLIT:
            mid = float(np.sqrt(f[i] * f[i + 1]))
            if f[i] < mid < f[i + 1]:
                proposals[mid] = max(proposals.get(mid, 0.0), float(priority))

    for m in mags.T:
        for i in range(1, len(f) - 1):
            if m[i] >= m[i - 1] and m[i] >= m[i + 1] and m[i] > 0:
                if max(m[i] - m[i - 1], m[i] - m[i + 1]) > tolerance * m[i]:
                    propose(i - 1, m[i])
                    propose(i, m[i])
        if target is not None and minima:
            for i in range(1, len(f) - 1):
                if selected[i] and m[i] > target and m[i] <= m[i - 1] and m[i] <= m[i + 1]:
                    if max(m[i - 1] - m[i], m[i + 1] - m[i]) > tolerance * m[i]:
                        propose(i - 1, m[i])
                        propose(i, m[i])
        if target is not None:
            for i in range(len(f) - 1):
                if selected[i] and selected[i + 1] and (m[i] > target) != (m[i + 1] > target) \
                        and f[i + 1] / f[i] - 1.0 > CROSSING_RESOLUTION:
                    propose(i, max(m[i], m[i + 1]))
    new = np.array(sorted(proposals))
    return new, np.array([proposals[x] for x in new])


@dataclass(frozen=True)
class PdnResult:
    """Result of ``PdnDocument.analyze``.

    plane:       the bare planes' ``PlaneImpedance`` on the final frequency grid
    z_loaded:    (F, P, P) impedance with the components connected, every port kept
    port_roles:  role of each port, in ``plane.port_names`` order
    checks:      one ``TargetCheck`` per load, empty without a target
    refinement:  samples added, passes, and whether the criteria were met
    """

    plane: PlaneImpedance
    z_loaded: np.ndarray
    port_roles: tuple
    target: float | None
    band: tuple | None
    checks: tuple
    refinement: dict
    reference_ohms: float
    input_json: str | None = None
    #: None for the result form without the optional ``output`` field, else that field
    output: dict | None = None

    @property
    def frequency(self):
        return self.plane.frequency

    @property
    def load_names(self):
        return tuple(n for n, r in zip(self.plane.port_names, self.port_roles) if r == "load")

    @property
    def z_load(self):
        """(F, L, L) loaded impedance between the load ports."""
        index = [k for k, r in enumerate(self.port_roles) if r == "load"]
        return self.z_loaded[:, index][:, :, index]

    @property
    def passed(self):
        """True, False, or None without a target."""
        return None if self.target is None else all(c.passed for c in self.checks)

    def network(self) -> LineNetwork:
        """The bare planes as a ``LineNetwork`` at the document's reference."""
        return self.plane.network(self.reference_ohms)

    def to_dict(self):
        def array(value):
            value = np.asarray(value)
            if np.iscomplexobj(value):
                return dict(real=value.real.tolist(), imag=value.imag.tolist())
            return value.tolist()

        network = self.network() if self.output is None or self.output["plane_network"] else None
        info = self.plane.diagnostics
        target = None
        if self.target is not None:
            details = bool(self.output and self.output["violation_details"])
            target = dict(impedance_ohms=self.target, frequency_hz=None if self.band is None else list(self.band),
                          passed=self.passed, checks=[c.to_dict(details) for c in self.checks],
                          coverage="frequency-samples-only")
            if details:
                target["notes"] = [DETAILS_NOTE]
        out = dict(
            model="plane-pair-pdn", method=self.plane.method,
            frequency_hz=array(self.frequency),
            port_names=list(self.plane.port_names), port_roles=list(self.port_roles),
            plane_network=None if network is None else dict(
                frequency_hz=array(network.frequency), port_names=list(network.port_names),
                basis=network.basis, reference_ohms=array(network.z_ref), s=array(network.s)),
            load_ports=list(self.load_names), load_impedance_ohms=array(self.z_load),
            target=target, refinement=dict(self.refinement),
            modes=info.get("modes"), mesh=info.get("mesh"),
            diagnostics={key: info[key] for key in ("passivity", "dielectric_kk", "skin_depth", "ports", "warnings")})
        if self.output is not None and not self.output["plane_network"]:
            del out["plane_network"]
        return out


def _shape(value, where):
    """Canonical shape dict and the object PlanePair takes."""
    if not isinstance(value, dict) or len(value) != 1:
        raise ValueError(f"{where} must be an object with exactly one of polygon, circle")
    if "polygon" in value:
        points = value["polygon"]
        if not isinstance(points, list) or len(points) < 3 or any(
                not isinstance(p, list) or len(p) != 2 for p in points):
            raise ValueError(f"{where} polygon must be a list of at least three [x, y] points")
        points = [[_number(c, f"{where} coordinate") for c in p] for p in points]
        return dict(polygon=points), np.array(points, dtype=float)
    if "circle" in value:
        data = value["circle"]
        _keys(data, ("center", "radius_m", "segments"), where=f"{where} circle")
        if not isinstance(data["center"], list) or len(data["center"]) != 2:
            raise ValueError(f"{where} circle center must be [x, y]")
        center = [_number(c, f"{where} coordinate") for c in data["center"]]
        radius = _positive(f"{where} radius_m", data["radius_m"])
        segments = _integer(f"{where} segments", data["segments"], 8, 256)
        return (dict(circle=dict(center=center, radius_m=radius, segments=segments)),
                circle(center, radius, n=segments))
    raise ValueError(f"{where} must be an object with exactly one of polygon, circle")


def _component(role, model, where):
    """Canonical model dict and the component object for a port role."""
    if role in ("load", "open"):
        if model is not None:
            raise ValueError(f"{where}: a {role} port takes model null")
        return None, None
    if role == "decap":
        _keys(model, ("capacitance_f", "esr_ohms", "esl_h", "mounting_inductance_h"), where=f"{where} model")
        part = Decap(model["capacitance_f"], model["esr_ohms"], model["esl_h"], model["mounting_inductance_h"])
        return dict(capacitance_f=part.capacitance, esr_ohms=part.esr, esl_h=part.esl,
                    mounting_inductance_h=part.mounting_inductance), part
    _keys(model, ("resistance_ohms", "inductance_h"), where=f"{where} model")
    part = Vrm(model["resistance_ohms"], model["inductance_h"])
    return dict(resistance_ohms=part.resistance, inductance_h=part.inductance), part


class PdnDocument:
    """Strict ``sipi.pdn/1``: one plane pair, its ports and their roles, a sweep and a target.

    plane_pair:  dict(outline, holes, separation_m, dielectric, conductor). Shapes are
                 ``{"polygon": [[x, y], ...]}`` or ``{"circle": {"center", "radius_m",
                 "segments"}}``; ``dielectric`` is a ``sipi.dielectric/1`` document
                 (``sipi.dielectric.dielectric_to_dict``); ``conductor`` is
                 dict(conductivity_s_per_m or null, thickness_m, surface_impedance).
    ports:       list of dict(name, shape, role, model); role is load, decap, vrm or open;
                 model is dict(capacitance_f, esr_ohms, esl_h, mounting_inductance_h) for a
                 decap, dict(resistance_ohms, inductance_h) for a vrm, else null.
    frequency:   increasing frequencies > 0 (Hz)
    target:      null, dict(kind="impedance", impedance_ohms, frequency_hz) or
                 dict(kind="ripple", voltage_v, ripple, current_step_a, frequency_hz);
                 frequency_hz is [low, high] or null for the whole sweep
    solver:      dict(method, mode_ratio, cells_per_wavelength, cavity_lobes,
                 mesh=dict(edge_size_m, far_size_m, grade)); null mesh sizes take the defaults
    refinement:  dict(max_added_frequencies, tolerance); 0 added frequencies turns it off.
                 Optional switches, off and unwritten when absent: seed_resonances (the bare
                 planes' resonances inside the sweep become samples; modal and cavity only)
                 and minima (``refine_frequencies``)
    output:      optional dict(plane_network, violation_details). Absent, the result is as
                 it was before the field existed (plane network included, no details).
    budgets:     dict(max_nodes, max_modes, max_ports, max_frequencies), each at most
                 50000, 400, 100 and 5000
    reference_ohms: reference of the plane network output

    Loading validates everything and builds no mesh. ``analyze`` raises
    ``PdnBudgetError`` before the eigenmode solve when the mesh or mode count exceeds
    a budget.
    """

    def __init__(self, plane_pair, ports, frequency, *, target=None, solver=None, refinement=None,
                 budgets=None, reference_ohms=50.0, output=None):
        solver = dict(solver or {})
        mesh = dict(solver.pop("mesh", None) or {})
        solver = dict(dict(method="modal", mode_ratio=3.0, cells_per_wavelength=20.0, cavity_lobes=8.0),
                      **solver)
        solver["mesh"] = dict(dict(edge_size_m=None, far_size_m=None, grade=0.15), **mesh)
        self._assign(dict(
            **({} if output is None else dict(output=output)),
            schema=SCHEMA, plane_pair=plane_pair, ports=ports,
            frequency_hz=np.asarray(frequency).tolist() if not isinstance(frequency, list) else frequency,
            target=target, solver=solver,
            refinement=dict(dict(max_added_frequencies=1000, tolerance=0.01), **(refinement or {})),
            budgets=dict(BUDGET_DEFAULTS, **(budgets or {})), reference_ohms=reference_ohms))

    def _assign(self, data):
        data = _json_copy(data)
        _keys(data, ("schema", "plane_pair", "ports", "frequency_hz", "target", "solver", "refinement",
                     "budgets", "reference_ohms"), ("output",), where="pdn")
        if data["schema"] != SCHEMA:
            raise ValueError("unsupported pdn schema")

        budgets = data["budgets"]
        _keys(budgets, tuple(BUDGET_LIMITS), where="pdn budgets")
        budgets = {key: _integer(f"budgets {key}", budgets[key], 1, limit)
                   for key, limit in BUDGET_LIMITS.items()}

        plane = data["plane_pair"]
        _keys(plane, ("outline", "holes", "separation_m", "dielectric", "conductor"), where="pdn plane_pair")
        outline, outline_object = _shape(plane["outline"], "outline")
        if not isinstance(plane["holes"], list):
            raise ValueError("holes must be a list")
        holes = [_shape(h, f"hole {k}") for k, h in enumerate(plane["holes"])]
        separation = _positive("separation_m", plane["separation_m"])
        dielectric = dielectric_from_dict(plane["dielectric"])
        conductor = plane["conductor"]
        _keys(conductor, ("conductivity_s_per_m", "thickness_m", "surface_impedance"), where="pdn conductor")
        conductivity = (None if conductor["conductivity_s_per_m"] is None
                        else _positive("conductivity_s_per_m", conductor["conductivity_s_per_m"]))
        thickness = _positive("thickness_m", conductor["thickness_m"])
        if not isinstance(conductor["surface_impedance"], str):
            raise ValueError('surface_impedance must be "skin" or "finite"')

        ports = data["ports"]
        if not isinstance(ports, list) or not 1 <= len(ports) <= budgets["max_ports"]:
            raise ValueError(f"ports must hold 1..{budgets['max_ports']} entries (budgets max_ports)")
        canonical_ports, port_objects, components = [], [], []
        for k, port in enumerate(ports):
            _keys(port, ("name", "shape", "role", "model"), where=f"port {k}")
            if not isinstance(port["name"], str) or not isinstance(port["role"], str) \
                    or port["role"] not in ROLES:
                raise ValueError(f"port {k} needs a name and a role among {', '.join(ROLES)}")
            shape, shape_object = _shape(port["shape"], f"port {port['name']!r}")
            model, component = _component(port["role"], port["model"], f"port {port['name']!r}")
            canonical_ports.append(dict(name=port["name"], shape=shape, role=port["role"], model=model))
            port_objects.append(PlanePort(port["name"], shape_object))
            components.append(component)

        frequency = _frequencies(data["frequency_hz"])
        if frequency[0] <= 0:
            raise ValueError("frequency must be > 0: the pair is an open circuit at DC")
        if len(frequency) > budgets["max_frequencies"]:
            raise ValueError(f"more than {budgets['max_frequencies']} frequencies (budgets max_frequencies)")

        # Builds no mesh: checks the shapes' placement and that the dielectric evaluates.
        pair = PlanePair(outline_object, separation, dielectric, holes=[h[1] for h in holes],
                         ports=port_objects, conductivity=conductivity, thickness=thickness,
                         surface_impedance=conductor["surface_impedance"])
        pair._permittivity(frequency)

        target = data["target"]
        loads = [p["name"] for p in canonical_ports if p["role"] == "load"]
        band_ends = 0
        if target is not None:
            if not isinstance(target, dict) or target.get("kind") not in ("impedance", "ripple"):
                raise ValueError('target must be null or have kind "impedance" or "ripple"')
            if target["kind"] == "impedance":
                _keys(target, ("kind", "impedance_ohms", "frequency_hz"), where="pdn target")
                canonical_target = dict(kind="impedance",
                                        impedance_ohms=_positive("impedance_ohms", target["impedance_ohms"]))
                value = canonical_target["impedance_ohms"]
            else:
                _keys(target, ("kind", "voltage_v", "ripple", "current_step_a", "frequency_hz"),
                      where="pdn target")
                value = target_impedance(target["voltage_v"], target["ripple"], target["current_step_a"])
                canonical_target = dict(kind="ripple", voltage_v=float(target["voltage_v"]),
                                        ripple=float(target["ripple"]),
                                        current_step_a=float(target["current_step_a"]))
            band = target["frequency_hz"]
            if band is not None:
                if not isinstance(band, list) or len(band) != 2:
                    raise ValueError("target frequency_hz must be [low, high] or null")
                band = [_positive("target frequency", x) for x in band]
                if not band[0] < band[1]:
                    raise ValueError("target frequency_hz needs low < high")
                _band(frequency, band)
                inside = sum(frequency[0] < x < frequency[-1] and x not in frequency for x in band)
                band_ends = inside
                if len(frequency) + inside > budgets["max_frequencies"]:
                    raise ValueError("the frequencies and the target band ends, which become samples, "
                                     f"exceed {budgets['max_frequencies']} (budgets max_frequencies)")
            canonical_target["frequency_hz"] = band
            if not loads:
                raise ValueError("a target needs at least one load port")
            self._target = (value, None if band is None else tuple(band))
        else:
            canonical_target, self._target = None, (None, None)

        solver = data["solver"]
        _keys(solver, ("method", "mode_ratio", "cells_per_wavelength", "cavity_lobes", "mesh"),
              where="pdn solver")
        if not isinstance(solver["method"], str) or solver["method"] not in ("modal", "direct", "cavity"):
            raise ValueError('solver method must be "modal", "direct" or "cavity"')
        mode_ratio = _number(solver["mode_ratio"], "mode_ratio")
        cells = _positive("cells_per_wavelength", solver["cells_per_wavelength"])
        lobes = _number(solver["cavity_lobes"], "cavity_lobes")
        if mode_ratio < 1 or lobes < 1:
            raise ValueError("mode_ratio and cavity_lobes must be >= 1")
        mesh = solver["mesh"]
        _keys(mesh, ("edge_size_m", "far_size_m", "grade"), where="pdn solver mesh")
        mesh = dict(edge_size_m=None if mesh["edge_size_m"] is None else _positive("edge_size_m", mesh["edge_size_m"]),
                    far_size_m=None if mesh["far_size_m"] is None else _positive("far_size_m", mesh["far_size_m"]),
                    grade=_positive("grade", mesh["grade"]))
        if solver["method"] == "cavity":
            from .plane_pair import _rectangle
            if _rectangle(pair.outline) is None or pair.holes or any(
                    _rectangle(p.shape) is None for p in pair.ports):
                raise ValueError('solver method "cavity" needs an axis-aligned rectangular outline given '
                                 "by its four vertices, no holes, and axis-aligned rectangular ports")

        refinement = data["refinement"]
        _keys(refinement, ("max_added_frequencies", "tolerance"), ("seed_resonances", "minima"),
              where="pdn refinement")
        switches = {}
        for key in ("seed_resonances", "minima"):
            if key in refinement:
                if not isinstance(refinement[key], bool):
                    raise ValueError(f"refinement {key} must be true or false")
                switches[key] = refinement[key]
        if switches.get("seed_resonances") and solver["method"] == "direct":
            raise ValueError('refinement seed_resonances needs solver method "modal" or "cavity": '
                             "the direct method has no resonances at hand")
        if switches.get("minima") and canonical_target is None:
            raise ValueError("refinement minima needs a target")
        output = None
        if "output" in data:
            output = data["output"]
            _keys(output, ("plane_network", "violation_details"), where="pdn output")
            if not all(isinstance(output[key], bool) for key in ("plane_network", "violation_details")):
                raise ValueError("output plane_network and violation_details must be true or false")
            output = dict(plane_network=output["plane_network"], violation_details=output["violation_details"])
        added = _integer("max_added_frequencies", refinement["max_added_frequencies"], 0,
                         BUDGET_LIMITS["max_frequencies"])
        tolerance = _positive("refinement tolerance", refinement["tolerance"])
        if tolerance >= 1:
            raise ValueError("refinement tolerance must be below 1")
        reference = _references(_number(data["reference_ohms"], "reference_ohms"), 1)[0]

        self._pair, self._components, self._band_ends = pair, tuple(components), band_ends
        self._data = dict(
            schema=SCHEMA,
            plane_pair=dict(outline=outline, holes=[h[0] for h in holes], separation_m=separation,
                            dielectric=dielectric_to_dict(dielectric),
                            conductor=dict(conductivity_s_per_m=conductivity, thickness_m=thickness,
                                           surface_impedance=conductor["surface_impedance"])),
            ports=canonical_ports, frequency_hz=frequency.tolist(), target=canonical_target,
            solver=dict(method=solver["method"], mode_ratio=mode_ratio, cells_per_wavelength=cells,
                        cavity_lobes=lobes, mesh=mesh),
            refinement=dict(max_added_frequencies=added, tolerance=tolerance, **switches),
            budgets=budgets, reference_ohms=float(reference))
        if output is not None:
            self._data["output"] = output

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
    def plane_pair(self) -> PlanePair:
        """The ``PlanePair`` this document describes."""
        return self._pair

    @property
    def target_ohms(self):
        """The target impedance in ohm, or None."""
        return self._target[0]

    def field_solves(self) -> int:
        """Upper bound on per-frequency factorizations: 0 unless the method is "direct"."""
        if self._data["solver"]["method"] != "direct":
            return 0
        return min(len(self._data["frequency_hz"]) + self._band_ends
                   + self._data["refinement"]["max_added_frequencies"],
                   self._data["budgets"]["max_frequencies"])

    def _loaded(self, frequency, z):
        shunts = {k: part.impedance(frequency) for k, part in enumerate(self._components) if part is not None}
        return connect_shunts(z, shunts)

    def analyze(self) -> PdnResult:
        data, pair = self._data, self._pair
        solver, budgets, refinement = data["solver"], data["budgets"], data["refinement"]
        frequency = np.array(data["frequency_hz"])
        top = float(frequency[-1])
        target, band = self._target
        # Sizes known before any mesh: the impedance is held for every port pair and frequency.
        most = min(len(frequency) + self._band_ends + refinement["max_added_frequencies"],
                   budgets["max_frequencies"])
        values = len(data["ports"]) ** 2 * most
        if values > MAX_WORK_VALUES:
            raise PdnBudgetError(
                f"{len(data['ports'])} ports at up to {most} frequencies hold {values} impedance values, "
                f"above {MAX_WORK_VALUES} (about 1 GB of working memory); use fewer frequencies, a "
                "smaller refinement max_added_frequencies or budgets max_frequencies, or fewer ports")
        if (data.get("output") is None or data["output"]["plane_network"]) and values > MAX_NETWORK_VALUES:
            raise PdnBudgetError(
                f"the plane network of {len(data['ports'])} ports at up to {most} frequencies holds "
                f"{values} complex values, above {MAX_NETWORK_VALUES} (about 23 MB of result); set "
                "output plane_network to false to get the load impedance and target assessment "
                "without it, or use fewer ports or frequencies")
        # The ends of the target band are judged too, so they become samples.
        edges = [] if band is None else [x for x in band if frequency[0] < x < top and x not in frequency]
        frequency = np.sort(np.concatenate([frequency, edges]))
        options = dict(method=solver["method"], mode_ratio=solver["mode_ratio"],
                       cavity_lobes=solver["cavity_lobes"], max_frequency=top)
        if solver["method"] != "cavity":
            far = solver["mesh"]["far_size_m"]
            if far is None:
                wavelength = 2.0 * np.pi / pair._wavenumber_max(frequency)
                far = min(pair._extent() / 30.0, wavelength / solver["cells_per_wavelength"])
            mesh = pair.mesh(edge_size=solver["mesh"]["edge_size_m"], far_size=far,
                             grade=solver["mesh"]["grade"])
            if mesh.num_nodes > budgets["max_nodes"]:
                raise PdnBudgetError(
                    f"the mesh has {mesh.num_nodes} nodes, above budgets max_nodes = {budgets['max_nodes']}; "
                    "raise solver mesh far_size_m or edge_size_m, or lower the highest frequency")
            options["mesh"] = mesh
            if solver["method"] == "modal":
                options["max_modes"] = budgets["max_modes"]

        def solve(f):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", PlanePairWarning)
                try:
                    return pair.impedance(f, **options)
                except ValueError as error:
                    if "modes, above the limit" in str(error):
                        raise PdnBudgetError(f"{error} (budgets max_modes)") from error
                    raise

        loads = [k for k, port in enumerate(data["ports"]) if port["role"] == "load"]
        complete = True
        room = min(refinement["max_added_frequencies"], budgets["max_frequencies"] - len(frequency))
        seeds = np.array([])
        if refinement.get("seed_resonances"):
            # The bare planes' resonances: where the loaded |Z| peaks near them, a sample there
            # shows the peak to the refinement. Components move the peaks, so these only start it.
            if solver["method"] == "cavity":
                resonant = pair.modes(top, method="cavity").frequency
            else:
                resonant = pair.modes(top, mesh=options["mesh"], mode_ratio=solver["mode_ratio"]).frequency
            inside = np.unique(resonant[(resonant > frequency[0]) & (resonant < top)])
            near = np.searchsorted(frequency, inside)
            fresh = (np.abs(frequency[near - 1] / inside - 1.0) > MINIMUM_SPLIT) \
                & (np.abs(frequency[np.minimum(near, len(frequency) - 1)] / inside - 1.0) > MINIMUM_SPLIT)
            inside = inside[fresh]
            inside = inside[np.concatenate([[True], inside[1:] / inside[:-1] - 1.0 > MINIMUM_SPLIT])]
            if len(inside) > room:
                complete = False            # out of budget: the lowest resonances are kept
            seeds = inside[:max(room, 0)]
            frequency = np.sort(np.concatenate([frequency, seeds]))
            room -= len(seeds)
        minima = bool(refinement.get("minima"))
        output = data.get("output")
        first = solve(frequency)
        z = np.array(first.z)
        added = passes = 0
        while loads and refinement["max_added_frequencies"] and complete:
            magnitude = np.abs(self._loaded(frequency, z)[:, loads, loads])
            new, priority = refine_frequencies(frequency, magnitude, tolerance=refinement["tolerance"],
                                               target=target, band=band, minima=minima)
            if not len(new):
                break
            if len(new) > room - added:
                # Out of budget: keep the proposals of the highest peaks, stop afterwards.
                complete = False
                keep = np.sort(np.argsort(-priority, kind="stable")[:room - added])
                new = new[keep]
                if not len(new):
                    break
            z_new = np.array(solve(new).z)
            order = np.argsort(np.concatenate([frequency, new]), kind="stable")
            frequency = np.concatenate([frequency, new])[order]
            z = np.concatenate([z, z_new])[order]
            added += len(new)
            passes += 1
            if not complete:
                break
        if added:           # (seeds were part of the first solve)
            diagnostics = {key: first.diagnostics[key] for key in ("modes", "mesh") if key in first.diagnostics}
            triangles = {name: info["triangles"] for name, info in first.diagnostics["ports"].items()}
            diagnostics.update(pair._diagnose(frequency, z, pair._wavenumber_max(frequency), triangles))
            z.setflags(write=False)
            plane = PlaneImpedance(frequency=frequency, z=z, port_names=first.port_names,
                                   method=first.method, diagnostics=diagnostics)
        else:
            plane = first
        loaded = self._loaded(plane.frequency, plane.z)
        checks = ()
        if target is not None:
            dips = "refined" if minima and complete and refinement["max_added_frequencies"] else "unsearched"
            checks = tuple(assess_target(plane.frequency, np.abs(loaded[:, k, k]), target,
                                         port=data["ports"][k]["name"], band=band, dips=dips) for k in loads)
        summary = dict(added_frequencies=added, passes=passes, complete=complete,
                       tolerance=refinement["tolerance"], base_frequencies=len(data["frequency_hz"]),
                       band_edges_added=len(edges))
        if "seed_resonances" in refinement:
            summary["seeded_frequencies"] = int(len(seeds))
        return PdnResult(
            plane=plane, z_loaded=loaded, port_roles=tuple(p["role"] for p in data["ports"]),
            target=target, band=band, checks=checks,
            refinement=summary, reference_ohms=data["reference_ohms"], input_json=self.dumps(),
            output=output)
