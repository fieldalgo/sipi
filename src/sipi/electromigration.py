"""Electromigration indicator: Black's law as a ratio to a reference state, element by element.

Black's empirical law gives a median time to failure MTTF = A |J|^(-n) exp(E_a / (k_B T)). Its prefactor A is
unknown in practice and cancels in a ratio, so this module returns only the ratio to a reference state
(J_ref, T_ref) chosen by the user:

    R_e = MTTF_e / MTTF_ref = (|J_e| / J_ref)^(-n) * exp((E_a / k_B) * (1/T_e - 1/T_ref)),

a relative indicator for comparing designs or locating hot spots, never a lifetime. R < 1 means a shorter
median life than the reference state. The current density J comes from a DC result (``PowerPlane.solve``:
``IRDropResult.current_density``) and the temperature from a separate thermal result or the user; nothing is
coupled here. Steady, unidirectional DC only: no AC or pulsed current, Blech length, thermomigration, stress
migration or via geometry factor.

k_B = scipy.constants.k / scipy.constants.e in eV/K (8.617333262145179e-05; both SI constants are exact).
See docs/packages/sipi/electromigration.md.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import constants

__all__ = ["BOLTZMANN_EV_PER_K", "ElectromigrationIndicator", "electromigration_indicator",
           "relative_lifetime"]

#: Boltzmann constant in eV/K (exact from the SI-2019 values of k and e).
BOLTZMANN_EV_PER_K = constants.k / constants.e

_MAX_EXPONENT = 10.0
_MAX_ACTIVATION_EV = 5.0


def _refuse_live(value, name):
    module = type(value).__module__.split(".")[0]
    if module in ("jax", "jaxlib", "torch"):
        raise TypeError(f"{name}: the electromigration indicator takes NumPy values; got a {module} value")


def _positive_scalar(value, name, upper=None, allow_zero=False):
    _refuse_live(value, name)
    if isinstance(value, (bool, np.bool_, str)):
        raise ValueError(f"{name} must be a finite real number")
    try:
        x = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a finite real number") from None
    if not np.isfinite(x) or (x < 0 if allow_zero else x <= 0) or (upper is not None and x > upper):
        bound = "at least 0" if allow_zero else "above 0"
        limit = f" and at most {upper:g}" if upper is not None else ""
        raise ValueError(f"{name} must be finite, {bound}{limit}; got {value!r}")
    return x


def _magnitude(current_density):
    _refuse_live(current_density, "current_density")
    j = np.asarray(current_density, dtype=float)
    if j.ndim == 2 and j.shape[1] == 2:
        j = np.hypot(j[:, 0], j[:, 1])
    elif j.ndim != 1:
        raise ValueError("current_density must have shape (T, 2) (element vectors, A/m^2) or (T,) (magnitudes)")
    if not np.all(np.isfinite(j)):
        raise ValueError("current_density must be finite")
    return j


def _element_temperature(temperature, count, triangles=None, node_count=None):
    _refuse_live(temperature, "temperature")
    t = np.asarray(temperature, dtype=float)
    if t.ndim == 0:
        t = np.full(count, float(t))
    elif t.ndim != 1:
        raise ValueError("temperature must be a scalar, an element array (T,) or a nodal array (N,) in K")
    elif len(t) != count:
        if triangles is None:
            raise ValueError(f"temperature has {len(t)} values for {count} elements; a nodal array needs the mesh "
                             "(pass an IRDropResult)")
        triangles = np.asarray(triangles)
        nodes = node_count if node_count is not None else (int(triangles.max()) + 1 if triangles.size else 0)
        if len(t) != nodes:
            raise ValueError(f"temperature has {len(t)} values: neither the {count} elements nor the {nodes} nodes")
        t = t[triangles].mean(axis=1)               # element temperature: the mean of its three nodes
    if not np.all(np.isfinite(t)) or np.any(t <= 0):
        raise ValueError("temperature must be finite and above 0 K at every element or node")
    return t


def relative_lifetime(current_density, temperature, *, current_exponent, activation_energy,
                      reference_current_density, reference_temperature, triangles=None) -> np.ndarray:
    """R_e = (|J_e|/J_ref)^(-n) exp((E_a/k_B)(1/T_e - 1/T_ref)) per element (elements with J = 0: +inf).

    current_density: (T, 2) element vectors or (T,) magnitudes in A/m^2; temperature: a scalar, (T,) element
    values or (N,) nodal values in K (nodal values need ``triangles`` and enter as the mean of each element's
    three nodes); current_exponent n in (0, 10]; activation_energy E_a in eV, in [0, 5];
    reference_current_density > 0 A/m^2 and reference_temperature > 0 K, the state where R = 1.
    """
    n = _positive_scalar(current_exponent, "current_exponent", _MAX_EXPONENT)
    ea = _positive_scalar(activation_energy, "activation_energy", _MAX_ACTIVATION_EV, allow_zero=True)
    j_ref = _positive_scalar(reference_current_density, "reference_current_density")
    t_ref = _positive_scalar(reference_temperature, "reference_temperature")
    j = _magnitude(current_density)
    t = _element_temperature(temperature, len(j), triangles)
    with np.errstate(divide="ignore"):
        current = (j / j_ref) ** (-n)                 # +inf where J = 0
    return current * np.exp((ea / BOLTZMANN_EV_PER_K) * (1.0 / t - 1.0 / t_ref))


@dataclass(frozen=True)
class ElectromigrationIndicator:
    """Per-element Black ratio of a plane result and its worst element.

    relative_lifetime: (T,) R_e (1 at the reference state, +inf where J = 0)
    relative_stress:   (T,) 1/R_e (0 where J = 0)
    current_magnitude: (T,) |J_e| in A/m^2;  temperature: (T,) element T_e in K
    worst: None when every element carries no current, else {"element", "centroid" (m),
           "relative_lifetime", "current_density" (A/m^2), "temperature" (K)} of the smallest R
    """
    relative_lifetime: np.ndarray
    relative_stress: np.ndarray
    current_magnitude: np.ndarray
    temperature: np.ndarray
    worst: dict | None


def electromigration_indicator(result, *, temperature, current_exponent, activation_energy,
                               reference_current_density, reference_temperature) -> ElectromigrationIndicator:
    """The Black ratio of an ``IRDropResult`` (``PowerPlane.solve``), element by element, and its worst element.

    temperature: a scalar, (T,) element values or (N,) nodal values in K; current_exponent: n, dimensionless,
    in (0, 10]; activation_energy: E_a in eV, in [0, 5]; reference_current_density: J_ref in A/m^2 (> 0);
    reference_temperature: T_ref in K (> 0). The result's current density comes in A/m^2. A relative
    indicator, not a lifetime.
    """
    mesh = result.mesh
    triangles = np.asarray(mesh.triangles)
    t_elem = _element_temperature(temperature, len(triangles), triangles, node_count=len(mesh.nodes))
    r = relative_lifetime(result.current_density, t_elem, current_exponent=current_exponent,
                          activation_energy=activation_energy, reference_current_density=reference_current_density,
                          reference_temperature=reference_temperature)
    j = _magnitude(result.current_density)
    worst = None
    if np.any(j > 0):
        e = int(np.argmin(r))
        centroid = np.asarray(mesh.nodes)[triangles[e]].mean(axis=0)
        worst = {"element": e, "centroid": (float(centroid[0]), float(centroid[1])),
                 "relative_lifetime": float(r[e]), "current_density": float(j[e]), "temperature": float(t_elem[e])}
    with np.errstate(divide="ignore"):
        stress = np.where(np.isinf(r), 0.0, 1.0 / r)
    for a in (r, stress, j, t_elem):
        a.setflags(write=False)
    return ElectromigrationIndicator(r, stress, j, t_elem, worst)
