# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Thin adapter for axisymmetric (r, z) electrostatics on the shared engine.

Prototype: the engine's dedicated axisymmetric electrostatics API is still
being written, so this adapter solves div(eps_r grad phi) = 0 with the public
axisymmetric steady-conduction solver, whose operator is the same weighted
Laplacian (conductivity -> eps_r, temperature -> potential, nodal reaction
heat rate -> nodal charge / epsilon_0). Only this module touches that API;
replacing it with the electrostatics API must keep `solve_axisymmetric`'s
signature and units.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.constants import epsilon_0
from galerkin import Mesh
from galerkin.thermal import solve_steady_heat

__all__ = ['AxisymmetricField', 'solve_axisymmetric']


@dataclass(frozen=True)
class AxisymmetricField:
    """Potential [V], nodal charge [C] over the full revolution and cell energy [J]."""
    potential: np.ndarray
    charge: np.ndarray
    cell_energy: np.ndarray


def solve_axisymmetric(nodes, triangles, regions, region_eps, fixed):
    """Solve the (r, z) Laplace problem; r = nodes[:, 0] >= 0 in metres.

    regions: (T,) integer region per triangle; region_eps: one positive real
    relative permittivity per region index; fixed: {node index: volts}.
    Untouched exterior edges (the axis included) carry zero normal D.
    """
    names = [f'region{i}' for i in range(len(region_eps))]
    mesh = Mesh(np.asarray(nodes, dtype=float), np.asarray(triangles, dtype=int), {},
                regions=np.asarray(regions, dtype=int), region_names=names)
    result = solve_steady_heat(mesh, thermal_conductivity=dict(zip(names, map(float, region_eps))),
                               prescribed_temperature={int(k): float(v) for k, v in fixed.items()},
                               coordinate_system='axisymmetric')
    eps = np.asarray(region_eps, dtype=float)[mesh.regions]
    p = mesh.nodes[mesh.triangles]
    radius = p[:, :, 0].mean(axis=1)
    # P1 fields have constant gradients and the 2*pi*r measure is linear, so
    # the centroid rule integrates each cell's energy exactly.
    flux = np.asarray(result.heat_flux)
    energy = .5*epsilon_0*np.sum(flux**2, axis=1)/eps*2*np.pi*radius*mesh.areas()
    return AxisymmetricField(np.asarray(result.temperature, dtype=float),
                             epsilon_0*np.asarray(result.reaction_heat_rate, dtype=float), energy)
