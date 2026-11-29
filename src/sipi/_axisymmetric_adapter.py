# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Thin adapter for axisymmetric (r, z) electrostatics on the shared engine.

Calls ``galerkin.solve_electrostatics(coordinate_system="axisymmetric")``:
P1 on an (r, z) mesh in metres, full-revolution charges in C and energy in J.
Only this module touches the engine API; `solve_axisymmetric` keeps a
stable signature and units for sipi.via.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from galerkin import Mesh, solve_electrostatics

__all__ = ['AxisymmetricField', 'solve_axisymmetric']


@dataclass(frozen=True)
class AxisymmetricField:
    """Potential [V], nodal charge [C] over the full revolution and cell energy [J].

    flux_density is the (r, z) displacement field [C/m^2] of each cell.
    """
    potential: np.ndarray
    charge: np.ndarray
    cell_energy: np.ndarray
    flux_density: np.ndarray = None


def solve_axisymmetric(nodes, triangles, regions, region_eps, signal, ground):
    """Solve the (r, z) Laplace problem with the signal nodes at 1 V.

    nodes: (N, 2) with r = nodes[:, 0] >= 0 in metres; regions: (T,) integer
    region per triangle; region_eps: one positive real relative permittivity
    per region index; signal, ground: node index arrays (ground at 0 V).
    Untouched exterior edges (the axis included) carry zero normal D.
    """
    names = [f'region{i}' for i in range(len(region_eps))]
    mesh = Mesh(np.array(nodes, dtype=float), np.array(triangles, dtype=int), {},
                regions=np.array(regions, dtype=int), region_names=names)
    result = solve_electrostatics(
        mesh, relative_permittivity=dict(zip(names, map(float, region_eps))),
        conductors={'signal': (np.asarray(signal, dtype=int), 1.)},
        ground=np.asarray(ground, dtype=int), coordinate_system='axisymmetric')
    p = mesh.nodes[mesh.triangles]
    radius = p[:, :, 0].mean(axis=1)
    # P1 fields are constant per cell and the 2*pi*r measure is linear, so the
    # centroid rule integrates each cell's energy exactly.
    density = .5*np.sum(np.asarray(result.electric_field)*np.asarray(result.electric_flux_density), axis=1)
    energy = density*2*np.pi*radius*mesh.areas()
    return AxisymmetricField(np.asarray(result.electric_potential, dtype=float),
                             np.asarray(result.reaction_charge, dtype=float), energy,
                             np.asarray(result.electric_flux_density, dtype=float))
