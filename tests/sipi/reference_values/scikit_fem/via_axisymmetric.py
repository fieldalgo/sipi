# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Independent axisymmetric via capacitance with scikit-fem (BSD-3-Clause), P2.

Shares no code with sipi.via: the geometry is restated from plain numbers,
the grid is built here (geometric spacing towards every edge), and the
weighted Laplacian is assembled and solved by scikit-fem with quadratic
elements. Writes the stored reference via_axisymmetric.json next to this file; run as

    python tests/sipi/reference_values/scikit_fem/via_axisymmetric.py OUTPUT.json

Each case gives the coaxial wall radius explicitly, so the comparison checks
the axisymmetric solve and the section charge partition, not the 2D ring.
"""
import json
import sys
import time

import numpy as np
from scipy.constants import epsilon_0


def spacing(breaks, fine, h_min, h_max, growth):
    out = [breaks[0]]
    for x0, x1, f0, f1 in zip(breaks[:-1], breaks[1:], fine[:-1], fine[1:]):
        length = x1-x0
        # Geometric sequences from both ends, met in the middle.
        sizes0, sizes1 = [], []
        s0 = h_min if f0 else h_max
        s1 = h_min if f1 else h_max
        total = 0.
        while total < length:
            if s0 <= s1:
                sizes0.append(s0); total += s0; s0 = min(s0*growth, h_max)
            else:
                sizes1.append(s1); total += s1; s1 = min(s1*growth, h_max)
        sizes = np.array(sizes0+sizes1[::-1])*length/total
        out.extend((x0+np.cumsum(sizes))[:-1].tolist())
        out.append(x1)
    return np.array(out)


def solve(case, level):
    import skfem
    from skfem.helpers import dot, grad
    t = np.array(case['thickness'])
    heights = np.concatenate([np.cumsum(t[::-1])[::-1], [0.]])
    top = heights[0]
    a, wall = case['drill_diameter']/2, case['wall_radius']
    end = case.get('backdrill_depth', 0.)
    bd = case.get('backdrill_diameter', 0.)/2
    air = 2*wall
    rbreak = sorted({0., a, wall, *[d/2 for d in case['pads'].values()],
                     *[d/2 for d in case['antipads'].values()], *([bd] if bd else [])})
    zbreak = sorted({-air, top+air, end, *heights.tolist()})
    feature = min(a, *np.diff(rbreak), *np.diff(zbreak[1:-1]))
    h_min, h_max = feature/(1000*2**level), feature/(1.5*2**level)
    growth = 1.3
    r = spacing(rbreak, [x > 0 for x in rbreak], h_min, h_max, growth)
    z = spacing(zbreak, [-air < x < top+air for x in zbreak], h_min, max(h_max, air/6), growth)
    mesh = skfem.MeshTri.init_tensor(r, z)
    centre = mesh.p[:, mesh.t].mean(axis=1)
    inside = (centre[0] < a) & (centre[1] > end) & (centre[1] < top)
    mesh = mesh.remove_elements(np.flatnonzero(inside))
    centre = mesh.p[:, mesh.t].mean(axis=1)
    eps = np.ones(mesh.t.shape[1])
    for k, e in enumerate(case['eps_r']):
        eps[(centre[1] < heights[k]) & (centre[1] > heights[k+1])] = e
    if bd:
        eps[(centre[0] < bd) & (centre[1] < end)] = 1.
    basis = skfem.Basis(mesh, skfem.ElementTriP2())
    coefficient = basis.zeros()
    element_eps = skfem.Basis(mesh, skfem.ElementTriP0(), quadrature=basis.quadrature)

    @skfem.BilinearForm
    def laplace(u, v, w):
        return w['eps']*dot(grad(u), grad(v))*w.x[0]

    stiffness = skfem.asm(laplace, basis, eps=element_eps.interpolate(eps))
    x, y = basis.doflocs
    tol = 1e-9*top
    level_of = {name: h for name, h in zip(case['metals'], heights)}
    signal = (x <= a+tol) & (y >= end-tol) & (y <= top+tol)
    for name, d in case['pads'].items():
        signal |= (abs(y-level_of[name]) < tol) & (x <= d/2+tol)
    ground = x >= wall-tol
    for name, d in case['antipads'].items():
        ground |= (abs(y-level_of[name]) < tol) & (x >= d/2-tol)
    u = basis.zeros()
    u[signal] = 1.
    fixed = np.flatnonzero(signal | ground)
    u = skfem.solve(*skfem.condense(stiffness, x=u, D=fixed))
    charge = 2*np.pi*epsilon_0*(stiffness @ u)
    total = 2*np.pi*epsilon_0*float(u @ (stiffness @ u))
    bounds = [h for h in heights if h >= end-tol]
    if abs(bounds[-1]-end) > tol:
        bounds.append(end)
    sections = []
    q, ys = charge[signal], y[signal]
    for k in range(len(bounds)-1):
        hi, lo = bounds[k], bounds[k+1]
        value = q[(ys < hi-tol) & (ys > lo+tol)].sum()
        for edge in (hi, lo):
            at = q[abs(ys-edge) < tol].sum()
            value += at if edge in (bounds[0], bounds[-1]) else at/2
        sections.append(float(value))
    return total, sections, int(basis.N)


CASES = [
    dict(name='through_8layer_stub', metals=['L1', 'L2', 'L3', 'L4', 'L5', 'L6', 'L7', 'L8'],
         thickness=[.1e-3, .2e-3, .2e-3, .3e-3, .2e-3, .2e-3, .1e-3],
         eps_r=[3.7, 4.0, 4.0, 4.2, 4.0, 4.0, 3.7], drill_diameter=.25e-3, wall_radius=1.16e-3,
         pads={'L1': .5e-3, 'L3': .5e-3}, antipads={'L2': .7e-3, 'L4': .7e-3, 'L5': .7e-3, 'L7': .7e-3}),
    dict(name='backdrilled_8layer', metals=['L1', 'L2', 'L3', 'L4', 'L5', 'L6', 'L7', 'L8'],
         thickness=[.1e-3, .2e-3, .2e-3, .3e-3, .2e-3, .2e-3, .1e-3],
         eps_r=[3.7, 4.0, 4.0, 4.2, 4.0, 4.0, 3.7], drill_diameter=.25e-3, wall_radius=1.16e-3,
         pads={'L1': .5e-3, 'L6': .5e-3}, antipads={'L2': .7e-3, 'L4': .7e-3, 'L5': .7e-3, 'L7': .7e-3},
         backdrill_depth=.15e-3, backdrill_diameter=.45e-3),
    dict(name='four_layer_pads', metals=['L1', 'L2', 'L3', 'L4'],
         thickness=[.2e-3, 1.0e-3, .2e-3], eps_r=[4.3, 4.5, 4.3],
         drill_diameter=.3e-3, wall_radius=.9e-3,
         pads={'L1': .6e-3, 'L4': .6e-3}, antipads={'L2': .8e-3, 'L3': .8e-3}),
]


def main(path):
    out = dict(schema='sipi.test-reference/via-axisymmetric/1', tool='scikit-fem',
               element='ElementTriP2', cases=[])
    import importlib.metadata as metadata
    out['tool_version'] = metadata.version('scikit-fem')
    for case in CASES:
        rows = []
        for level in (1, 2):
            start = time.perf_counter()
            total, sections, dofs = solve(case, level)
            rows.append(dict(level=level, capacitance_f=total, sections_f=sections, dofs=dofs,
                             seconds=round(time.perf_counter()-start, 1)))
            print(case['name'], rows[-1], flush=True)
        change = abs(rows[1]['capacitance_f']/rows[0]['capacitance_f']-1)
        out['cases'].append(dict(case=case, levels=rows, capacitance_f=rows[-1]['capacitance_f'],
                                 sections_f=rows[-1]['sections_f'], last_refinement_change=change))
    with open(path, 'w') as handle:
        json.dump(out, handle, indent=1)
        handle.write('\n')


if __name__ == '__main__':
    main(sys.argv[1])
