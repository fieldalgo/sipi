# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Differential signal-via pair: sipi.differential-via/1, exp(+j omega t), SI.

Two identical barrels at x = -pitch/2 ('p') and +pitch/2 ('n') share one
ground-via ring centred between them, with ground vias at angles
90 deg + 360 deg k/count from the pair axis (mirror-symmetric about x = 0).
A 2D finite-element solve of that cross-section gives the vacuum Maxwell
C' (2x2) and L' = mu0 eps0 inv(C'). Each barrel section is a coupled
two-conductor TEM line with

    C_section = eps_r h C'_vac + excess I,

where excess is the pad/antipad/end capacitance of one barrel from the
axisymmetric single-via solve with its coaxial wall at the self equivalent
radius (2 pi eps0 / ln(r_self/a) = C'_11, the other barrel grounded), so that
the diagonal equals that solve's section capacitance. Sections between the
ports are cascaded and the barrel beyond each port is an open coupled stub.
The four ports are entry_p, entry_n, exit_p, exit_n; LineNetwork.mixed_mode()
gives Sdd, Scc, Sdc. Both barrels share every pad, antipad and the backdrill,
so the model is mirror-symmetric and has no mode conversion by construction.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
from scipy.constants import epsilon_0, mu_0

from .connection import cascade_networks, connect_networks, ideal_junction
from .network import LineNetwork, _frequencies, _scalar, rlgc_network
from .via import (PORT_REFERENCE, EquivalentRadius, Via, ViaDocument, _SPEED, _WAVELENGTH_FRACTION, _check_band, _positive, _refinement)

__all__ = ['DifferentialVia', 'PairCapacitance', 'PairSection', 'DifferentialViaResult',
           'DifferentialViaDocument', 'pair_capacitance_2d']

_SCHEMA = 'sipi.differential-via/1'
_PORTS = ('entry_p', 'entry_n', 'exit_p', 'exit_n')


@dataclass(frozen=True)
class PairCapacitance:
    """Vacuum 2D Maxwell C' [F/m] (symmetrized) and the solve's raw p/n asymmetry.

    Fields: matrix is the symmetrized 2x2 C' [F/m] and mesh_nodes counts the 2D mesh
    nodes.

    Example: docs/packages/sipi/via_pair.md runs pair_capacitance_2d, which returns
    it.
    """
    matrix: np.ndarray
    asymmetry: float
    mesh_nodes: int

    @property
    def coupling(self):
        """C'_12 / C'_11 (negative for a Maxwell matrix)."""
        return float(self.matrix[0, 1]/self.matrix[0, 0])


@dataclass(frozen=True)
class PairSection:
    """One coupled section: C [F] (2x2), per-length L' [H/m] (2x2), modal impedances [ohm].

    Fields: top and bottom are heights [m] above the bottom metal; role is 'through'
    or 'stub'; capacitance and inductance_per_length are the 2x2 matrices;
    loss_tangent is the field-energy-weighted tan_delta, excess_capacitance [F] the
    single-barrel excess on each diagonal entry, and odd_impedance and even_impedance
    [ohm] the modal impedances.

    Example: docs/packages/sipi/via_pair.md runs DifferentialVia.analyze; the sections
    of its result are these.
    """
    top: float
    bottom: float
    role: str
    capacitance: np.ndarray
    inductance_per_length: np.ndarray
    loss_tangent: float
    excess_capacitance: float
    odd_impedance: float
    even_impedance: float

    @property
    def length(self):
        return self.top-self.bottom


@dataclass(frozen=True)
class DifferentialViaResult:
    """Four-port network (entry_p, entry_n, exit_p, exit_n) and recorded model quantities.

    Units: single_capacitance (from nodal charge) and single_energy_capacitance (from
    the field energy) of one barrel and end_capacitance (top, bottom) in F; f_max in
    Hz, with f_max_basis listing each rule; mesh_nodes and refinement are counts.

    Fields: sections holds one PairSection per barrel section; pair_capacitance is the
    PairCapacitance and self_radius the EquivalentRadius (method 'pair2d') derived
    from it; warnings lists the model warnings as text.

    Example: docs/packages/sipi/via_pair.md runs DifferentialVia.analyze, which
    returns it.
    """
    network: LineNetwork
    sections: tuple
    pair_capacitance: PairCapacitance
    self_radius: EquivalentRadius
    single_capacitance: float
    single_energy_capacitance: float
    f_max: float
    f_max_basis: tuple
    mesh_nodes: int
    refinement: int
    end_capacitance: tuple = (0., 0.)
    warnings: tuple = ()

    def mixed_mode(self):
        """LineNetwork with ports d_near, d_far, c_near, c_far (Zd = 2 Z0, Zc = Z0/2)."""
        return self.network.mixed_mode()

    def record(self):
        """JSON-ready model record (no S-parameters; use network.touchstone())."""
        c = self.pair_capacitance
        return dict(schema='sipi.differential-via-result/1', port_reference=PORT_REFERENCE,
                    warnings=list(self.warnings),
                    end_capacitance_f=dict(top=self.end_capacitance[0], bottom=self.end_capacitance[1]),
                    pair_capacitance_vacuum_f_per_m=c.matrix.tolist(), pair_asymmetry=c.asymmetry,
                    self_radius_m=self.self_radius.radius,
                    single_capacitance_f=self.single_capacitance,
                    single_energy_capacitance_f=self.single_energy_capacitance,
                    f_max_hz=self.f_max, f_max_basis=[dict(x) for x in self.f_max_basis],
                    sections=[dict(top_m=s.top, bottom_m=s.bottom, role=s.role,
                                   capacitance_f=s.capacitance.tolist(),
                                   inductance_h_per_m=s.inductance_per_length.tolist(),
                                   loss_tangent=s.loss_tangent, excess_capacitance_f=s.excess_capacitance,
                                   odd_impedance_ohm=s.odd_impedance, even_impedance_ohm=s.even_impedance)
                              for s in self.sections],
                    mesh_nodes=self.mesh_nodes, refinement=self.refinement)


def _ground_centres(ring):
    angles = np.pi/2+2*np.pi*np.arange(ring.count)/ring.count
    return ring.ring_radius*np.column_stack([np.cos(angles), np.sin(angles)])


def pair_capacitance_2d(drill_diameter, pitch, ring, *, refinement=0):
    """Vacuum Maxwell C' [F/m] of two barrels at x = -/+pitch/2 in a ground-via ring.

    Same discretization rules as the single-via ring solve: polygons of
    64*2**refinement sides, size growing 0.1/2**refinement with distance from
    the nearest circle, insulated far circle at 40 times (ring radius + b).

    drill_diameter and pitch are in m; ring is the GroundViaRing; refinement is the
    integer mesh level, 0 to 3.

    Returns: a PairCapacitance. A rejected input raises ValueError.
    """
    from meshine import Circle, Domain, generate
    from galerkin import from_mesher
    from .quasistatic import capacitance_matrix
    refinement = _refinement(refinement)
    a, b = drill_diameter/2, ring.drill_diameter/2
    scale = ring.ring_radius+b
    polygon = 64*2**refinement
    signals = np.array([[-pitch/2, 0.], [pitch/2, 0.]])
    centres = np.vstack([signals, _ground_centres(ring)])/scale
    radii = np.array([a, a]+[b]*ring.count)/scale
    domain = Domain(size=1.)
    domain.add_region('vacuum', Circle((0., 0.), 40., 128),
                      holes=[Circle(tuple(c), r, polygon) for c, r in zip(centres, radii)])
    slope = .1/2**refinement
    names = ['p', 'n']+['ground']*ring.count

    def size(x, y):
        gap = np.hypot(x[:, None]-centres[:, 0], y[:, None]-centres[:, 1])-radii
        nearest = np.argmin(gap, axis=1)
        return 2*np.pi*radii[nearest]/polygon+slope*np.maximum(gap[np.arange(len(x)), nearest], 0)

    def boundary(point):
        if math.hypot(*point) > 2:
            return 'far'
        gap = np.hypot(point[0]-centres[:, 0], point[1]-centres[:, 1])-radii
        return names[int(np.argmin(gap))]

    mesh = from_mesher(generate(domain, boundary, size_fn=size, candidate_order='stable'))
    mesh.nodes *= scale
    raw = np.asarray(capacitance_matrix(mesh, 1., {'p': mesh.boundary['p'], 'n': mesh.boundary['n']},
                                        mesh.boundary['ground']), dtype=float)
    if not np.all(np.isfinite(raw)) or np.any(np.linalg.eigvalsh((raw+raw.T)/2) <= 0):
        raise ValueError('pair capacitance must be finite and positive definite')
    asymmetry = float(abs(raw[0, 0]-raw[1, 1])/raw[0, 0])
    # The geometry is mirror-symmetric about x = 0; average out mesh asymmetry.
    self_term, mutual = (raw[0, 0]+raw[1, 1])/2, (raw[0, 1]+raw[1, 0])/2
    matrix = np.array([[self_term, mutual], [mutual, self_term]])
    return PairCapacitance(matrix, asymmetry, mesh.num_nodes)


@dataclass(frozen=True, kw_only=True)
class DifferentialVia(Via):
    """Two identical signal vias, pitch [m] centre to centre, in one ground ring.

    All Via inputs apply to both barrels (pads, antipads, backdrill, entry,
    exit). ring_radius is measured from the pair centre. Circular antipads
    must not overlap: pitch must exceed every pad, antipad and backdrill
    diameter.

    Fields: metals, dielectrics, drill_diameter, ground_vias and the other Via fields
    describe both barrels as in Via.

    Errors: its own checks raise ValueError, for example "pitch must exceed every pad,
    antipad and backdrill diameter (circular antipads of the two barrels must not
    overlap)" or "ground vias must lie outside every pad, antipad and backdrill hole
    of both barrels".
    """
    pitch: float

    def __post_init__(self):
        object.__setattr__(self, 'pitch', _positive(self.pitch, 'pitch'))
        super().__post_init__()

    def _check_ring_clearance(self, largest):
        if self.pitch <= 2*largest:
            raise ValueError('pitch must exceed every pad, antipad and backdrill diameter '
                             '(circular antipads of the two barrels must not overlap)')
        b = self.ground_vias.drill_diameter/2
        for centre in _ground_centres(self.ground_vias):
            for x in (-self.pitch/2, self.pitch/2):
                if math.hypot(centre[0]-x, centre[1])-b <= largest:
                    raise ValueError('ground vias must lie outside every pad, antipad and backdrill hole '
                                     'of both barrels')

    def frequency_limit(self):
        f_max, basis = super().frequency_limit()
        eps = max(d.eps_r for d in self.dielectrics)
        size = self.pitch+self.drill_diameter
        rule = dict(criterion='pair_pitch', limit_hz=_SPEED/math.sqrt(eps)/(_WAVELENGTH_FRACTION*size),
                    size_m=size, rule='pair span pitch + drill <= wavelength/10 in the highest-permittivity '
                                      'dielectric; the coupled section is quasi-static across the pair')
        basis = (*basis, rule)
        return min(x['limit_hz'] for x in basis), basis

    def pair_capacitance(self, *, refinement=0):
        return pair_capacitance_2d(self.drill_diameter, self.pitch, self.ground_vias, refinement=refinement)

    def self_radius(self, pair):
        """Coaxial wall radius whose C' equals the pair's C'_11 (other barrel grounded)."""
        a = self.drill_diameter/2
        return EquivalentRadius(a*math.exp(2*np.pi*epsilon_0/pair.matrix[0, 0]), 'pair2d', pair.mesh_nodes)

    def equivalent_radius(self, *, refinement=0):
        return self.self_radius(self.pair_capacitance(refinement=refinement))

    def analyze(self, frequency, *, z_ref=50., refinement=0):
        """Return a DifferentialViaResult with ports entry_p, entry_n, exit_p, exit_n."""
        f = _frequencies(frequency)
        z_ref = _scalar('z_ref', z_ref)
        refinement = _refinement(refinement)
        f_max, basis = _check_band(self, f)
        pair = self.pair_capacitance(refinement=refinement)
        radius = self.self_radius(pair)
        single = self.capacitance(radius.radius, refinement=refinement)
        inductance = mu_0*epsilon_0*np.linalg.inv(pair.matrix)
        bounds = self.section_boundaries()
        heights = self.heights()
        ports = sorted((self.entry, self.exit), key=lambda name: -heights[name])
        upper, lower = (bounds.index(heights[p]) for p in ports)
        sections = []
        for k, (eps, loss, excess) in enumerate(zip(self.section_permittivity(), single.loss_tangents,
                                                    single.excess)):
            length = bounds[k]-bounds[k+1]
            c = eps*length*pair.matrix+excess*np.eye(2)
            per = c/length
            odd = math.sqrt((inductance[0, 0]-inductance[0, 1])/(per[0, 0]-per[0, 1]))
            even = math.sqrt((inductance[0, 0]+inductance[0, 1])/(per[0, 0]+per[0, 1]))
            sections.append(PairSection(bounds[k], bounds[k+1], 'through' if upper <= k < lower else 'stub',
                                        c, inductance, loss, excess, odd, even))
        network = _assemble(f, sections, upper, lower, z_ref)
        if ports[0] != self.entry:
            network = LineNetwork(f, network.s[:, [2, 3, 0, 1]][:, :, [2, 3, 0, 1]], network.z_ref, _PORTS)
        return DifferentialViaResult(network, tuple(sections), pair, radius, single.capacitance,
                                     single.energy_capacitance, f_max, tuple(basis),
                                     single.mesh_nodes+pair.mesh_nodes, refinement, single.end_capacitance,
                                     self.model_warnings())


def _line(f, section, z_ref, k):
    c = section.capacitance/section.length
    g = 2*np.pi*f[:, None, None]*c*section.loss_tangent
    return rlgc_network(f, R=np.zeros((2, 2)), L=section.inductance_per_length, G=g, C=c,
                        length=section.length, z_ref=z_ref, names=(f's{k}p', f's{k}n'))


def _chain(f, sections, indices, z_ref):
    lines = [_line(f, sections[k], z_ref, k) for k in indices]
    out = lines[0]
    for line in lines[1:]:
        out = cascade_networks(out, line)
    return out


def _open_stub(f, sections, indices, z_ref, port_at_start):
    """Two-port coupled stub seen from its port end; the far end is open on both barrels."""
    chain = _chain(f, sections, indices, z_ref)
    names = chain.port_names
    port, open_end = (names[:2], names[2:]) if port_at_start else (names[2:], names[:2])
    opened = LineNetwork(f, np.broadcast_to(np.eye(2), (len(f), 2, 2)), z_ref, ('open_p', 'open_n'))
    return connect_networks(chain, opened, [(open_end[0], 'open_p'), (open_end[1], 'open_n')],
                            port_names=port)


def _attach(f, network, ports, stub, z_ref):
    """Join stub in parallel at network's two ports; joined ports come first."""
    s = np.zeros((len(f), 6, 6), dtype=complex)
    for i, name in enumerate(('p', 'n')):
        junction = ideal_junction(f, port_names=('a', 'b', 'c'), z_ref=z_ref).s
        index = [i, 2+i, 4+i]
        s[:, np.ix_(index, index)[0], np.ix_(index, index)[1]] = junction
    tee = LineNetwork(f, s, z_ref, ('ext_p', 'ext_n', 'stub_p', 'stub_n', 'line_p', 'line_n'))
    joined = connect_networks(tee, stub, [('stub_p', stub.port_names[0]), ('stub_n', stub.port_names[1])])
    rest = [p for p in network.port_names if p not in ports]
    return connect_networks(joined, network, [('line_p', ports[0]), ('line_n', ports[1])],
                            port_names=(*ports, *rest))


def _assemble(f, sections, upper, lower, z_ref):
    through = _chain(f, sections, range(upper, lower), z_ref)
    names = ('upper_p', 'upper_n', 'lower_p', 'lower_n')
    network = LineNetwork(f, through.s, through.z_ref, names)
    if upper > 0:
        stub = _open_stub(f, sections, range(0, upper), z_ref, port_at_start=False)
        network = _attach(f, network, names[:2], stub, z_ref)
    if lower < len(sections):
        stub = _open_stub(f, sections, range(lower, len(sections)), z_ref, port_at_start=True)
        joined = _attach(f, network, names[2:], stub, z_ref)
        order = [2, 3, 0, 1]
        network = LineNetwork(f, joined.s[:, order][:, :, order], joined.z_ref[order], names)
    return LineNetwork(f, network.s, network.z_ref, _PORTS)


class DifferentialViaDocument(ViaDocument):
    """Strict sipi.differential-via/1 input: sipi.via/1 fields plus pitch.

    Units: as ViaDocument, with pitch (centre to centre) in m: frequency in Hz,
    z_ref in ohm, every via length in m.

    Fields: refinement is the integer mesh level, 0 to 3.
    """
    _schema = _SCHEMA
    _via_type = DifferentialVia
    _extra = ('pitch',)
