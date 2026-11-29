# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Independent 2D Maxwell C' of a via pair in a ground-via ring, scikit-fem P2.

Shares no code with sipi: points are placed here (rings around every circle,
a polar background, an insulated far circle at 40 times ring radius + ground
radius, as in the model definition), triangulated with scipy's Delaunay, and
the Laplacian is assembled and solved by scikit-fem (BSD-3-Clause) with
quadratic elements. Writes the stored reference via_pair_2d.json; run as

    python tests/sipi/reference_values/scikit_fem/via_pair_2d.py OUTPUT.json
"""
import json
import sys
import time

import numpy as np
from scipy.constants import epsilon_0
from scipy.spatial import Delaunay


def geometry(case):
    a, b, pitch, count, radius = (case[k] for k in ('a', 'b', 'pitch', 'count', 'ring_radius'))
    angles = np.pi/2+2*np.pi*np.arange(count)/count
    centres = np.vstack([[-pitch/2, 0.], [pitch/2, 0.], radius*np.column_stack([np.cos(angles), np.sin(angles)])])
    radii = np.array([a, a]+[b]*count)
    return centres, radii, 40*(radius+b)


def points(case, level):
    centres, radii, far = geometry(case)
    n = 96*2**level
    theta = np.arange(n)*2*np.pi/n
    unit = np.column_stack([np.cos(theta), np.sin(theta)])
    cloud = []
    h_near = 2*np.pi*radii.min()/n
    for c, r in zip(centres, radii):
        h, rho = 2*np.pi*r/n, r
        # Rings growing by 6 %, half-angle staggered, until the local size reaches 4h.
        for k in range(200):
            m = max(16, int(round(2*np.pi*rho/h)))
            phase = .5*(k % 2)*2*np.pi/m
            t = np.arange(m)*2*np.pi/m+phase
            cloud.append(c+rho*np.column_stack([np.cos(t), np.sin(t)]))
            h *= 1.06
            rho += h
            if h > 6*2*np.pi*r/n:
                break
    # Polar background around the origin, graded to the far circle.
    spacing = 6*h_near*4
    rho = spacing
    background = [np.zeros((1, 2))]
    while rho < far:
        m = max(16, int(round(2*np.pi*rho/spacing)))
        t = np.arange(m)*2*np.pi/m
        background.append(rho*np.column_stack([np.cos(t), np.sin(t)]))
        spacing = min(spacing*1.04, .08*far) if rho > case['ring_radius']+3*case['b'] else spacing
        rho += spacing
    background = np.vstack(background)
    keep = np.ones(len(background), dtype=bool)
    for c, r in zip(centres, radii):
        dist = np.hypot(*(background-c).T)
        # Keep background points clear of each circle's ring zone.
        ring_extent = r+40*2*np.pi*r/n
        keep &= dist > ring_extent
    m = max(64, int(2*np.pi*far/(.08*far)))
    t = np.arange(4*m)*2*np.pi/(4*m)
    outer = far*np.column_stack([np.cos(t), np.sin(t)])
    p = np.vstack([*cloud, background[keep & (np.hypot(*background.T) < far*.995)], outer])
    return p, centres, radii, far


def solve(case, level):
    import skfem
    from skfem.helpers import dot, grad
    p, centres, radii, far = points(case, level)
    tri = Delaunay(p).simplices
    centroid = p[tri].mean(axis=1)
    inside = np.zeros(len(tri), dtype=bool)
    for c, r in zip(centres, radii):
        inside |= np.hypot(*(centroid-c).T) < r
    tri = tri[~inside]
    used = np.unique(tri)
    renumber = -np.ones(len(p), dtype=int)
    renumber[used] = np.arange(len(used))
    mesh = skfem.MeshTri(p[used].T.copy(), renumber[tri].T.copy())
    basis = skfem.Basis(mesh, skfem.ElementTriP2())

    @skfem.BilinearForm
    def laplace(u, v, w):
        return dot(grad(u), grad(v))

    stiffness = skfem.asm(laplace, basis)
    x = basis.doflocs.T
    tags = []
    for c, r in zip(centres, radii):
        tags.append(np.hypot(*(x-c).T) <= r*(1+1e-9))
    fixed = np.flatnonzero(np.any(tags, axis=0))
    potentials = []
    for i in (0, 1):
        u = basis.zeros()
        u[tags[i]] = 1.
        potentials.append(skfem.solve(*skfem.condense(stiffness, x=u, D=fixed)))
    matrix = [[float(epsilon_0*potentials[i] @ (stiffness @ potentials[j])) for j in (0, 1)] for i in (0, 1)]
    return matrix, int(basis.N)


CASES = [
    dict(name='pitch1_ring6', a=.125e-3, b=.125e-3, pitch=1.0e-3, count=6, ring_radius=1.4e-3),
    dict(name='pitch08_ring8', a=.1e-3, b=.15e-3, pitch=.8e-3, count=8, ring_radius=1.2e-3),
    dict(name='pitch2_ring10', a=.15e-3, b=.125e-3, pitch=2.0e-3, count=10, ring_radius=1.8e-3),
]


def main(path):
    import importlib.metadata as metadata
    out = dict(schema='sipi.test-reference/via-pair-2d/1', tool='scikit-fem',
               tool_version=metadata.version('scikit-fem'), element='ElementTriP2', cases=[])
    for case in CASES:
        rows = []
        for level in (1, 2):
            start = time.perf_counter()
            matrix, dofs = solve(case, level)
            rows.append(dict(level=level, matrix_f_per_m=matrix, dofs=dofs,
                             seconds=round(time.perf_counter()-start, 1)))
            print(case['name'], rows[-1], flush=True)
        a, b = (np.array(r['matrix_f_per_m']) for r in rows)
        out['cases'].append(dict(case=case, levels=rows, matrix_f_per_m=rows[-1]['matrix_f_per_m'],
                                 last_refinement_change=float(np.max(abs(b-a))/abs(b[0][0]))))
    with open(path, 'w') as handle:
        json.dump(out, handle, indent=1)
        handle.write('\n')


if __name__ == '__main__':
    main(sys.argv[1])
