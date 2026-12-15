# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Reduced-model sweep of the bounded TEM two-port against the per-frequency solve."""
from dataclasses import replace

import numpy as np
import pytest
from galerkin.mesh3d import Mesh3D
from sipi.constants import epsilon_0, mu_0
from sipi.ports3d import TEMSweep3D, solve_tem_ports_3d, sweep_tem_ports_3d
from test_ports3d import EPS, LENGTH, coax

BAND = np.linspace(1e8, 20e9, 41)


def test_sweep_matches_the_per_frequency_solve():
    mesh, ports, _ = coax(2, 24, 4)
    swept = sweep_tem_ports_3d(mesh, ports=ports, frequency=BAND, eps_r=EPS)
    direct = solve_tem_ports_3d(mesh, ports=ports, frequency=BAND, eps_r=EPS)
    assert isinstance(swept, TEMSweep3D)
    assert np.max(abs(swept.network.s-direct.network.s)) <= 1e-6
    assert np.array_equal(swept.network.frequency, direct.network.frequency)
    assert np.array_equal(swept.network.z_ref, direct.network.z_ref)
    assert swept.network.port_names == direct.network.port_names == ('near', 'far')
    assert swept.reciprocity.max() <= 1e-10
    assert swept.converged and swept.relative_residual.max() <= 1e-8
    assert 3 <= len(swept.sample_frequency) <= 30 and swept.basis_size >= 6
    assert (swept.num_tets, swept.num_edges) == (direct.num_tets, direct.num_edges)
    np.testing.assert_allclose(swept.projected_unitarity, direct.projected_unitarity, rtol=0, atol=1e-6)
    for name in ('relative_residual', 'sample_frequency', 'reciprocity', 'projected_unitarity'):
        assert not getattr(swept, name).flags.writeable


def test_sweep_transmission_against_the_tem_delay_tracks_the_direct_solve():
    mesh, ports, _ = coax(2, 24, 4)
    swept = sweep_tem_ports_3d(mesh, ports=ports, frequency=BAND, eps_r=EPS).network.s
    direct = solve_tem_ports_3d(mesh, ports=ports, frequency=BAND, eps_r=EPS).network.s
    exact = np.exp(-2j*np.pi*BAND*np.sqrt(mu_0*epsilon_0*EPS)*LENGTH)
    assert abs(np.max(abs(swept[:, 1, 0]-exact))-np.max(abs(direct[:, 1, 0]-exact))) <= 1e-6


def test_rotated_scaled_and_reordered_input_gives_the_same_sweep():
    mesh, ports, _ = coax(2, 16, 3)
    q, _ = np.linalg.qr(np.array([[1., 2., 3.], [2., -3., 1.], [4., 1., -2.]]))
    moved = Mesh3D(7*mesh.nodes@q+[.02, -.01, .03], mesh.tets[:, [1, 0, 2, 3]])
    reordered = [replace(p, faces=p.faces[::-1, ::-1], signal=p.signal[::-1], ground=p.ground[::-1])
                 for p in ports[::-1]]
    band = np.linspace(1e8, 20e9, 21)
    plain = sweep_tem_ports_3d(mesh, ports=ports, frequency=band, eps_r=EPS).network.s
    other = sweep_tem_ports_3d(moved, ports=reordered, frequency=band/7, eps_r=EPS).network.s
    assert np.max(abs(other[:, ::-1, ::-1]-plain)) <= 1e-6


@pytest.mark.parametrize('frequency', [[1e9, 2e9], [1e9, 2e9, 2e9], [0., 1e9, 2e9], [3e9, 2e9, 1e9]])
def test_bad_sweep_frequencies_rejected(frequency):
    mesh, ports, _ = coax()
    with pytest.raises(ValueError):
        sweep_tem_ports_3d(mesh, ports=ports, frequency=frequency, eps_r=EPS)


@pytest.mark.parametrize('kw', [dict(iteration_limit=2), dict(relative_tolerance=0.), dict(eps_r=-1.)])
def test_bad_sweep_options_rejected(kw):
    mesh, ports, _ = coax()
    with pytest.raises(ValueError):
        sweep_tem_ports_3d(mesh, ports=ports, frequency=[1e9, 2e9, 3e9], **{'eps_r': EPS, **kw})


def test_iteration_limit_reports_an_unconverged_sweep():
    mesh, ports, _ = coax(2, 24, 4)
    swept = sweep_tem_ports_3d(mesh, ports=ports, frequency=BAND, eps_r=EPS, iteration_limit=3)
    assert not swept.converged and len(swept.sample_frequency) == 3
    assert swept.relative_residual.max() > 1e-8
