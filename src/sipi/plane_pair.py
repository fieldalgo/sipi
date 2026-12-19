# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0

"""Impedance of a power/ground plane pair.

Two parallel copper planes a distance d apart, with a dielectric between them,
form a thin cavity. For d far below the wavelength the voltage V(x, y) between
the planes does not vary across the gap, and with exp(+j omega t)

    grad V = -Zs Js,      div Js = -Ys V + J,

where Js (A/m) is the sheet current, J (A/m^2) the current injected between the
planes, and per unit area

    Zs = j omega mu0 d + 2 Zc                          series (ohm per square),
    Ys = j omega eps0 eps_r(f) / d                     shunt (S/m^2),

with Zc the surface impedance of one plane, the factor 2 for the two planes, and
a complex eps_r = eps' - j eps''. By default Zc = (1 + j) / (sigma delta), with
delta = sqrt(2 / (omega mu0 sigma)) the skin depth ("skin"); it holds for copper
thicker than delta. ``surface_impedance="finite"`` uses
Zc = (1 + j) / (sigma delta) coth((1 + j) t / delta) for copper of thickness t,
which tends to the sheet resistance 1 / (sigma t) at low frequency. Eliminating Js,

    -div(grad V) / Zs + Ys V = J.

Edges. Holes are open: no current crosses them. The outline is set by ``rim``:

- ``"open"`` (default): no current crosses it, V free (a bare board edge without its
  radiation loss).
- ``"shorted"``: V = 0, the two planes joined all along it (a via fence or a metal wall).
- ``"matched"``: a circular outline that lets an outgoing cylindrical wave leave,
  dV/dn = -k H1(kR) / H0(kR) V with k = sqrt(-Zs Ys) and H the Hankel functions of the
  second kind: the exact condition for the axisymmetric part of the field about the
  circle's centre, so an infinite plane pair for sources near that centre.

``shorts`` are conductors that join the two planes (ground vias): holes whose edge is
held at V = 0.

With P1 elements on the plane shape (galerkin stiffness K and mass M),

    (K / Zs + Ys M) v = B i,        Z = B^T (K / Zs + Ys M)^-1 B,

where column p of B holds port p's current. A ``"patch"`` port (default) is a small
patch carrying a uniform current density with unit total; its voltage is the patch
average of V. A ``"conductor"`` port is a hole whose whole edge is one potential (a via
barrel passing through both planes): the edge nodes share one unknown, the port voltage,
and the unit current enters there. Z is symmetric either way.

Three methods give Z (ports x ports x frequencies):

- ``"modal"`` (default): the eigenmodes K phi = lambda M phi, found once, give

      Z = 1 1^T / (Ys A) + sum_n b_n b_n^T [1 / (lambda_n / Zs + Ys) - Zs / lambda_n]
          + Zs S,

  with b_n = B^T phi_n, A the plane area, and S = B^T K^+ B the static
  (frequency-independent) response of all modes above the uniform one, from one
  sparse solve. The bracket falls as lambda^-2, so the sum is cut at
  sqrt(lambda) = mode_ratio x the largest wavenumber of the sweep. With a shorted
  rim or shorts there is no uniform mode: its term is absent and K is invertible.
- ``"direct"``: one sparse factorization per frequency, the check for "modal" and
  the only method for a matched rim, whose edge condition depends on frequency.
- ``"cavity"``: the closed-form modes of a rectangle (open or shorted rim) with
  rectangular patch ports, the reference for both.

Lengths are metres, frequencies Hz, impedances ohm.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass

import numpy as np
import scipy.linalg
import scipy.sparse as sp
import scipy.sparse.linalg as spla
import scipy.special
import shapely
from galerkin import Mesh, from_mesher
from galerkin.kernels import assemble_load, assemble_mass, assemble_stiffness
from meshine import Circle, Domain, generate

from ._mesh_input import close_vertices, coincidence_message, explained, merge_distance
from .network import LineNetwork, _frequencies, _references
from .plane import COPPER_CONDUCTIVITY, _distance_to_shape, _scale, _vertices

__all__ = ["PlanePort", "PlanePair", "PlaneImpedance", "PlaneModes", "PlanePairWarning",
           "dielectric_kk_mismatch", "RIMS", "CONTACTS"]

MU0 = 4e-7 * np.pi
C0 = 299792458.0
EPS0 = 1.0 / (MU0 * C0 * C0)

#: A port patch larger than this fraction of the wavelength at the highest frequency is
#: reported: the patch average then differs from the voltage at a point contact.
PORT_WAVELENGTH_FRACTION = 0.1
#: A dielectric whose eps' departs from the Kramers-Kronig value of its own eps'' by more than
#: this fraction of eps' across the sweep is reported.
KK_MISMATCH_LIMIT = 0.01
#: Re(Z) eigenvalues below minus this fraction of the largest |Z| entry count as not passive.
PASSIVITY_TOLERANCE = 1e-9
#: Share of the lumped (row-sum) mass in the mass matrix; the rest is the consistent P1 mass.
MASS_LUMPING = 0.5
#: Outline conditions (module docstring).
RIMS = ("open", "shorted", "matched")
#: Port kinds: a uniform-current patch or an equipotential conductor hole.
CONTACTS = ("patch", "conductor")


class PlanePairWarning(UserWarning):
    """A plane-pair result is outside the range its model describes well."""


@dataclass(frozen=True)
class PlanePort:
    """A port between the two planes.

    shape:   a ``sipi.circle`` or polygon vertices (m), inside the plane and clear of
             its edges, holes, shorts and other ports
    contact: ``"patch"`` (default): the patch carries a uniform current density and the
             port voltage is its average V. ``"conductor"``: the shape is a hole whose
             edge is one potential, the port voltage (a via barrel through both planes).

    Fields: name labels the port in the impedance's port_names.
    """

    name: str
    shape: object
    contact: str = "patch"


@dataclass(frozen=True)
class PlaneModes:
    """Eigenmodes of a plane shape with its rim, shorts and open-circuited ports.

    wavenumber: sqrt(lambda_n) in rad/m, ascending, the uniform mode (0, open edges only)
                left out
    frequency:  resonant frequencies (Hz) for the pair's eps'(f), conductor loss ignored

    Example: docs/packages/sipi/plane_pair.md runs PlanePair.modes, which returns it.
    """

    wavenumber: np.ndarray
    frequency: np.ndarray


@dataclass(frozen=True)
class PlaneImpedance:
    """Port impedance of a plane pair.

    frequency:   (F,) Hz
    z:           (F, P, P) ohm, symmetric
    port_names:  port order of z
    method:      "modal", "direct" or "cavity"
    diagnostics: measured quantities behind the checks (see ``PlanePair.impedance``);
                 ``diagnostics["warnings"]`` lists the messages also raised as
                 ``PlanePairWarning``

    Errors: the functions it calls raise ValueError, for example "z_ref must be
    positive, scalar or one real value per port".

    Example: docs/packages/sipi/plane_pair.md runs PlanePair.impedance, which returns
    it.
    """

    frequency: np.ndarray
    z: np.ndarray
    port_names: tuple
    method: str
    diagnostics: dict

    def network(self, z_ref=50.0) -> LineNetwork:
        """Power-wave S at positive real references (scalar or one per port)."""
        ref = _references(z_ref, len(self.port_names))
        root = np.sqrt(ref)
        # a = (V + Zr I) / (2 sqrt Zr), b = (V - Zr I) / (2 sqrt Zr), V = Z I.
        s = np.linalg.solve((self.z + np.diag(ref)).swapaxes(-1, -2),
                            (self.z - np.diag(ref)).swapaxes(-1, -2)).swapaxes(-1, -2)
        s = s * root[None, None, :] / root[None, :, None]
        return LineNetwork(self.frequency, s, ref, self.port_names)

    def touchstone(self, z_ref=50.0) -> str:
        """Touchstone 2.0 text of ``network(z_ref)``; no file is written."""
        return self.network(z_ref).touchstone()


def _rectangle(shape):
    """(x0, y0, x1, y1) of an axis-aligned rectangle polygon, else None."""
    if isinstance(shape, Circle):
        return None
    v = np.asarray(shape, dtype=float)
    if v.shape != (4, 2):
        return None
    x0, y0 = v.min(axis=0)
    x1, y1 = v.max(axis=0)
    corners = {(x0, y0), (x1, y0), (x1, y1), (x0, y1)}
    if not (x1 > x0 and y1 > y0) or {tuple(p) for p in v} != corners:
        return None
    return float(x0), float(y0), float(x1), float(y1)


def _sheet_immittance(pair, f):
    """Series Zs (ohm/sq) and shunt Ys (S/m^2) at frequencies f > 0."""
    w = 2.0 * np.pi * f
    zs = 1j * w * MU0 * pair.separation
    if pair.conductivity is not None:
        surface = (1.0 + 1.0j) * np.sqrt(w * MU0 / (2.0 * pair.conductivity))
        if pair.surface_impedance == "finite":
            # Field entering one face of a sheet of thickness t, none leaving the other:
            # (1 + j) / (sigma delta) coth((1 + j) t / delta) -> 1 / (sigma t) for t << delta.
            surface = surface / np.tanh(surface * pair.conductivity * pair.thickness)
        zs = zs + 2.0 * surface
    ys = 1j * w * EPS0 * pair._permittivity(f) / pair.separation
    return zs, ys


def dielectric_kk_mismatch(model, f_min: float, f_max: float, *, points_per_decade: int = 60,
                           margin_decades: float = 8.0):
    """How far eps'(f) is from the Kramers-Kronig value of the model's own eps''(f).

    Causality fixes eps' up to one constant from eps'' at all frequencies. With u = ln f,

        eps'(f) = eps_inf + (2/pi) PV int eps''(u) K(u - ln f) du,   K(s) = 1 / (1 - exp(-2 s)),

    so eps'(f) minus the integral must be the same at every f. The integral is taken by the
    midpoint rule on a uniform grid in u placed symmetrically about each evaluation point
    (the singular parts cancel), extended ``margin_decades`` beyond the band; differences
    between two f converge without knowing eps_inf. Returns the spread (largest minus
    smallest) of that difference over [f_min, f_max], divided by the mean eps': 0 for a
    causal model or a real constant. A constant loss tangent over D decades gives
    (2/pi) ln(10) tan_delta D, for example 0.176 for 0.02 over six decades.

    model is any object with permittivity(f) returning the complex relative
    permittivity; f_min and f_max are in Hz; points_per_decade sets the quadrature
    step in u (ln(10)/points_per_decade) and margin_decades the extension.

    Returns: that spread as a float, a fraction of the mean eps' (0 for a causal model).

    Errors: its own checks raise ValueError, for example "need 0 < f_min <= f_max".
    """
    if not (np.isfinite(f_min) and np.isfinite(f_max) and 0 < f_min <= f_max):
        raise ValueError("need 0 < f_min <= f_max")
    h = np.log(10.0) / points_per_decade
    span = np.log(f_max / f_min)
    count = max(2, min(65, int(np.ceil(span / h)) + 1))
    # Evaluation points sit on a grid of step h (so one quadrature grid serves all of them),
    # thinned to at most 65.
    steps = np.unique(np.round(np.linspace(0.0, span, count) / h).astype(int))
    v = np.log(f_min) + steps * h
    reach = int(np.ceil(margin_decades * np.log(10.0) / h))
    u = np.log(f_min) + (np.arange(-reach, steps[-1] + reach) + 0.5) * h
    loss = -np.imag(np.asarray(model.permittivity(np.exp(u)), dtype=complex))
    real = np.real(np.asarray(model.permittivity(np.exp(v)), dtype=complex))
    with np.errstate(over="ignore"):
        kernel = 1.0 / (1.0 - np.exp(-2.0 * (u[None, :] - v[:, None])))
    # Subtracting the first row before the sum keeps the common part of the integrals,
    # which grows with the margin, out of the rounding.
    offset = (real - real[0]) - (2.0 / np.pi) * h * ((kernel - kernel[0]) @ loss)
    return float((np.max(offset) - np.min(offset)) / np.mean(real))


#: Above this many ports the sums over modes go through matrix products per frequency
#: (BLAS) instead of one einsum; at or below it results are bit-identical to the einsum.
_EINSUM_PORTS = 16


def _mode_sum(weight, b):
    """sum_n weight[f, n] b[n, p] b[n, q] -> (F, P, P)."""
    if b.shape[1] <= _EINSUM_PORTS:
        return np.einsum("fn,np,nq->fpq", weight, b, b)
    out = np.empty((weight.shape[0], b.shape[1], b.shape[1]), dtype=np.result_type(weight, b))
    transposed = np.ascontiguousarray(b.T)
    for k, row in enumerate(weight):
        out[k] = (transposed * row) @ b
    return out


def _separable_sums(fx, fy, weights):
    """sum_mn w[m, n] fx[m, p] fy[n, p] fx[m, q] fy[n, q] for each w -> list of (P, P)."""
    if fx.shape[1] <= _EINSUM_PORTS:
        return [np.einsum("mp,mn,np,mq,nq->pq", fx, w, fy, fx, fy, optimize=True) for w in weights]
    sums = [np.zeros((fx.shape[1],) * 2) for _ in weights]
    transposed = np.ascontiguousarray(fy.T)
    for m, row in enumerate(fx):
        outer = row[:, None] * row[None, :]
        for total, w in zip(sums, weights):
            if np.any(w[m]):
                total += outer * ((transposed * w[m]) @ fy)
    return sums


def _edge_mass(mesh: Mesh, label: str) -> sp.csc_matrix:
    """P1 mass of the boundary edges named ``label``: the integral of N_i N_j along them."""
    edges = mesh.boundary_edges[label]
    length = np.hypot(*(mesh.nodes[edges[:, 1]] - mesh.nodes[edges[:, 0]]).T)
    rows = np.concatenate([edges[:, 0], edges[:, 1], edges[:, 0], edges[:, 1]])
    cols = np.concatenate([edges[:, 0], edges[:, 1], edges[:, 1], edges[:, 0]])
    data = np.concatenate([length / 3.0, length / 3.0, length / 6.0, length / 6.0])
    n = mesh.num_nodes
    return sp.csc_matrix((data, (rows, cols)), shape=(n, n))


@dataclass(frozen=True)
class _OpenPatches:
    """The edge set-up of an open-edged pair with patch ports only."""

    ports: tuple
    rim: str = "open"
    shorts: tuple = ()


class _Discretization:
    """P1 matrices of a meshed plane pair: K, M, port vectors B and the area.

    The unknowns are the mesh nodes less those held at V = 0 (a shorted rim, shorts),
    with the edge nodes of each conductor port merged into one unknown: K, M and B are
    P^T K P, P^T M P and P^T B for the node-to-unknown map P.
    """

    def __init__(self, mesh: Mesh, pair):
        if mesh.regions is None or mesh.region_names is None:
            raise ValueError("the mesh carries no regions; use PlanePair.mesh()")
        if not isinstance(pair, PlanePair):
            # Port names alone: patch ports on an open-edged pair without shorts.
            pair = _OpenPatches(tuple(PlanePort(name, None) for name in pair))
        self.mesh = mesh
        n = mesh.num_nodes
        labels = mesh.boundary_edges.keys()
        fixed = np.zeros(n, dtype=bool)
        grounding = (["outline"] if pair.rim == "shorted" else []) + \
            [f"short:{k}" for k in range(len(pair.shorts))]
        for label in grounding:
            if label not in labels:
                raise ValueError(f"the mesh has no edge {label!r}; mesh it with this PlanePair")
            fixed[mesh.boundary[label]] = True
        conductors = [p.name for p in pair.ports if p.contact == "conductor"]
        index = np.full(n, -1)
        free = ~fixed
        tied = []
        for name in conductors:
            label = f"conductor:{name}"
            if label not in labels:
                raise ValueError(f"the mesh has no edge {label!r}; mesh it with this PlanePair")
            nodes = np.asarray(mesh.boundary[label])
            if np.any(fixed[nodes]):
                raise ValueError(f"conductor port {name!r} touches a grounded edge")
            free[nodes] = False
            tied.append(nodes)
        count = int(free.sum())
        index[free] = np.arange(count)
        for j, nodes in enumerate(tied):
            index[nodes] = count + j
        used = np.flatnonzero(index >= 0)
        self.size = count + len(tied)
        self.P = sp.csc_matrix((np.ones(len(used)), (used, index[used])), shape=(n, self.size))
        self.grounded = bool(np.any(fixed))
        stiffness = assemble_stiffness(mesh).tocsc()
        consistent = assemble_mass(mesh)
        # Half consistent, half lumped (row-sum) mass: the two err on opposite sides of the
        # true wavenumber by the same leading (k h)^2 term, which the average removes.
        lumped = sp.diags(np.asarray(consistent.sum(axis=1)).ravel())
        mass = ((1.0 - MASS_LUMPING) * consistent + MASS_LUMPING * lumped).tocsc()
        self.K = (self.P.T @ stiffness @ self.P).tocsc()
        self.M = (self.P.T @ mass @ self.P).tocsc()
        self.rim_mass = (self.P.T @ _edge_mass(mesh, "outline") @ self.P).tocsc() \
            if pair.rim == "matched" else None
        columns, self.port_triangles = [], {}
        for port in pair.ports:
            if port.contact == "conductor":
                column = np.zeros(self.size)
                column[count + conductors.index(port.name)] = 1.0
                columns.append(column)
                self.port_triangles[port.name] = None
                continue
            label = f"port:{port.name}"
            if label not in mesh.region_names:
                raise ValueError(f"the mesh has no region {label!r}; mesh it with this PlanePair")
            inside = (mesh.regions == mesh.region_names.index(label)).astype(float)
            b = np.asarray(assemble_load(mesh, inside), dtype=float)
            columns.append(self.P.T @ (b / b.sum()))
            self.port_triangles[port.name] = int(inside.sum())
        self.B = np.column_stack(columns)
        self.area = float(mesh.areas().sum())
        self._bordered = None
        self._modes = None                  # (lambda_max, result) of the last mode solve
        self._tails = None                  # (phi, sums) of the last static solve

    def _solver(self):
        """Solve K u = r: with 1^T M u = 0 for r with 1^T r = 0 (bordered LU) on open edges,
        directly when some edge is held at V = 0."""
        n = self.size
        if self._bordered is None:
            if self.grounded:
                self._bordered = spla.splu(self.K)
            else:
                m1 = np.asarray(self.M @ np.ones(n)).ravel()
                border = sp.csc_matrix(m1[:, None])
                self._bordered = spla.splu(sp.bmat([[self.K, border], [border.T, None]], format="csc"))
        if self.grounded:
            return lambda r: self._bordered.solve(np.asarray(r, dtype=float))
        return lambda r: self._bordered.solve(np.vstack([r, np.zeros((1, r.shape[1]))]))[:n]

    def static_tails(self, phi):
        """Frequency-independent sums over every mode not in ``phi`` and not uniform.

        Returns S1, S2, S3 with S_j = sum b_n b_n^T / lambda_n^j over the left-out modes:
        S1 = R^T K^+ R, S2 = U^T M U, S3 = U^T M K^+ M U with R the port vectors minus
        their uniform and kept-mode parts and U = K^+ R. Removing the kept modes before
        the solves keeps the small left-out sums free of the kept modes' rounding.
        """
        if self._tails is not None and self._tails[0] is phi:
            return self._tails[1]
        n = self.size
        solve = self._solver()
        m1 = np.zeros(n) if self.grounded else np.asarray(self.M @ np.ones(n)).ravel()
        m_phi = self.M @ phi

        def deflate(u):       # remove the uniform (open edges only) and kept-mode parts
            u = u - np.ones((n, 1)) * (m1 @ u)[None, :] / self.area
            return u - phi @ (m_phi.T @ u)

        rhs = self.B - m1[:, None] / self.area - m_phi @ (phi.T @ self.B)
        u1 = deflate(solve(rhs))
        mu1 = self.M @ u1
        u2 = deflate(solve(mu1))
        sums = tuple((s + s.T) / 2.0 for s in (self.B.T @ u1, u1.T @ mu1, mu1.T @ u2))
        self._tails = (phi, sums)
        return sums

    def modes(self, lambda_max: float, max_modes: int | None = None):
        """``_solve_modes``, keeping the last result for a repeated lambda_max."""
        if self._modes is None or self._modes[0] != lambda_max:
            self._modes = (lambda_max, self._solve_modes(lambda_max, max_modes))
        lam = self._modes[1][0]
        if max_modes is not None and len(lam) > max_modes and not self._modes[1][2]:
            raise ValueError(f"the sweep needs {len(lam)} modes, above the limit of {max_modes}; "
                             "lower the highest frequency or mode_ratio")
        return self._modes[1]

    def _solve_modes(self, lambda_max: float, max_modes: int | None):
        """(lambda_n, phi_n) of every mode with 0 < lambda_n <= lambda_max, M-orthonormal.

        A mesh of at most 600 nodes, or one with few modes above lambda_max, is solved densely
        and returns all its modes; the third value says so (then no mode is left out).
        """
        n = self.size
        dense = n <= 600
        if not dense:
            perimeter = sum(float(np.sum(np.hypot(*(self.mesh.nodes[e[:, 1]] - self.mesh.nodes[e[:, 0]]).T)))
                            for e in self.mesh.boundary_edges.values())
            # Weyl's count for open (Neumann) edges, with room for its fluctuation.
            weyl = self.area * lambda_max / (4 * np.pi) + perimeter * np.sqrt(lambda_max) / (4 * np.pi)
            if max_modes is not None and weyl > 1.3 * max_modes + 12:
                raise ValueError(f"the sweep needs about {int(weyl)} modes, above the limit of "
                                 f"{max_modes}; lower the highest frequency or mode_ratio")
            count = int(np.ceil(1.15 * weyl)) + 12
            shift = -0.01 * lambda_max
            while True:
                if count >= n - 1:
                    dense = True
                    break
                lam, phi = spla.eigsh(self.K, k=count, M=self.M, sigma=shift, which="LM",
                                      v0=np.ones(n))
                order = np.argsort(lam)
                lam, phi = lam[order], phi[:, order]
                if lam[-1] > lambda_max:
                    break
                count = int(np.ceil(1.5 * count))
        if dense:
            lam, phi = scipy.linalg.eigh(self.K.toarray(), self.M.toarray())
        if self.grounded:
            if not lam[0] > 1e-9 * lam[-1]:
                raise RuntimeError("a part of the plane mesh is not joined to a shorted edge")
        else:
            if abs(lam[0]) > 1e-6 * lam[1]:
                raise RuntimeError("the plane mesh is not one connected sheet with one uniform mode")
            lam, phi = lam[1:], phi[:, 1:]  # the uniform mode is handled in closed form
        if dense:                           # every mode of the mesh is at hand: leave none out
            return lam, phi, True
        keep = lam <= lambda_max
        return lam[keep], phi[:, keep], False


class PlanePair:
    """A power/ground plane pair with ports (see module docstring).

    outline:      polygon vertices (m) or a ``sipi.circle``, as for ``PowerPlane``
    separation:   dielectric thickness d between the planes (m)
    dielectric:   relative permittivity: a real number >= 1 (lossless) or a model with
                  ``permittivity(frequency)`` returning eps' - j eps'', such as
                  ``sipi.dielectric.WidebandDielectric``
    holes:        cutouts through the pair (polygons or circles), open edges
    ports:        ``PlanePort`` patches or conductors
    rim:          outline condition, "open" (default), "shorted" or "matched" (module
                  docstring); "matched" needs a circular outline
    shorts:       conductors joining the two planes (polygons or circles): holes held at V = 0
    conductivity: plane copper conductivity (S/m); None for lossless planes
    thickness:    copper thickness of each plane (m)
    surface_impedance: "skin" (default) is the thick-copper sqrt(f) law, with ``thickness``
                  used only to report where the skin depth exceeds it; "finite" accounts
                  for ``thickness`` (module docstring)

    Errors: its own checks raise ValueError, for example "outline must be a circle or
    a polygon of >= 3 finite (x, y) vertices", "conductivity must be > 0, or None for
    lossless planes" or "surface_impedance must be "skin" or "finite""; RuntimeError,
    for example "the plane-pair impedance is not finite".
    mesh() passes on the mesher's MeshInputError, with any coincident-edge explanation
    added, and MeshSizeLimitError, with the point-limit explanation added, when the mesh
    would exceed max_points.
    """

    def __init__(self, outline, separation: float, dielectric, *, holes=(), ports=(),
                 conductivity: float | None = COPPER_CONDUCTIVITY, thickness: float = 35e-6,
                 surface_impedance: str = "skin", rim: str = "open", shorts=()):
        self.outline = outline if isinstance(outline, Circle) else np.asarray(outline, dtype=float)
        if not isinstance(self.outline, Circle) and (
                self.outline.ndim != 2 or self.outline.shape[1] != 2 or len(self.outline) < 3
                or not np.all(np.isfinite(self.outline))):
            raise ValueError("outline must be a circle or a polygon of >= 3 finite (x, y) vertices")
        for name, value in (("separation", separation), ("thickness", thickness)):
            if isinstance(value, bool) or not np.isscalar(value) or not (np.isfinite(value) and value > 0):
                raise ValueError(f"{name} must be > 0")
        if conductivity is not None and not (np.isscalar(conductivity) and np.isfinite(conductivity)
                                             and conductivity > 0):
            raise ValueError("conductivity must be > 0, or None for lossless planes")
        self.separation = float(separation)
        self.thickness = float(thickness)
        self.conductivity = None if conductivity is None else float(conductivity)
        if surface_impedance not in ("skin", "finite"):
            raise ValueError('surface_impedance must be "skin" or "finite"')
        self.surface_impedance = surface_impedance
        self._solved = None                 # (mesh, its discretization) of the last solve
        if hasattr(dielectric, "permittivity"):
            self.dielectric = dielectric
        else:
            if isinstance(dielectric, bool) or not np.isscalar(dielectric) or not np.isreal(dielectric) \
                    or not (np.isfinite(dielectric) and dielectric >= 1):
                raise ValueError("dielectric must be a real relative permittivity >= 1 or a model "
                                 "with permittivity(frequency)")
            self.dielectric = float(dielectric)
        self.holes = tuple(holes)
        self.shorts = tuple(shorts)
        self.ports = tuple(ports)
        if rim not in RIMS:
            raise ValueError(f"rim must be one of {', '.join(RIMS)}")
        if rim == "matched" and not isinstance(self.outline, Circle):
            raise ValueError('rim "matched" needs a circular outline')
        self.rim = rim
        if not self.ports or not all(isinstance(p, PlanePort) for p in self.ports):
            raise ValueError("at least one PlanePort is needed")
        if any(p.contact not in CONTACTS for p in self.ports):
            raise ValueError(f"port contact must be one of {', '.join(CONTACTS)}")
        names = [p.name for p in self.ports]
        if any(not isinstance(n, str) or not n.strip() or "\n" in n or "\r" in n for n in names) \
                or len(set(names)) != len(names):
            raise ValueError("port names must be unique nonempty single-line strings")
        self._check_placement()

    # -- geometry ---------------------------------------------------------------------------

    def _check_placement(self):
        def polygon(label, shape):
            v = _vertices(shape)
            if v.ndim != 2 or v.shape[1] != 2 or len(v) < 3 or not np.all(np.isfinite(v)):
                raise ValueError(f"{label} must be a circle or a polygon of >= 3 finite (x, y) vertices")
            poly = shapely.Polygon(v)
            if not poly.is_valid or poly.area <= 0:
                raise ValueError(f"{label} is not a simple polygon")
            return poly

        copper = polygon("outline", self.outline)
        placed = []
        for k, hole in enumerate(self.holes):
            placed.append((f"hole {k}", polygon(f"hole {k}", hole), None))
        for k, short in enumerate(self.shorts):
            placed.append((f"short {k}", polygon(f"short {k}", short), None))
        for port in self.ports:
            placed.append((f"port {port.name!r}", polygon(f"port {port.name!r}", port.shape), port))
        self._edge_ports = []
        for k, (label, poly, port) in enumerate(placed):
            if not copper.contains_properly(poly):
                # A patch port may lie along an open polygon edge (an edge launch); nothing
                # else may.
                on_edge = port is not None and port.contact == "patch" and copper.covers(poly)
                if not on_edge or isinstance(self.outline, Circle) or self.rim != "open":
                    raise ValueError(f"{label} must lie strictly inside the outline" + (
                        " (a patch port may touch an open polygon outline, not a circle or a "
                        "shorted rim)" if on_edge else ""))
                self._edge_ports.append(port.name)
            for other_label, other, _ in placed[:k]:
                if not poly.disjoint(other):
                    raise ValueError(f"{label} touches or overlaps {other_label}")

    def _loops(self):
        loops = [("outline", _vertices(self.outline))]
        loops += [(f"cutout {k}", _vertices(h)) for k, h in enumerate(self.holes)]
        loops += [(f"short {k}", _vertices(h)) for k, h in enumerate(self.shorts)]
        loops += [(f"port {p.name!r}", _vertices(p.shape)) for p in self.ports]
        return loops

    def _extent(self) -> float:
        return float(np.max(np.ptp(_vertices(self.outline), axis=0)))

    def _permittivity(self, f):
        f = np.asarray(f, dtype=float)
        if isinstance(self.dielectric, float):
            return np.full(f.shape, self.dielectric, dtype=complex)
        eps = np.asarray(self.dielectric.permittivity(f), dtype=complex)
        if eps.shape != f.shape or not np.all(np.isfinite(eps)) or np.any(eps.real < 1) \
                or np.any(eps.imag > 0):
            raise ValueError("dielectric.permittivity(frequency) must return one finite scalar "
                             "eps' - j eps'' per frequency with eps' >= 1 and eps'' >= 0")
        return eps

    def mesh(self, *, edge_size: float | None = None, far_size: float | None = None,
             grade: float = 0.15, min_angle: float = 28.0) -> Mesh:
        """Mesh the plane shape, with every port patch as its own region ``port:<name>``.

        Conductor ports and shorts are holes whose edges are named ``conductor:<name>``
        and ``short:<k>``; the outline edges are ``outline``, hole edges ``cutout``.

        edge_size: target edge length on ports and shorts (default: smallest of their
                   sizes / 8)
        far_size:  largest edge length (default: outline extent / 30; ``impedance`` also
                   keeps it below a fraction of the shortest wavelength)
        grade:     growth of the edge length per unit distance from the ports
        """
        extent = self._extent()
        shapes = [p.shape for p in self.ports] + list(self.shorts)
        if far_size is None:
            far_size = extent / 30.0
        if edge_size is None:
            edge_size = min(min(_scale(s) for s in shapes) / 8.0, far_size)
        if not (0 < edge_size <= far_size):
            raise ValueError("need 0 < edge_size <= far_size")

        domain = Domain(size=far_size)
        patches = [p for p in self.ports if p.contact == "patch"]
        for port in patches:
            domain.add_region(f"port:{port.name}", port.shape)
        inner = [p.shape for p in self.ports if p.name not in self._edge_ports]
        outline = self.outline
        if self._edge_ports:
            # Ports on the plane edge are cut out of the outline, so that the rest of the plane
            # is one polygon sharing their inner sides.
            cut = shapely.Polygon(_vertices(self.outline)).difference(shapely.union_all(
                [shapely.Polygon(_vertices(p.shape)) for p in self.ports if p.name in self._edge_ports]))
            if cut.geom_type != "Polygon" or len(cut.interiors):
                raise ValueError("ports on the plane edge must leave the rest of the plane in one piece")
            outline = np.asarray(shapely.geometry.polygon.orient(cut).exterior.coords)[:-1]
        domain.add_region("plane", outline, holes=[*self.holes, *self.shorts, *inner])
        polygons = [shapely.Polygon(_vertices(s)) for s in shapes]

        def size_fn(x, y):
            p = np.column_stack([np.ravel(x), np.ravel(y)])
            inside = np.zeros(len(p), dtype=bool)
            for poly in polygons:
                inside |= shapely.contains_xy(poly, p[:, 0], p[:, 1])
            d = np.min(np.stack([_distance_to_shape(s, p) for s in shapes]), axis=0)
            d[inside] = 0.0
            return np.minimum(edge_size + grade * d, far_size).reshape(np.shape(x))

        candidates = [("outline", self.outline), *(("cutout", h) for h in self.holes),
                      *((f"short:{k}", h) for k, h in enumerate(self.shorts)),
                      *((f"conductor:{p.name}", p.shape) for p in self.ports if p.contact == "conductor")]

        def namer(mid):
            p = np.asarray([mid], dtype=float)
            dist = [float(_distance_to_shape(s, p)[0]) for _, s in candidates]
            return candidates[int(np.argmin(dist))][0]

        def coincidences():
            tol = merge_distance(domain.extent())
            return coincidence_message(
                close_vertices(self._loops(), tol), tol, "the outline's bounding-box diagonal",
                "Make such vertices exactly equal or separate them by more than that distance. "
                "The plane outline, holes, shorts and ports are free polygons, so SIPI does not "
                "move them.")

        def point_limit():
            return (f"SIPI: this plane-pair mesh needs more points than the mesher allows, with "
                    f"edge_size {edge_size:.4g} m, far_size {far_size:.4g} m and grade {grade:g}. "
                    "Raise far_size or edge_size, or lower the highest frequency if far_size came "
                    "from the wavelength rule, and compare the impedance before and after.")

        with explained(coincidences, point_limit):
            generated = generate(domain, namer, min_angle=min_angle, size_fn=size_fn,
                                 candidate_order="stable")
        return from_mesher(generated)

    # -- solving ----------------------------------------------------------------------------

    def _wavenumber_max(self, f) -> float:
        """Largest lossless wavenumber omega sqrt(mu0 eps0 eps') of the sweep (rad/m)."""
        return float(np.max(2.0 * np.pi * f * np.sqrt(self._permittivity(f).real) / C0))

    def _discretize(self, f, mesh, cells_per_wavelength, mesh_options):
        if mesh is None:
            options = dict(mesh_options)
            if options.get("far_size") is None:
                wavelength = 2.0 * np.pi / self._wavenumber_max(f)
                options["far_size"] = min(self._extent() / 30.0, wavelength / cells_per_wavelength)
            mesh = self.mesh(**options)
        elif mesh_options:
            raise ValueError("give either a mesh or mesh options, not both")
        if self._solved is None or self._solved[0] is not mesh:
            self._solved = (mesh, _Discretization(mesh, self))
        return self._solved[1]

    def modes(self, max_frequency: float, *, method: str = "modal", mode_ratio: float = 1.0,
              mesh: Mesh | None = None, cells_per_wavelength: float = 20.0, **mesh_options) -> PlaneModes:
        """Resonances of the pair up to ``max_frequency`` (Hz), with its rim and shorts.

        The resonant frequency of mode n solves f = c k_n / (2 pi sqrt(eps'(f))); conductor
        and dielectric loss are ignored, ports are open-circuited (a conductor port is a
        floating conductor). ``method="cavity"`` gives the closed-form modes of a
        rectangular outline, open or shorted (holes, shorts and ports play no part).
        ``mode_ratio`` only sizes the mode solve, so that a call after ``impedance`` with
        the same value reuses its modes. A matched rim has no modes.
        """
        f = _frequencies([max_frequency])
        if f[0] <= 0:
            raise ValueError("max_frequency must be > 0")
        if not (np.isfinite(mode_ratio) and mode_ratio >= 1):
            raise ValueError("mode_ratio must be >= 1")
        k_max = self._wavenumber_max(f)
        if self.rim == "matched":
            raise ValueError('a matched rim lets waves leave: the pair has no modes')
        if method == "cavity":
            box = _rectangle(self.outline)
            if box is None or self.holes or self.shorts or mesh is not None or mesh_options:
                raise ValueError('method "cavity" needs an axis-aligned rectangular outline given by '
                                 "its four vertices and no holes or shorts, and uses no mesh")
            a, b = box[2] - box[0], box[3] - box[1]
            first = 1 if self.rim == "shorted" else 0
            m = np.arange(first, int(k_max * a / np.pi) + 2)[:, None] * np.pi / a
            n = np.arange(first, int(k_max * b / np.pi) + 2)[None, :] * np.pi / b
            k = np.sort(np.hypot(m, n).ravel())
            k = k[k > 0]
            k = k[k <= k_max]
        elif method == "modal":
            disc = self._discretize(f, mesh, cells_per_wavelength, mesh_options)
            lam, _, _ = disc.modes((mode_ratio * k_max) ** 2)
            k = np.sqrt(lam[lam <= k_max ** 2])   # the solve hands back more than was asked
        else:
            raise ValueError('method must be "modal" or "cavity"')
        if not len(k):
            return PlaneModes(wavenumber=k, frequency=k.copy())
        resonant = k * C0 / (2.0 * np.pi * np.sqrt(self._permittivity(f).real[0]))
        for _ in range(60):
            resonant = k * C0 / (2.0 * np.pi * np.sqrt(self._permittivity(resonant).real))
        return PlaneModes(wavenumber=k, frequency=resonant)

    def impedance(self, frequency, *, method: str = "modal", mode_ratio: float = 3.0,
                  mesh: Mesh | None = None, cells_per_wavelength: float = 20.0,
                  cavity_lobes: float = 8.0, max_frequency: float | None = None,
                  max_modes: int | None = None, **mesh_options) -> PlaneImpedance:
        """Port impedance matrix at ``frequency`` (increasing, > 0, Hz).

        method:     "modal" (default), "direct" or "cavity" (module docstring); a matched
                    rim needs "direct"
        mode_ratio: "modal" keeps every mode whose wavenumber is at most this many times
                    the largest wavenumber of the sweep; the rest enter statically
        mesh:       a mesh from ``mesh()`` to reuse; otherwise ``mesh_options`` go to
                    ``mesh()`` with far_size at most the shortest wavelength /
                    ``cells_per_wavelength``
        cavity_lobes: "cavity" sums modes up to this many zeros of the smallest port's
                    patch factor in each direction
        max_frequency: the frequency the mode set and the default mesh are sized for
                    (default: the last sample). Calls on one mesh with one max_frequency
                    reuse the modes, so more samples inside the band cost little
        max_modes:  refuse a "modal" sweep that needs more modes than this

        ``diagnostics`` of the result:

        - ``passivity``: the smallest eigenvalue of Re(Z) over the sweep divided by the
          largest |Z| entry at that frequency, and ``passive`` (>= -1e-9).
        - ``dielectric_kk``: ``dielectric_kk_mismatch`` over the sweep (None, with the
          reason, when the model cannot be evaluated outside the sweep).
        - ``skin_depth``: the frequency below which the skin depth exceeds ``thickness``
          and the number of samples below it. There the sqrt(f) surface impedance
          understates the plane resistance.
        - ``ports``: per port, its size over the shortest wavelength and its triangle count.
        - ``modes`` ("modal", "cavity") and ``mesh`` ("modal", "direct"): counts and sizes.
        """
        f = _frequencies(frequency)
        if f[0] <= 0:
            raise ValueError("frequency must be > 0: the pair is an open circuit at DC")
        if not (np.isfinite(mode_ratio) and mode_ratio >= 1):
            raise ValueError("mode_ratio must be >= 1")
        if max_frequency is not None and not (np.isfinite(max_frequency) and max_frequency >= f[-1]):
            raise ValueError("max_frequency must be at least the last frequency")
        zs, ys = _sheet_immittance(self, f)
        sized = f if max_frequency is None else np.append(f, float(max_frequency))
        k_max = self._wavenumber_max(sized)
        names = tuple(p.name for p in self.ports)
        diagnostics = {"rim": self.rim, "shorts": len(self.shorts)}
        if self.rim == "matched" and method != "direct":
            raise ValueError('a matched rim depends on frequency: use method "direct"')
        if method == "cavity":
            if mesh is not None or mesh_options:
                raise ValueError('method "cavity" uses no mesh')
            z, diagnostics["modes"] = self._cavity(zs, ys, k_max, mode_ratio, cavity_lobes)
            triangles = dict.fromkeys(names)
        elif method in ("modal", "direct"):
            disc = self._discretize(sized, mesh, cells_per_wavelength, mesh_options)
            triangles = disc.port_triangles
            edges = disc.mesh.nodes[disc.mesh.triangles]
            longest = float(np.max(np.hypot(*(edges - np.roll(edges, 1, axis=1)).transpose(2, 0, 1))))
            diagnostics["mesh"] = {"nodes": disc.mesh.num_nodes, "triangles": disc.mesh.num_triangles,
                                   "longest_edge": longest,
                                   "longest_edge_over_wavelength": longest * k_max / (2.0 * np.pi)}
            if method == "modal":
                z, diagnostics["modes"] = self._modal(disc, zs, ys, k_max, mode_ratio, max_modes)
            else:
                z = self._direct(disc, zs, ys, f)
        else:
            raise ValueError('method must be "modal", "direct" or "cavity"')
        z = (z + z.swapaxes(-1, -2)) / 2.0
        if not np.all(np.isfinite(z)):
            raise RuntimeError("the plane-pair impedance is not finite")
        diagnostics.update(self._diagnose(f, z, k_max, triangles))
        for message in diagnostics["warnings"]:
            warnings.warn(message, PlanePairWarning, stacklevel=2)
        z.setflags(write=False)
        return PlaneImpedance(frequency=f, z=z, port_names=names, method=method,
                              diagnostics=diagnostics)

    def _modal(self, disc, zs, ys, k_max, mode_ratio, max_modes=None):
        lam, phi, complete = disc.modes((mode_ratio * k_max) ** 2, max_modes)
        b = phi.T @ disc.B
        ports = len(self.ports)
        if disc.grounded:
            z = np.zeros((len(zs), ports, ports), dtype=complex)
        else:
            z = np.ones((ports, ports))[None] / disc.area / ys[:, None, None]
        weight = 1.0 / (lam[None, :] / zs[:, None] + ys[:, None])
        z = z + _mode_sum(weight, b)
        if not complete:
            # Left-out modes: 1 / (lambda / Zs + Ys) = Zs / lambda - Zs^2 Ys / lambda^2
            # + Zs^3 Ys^2 / lambda^3 - ..., each sum over them from a static solve.
            s1, s2, s3 = disc.static_tails(phi)
            t = zs * ys
            z = z + (zs[:, None, None] * s1[None] - (zs * t)[:, None, None] * s2[None]
                     + (zs * t * t)[:, None, None] * s3[None])
        info = {"count": int(len(lam)), "mode_ratio": float(mode_ratio), "all_mesh_modes": complete,
                "largest_wavenumber": float(np.sqrt(lam[-1])) if len(lam) else 0.0}
        return z, info

    def _direct(self, disc, zs, ys, f):
        n, ports = disc.size, len(self.ports)
        if disc.grounded or disc.rim_mass is not None:
            # A shorted edge makes K invertible; a matched rim adds kappa times the rim mass,
            # kappa = k H1(kR) / H0(kR) the outgoing wave's -dV/dn / V (module docstring).
            z = np.empty((len(zs), ports, ports), dtype=complex)
            for k, (zsk, ysk) in enumerate(zip(zs, ys)):
                system = disc.K + (zsk * ysk) * disc.M
                if disc.rim_mass is not None:
                    system = system + self._rim_admittance(zsk, ysk) * disc.rim_mass
                v = spla.splu(system.tocsc()).solve(disc.B.astype(complex))
                z[k] = zsk * (disc.B.T @ v)
            return z
        # The uniform mode decouples (K 1 = 0) and is 1 1^T / (Ys A) in closed form. Solving the
        # rest with 1^T M v = 0 as a bordered system keeps the matrix well conditioned at low
        # frequency, where K / Zs + Ys M alone is nearly singular.
        m1 = np.asarray(disc.M @ np.ones(n)).ravel()
        border = sp.csc_matrix(m1[:, None])
        rhs = np.vstack([disc.B - m1[:, None] / disc.area, np.zeros((1, ports))]).astype(complex)
        z = np.empty((len(zs), ports, ports), dtype=complex)
        for k, (zsk, ysk) in enumerate(zip(zs, ys)):
            # Scaled by Zs so that the entries stay of the size of K at every frequency.
            system = sp.bmat([[disc.K + (zsk * ysk) * disc.M, border], [border.T, None]], format="csc")
            v = spla.splu(system).solve(rhs)[:n]
            z[k] = zsk * (disc.B.T @ v) + np.ones((ports, ports)) / (ysk * disc.area)
        return z

    def _rim_admittance(self, zs, ys):
        """kappa = k H1(kR) / H0(kR) of the matched rim (1/m), k = sqrt(-Zs Ys), Im k <= 0."""
        k = np.sqrt(-zs * ys + 0j)
        if k.imag > 0:
            k = -k
        x = k * self.outline.radius
        # The exponentially scaled functions share one factor, which cancels in the ratio.
        return k * scipy.special.hankel2e(1, x) / scipy.special.hankel2e(0, x)

    def _cavity(self, zs, ys, k_max, mode_ratio, lobes):
        box = _rectangle(self.outline)
        patches = [_rectangle(p.shape) for p in self.ports]
        if box is None or self.holes or self.shorts or any(p is None for p in patches) \
                or any(p.contact != "patch" for p in self.ports):
            raise ValueError('method "cavity" needs an axis-aligned rectangular outline given by its '
                             "four vertices, no holes or shorts, and axis-aligned rectangular patch ports")
        shorted = self.rim == "shorted"
        if not (np.isfinite(lobes) and lobes >= 1):
            raise ValueError("cavity_lobes must be >= 1")
        a, b = box[2] - box[0], box[3] - box[1]
        centre = np.array([[(p[0] + p[2]) / 2 - box[0], (p[1] + p[3]) / 2 - box[1]] for p in patches])
        size = np.array([[p[2] - p[0], p[3] - p[1]] for p in patches])
        m_count = int(np.ceil(lobes * 2.0 * a / size[:, 0].min()))
        n_count = int(np.ceil(lobes * 2.0 * b / size[:, 1].min()))
        if (m_count + 1) * (n_count + 1) > 20_000_000:
            raise ValueError(f"the cavity sum would take {(m_count + 1) * (n_count + 1)} modes; "
                             "use larger port patches or a smaller cavity_lobes")

        def factors(count, length, x, w):
            # Patch average of sqrt(eps_m / length) cos(m pi x / length), eps_0 = 1, eps_m = 2
            # (open), or of sqrt(2 / length) sin(m pi x / length), row 0 zero (shorted).
            m = np.arange(count + 1)[:, None]
            wave = np.sin if shorted else np.cos
            value = wave(m * np.pi * x[None, :] / length) * np.sinc(m * w[None, :] / (2.0 * length))
            value *= np.sqrt(2.0 / length)
            value[0] = 0.0 if shorted else np.sqrt(1.0 / length)
            return value

        fx = factors(m_count, a, centre[:, 0], size[:, 0])          # (M+1, P)
        fy = factors(n_count, b, centre[:, 1], size[:, 1])          # (N+1, P)
        lx = (np.arange(m_count + 1) * np.pi / a) ** 2
        ly = (np.arange(n_count + 1) * np.pi / b) ** 2
        lam = lx[:, None] + ly[None, :]
        lam[0, 0] = np.inf                                          # the uniform mode, in closed form
        if shorted:                                                 # no m = 0 or n = 0 modes
            lam[0, :] = np.inf
            lam[:, 0] = np.inf
        ports = len(self.ports)
        # Modes above the switch enter by three terms of
        # 1 / (lambda / Zs + Ys) = Zs / lambda - Zs^2 Ys / lambda^2 + Zs^3 Ys^2 / lambda^3 - ...,
        # whose next term is below (k_max^2 / lambda)^3 <= 1.4e-9 of the first.
        switch = (max(mode_ratio, 30.0) * k_max) ** 2
        low = np.argwhere(lam <= switch)
        high = np.where(lam > switch, 1.0 / lam, 0.0)
        series = _separable_sums(fx, fy, [high, high ** 2, high ** 3])
        t = zs * ys
        z = (zs[:, None, None] * series[0][None] - (zs * t)[:, None, None] * series[1][None]
             + (zs * t * t)[:, None, None] * series[2][None])
        if not shorted:
            z = z + np.ones((ports, ports))[None] / (a * b) / ys[:, None, None]
        b_low = fx[low[:, 0]] * fy[low[:, 1]]                       # (modes, P)
        lam_low = lam[low[:, 0], low[:, 1]]
        weight = 1.0 / (lam_low[None, :] / zs[:, None] + ys[:, None])
        z = z + _mode_sum(weight, b_low)
        # Static sum over the lower quarter of the modes: what halving both counts leaves out.
        full = np.where(np.isfinite(lam), 1.0 / lam, 0.0)
        half = full[:m_count // 2 + 1, :n_count // 2 + 1]
        s_full = _separable_sums(fx, fy, [full])[0]
        s_half = _separable_sums(fx[:m_count // 2 + 1], fy[:n_count // 2 + 1], [half])[0]
        info = {"count": int((m_count + 1) * (n_count + 1) - 1), "m_max": m_count, "n_max": n_count,
                "resonant_count": int(len(lam_low)),
                "static_change_from_half": float(np.max(np.abs(s_full - s_half)) / np.max(np.abs(s_full)))}
        return z, info

    # -- diagnostics ------------------------------------------------------------------------

    def _diagnose(self, f, z, k_max, triangles):
        messages = []
        ratio = np.array([np.linalg.eigvalsh(zk.real)[0] / np.max(np.abs(zk)) for zk in z])
        worst = int(np.argmin(ratio))
        passive = bool(ratio[worst] >= -PASSIVITY_TOLERANCE)
        if not passive:
            messages.append(f"the impedance is not passive: Re(Z) has an eigenvalue of {ratio[worst]:.3g} "
                            f"times the largest |Z| entry at {f[worst]:.6g} Hz")
        result = {"passivity": {"min_eigenvalue_ratio": float(ratio[worst]),
                                "frequency": float(f[worst]), "passive": passive}}

        if isinstance(self.dielectric, float):
            result["dielectric_kk"] = {"mismatch": 0.0, "reason": "real constant permittivity"}
        elif len(f) < 2:
            result["dielectric_kk"] = {"mismatch": None, "reason": "one frequency: no band to compare over"}
        else:
            try:
                mismatch = dielectric_kk_mismatch(self.dielectric, f[0], f[-1])
                result["dielectric_kk"] = {"mismatch": mismatch, "reason": ""}
                if mismatch > KK_MISMATCH_LIMIT:
                    messages.append(
                        f"the dielectric model's eps' departs by {mismatch:.2%} of eps' from the "
                        f"Kramers-Kronig value of its own loss across {f[0]:.6g}-{f[-1]:.6g} Hz, so the "
                        "response is not causal; a constant loss tangent does this, and "
                        "sipi.dielectric.WidebandDielectric does not")
            except (ValueError, FloatingPointError) as error:
                result["dielectric_kk"] = {"mismatch": None,
                                           "reason": f"the model cannot be evaluated beyond the sweep: {error}"}

        if self.conductivity is None:
            result["skin_depth"] = {"thickness_frequency": None, "samples_below": 0, "model": None}
        else:
            crossover = 1.0 / (np.pi * MU0 * self.conductivity * self.thickness ** 2)
            below = int(np.sum(f < crossover))
            result["skin_depth"] = {"thickness_frequency": float(crossover), "samples_below": below,
                                    "model": self.surface_impedance}
            if below and self.surface_impedance == "skin":
                messages.append(
                    f"the skin depth exceeds the {self.thickness:.3g} m copper thickness below "
                    f"{crossover:.4g} Hz ({below} of {len(f)} samples): the sqrt(f) surface impedance "
                    "understates the plane resistance there; surface_impedance=\"finite\" accounts for "
                    "the thickness")

        wavelength = 2.0 * np.pi / k_max
        result["ports"] = {}
        for port in self.ports:
            v = _vertices(port.shape)
            size = float(np.max(np.ptp(v, axis=0)))
            result["ports"][port.name] = {"size": size, "size_over_wavelength": size / wavelength,
                                          "triangles": triangles[port.name], "contact": port.contact}
            if size > PORT_WAVELENGTH_FRACTION * wavelength:
                messages.append(
                    f"port {port.name!r} is {size / wavelength:.3g} of the shortest wavelength across "
                    f"(limit {PORT_WAVELENGTH_FRACTION:g}): its patch-averaged voltage is no longer that "
                    "of a point contact")
        result["warnings"] = messages
        return result
