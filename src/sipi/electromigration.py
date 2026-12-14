# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0

"""Relative electromigration indicator from current density and temperature.

Black's equation (J. R. Black, IEEE Trans. Electron Devices ED-16(4), 338-347,
1969) models the median time to failure of a metal line under DC current as

    MTTF = A J^(-n) exp(Ea / (k_B T)).

The prefactor A depends on the metal, its process and the failure criterion
and is not known here. Dividing by the same expression at a reference
condition removes it:

    r(J, T) = MTTF(J, T) / MTTF(J_ref, T_ref)
            = (|J| / J_ref)^(-n) exp((Ea / k_B) (1/T - 1/T_ref)).

r < 1 means a shorter expected life than at the reference condition, r > 1 a
longer one; s = 1/r is the relative failure rate. This is a relative
indicator for comparing conditions and ranking regions with the same metal and
the same n and Ea. It is not a lifetime prediction. The current exponent n and
the activation energy Ea are empirical fits of the user's metal and process;
this module has no default values for them.

Units: current density A/m^2 (any unit works if J and J_ref share it),
temperature K, Ea eV, lengths m, current A. Only the magnitude of J is used.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.constants import physical_constants

__all__ = ["BOLTZMANN_EV", "TEMPERATURE_RANGE", "CURRENT_EXPONENT_RANGE", "ACTIVATION_ENERGY_RANGE",
           "BlackParameters", "ReferenceCondition", "relative_mttf", "trace_current_density",
           "via_barrel_current_density", "PlaneElectromigration", "plane_electromigration"]

#: Boltzmann constant in eV/K (exact from the SI definitions of k_B and e).
BOLTZMANN_EV = physical_constants["Boltzmann constant in eV/K"][0]

#: Accepted temperatures (K). The range covers board metal far beyond its operating
#: temperatures; its lower end refuses temperatures given in degrees Celsius.
TEMPERATURE_RANGE = (200.0, 1000.0)
#: Accepted current exponent n: positive, at most 10.
CURRENT_EXPONENT_RANGE = (0.0, 10.0)
#: Accepted activation energy (eV). Refuses a value given in joules (about 1e-19).
ACTIVATION_ENERGY_RANGE = (0.05, 3.0)


def _finite(value, name):
    try:
        x = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a real number") from None
    if not np.isfinite(x):
        raise ValueError(f"{name} must be finite")
    return x


def _temperatures(value, name):
    t = np.asarray(value, dtype=float)
    if not np.all(np.isfinite(t)):
        raise ValueError(f"{name} must be finite")
    lo, hi = TEMPERATURE_RANGE
    if t.size and (np.min(t) < lo or np.max(t) > hi):
        raise ValueError(f"{name} must be in kelvin, between {lo:g} K and {hi:g} K "
                         f"(got {np.min(t):g} to {np.max(t):g}); convert degrees Celsius with T + 273.15")
    return t


@dataclass(frozen=True)
class BlackParameters:
    """Empirical constants of Black's equation for one metal and process.

    current_exponent:     n, dimensionless, 0 < n <= 10
    activation_energy_ev: Ea in eV, 0.05 <= Ea <= 3 (not joules)
    source:               where the values come from (required, free text)
    """

    current_exponent: float
    activation_energy_ev: float
    source: str

    def __post_init__(self):
        n = _finite(self.current_exponent, "current_exponent")
        lo, hi = CURRENT_EXPONENT_RANGE
        if not lo < n <= hi:
            raise ValueError(f"current_exponent n must satisfy {lo:g} < n <= {hi:g} (got {n:g}); "
                             "MTTF falls as J^(-n), so n is given positive")
        ea = _finite(self.activation_energy_ev, "activation_energy_ev")
        lo, hi = ACTIVATION_ENERGY_RANGE
        if not lo <= ea <= hi:
            raise ValueError(f"activation_energy_ev must be in eV, between {lo:g} and {hi:g} "
                             f"(got {ea:g}); a value near 1e-19 is in joules: divide by 1.602176634e-19")
        if not isinstance(self.source, str) or not self.source.strip():
            raise ValueError("source must name where n and Ea come from")
        object.__setattr__(self, "current_exponent", n)
        object.__setattr__(self, "activation_energy_ev", ea)


@dataclass(frozen=True)
class ReferenceCondition:
    """The condition every result is divided by: current density (A/m^2, > 0) and temperature (K)."""

    current_density: float
    temperature: float

    def __post_init__(self):
        j = _finite(self.current_density, "reference current_density")
        if j <= 0:
            raise ValueError("reference current_density must be > 0")
        t = float(_temperatures(_finite(self.temperature, "reference temperature"), "reference temperature"))
        object.__setattr__(self, "current_density", j)
        object.__setattr__(self, "temperature", t)


def _log_relative_mttf(j, t, parameters, reference):
    """ln r for arrays |J| >= 0 and T (K); -ln 0 = +inf for J = 0."""
    with np.errstate(divide="ignore"):
        log_j = np.log(j / reference.current_density)
    thermal = (parameters.activation_energy_ev / BOLTZMANN_EV) * (1.0 / t - 1.0 / reference.temperature)
    return -parameters.current_exponent * log_j + thermal


def relative_mttf(current_density, temperature, parameters: BlackParameters, reference: ReferenceCondition):
    """MTTF(J, T) / MTTF(J_ref, T_ref) from Black's equation (dimensionless).

    current_density: A/m^2 (same unit as the reference), scalar or array; its
                     magnitude is used, and J = 0 gives +inf
    temperature:     K, scalar or array broadcastable with current_density
    Returns a float for scalar inputs, else an array.
    """
    if not isinstance(parameters, BlackParameters) or not isinstance(reference, ReferenceCondition):
        raise TypeError("pass BlackParameters and ReferenceCondition")
    j = np.abs(np.asarray(current_density, dtype=float))
    if not np.all(np.isfinite(j)):
        raise ValueError("current_density must be finite")
    t = _temperatures(temperature, "temperature")
    with np.errstate(over="ignore"):
        r = np.exp(_log_relative_mttf(j, t, parameters, reference))
    return float(r) if r.ndim == 0 else r


def trace_current_density(current, width, thickness):
    """Uniform DC current density I / (w t) in a rectangular trace (A/m^2); w, t in m."""
    i = _finite(current, "current")
    w, t = _finite(width, "width"), _finite(thickness, "thickness")
    if w <= 0 or t <= 0:
        raise ValueError("width and thickness must be > 0")
    return abs(i) / (w * t)


def via_barrel_current_density(current, drill_diameter, plating_thickness):
    """Uniform DC current density in a plated via barrel (A/m^2).

    The plating lines the drilled hole: with r = drill_diameter / 2 the metal
    annulus has area pi (r^2 - (r - t)^2). A plating thickness of r or more is
    a filled via, area pi r^2. Lengths in m, current in A.
    """
    i = _finite(current, "current")
    d, t = _finite(drill_diameter, "drill_diameter"), _finite(plating_thickness, "plating_thickness")
    if d <= 0 or t <= 0:
        raise ValueError("drill_diameter and plating_thickness must be > 0")
    r = d / 2.0
    inner = max(r - t, 0.0)
    return abs(i) / (np.pi * (r * r - inner * inner))


@dataclass(frozen=True)
class PlaneElectromigration:
    """Relative electromigration indicator on each element of a power-plane solution.

    current_density: element |J| (A/m^2), shape (T,)
    temperature:     element temperature (K), shape (T,)
    area:            element area (m^2), shape (T,)
    centroid:        element centroid (m), shape (T, 2)
    relative_mttf:   r, dimensionless, shape (T,); +inf where J = 0
    relative_rate:   s = 1/r, shape (T,)

    The largest |J| sits at re-entrant corners and terminal edges, where it
    grows without bound as the mesh is refined; ``worst`` follows it. The
    area-weighted ``mean_relative_rate`` and ``area_quantile`` are the
    quantities meant for comparison between meshes.
    """

    current_density: np.ndarray
    temperature: np.ndarray
    area: np.ndarray
    centroid: np.ndarray
    relative_mttf: np.ndarray
    relative_rate: np.ndarray

    @property
    def worst(self):
        """(element index, centroid (x, y) in m, r) of the element with the smallest r."""
        k = int(np.argmin(self.relative_mttf))
        return k, tuple(float(c) for c in self.centroid[k]), float(self.relative_mttf[k])

    @property
    def mean_relative_rate(self) -> float:
        """Area-weighted mean of s = 1/r over the plane: sum(s A) / sum(A)."""
        return float(np.sum(self.relative_rate * self.area) / np.sum(self.area))

    def area_quantile(self, q: float) -> float:
        """The r below which a fraction q of the copper area lies (0 < q <= 1).

        Elements are sorted by r; the result is the r of the first element at
        which the cumulative area reaches q times the total (no interpolation).
        """
        q = _finite(q, "q")
        if not 0 < q <= 1:
            raise ValueError("q must satisfy 0 < q <= 1")
        order = np.argsort(self.relative_mttf, kind="stable")
        cumulative = np.cumsum(self.area[order])
        k = int(np.searchsorted(cumulative, q * cumulative[-1], side="left"))
        return float(self.relative_mttf[order[min(k, len(order) - 1)]])

    def ranking(self, count: int = 10):
        """The ``count`` elements with the smallest r: [(index, (x, y) m, r), ...]."""
        order = np.argsort(self.relative_mttf, kind="stable")[:int(count)]
        return [(int(k), tuple(float(c) for c in self.centroid[k]), float(self.relative_mttf[k]))
                for k in order]


def plane_electromigration(result, parameters: BlackParameters, reference: ReferenceCondition, *,
                           temperature, temperature_at: str | None = None) -> PlaneElectromigration:
    """Evaluate the relative indicator on every element of a ``PowerPlane.solve()`` result.

    result:         an ``IRDropResult`` (its mesh and element current density)
    temperature:    K; a scalar, one value per mesh node (shape (N,), averaged over
                    each element's three nodes) or one per element (shape (T,)),
                    for example the nodal temperature of a separate heat solve on
                    the same mesh
    temperature_at: "nodes" or "elements"; required only when N equals T
    """
    mesh = result.mesh
    nodes = np.asarray(mesh.nodes, dtype=float)
    triangles = np.asarray(mesh.triangles, dtype=int)
    density = np.asarray(result.current_density, dtype=float)
    if density.shape != (len(triangles), 2):
        raise ValueError("result.current_density must have one (Jx, Jy) per mesh triangle")
    j = np.hypot(density[:, 0], density[:, 1])

    t_in = np.asarray(temperature, dtype=float)
    n_nodes, n_elems = len(nodes), len(triangles)
    if temperature_at not in (None, "nodes", "elements"):
        raise ValueError("temperature_at must be 'nodes' or 'elements'")
    if t_in.ndim == 0:
        t = np.full(n_elems, float(t_in))
    elif t_in.ndim == 1 and t_in.shape[0] in (n_nodes, n_elems):
        where = temperature_at
        if where is None:
            if n_nodes == n_elems:
                raise ValueError("the mesh has as many nodes as elements: pass temperature_at")
            where = "nodes" if t_in.shape[0] == n_nodes else "elements"
        if t_in.shape[0] != (n_nodes if where == "nodes" else n_elems):
            raise ValueError(f"temperature has {t_in.shape[0]} values, not one per mesh {where[:-1]}")
        _temperatures(t_in, "temperature")
        t = t_in[triangles].mean(axis=1) if where == "nodes" else t_in.copy()
    else:
        raise ValueError(f"temperature must be a scalar or have {n_nodes} (nodes) or "
                         f"{n_elems} (elements) values")

    p = nodes[triangles]
    area = 0.5 * np.abs((p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1])
                        - (p[:, 2, 0] - p[:, 0, 0]) * (p[:, 1, 1] - p[:, 0, 1]))
    r = np.asarray(relative_mttf(j, t, parameters, reference), dtype=float).reshape(n_elems)
    with np.errstate(divide="ignore"):
        s = 1.0 / r
    arrays = dict(current_density=j, temperature=t, area=area, centroid=p.mean(axis=1),
                  relative_mttf=r, relative_rate=s)
    for a in arrays.values():
        a.setflags(write=False)
    return PlaneElectromigration(**arrays)
