# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0

"""Quasi-static (quasi-TEM) per-unit-length parameters of a multiconductor line.

A transmission line whose conductors run along z and whose cross-section is
small against the wavelength carries a quasi-TEM wave. Its per-unit-length
capacitance and inductance follow from two 2D electrostatic problems on the
cross-section (Paul, *Analysis of Multiconductor Transmission Lines*, ch. 5):

    div(eps grad V) = 0   outside the conductors,   V = V_k on conductor k

- C  (F/m): Maxwell capacitance matrix with the real dielectrics.
- C0 (F/m): the same matrix with every dielectric replaced by vacuum.
- L  (H/m): L = mu0 eps0 C0^{-1}, exact for TEM lines in homogeneous
            non-magnetic media and the standard quasi-TEM approximation
            otherwise.
- G  (S/m): a lossy dielectric eps0 eps_r (1 - j tan d) makes the solved
            capacitance complex, C_c = C - j C_loss, and G = omega C_loss.
            With a frequency-independent tan d, C_loss is one number per
            entry and G grows linearly with frequency.

Conductor loss R is not computed here: it needs the current distribution on
the conductor surfaces and the skin depth, a separate formulation.

The capacitance entries come from the discrete energy, C_ij = eps0 V_i^T K V_j,
where V_j is the solved potential with conductor j at 1 V and every other
conductor (and the ground) at 0 V. Evaluate its equivalent element-gradient
integral with compensated sums to avoid cancellation in the global K V
product. The reciprocal bilinear form uses no complex conjugation. The matrix
is symmetric by construction and equals the conductor charge in exact arithmetic.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
from .constants import SPEED_OF_LIGHT, epsilon_0, mu_0

from galerkin import Mesh, element_gradient
from galerkin.kernels import assemble_stiffness, solve_dirichlet

__all__ = ["LineParameters", "capacitance_matrix", "line_parameters"]


def _node_set(name, nodes, num_nodes):
    idx = np.unique(np.asarray(nodes, dtype=int).ravel())
    if idx.size == 0:
        raise ValueError(f"conductor {name!r} has no mesh nodes")
    if idx.min() < 0 or idx.max() >= num_nodes:
        raise ValueError(f"conductor {name!r} refers to nodes outside the mesh")
    return idx


def _has_boolean(value):
    if isinstance(value, np.ndarray) and value.dtype.kind != 'O':
        return value.dtype.kind == 'b'
    return any(isinstance(x, (bool, np.bool_)) for x in np.asarray(value, dtype=object).flat)


def _permittivity(eps_r, triangles):
    """Scalar isotropic or reciprocal passive transverse tensor coefficients."""
    eps = np.asarray(eps_r)
    if eps.ndim in (0, 1):
        if eps.ndim == 1 and eps.shape != (triangles,):
            raise ValueError('eps_r must have one value per triangle')
        if not np.all(np.isfinite(eps)) or np.any(np.real(eps) <= 0):
            raise ValueError('eps_r must be finite with a positive real part')
        if np.any(np.imag(eps) > 0):
            raise ValueError("a passive dielectric has Im(eps_r) <= 0 (eps' (1 - j tan d))")
        return eps
    if eps.shape == (2, 2):
        eps = np.broadcast_to(eps, (triangles, 2, 2))
    if eps.shape != (triangles, 2, 2) or eps.dtype.kind not in 'iufc' or _has_boolean(eps_r):
        raise ValueError('tensor eps_r needs finite numeric shape (2,2) or (triangles,2,2)')
    if not np.all(np.isfinite(eps)):
        raise ValueError('tensor eps_r must be finite')
    scale = np.maximum(np.max(abs(eps.real), axis=(1, 2)),
                       np.max(abs(eps.imag), axis=(1, 2)))
    normalized = eps/np.where(scale > 0, scale, 1)[:, None, None]
    if np.any(np.max(abs(normalized-normalized.swapaxes(-1, -2)), axis=(1, 2)) > 1e-12):
        raise ValueError('relative permittivity tensors must be symmetric (reciprocal)')
    # Average only accepted roundoff, without overflowing the sum of large entries.
    eps = .5*eps+.5*eps.swapaxes(-1, -2)
    real_eigenvalues = np.linalg.eigvalsh(eps.real)
    loss_eigenvalues = np.linalg.eigvalsh(-eps.imag)
    if not np.all(np.isfinite(real_eigenvalues)) or np.any(real_eigenvalues <= 0):
        raise ValueError('real permittivity tensor must be positive definite')
    loss_scale = np.max(abs(eps.imag), axis=(1, 2))
    if (not np.all(np.isfinite(loss_eigenvalues))
            or np.any(loss_eigenvalues < -1e-12*loss_scale[:, None])):
        raise ValueError('passive permittivity requires -Im(tensor) positive semidefinite')
    return eps


def _capacitance_energy(mesh, eps_r, potentials):
    """Equivalent P1 bilinear energy for already validated material and fields."""
    areas = mesh.areas()
    gradients = [element_gradient(mesh, potentials[:, i])
                 for i in range(potentials.shape[1])]
    count = len(gradients)
    result = np.empty((count, count), dtype=np.result_type(potentials.dtype, eps_r))
    for i, a in enumerate(gradients):
        for j in range(i, count):
            b = gradients[j]
            if np.ndim(eps_r) < 2:
                values = areas * eps_r * (a[:, 0]*b[:, 0] + a[:, 1]*b[:, 1])
            else:
                values = areas * (
                    a[:, 0]*(eps_r[:, 0, 0]*b[:, 0] + eps_r[:, 0, 1]*b[:, 1])
                    + a[:, 1]*(eps_r[:, 1, 0]*b[:, 0] + eps_r[:, 1, 1]*b[:, 1]))
            value = math.fsum(values.real)
            if np.iscomplexobj(values):
                value = complex(value, math.fsum(values.imag))
            result[i, j] = result[j, i] = epsilon_0 * value
    return result


def capacitance_matrix(mesh: Mesh, eps_r, signals: dict, ground) -> np.ndarray:
    """Maxwell capacitance matrix (F/m) of the signal conductors.

    mesh:    galerkin ``Mesh`` of the dielectric around the conductors, in metres
    eps_r:   relative permittivity, scalar/(T,) or transverse tensor (2,2)/(T,2,2).
             Complex coefficients give C - j C_loss. Tensors must be reciprocal,
             with positive-definite real part and positive-semidefinite -imaginary
             part; relative symmetry/passivity roundoff tolerance is 1e-12.
             Tensor axes are global mesh x/y; no longitudinal coupling is modeled.
    signals: {name: node indices} for each signal conductor, in matrix order
    ground:  node indices held at 0 V (reference conductors). Mesh boundary
             nodes in neither set are insulated (zero normal D).

    Returns: the (signals, signals) Maxwell capacitance matrix in F/m, in signal order.

    Errors: its own checks raise ValueError, for example "at least one signal
    conductor is needed" or "conductor … shares mesh nodes with another conductor or
    the ground; conductors must not touch".
    """
    if not signals:
        raise ValueError("at least one signal conductor is needed")
    n = mesh.num_nodes
    ground_idx = _node_set("ground", ground, n)
    sets = [_node_set(name, nodes, n) for name, nodes in signals.items()]
    seen = ground_idx
    for name, idx in zip(signals, sets):
        if np.intersect1d(seen, idx).size:
            raise ValueError(f"conductor {name!r} shares mesh nodes with another conductor "
                             "or the ground; conductors must not touch")
        seen = np.union1d(seen, idx)

    eps_r = _permittivity(eps_r, mesh.num_triangles)

    K = assemble_stiffness(mesh, eps_r)
    zero = np.zeros(n, dtype=K.dtype)
    potentials = []
    for j in range(len(sets)):
        bc = {tuple(ground_idx): 0.0}
        for k, idx in enumerate(sets):
            bc[tuple(idx)] = 1.0 if k == j else 0.0
        potentials.append(solve_dirichlet(K, zero, bc))
    V = np.stack(potentials, axis=1)
    return _capacitance_energy(mesh, eps_r, V)


@dataclass(frozen=True)
class LineParameters:
    """Per-unit-length parameters of an N-conductor quasi-TEM line.

    names:   signal conductor names, the row/column order of every matrix
    C:       capacitance matrix with the dielectrics (F/m)
    C0:      capacitance matrix in vacuum (F/m)
    L:       inductance matrix (H/m)
    C_loss:  loss part of the complex capacitance (F/m); G = 2 pi f C_loss

    Errors: its own checks raise ValueError, for example "this quantity is defined for
    a single signal conductor; use modes() or even_odd() for coupled lines", "lossless
    characteristic matrix has a non-negligible imaginary part" or "z_diff_forward
    requires exactly two signal conductors".

    Example: docs/packages/sipi/tensor_electrostatics.md runs line_parameters, which
    returns it.
    """

    names: tuple[str, ...]
    C: np.ndarray
    C0: np.ndarray
    L: np.ndarray
    C_loss: np.ndarray

    def G(self, frequency: float) -> np.ndarray:
        """Conductance matrix (S/m) at ``frequency`` (Hz), constant tan d."""
        return 2.0 * np.pi * float(frequency) * self.C_loss

    def _single(self):
        if len(self.names) != 1:
            raise ValueError("this quantity is defined for a single signal conductor; "
                             "use modes() or even_odd() for coupled lines")
        return self.C[0, 0], self.C0[0, 0], self.L[0, 0]

    @property
    def z0(self) -> float:
        """Characteristic impedance (ohm) of a single lossless line."""
        C, _, L = self._single()
        return float(np.sqrt(L / C))

    def characteristic_impedance_matrix(self) -> np.ndarray:
        """Real lossless forward Zc from L and Re(C), including asymmetric lines.

        Zc C Zc = L, with the positive-definite physical branch. Reuse the
        checked RLGC matrix solver at arbitrary reference 1 Hz; frequency
        cancels for R=G=0. C_loss and conductor resistance are not included.
        Return a read-only snapshot; no field solve or mode tracking.
        """
        from .characteristic import rlgc_characteristic
        result = rlgc_characteristic([1.], R=np.zeros_like(self.L), L=self.L,
            G=np.zeros_like(self.C), C=self.C, names=self.names).z_characteristic[0]
        if np.max(abs(result.imag)) > 1e-10*np.max(abs(result.real)):
            raise ValueError('lossless characteristic matrix has a non-negligible imaginary part')
        out = np.array(result.real, copy=True)
        out.setflags(write=False)
        return out

    @property
    def z_diff_forward(self) -> float:
        """Vdiff/Idiff for a lossless forward pair launch with Icommon=0, ohms.

        I=[Idiff,-Idiff], Vdiff=V1-V2. This retains asymmetric coupling and
        does not assert independent differential/common eigenmodes. C_loss
        and conductor resistance are excluded, as for the real z0 diagnostic.
        """
        if len(self.names) != 2:
            raise ValueError('z_diff_forward requires exactly two signal conductors')
        d = np.array([1., -1.])
        with np.errstate(over='ignore', invalid='ignore'):
            value = float(d@self.characteristic_impedance_matrix()@d)
        if not np.isfinite(value) or value <= 0:
            raise ValueError('forward differential impedance is not positive and representable')
        return value

    @property
    def eps_eff(self) -> float:
        """Effective relative permittivity C / C0 of a single line."""
        C, C0, _ = self._single()
        return float(C / C0)

    @property
    def phase_velocity(self) -> float:
        """Phase velocity (m/s) of a single lossless line."""
        return SPEED_OF_LIGHT / np.sqrt(self.eps_eff)

    @property
    def delay(self) -> float:
        """Propagation delay per unit length (s/m) of a single lossless line."""
        return 1.0 / self.phase_velocity

    def loss_tangent(self) -> float:
        """Effective loss tangent C_loss / C of a single line."""
        C, _, _ = self._single()
        return float(self.C_loss[0, 0] / C)

    def modes(self):
        """Lossless quasi-TEM modes: (eps_eff per mode, voltage eigenvectors).

        Voltage modes solve (L C) v = v / u^2 with phase velocity u; the modal
        effective permittivity is (c / u)^2. Modes are sorted from slowest.
        """
        w, vecs = np.linalg.eig(self.L @ self.C)
        eps = np.real(w) * SPEED_OF_LIGHT ** 2
        order = np.argsort(eps)[::-1]
        return eps[order], np.real(vecs[:, order])

    def even_odd(self, rtol: float = 1e-2) -> dict:
        """Even/odd-mode parameters of a symmetric coupled pair.

        Requires two signal conductors with equal self terms to ``rtol``. A
        mesh is not mirror-symmetric, so the two self terms of a symmetric
        geometry differ by the discretization error; their mean is used.
        Returns impedances in ohm: z_even, z_odd, z_diff = 2 z_odd and
        z_common = z_even / 2, and eps_eff_even, eps_eff_odd.
        """
        if len(self.names) != 2:
            raise ValueError("even/odd modes need exactly two signal conductors")
        for M, label in ((self.C, "C"), (self.C0, "C0")):
            if not np.isclose(M[0, 0], M[1, 1], rtol=rtol, atol=0.0):
                raise ValueError(f"the pair is not symmetric: {label}[0,0] != {label}[1,1]")
        out = {}
        for mode, sign in (("even", 1.0), ("odd", -1.0)):
            # Sum the projection together: rounding the diagonal mean first
            # can lose a term that matters when the mutual term cancels it.
            Cm = math.fsum((0.5 * self.C[0, 0], 0.5 * self.C[1, 1], sign * self.C[0, 1]))
            C0m = math.fsum((0.5 * self.C0[0, 0], 0.5 * self.C0[1, 1], sign * self.C0[0, 1]))
            Lm = math.fsum((0.5 * self.L[0, 0], 0.5 * self.L[1, 1], sign * self.L[0, 1]))
            out[f"z_{mode}"] = float(np.sqrt(Lm / Cm))
            out[f"eps_eff_{mode}"] = float(Cm / C0m)
        out["z_diff"] = 2.0 * out["z_odd"]
        out["z_common"] = 0.5 * out["z_even"]
        return out


def line_parameters(mesh: Mesh, eps_r, signals: dict, ground,
                    tan_delta=0.0) -> LineParameters:
    """Solve C, C0, L and C_loss on one mesh.

    eps_r is real scalar/(T,) or a real positive-definite transverse tensor
    (2,2)/(T,2,2). tan_delta is scalar or (T,): one local loss tangent multiplies
    the entire local tensor, not separate axis loss tangents. For a general
    complex tensor use capacitance_matrix explicitly. The vacuum problem uses
    eps_r = 1; the usual nonmagnetic quasi-TEM inductance approximation is retained.
    signals maps each signal conductor name to its mesh node indices, in matrix
    order; ground lists the node indices held at 0 V, as in capacitance_matrix.

    Units: eps_r and tan_delta are dimensionless. The returned C, C0 and C_loss are in
    F/m and L in H/m; a 2D capacitance per length does not depend on the length unit of
    the mesh.

    Returns: a LineParameters.

    Errors: a complex tensor eps_r, a tensor tan_delta that is not a real scalar or
    one value per triangle, or a negative or nonfinite tan_delta raises ValueError.
    """
    raw = np.asarray(eps_r)
    tensor = raw.ndim >= 2
    if tensor:
        if np.iscomplexobj(raw):
            raise ValueError('line_parameters requires real tensor eps_r; use capacitance_matrix for complex tensors')
        eps_r = _permittivity(eps_r, mesh.num_triangles)
        tangent = np.asarray(tan_delta)
        if (tangent.dtype.kind not in 'iuf' or _has_boolean(tan_delta) or tangent.ndim not in (0, 1)
                or (tangent.ndim == 1 and tangent.shape != (mesh.num_triangles,))):
            raise ValueError('tensor tan_delta must be a real scalar or one value per triangle')
    else:
        eps_r = np.asarray(eps_r, dtype=float)
    tan_delta = np.asarray(tan_delta, dtype=float)
    if np.any(tan_delta < 0) or not np.all(np.isfinite(tan_delta)):
        raise ValueError("tan_delta must be finite and >= 0")
    lossy = np.any(tan_delta > 0)
    factor = 1.0 - 1j * tan_delta
    if tensor:
        factor = np.asarray(factor)[..., None, None]
    eps = eps_r * factor if lossy else eps_r
    Cc = capacitance_matrix(mesh, eps, signals, ground)
    C0 = capacitance_matrix(mesh, 1.0, signals, ground)
    L = mu_0 * epsilon_0 * np.linalg.inv(C0)
    return LineParameters(names=tuple(signals), C=np.real(Cc), C0=C0, L=L,
                          C_loss=-np.imag(Cc) if lossy else np.zeros_like(C0))
