# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0

"""Temperature in a power plane: Joule heating fed back into the conductivity.

The copper resistivity grows with temperature, rho = rho0 (1 + alpha (T - T0)),
so a plane that heats up drops more voltage, which heats it further. With
``PowerPlane(..., thermal=PlaneThermal(...))`` the DC solve becomes a
fixed-point (Picard) iteration between

    electric:  div(sigma(T) t grad V) = 0,   sigma(T) = sigma0 / (1 + alpha (T - T0))
    heat:      -div(k t grad T) + h (T - T_a) = sigma(T) |grad V|^2 t     [W/m^2]

on the same mesh. sigma0 is ``PowerPlane.conductivity``, valid at the reference
temperature T0. The heat model is layer-averaged: the temperature does not vary
through the copper thickness, and h (W/(m^2 K)) lumps every path from the plane
to an ambient at T_a per unit area (down through the dielectric to a heat sink,
convection from the top). The plane's edges, holes and terminal contacts are
insulated unless a terminal's temperature is fixed. Each triangle's sigma uses
the mean of its three nodal temperatures.

Limits: the temperature through the thickness and the lateral spreading of heat
inside the dielectric are ignored (fair while h t / k << 1 and the plane's
features are much wider than the dielectric is thick); k is constant; there is
no radiation, no via or other-layer heat path, and only the steady state.

Units: metres, kelvin, W/(m K), W/(m^2 K), S/m, 1/K.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu

from galerkin.electric import ElementConductivity, solve_steady_electric
from galerkin.kernels import assemble_load, assemble_mass, assemble_stiffness

__all__ = ["COPPER_TEMPERATURE_COEFFICIENT", "COPPER_REFERENCE_TEMPERATURE", "PLANE_TEMPERATURE_RANGE",
           "PlaneThermal", "PlaneThermalReport", "PlaneThermalConvergenceError"]

#: Temperature coefficient of resistance of annealed copper at 20 °C, 1/K: the
#: 100 % IACS value 0.00393 that goes with ``COPPER_CONDUCTIVITY``.
COPPER_TEMPERATURE_COEFFICIENT = 3.93e-3
#: 20 °C in kelvin, the temperature at which ``COPPER_CONDUCTIVITY`` holds.
COPPER_REFERENCE_TEMPERATURE = 293.15
#: Accepted temperatures (K), as for the electromigration indicator: far beyond
#: board operating temperatures, and the lower end refuses degrees Celsius.
PLANE_TEMPERATURE_RANGE = (200.0, 1000.0)
# The convergence test's relative part, on top of ``tolerance`` (K).
_RELATIVE_TOLERANCE = 1e-12


def _real(value, name):
    if isinstance(value, (str, bytes)):
        raise TypeError(f"{name} must be a number, not text")
    try:
        x = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a real number") from None
    if not np.isfinite(x):
        raise ValueError(f"{name} must be finite")
    return x


def _kelvin(value, name):
    x = _real(value, name)
    lo, hi = PLANE_TEMPERATURE_RANGE
    if not lo <= x <= hi:
        raise ValueError(f"{name} must be in kelvin, between {lo:g} K and {hi:g} K (got {x:g}); "
                         "convert degrees Celsius with T + 273.15")
    return x


@dataclass(frozen=True)
class PlaneThermal:
    """Thermal model of a power plane, for ``PowerPlane(..., thermal=...)``.

    heat_transfer_coefficient: h, W/(m^2 K) >= 0, from the plane to the ambient per unit area
    ambient_temperature:       T_a, K
    thermal_conductivity:      k of the copper, W/(m K) > 0
    temperature_coefficient:   alpha, 1/K, of rho = rho0 (1 + alpha (T - T0))
                               (default annealed copper, 3.93e-3)
    reference_temperature:     T0, K, at which the plane's conductivity holds (default 293.15)
    terminal_temperatures:     {terminal name: K}, contacts held at a fixed temperature
                               (default none: every contact insulated); with h = 0 at least one
    initial_temperature:       K, the uniform starting temperature (default T_a)
    tolerance:                 K > 0, the iteration stops when the largest change of the
                               nodal temperature is below tolerance + 1e-12 max|T|
    relaxation:                omega in (0, 1]: T <- T + omega (H(T) - T)
    iteration_limit:           the most iterations
    """

    heat_transfer_coefficient: float
    ambient_temperature: float
    thermal_conductivity: float
    temperature_coefficient: float = COPPER_TEMPERATURE_COEFFICIENT
    reference_temperature: float = COPPER_REFERENCE_TEMPERATURE
    terminal_temperatures: Mapping | None = None
    initial_temperature: float | None = None
    tolerance: float = 1e-6
    relaxation: float = 1.0
    iteration_limit: int = 100

    def __post_init__(self):
        h = _real(self.heat_transfer_coefficient, "heat_transfer_coefficient")
        if h < 0:
            raise ValueError("heat_transfer_coefficient must be >= 0 W/(m^2 K)")
        k = _real(self.thermal_conductivity, "thermal_conductivity")
        if k <= 0:
            raise ValueError("thermal_conductivity must be > 0 W/(m K)")
        alpha = _real(self.temperature_coefficient, "temperature_coefficient")
        fixed = {}
        for name, value in dict(self.terminal_temperatures or {}).items():
            if not isinstance(name, str):
                raise ValueError("terminal_temperatures keys must be terminal names")
            fixed[name] = _kelvin(value, f"terminal temperature of {name!r}")
        if h == 0 and not fixed:
            raise ValueError("with heat_transfer_coefficient 0 the plane has no heat path: "
                             "fix at least one terminal temperature")
        tol = _real(self.tolerance, "tolerance")
        if tol <= 0:
            raise ValueError("tolerance must be > 0 K")
        omega = _real(self.relaxation, "relaxation")
        if not 0 < omega <= 1:
            raise ValueError("relaxation must satisfy 0 < relaxation <= 1")
        if isinstance(self.iteration_limit, bool) or int(self.iteration_limit) != self.iteration_limit \
                or self.iteration_limit < 1:
            raise ValueError("iteration_limit must be an integer >= 1")
        ambient = _kelvin(self.ambient_temperature, "ambient_temperature")
        reference = _kelvin(self.reference_temperature, "reference_temperature")
        initial = ambient if self.initial_temperature is None else _kelvin(self.initial_temperature,
                                                                          "initial_temperature")
        for name, value in (("heat_transfer_coefficient", h), ("thermal_conductivity", k),
                            ("temperature_coefficient", alpha), ("ambient_temperature", ambient),
                            ("reference_temperature", reference), ("initial_temperature", initial),
                            ("tolerance", tol), ("relaxation", omega),
                            ("iteration_limit", int(self.iteration_limit))):
            object.__setattr__(self, name, value)
        object.__setattr__(self, "terminal_temperatures", MappingProxyType(fixed))


@dataclass(frozen=True)
class PlaneThermalReport:
    """How the electro-thermal iteration ended (``IRDropResult.thermal``).

    iterations:           electric and heat solves done
    history:              the largest |H(T) - T| (K) of each iteration, H the heat solve
    residual_temperature: the last entry of history (K): the returned temperature is
                          H(T) and the returned electric solution is the one at sigma(T)
    joule_power:          W dissipated in the copper (the heat source)
    cooling_power:        W leaving through h to the ambient
    terminal_heat:        {name: W} leaving through each fixed-temperature contact
    biot_number:          h t / k, the through-thickness Biot number of the copper; the
                          layer-averaged model holds while it is small (say <= 0.1)
    spreading_length:     sqrt(k t / h), m, how far heat spreads in the plane before it
                          leaves through h (inf for h = 0); compare it with the plane and
                          pattern widths
    """

    iterations: int
    history: tuple
    residual_temperature: float
    joule_power: float
    cooling_power: float
    terminal_heat: Mapping
    biot_number: float
    spreading_length: float


class PlaneThermalConvergenceError(RuntimeError):
    """The electro-thermal iteration did not converge; no result is returned.

    reason: the message; history: the largest |H(T) - T| (K) per completed iteration;
    last_temperature: the nodal temperature (K) where it stopped, read-only.
    """

    def __init__(self, reason, history, last_temperature):
        super().__init__(reason)
        self.reason = reason
        self.history = tuple(history)
        last = np.array(last_temperature, dtype=float)
        last.setflags(write=False)
        self.last_temperature = last


def _sigma(model, sigma0, element_temperature):
    factor = 1.0 + model.temperature_coefficient * (element_temperature - model.reference_temperature)
    return factor, sigma0 / factor


def solve_thermal(plane, mesh, dirichlet, inward):
    """Run the iteration for ``plane`` on ``mesh``; returns (electric result, sigma, T, report).

    dirichlet and inward are the electric conditions of ``PowerPlane.solve``.
    """
    model = plane.thermal
    t, sigma0 = plane.thickness, plane.conductivity
    triangles = np.asarray(mesh.triangles)
    edges = mesh.boundary_edges
    n = mesh.num_nodes

    fixed = {}
    for name, value in model.terminal_temperatures.items():
        for node in np.unique(edges[name]):
            fixed.setdefault(int(node), (name, value))
    fixed_nodes = np.array(sorted(fixed), dtype=int)
    free = np.setdiff1d(np.arange(n), fixed_nodes)
    fixed_values = np.array([fixed[i][1] for i in fixed_nodes], dtype=float)

    stiffness = assemble_stiffness(mesh, model.thermal_conductivity * t)
    cooling = assemble_mass(mesh, model.heat_transfer_coefficient)
    matrix = sp.csr_array(stiffness + cooling)
    ambient_load = cooling @ np.full(n, model.ambient_temperature)
    lu = splu(sp.csc_array(matrix[free][:, free]))
    coupling = matrix[free][:, fixed_nodes]

    def heat(source):
        b = assemble_load(mesh, source) + ambient_load
        temperature = np.empty(n)
        temperature[fixed_nodes] = fixed_values
        temperature[free] = lu.solve(b[free] - coupling @ fixed_values)
        return temperature, b

    lo, hi = PLANE_TEMPERATURE_RANGE
    temperature = np.full(n, model.initial_temperature)
    history = []
    for _ in range(model.iteration_limit):
        factor, sigma = _sigma(model, sigma0, temperature[triangles].mean(axis=1))
        if not np.all(factor > 0) or not np.all(np.isfinite(sigma)):
            raise PlaneThermalConvergenceError(
                "the resistivity factor 1 + alpha (T - T0) reached zero or below", history, temperature)
        electric = solve_steady_electric(mesh, electrical_conductivity=ElementConductivity(mesh, sigma),
                                         prescribed_electric_potential=dirichlet,
                                         inward_current_density=inward)
        source = np.asarray(electric.joule_power_density, dtype=float) * t
        updated, load = heat(source)
        change = float(np.max(np.abs(updated - temperature)))
        history.append(change)
        if not np.all(np.isfinite(updated)) or np.min(updated) < lo or np.max(updated) > hi:
            raise PlaneThermalConvergenceError(
                f"the plane temperature left the accepted {lo:g}-{hi:g} K "
                f"(reached {np.min(updated):.6g}-{np.max(updated):.6g} K after {len(history)} iterations): "
                "either the steady temperature lies above that range or there is none (thermal runaway: "
                "Joule heating grows faster with temperature than the plane loses heat)",
                history, updated)
        if change <= model.tolerance + _RELATIVE_TOLERANCE * float(np.max(np.abs(updated))):
            reaction = matrix @ updated - load
            terminal_heat = {name: 0.0 for name in model.terminal_temperatures}
            for node, (name, _) in fixed.items():
                terminal_heat[name] -= float(reaction[node])  # A T - b is minus the heat leaving
            report = PlaneThermalReport(
                iterations=len(history), history=tuple(history), residual_temperature=change,
                joule_power=float(np.sum(load - ambient_load)),
                cooling_power=float(np.sum(cooling @ (updated - model.ambient_temperature))),
                terminal_heat=MappingProxyType(terminal_heat),
                biot_number=model.heat_transfer_coefficient * t / model.thermal_conductivity,
                spreading_length=(math.sqrt(model.thermal_conductivity * t / model.heat_transfer_coefficient)
                                  if model.heat_transfer_coefficient > 0 else math.inf))
            updated.setflags(write=False)
            sigma.setflags(write=False)
            return electric, sigma, updated, report
        temperature = temperature + model.relaxation * (updated - temperature)
    raise PlaneThermalConvergenceError(
        f"no convergence in {model.iteration_limit} iterations (last change {history[-1]:.3g} K); "
        "near thermal runaway the iteration slows down: raise iteration_limit or check h",
        history, temperature)
