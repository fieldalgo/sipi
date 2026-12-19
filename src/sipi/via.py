# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Single signal via through a planar stackup: sipi.via/1, exp(+j omega t), SI.

The barrel is split into sections at every metal layer it reaches. Each
section is a uniform TEM line whose capacitance comes from one axisymmetric
(r, z) electrostatic solve of the whole via (barrel, pads, plane antipads,
backdrill hole) inside a grounded coaxial wall. The wall radius is the
equivalent radius of the ground-via ring: exact two-cylinder acosh formula
for one ground via, a two-dimensional finite-element solve for two or more.
The same radius sets the coaxial inductance per length. Sections between the
signal ports are cascaded; the barrel beyond each port is an open stub joined
in parallel at that port. The result records the highest frequency at which
these quasi-static return-path assumptions are accepted and why; inputs whose
plane-pair cavity behaviour the model cannot represent are rejected.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
import json
import math
from numbers import Integral
from types import MappingProxyType

import numpy as np
from scipy.constants import c as SPEED_OF_LIGHT, epsilon_0, mu_0

from ._validation import _keys, _number, _unique_object
from ._axisymmetric_adapter import solve_axisymmetric
from .connection import cascade_networks, connect_networks, ideal_junction
from .network import LineNetwork, _frequencies, _scalar, rlgc_network

__all__ = ['ViaMetal', 'ViaDielectric', 'GroundViaRing', 'Backdrill', 'Via', 'ViaSection',
           'EquivalentRadius', 'ViaCapacitance', 'ViaResult', 'ViaDocument', 'ground_ring_equivalent_radius']

_SCHEMA = 'sipi.via/1'
_ROLES = ('signal', 'plane')
# One tenth of the shortest wavelength in the stackup: the electrical-size rule
# for every quasi-static assumption the model makes (see frequency_limit).
_WAVELENGTH_FRACTION = 10.
_SPEED = SPEED_OF_LIGHT
# Air above and below the board, in wall radii, ending in a zero-normal-field
# lid; the lid's truncation error is checked in tests/sipi/test_via.py.
_AIR_HEIGHT = 2.
# Ring radius at or above which the coaxial-wall inductance is known to be low:
# an independent finite-element full-wave comparison found L -5.5 to -8 % at
# 1.0 mm and -13.9 to -18 % at 1.5 mm.
LARGE_RING_RADIUS = 1.0e-3
CAVITY_WARNING = (
    'Plane-pair cavity resonances of the board outline are outside this model; on low-loss '
    'dielectrics they can cause large errors in narrow bands (about 0.02-0.05 GHz wide) even '
    'below f_max.')
PORT_REFERENCE = (
    'Each port is the barrel at its pad layer. The barrel stops at the top metal and at the bottom metal '
    '(or the backdrill end); the field beyond those ends, inside the coaxial wall (air above and below the '
    'board, the backdrill hole), is part of the end sections. end_capacitance_f reports that share, so a '
    'trace-to-pad model that already includes it can subtract it.')


def _name(value, where):
    if not isinstance(value, str) or not value.strip() or '\n' in value or '\r' in value:
        raise ValueError(f'{where} must be a nonempty single-line string')
    return value


def _positive(value, where):
    value = _number(value, where)
    if value <= 0:
        raise ValueError(f'{where} must be > 0')
    return value


def _refinement(value):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Integral) or not 0 <= value <= 3:
        raise ValueError('refinement must be an integer from 0 to 3')
    return int(value)


@dataclass(frozen=True)
class ViaMetal:
    """A zero-thickness metal layer: role 'signal' (pads, traces) or 'plane' (ground).

    Fields: name is the layer name that pads, antipads, entry and exit refer to.

    Errors: its own checks raise ValueError, for example "metal role must be 'signal'
    or 'plane'".
    """
    name: str
    role: str

    def __post_init__(self):
        _name(self.name, 'metal name')
        if self.role not in _ROLES:
            raise ValueError("metal role must be 'signal' or 'plane'")


@dataclass(frozen=True)
class ViaDielectric:
    """Homogeneous dielectric between two adjacent metal layers, thickness in m.

    Fields: eps_r is the relative permittivity and tan_delta the loss tangent, both
    dimensionless.

    Errors: its own checks raise ValueError, for example "dielectric eps_r must be >=
    1" or "dielectric tan_delta must be >= 0 and < 1".
    """
    thickness: float
    eps_r: float
    tan_delta: float = 0.

    def __post_init__(self):
        object.__setattr__(self, 'thickness', _positive(self.thickness, 'dielectric thickness'))
        object.__setattr__(self, 'eps_r', _number(self.eps_r, 'dielectric eps_r'))
        object.__setattr__(self, 'tan_delta', _number(self.tan_delta, 'dielectric tan_delta'))
        if self.eps_r < 1:
            raise ValueError('dielectric eps_r must be >= 1')
        if not 0 <= self.tan_delta < 1:
            raise ValueError('dielectric tan_delta must be >= 0 and < 1')


@dataclass(frozen=True)
class GroundViaRing:
    """count ground vias, centres ring_radius from the signal via, drill diameter in m.

    The ground vias are equally spaced, run through the whole stackup and
    connect every plane. ring_radius is the centre-to-centre distance.

    Fields: drill_diameter is each ground via's drill diameter.

    Errors: its own checks raise ValueError, for example "ground via count must be an
    integer from 1 to 64" or "ground vias overlap: increase ring_radius or reduce
    count or drill_diameter".
    """
    count: int
    ring_radius: float
    drill_diameter: float

    def __post_init__(self):
        if isinstance(self.count, (bool, np.bool_)) or not isinstance(self.count, Integral) or not 1 <= self.count <= 64:
            raise ValueError('ground via count must be an integer from 1 to 64')
        object.__setattr__(self, 'count', int(self.count))
        object.__setattr__(self, 'ring_radius', _positive(self.ring_radius, 'ground ring_radius'))
        object.__setattr__(self, 'drill_diameter', _positive(self.drill_diameter, 'ground drill_diameter'))
        b = self.drill_diameter/2
        if self.count > 1 and 2*self.ring_radius*math.sin(math.pi/self.count) <= 2*b:
            raise ValueError('ground vias overlap: increase ring_radius or reduce count or drill_diameter')


@dataclass(frozen=True)
class Backdrill:
    """Barrel removed from the bottom surface up to depth [m]; the hole (diameter) is air.

    Errors: the functions it calls raise ValueError, for example "backdrill depth must
    be > 0" or "backdrill diameter must be a finite real number".
    """
    depth: float
    diameter: float

    def __post_init__(self):
        object.__setattr__(self, 'depth', _positive(self.depth, 'backdrill depth'))
        object.__setattr__(self, 'diameter', _positive(self.diameter, 'backdrill diameter'))


@dataclass(frozen=True)
class EquivalentRadius:
    """Coaxial wall radius [m] with the same 2D vacuum C' as the ground-via ring.

    Fields: method is 'acosh' (exact, one ground via), 'fem2d' (2D ring solve) or
    'pair2d' (a DifferentialVia's self radius); mesh_nodes counts that solve's mesh
    nodes (0 for 'acosh').

    Example: docs/packages/sipi/via.md runs ground_ring_equivalent_radius, which
    returns it.
    """
    radius: float
    method: str
    mesh_nodes: int = 0


@dataclass(frozen=True)
class ViaSection:
    """One TEM section of the barrel, top/bottom heights [m] above the bottom metal.

    Fields: role is 'through' (between the ports) or 'stub'; capacitance is the
    section's C [F] from nodal charge, inductance its series L [H] (the coaxial L'
    times its length), loss_tangent its field-energy-weighted tan_delta and
    excess_capacitance [F] what pads, antipads, barrel ends and the backdrill add to
    its coaxial value.

    Example: docs/packages/sipi/via.md runs Via.analyze; the sections of its result
    are these.
    """
    top: float
    bottom: float
    role: str
    capacitance: float
    inductance: float
    loss_tangent: float
    excess_capacitance: float = 0.

    @property
    def length(self):
        return self.top-self.bottom


@dataclass(frozen=True)
class ViaCapacitance:
    """Axisymmetric solve: total C [F] from charge and from energy, per-section C [F].

    coaxial holds each section's uniform coaxial value 2 pi eps0 eps_r h /
    ln(wall/a) in its own dielectric; excess = sections - coaxial is what the
    pads, antipads, barrel ends and backdrill hole add (or remove).
    end_capacitance (top, bottom) [F] is the part of the total charge that the
    field beyond each barrel end carries: above the board at the top, below
    the barrel's bottom end (backdrill hole, deeper layers, air) at the bottom.
    It is already included in the end sections; see ViaResult.record().

    Fields: capacitance [F] is the total from nodal charge and energy_capacitance [F]
    the total from field energy; sections holds each section's C [F] and loss_tangents
    its weighted tan_delta; mesh_nodes counts the axisymmetric mesh nodes.

    Example: docs/packages/sipi/via.md runs Via.analyze, which builds it through
    Via.capacitance.
    """
    capacitance: float
    energy_capacitance: float
    sections: tuple
    loss_tangents: tuple
    mesh_nodes: int
    coaxial: tuple = ()
    end_capacitance: tuple = (0., 0.)

    @property
    def excess(self):
        return tuple(c-x for c, x in zip(self.sections, self.coaxial))


@dataclass(frozen=True)
class ViaResult:
    """Two-port network (entry, exit) and the recorded model quantities.

    capacitance is the total barrel+pad capacitance [F] from nodal charge;
    energy_capacitance is 2W/V^2 from the field energy of the same solve.
    f_max [Hz] is the accepted upper frequency; f_max_basis lists each rule.

    Fields: sections holds one ViaSection per barrel section; equivalent_radius is the
    ring's EquivalentRadius and inductance_per_length [H/m] the coaxial L' it gives;
    mesh_nodes and refinement describe the solve; end_capacitance (top, bottom) [F] is
    the charge beyond each barrel end; warnings lists the model warnings as text.

    Example: docs/packages/sipi/via.md runs Via.analyze, which returns it.
    """
    network: LineNetwork
    sections: tuple
    capacitance: float
    energy_capacitance: float
    equivalent_radius: EquivalentRadius
    inductance_per_length: float
    f_max: float
    f_max_basis: tuple
    mesh_nodes: int
    refinement: int
    end_capacitance: tuple = (0., 0.)
    warnings: tuple = ()

    def record(self):
        """JSON-ready model record (no S-parameters; use network.touchstone())."""
        return dict(schema='sipi.via-result/1', port_reference=PORT_REFERENCE, warnings=list(self.warnings),
                    end_capacitance_f=dict(top=self.end_capacitance[0], bottom=self.end_capacitance[1]),
                    capacitance_f=self.capacitance, energy_capacitance_f=self.energy_capacitance,
                    equivalent_radius_m=self.equivalent_radius.radius,
                    equivalent_radius_method=self.equivalent_radius.method,
                    inductance_per_length_h_per_m=self.inductance_per_length,
                    f_max_hz=self.f_max, f_max_basis=[dict(x) for x in self.f_max_basis],
                    sections=[dict(top_m=s.top, bottom_m=s.bottom, role=s.role, capacitance_f=s.capacitance,
                                   inductance_h=s.inductance, loss_tangent=s.loss_tangent,
                                   excess_capacitance_f=s.excess_capacitance)
                              for s in self.sections],
                    mesh_nodes=self.mesh_nodes, refinement=self.refinement)


# ---------------------------------------------------------------- ground ring

def _acosh_radius(a, ring):
    b, d = ring.drill_diameter/2, ring.ring_radius
    # Two parallel cylinders: C' = 2 pi eps / acosh((d^2-a^2-b^2)/(2ab)).
    argument = (d/a*d/b-a/b-b/a)/2
    return a*math.exp(math.acosh(argument))


def _fem_radius(a, ring, refinement):
    from meshine import Circle, Domain, generate
    from galerkin import from_mesher
    from .quasistatic import capacitance_matrix
    n, b, d = ring.count, ring.drill_diameter/2, ring.ring_radius
    scale = d+b
    polygon = 64*2**refinement
    centres = [(0., 0.)]+[(d/scale*math.cos(2*math.pi*k/n), d/scale*math.sin(2*math.pi*k/n)) for k in range(n)]
    radii = np.array([a/scale]+[b/scale]*n)
    centre = np.array(centres)
    domain = Domain(size=1.)
    # Insulated far circle: the ring carries the full return charge, so the
    # far field is multipolar and a zero-flux wall at 40 ring radii only
    # perturbs it at (1/40)^2 relative order.
    domain.add_region('vacuum', Circle((0., 0.), 40., 128),
                      holes=[Circle(c, r, polygon) for c, r in zip(centres, radii)])
    slope = .1/2**refinement
    signal_limit = (a+d-b)/2/scale

    def size(x, y):
        gap = np.hypot(x[:, None]-centre[:, 0], y[:, None]-centre[:, 1])-radii
        nearest = np.argmin(gap, axis=1)
        return 2*np.pi*radii[nearest]/polygon+slope*np.maximum(gap[np.arange(len(x)), nearest], 0)

    def boundary(point):
        r = math.hypot(*point)
        return 'far' if r > 2 else 'signal' if r < signal_limit else 'ground'

    mesh = from_mesher(generate(domain, boundary, size_fn=size, candidate_order='stable'))
    mesh.nodes *= scale
    c = float(capacitance_matrix(mesh, 1., {'signal': mesh.boundary['signal']}, mesh.boundary['ground'])[0, 0])
    if not c > 0 or not math.isfinite(c):
        raise ValueError('ground-ring capacitance must be positive and finite')
    return a*math.exp(2*math.pi*epsilon_0/c), mesh.num_nodes


def ground_ring_equivalent_radius(drill_diameter, ring, *, refinement=0, method='auto'):
    """Equivalent coaxial wall radius of a ground-via ring around a signal barrel.

    method 'auto' uses the exact acosh formula for one ground via and the 2D
    finite-element solve (meshine + shared P1 capacitance) for two or more;
    'fem' forces the 2D solve, for checking it against the exact formula.
    drill_diameter (of the signal barrel) is in m; ring is the GroundViaRing;
    refinement is the integer mesh level, 0 to 3, of the 2D solve.

    Returns: an EquivalentRadius. A rejected input raises ValueError or TypeError.
    """
    a = _positive(drill_diameter, 'drill_diameter')/2
    if not isinstance(ring, GroundViaRing):
        raise TypeError('ring must be a GroundViaRing')
    refinement = _refinement(refinement)
    if method not in ('auto', 'fem'):
        raise ValueError("method must be 'auto' or 'fem'")
    if ring.ring_radius-ring.drill_diameter/2 <= a:
        raise ValueError('ground vias must not touch the signal barrel')
    if ring.count == 1 and method == 'auto':
        return EquivalentRadius(_acosh_radius(a, ring), 'acosh')
    radius, nodes = _fem_radius(a, ring, refinement)
    return EquivalentRadius(radius, 'fem2d', nodes)


# ---------------------------------------------------------------- the via

def _graded(x0, x1, h0, h1, hmax, ratio):
    """Interior points of [x0, x1]: sizes grow geometrically from h0, h1 to hmax."""
    length = x1-x0
    left, right, total, a, b = [], [], 0., min(h0, hmax), min(h1, hmax)
    while total < length:
        if a <= b:
            left.append(a)
            total, a = total+a, min(a*ratio, hmax)
        else:
            right.append(b)
            total, b = total+b, min(b*ratio, hmax)
    sizes = np.array(left+right[::-1])*(length/total)
    return x0+np.cumsum(sizes)[:-1]


def _axis(breaks, fine, h_fine, hmax, ratio):
    """Graded 1D grid through every breakpoint; returns points and breakpoint indices.

    hmax is one largest size per interval between consecutive breakpoints.
    """
    points, index = [breaks[0]], [0]
    for i in range(len(breaks)-1):
        h0 = h_fine if fine[i] else hmax[i]
        h1 = h_fine if fine[i+1] else hmax[i]
        points.extend(_graded(breaks[i], breaks[i+1], h0, h1, hmax[i], ratio))
        points.append(breaks[i+1])
        index.append(len(points)-1)
    return np.array(points), index


@dataclass(frozen=True)
class Via:
    """A signal via from `entry` to `exit` through metals (top to bottom).

    dielectrics[i] lies between metals[i] and metals[i+1]. drill_diameter is
    the plated barrel's outer diameter. pads maps signal layers to pad
    diameters (entry and exit need one); antipads maps every plane to its
    clearance diameter. Lengths are metres; metals have zero thickness.

    Fields: ground_vias is the GroundViaRing; backdrill is an optional Backdrill
    (None: no backdrill).

    Errors: its own checks raise ValueError, for example "metals must list at least
    two ViaMetal layers, top to bottom", "metal names must be unique" or "dielectrics
    must list one ViaDielectric between each pair of adjacent metals"; TypeError, for
    example "ground_vias must be a GroundViaRing" or "backdrill must be a Backdrill or
    None".
    """
    metals: tuple
    dielectrics: tuple
    drill_diameter: float
    pads: Mapping
    antipads: Mapping
    ground_vias: GroundViaRing
    entry: str
    exit: str
    backdrill: Backdrill | None = None
    _heights: tuple = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        try:
            metals, dielectrics = tuple(self.metals), tuple(self.dielectrics)
        except TypeError as exc:
            raise ValueError('metals and dielectrics must be sequences') from exc
        if len(metals) < 2 or any(not isinstance(m, ViaMetal) for m in metals):
            raise ValueError('metals must list at least two ViaMetal layers, top to bottom')
        names = [m.name for m in metals]
        if len(set(names)) != len(names):
            raise ValueError('metal names must be unique')
        if len(dielectrics) != len(metals)-1 or any(not isinstance(d, ViaDielectric) for d in dielectrics):
            raise ValueError('dielectrics must list one ViaDielectric between each pair of adjacent metals')
        object.__setattr__(self, 'metals', metals)
        object.__setattr__(self, 'dielectrics', dielectrics)
        object.__setattr__(self, 'drill_diameter', _positive(self.drill_diameter, 'drill_diameter'))
        if not isinstance(self.ground_vias, GroundViaRing):
            raise TypeError('ground_vias must be a GroundViaRing')
        if self.backdrill is not None and not isinstance(self.backdrill, Backdrill):
            raise TypeError('backdrill must be a Backdrill or None')
        role = {m.name: m.role for m in metals}
        pads, antipads = {}, {}
        for label, source, target, wanted in (('pads', self.pads, pads, 'signal'),
                                              ('antipads', self.antipads, antipads, 'plane')):
            if not isinstance(source, Mapping):
                raise ValueError(f'{label} must map layer names to diameters')
            for key, value in source.items():
                if key not in role:
                    raise ValueError(f'{label}: unknown metal layer {key!r}')
                if role[key] != wanted:
                    raise ValueError(f'{label}: layer {key!r} is a {role[key]} layer, not a {wanted} layer')
                diameter = _positive(value, f'{label}[{key!r}]')
                if diameter <= self.drill_diameter:
                    raise ValueError(f'{label}[{key!r}] must be larger than drill_diameter')
                target[key] = diameter
        # Read-only views keep the validated geometry immutable.
        object.__setattr__(self, 'pads', MappingProxyType(pads))
        object.__setattr__(self, 'antipads', MappingProxyType(antipads))
        missing = [m.name for m in metals if m.role == 'plane' and m.name not in antipads]
        if missing:
            raise ValueError(f'every plane needs an antipad; missing {missing}')
        for label in ('entry', 'exit'):
            value = getattr(self, label)
            if not isinstance(value, str) or value not in role:
                raise ValueError(f'{label} must name a metal layer')
            if role[value] != 'signal':
                raise ValueError(f'{label} layer {value!r} must be a signal layer')
            if value not in pads:
                raise ValueError(f'{label} layer {value!r} needs a pad')
        if self.entry == self.exit:
            raise ValueError('entry and exit must be different layers')
        heights = np.concatenate([np.cumsum([d.thickness for d in dielectrics[::-1]])[::-1], [0.]])
        object.__setattr__(self, '_heights', tuple(float(z) for z in heights))
        z = dict(zip(names, self._heights))
        end = 0.
        if self.backdrill is not None:
            if self.backdrill.diameter <= self.drill_diameter:
                raise ValueError('backdrill diameter must be larger than drill_diameter')
            end = self.backdrill.depth
            if end >= self._heights[0]:
                raise ValueError('backdrill depth must be less than the stackup thickness')
            lower = min(z[self.entry], z[self.exit])
            if end > lower:
                raise ValueError('backdrill removes the barrel at a port layer: its depth must not exceed '
                                 'the height of the lower port layer above the bottom metal')
            for name, diameter in pads.items():
                if z[name] < end:
                    raise ValueError(f'pad on {name!r} lies in the backdrilled hole')
            for name, diameter in antipads.items():
                if z[name] <= end and diameter <= self.backdrill.diameter:
                    raise ValueError(f'antipad on {name!r} must be larger than the backdrill diameter')
        largest = max([*pads.values(), *antipads.values(),
                       *([self.backdrill.diameter] if self.backdrill else [])])/2
        self._check_ring_clearance(largest)
        self._check_return_count([z[m.name] for m in metals if m.role == 'plane'], end)

    def _check_return_count(self, planes, end):
        """Reject fewer than four ground vias around a barrel that enters a plane-pair cavity.

        Fewer than four return vias do not stop the plane-pair cavity the barrel
        enters from resonating with the board outline, which is not part of this
        input: an independent finite-element full-wave comparison on an 8 mm board
        found |dS21| 0.60 near 9.4 GHz with three vias, below f_max.
        """
        if self.ground_vias.count >= 4:
            return
        for upper in planes[:-1]:
            if end < upper:
                raise ValueError(
                    'the barrel enters a plane-pair cavity but fewer than four return (ground) vias '
                    'surround it: with three or fewer, plane-pair cavity resonances set by the board '
                    'outline (not part of this input) are not suppressed and govern the return path '
                    'even below f_max; use at least four ground vias')

    def _check_ring_clearance(self, largest):
        ring = self.ground_vias
        if ring.ring_radius-ring.drill_diameter/2 <= largest:
            raise ValueError('ground vias must lie outside every pad, antipad and backdrill hole '
                             '(ring_radius - ground drill radius > largest radius)')

    # -- geometry helpers
    @property
    def thickness(self):
        return self._heights[0]

    @property
    def barrel_bottom(self):
        return 0. if self.backdrill is None else self.backdrill.depth

    def heights(self):
        """{metal name: height above the bottom metal [m]}."""
        return {m.name: z for m, z in zip(self.metals, self._heights)}

    def section_boundaries(self):
        """Barrel section boundaries, top to bottom: every metal it reaches, then its end."""
        end = self.barrel_bottom
        bounds = [z for z in self._heights if z >= end]
        if bounds[-1] != end:
            bounds.append(end)
        return bounds

    def frequency_limit(self):
        """(f_max [Hz], basis) of the quasi-static return-path assumptions.

        Both rules ask for an electrical size of at most a tenth of the
        wavelength in the highest-permittivity dielectric: the ground ring
        (diameter 2R + d) that carries the return current, and the longest
        barrel section, whose fringing charge is spread uniformly.
        """
        eps = max(d.eps_r for d in self.dielectrics)
        ring = self.ground_vias
        loop = 2*ring.ring_radius+ring.drill_diameter
        bounds = self.section_boundaries()
        longest = max(bounds[i]-bounds[i+1] for i in range(len(bounds)-1))
        speed = SPEED_OF_LIGHT/math.sqrt(eps)
        basis = (
            dict(criterion='return_loop', limit_hz=speed/(_WAVELENGTH_FRACTION*loop), size_m=loop,
                 rule='ground-ring diameter 2*ring_radius + ground drill <= wavelength/10 in the '
                      'highest-permittivity dielectric; above it plane-pair cavity modes leak through '
                      'the ring and the coaxial return model fails'),
            dict(criterion='section_length', limit_hz=speed/(_WAVELENGTH_FRACTION*longest), size_m=longest,
                 rule='longest barrel section <= wavelength/10 in the highest-permittivity dielectric; '
                      'pad and antipad fringing charge is spread uniformly along each section'),
        )
        return min(x['limit_hz'] for x in basis), basis

    def model_warnings(self):
        """Warnings every result of this via records (no mesh needed)."""
        out = [CAVITY_WARNING]
        radius = self.ground_vias.ring_radius
        if radius >= LARGE_RING_RADIUS:
            out.append(f'ring_radius {radius*1e3:.3g} mm is at least {LARGE_RING_RADIUS*1e3:.3g} mm: the coaxial '
                       'return model underestimates the inductance there (independent full-wave comparison: '
                       '-5.5 to -8 % at 1.0 mm, -13.9 to -18 % at 1.5 mm)')
        return tuple(out)

    def equivalent_radius(self, *, refinement=0):
        return ground_ring_equivalent_radius(self.drill_diameter, self.ground_vias, refinement=refinement)

    def _grid(self, wall, refinement):
        a = self.drill_diameter/2
        top, end = self.thickness, self.barrel_bottom
        air = _AIR_HEIGHT*wall
        radii = {0.: False, a: True, wall: True}
        for d in [*self.pads.values(), *self.antipads.values()]:
            radii[d/2] = True
        if self.backdrill is not None:
            radii[self.backdrill.diameter/2] = True
        heights = {-air: False, top+air: False, end: True}
        for z in self._heights:
            heights[z] = True
        rb = sorted(radii)
        zb = sorted(heights)
        gaps = np.diff(rb).tolist()+np.diff(zb[1:-1]).tolist()
        base = min(a, *gaps)
        # Zero-thickness metal edges carry r**(1/2) field singularities: a
        # geometric grading from base/300 resolves them; base/1.5 bounds the
        # P1 error in the smooth field (studied against an independent P2
        # solve in tests/sipi/test_via.py).
        h_fine = base/(300*2**refinement)
        hmax = base/(1.5*2**refinement)
        ratio = 1.2**(.5**refinement)
        r, r_index = _axis(rb, [radii[x] for x in rb], h_fine, [hmax]*(len(rb)-1), ratio)
        # The two air intervals beyond the board surfaces may grow coarser.
        coarse = [max(hmax, air/8)]+[hmax]*(len(zb)-3)+[max(hmax, air/8)]
        zz, z_index = _axis(zb, [heights[x] for x in zb], h_fine, coarse, ratio)
        return r, dict(zip(rb, r_index)), zz, dict(zip(zb, z_index))

    def _solve(self, wall, refinement):
        if wall <= max([*self.pads.values(), *self.antipads.values(),
                        *([self.backdrill.diameter] if self.backdrill else [])])/2:
            raise ValueError('the ground ring equivalent radius must exceed every pad, antipad and '
                             'backdrill radius; move the ground vias out or add more of them')
        a = self.drill_diameter/2
        top, end = self.thickness, self.barrel_bottom
        r, ri, z, zi = self._grid(wall, refinement)
        nr, nz = len(r), len(z)
        node = np.arange(nr*nz).reshape(nz, nr)
        rc, zc = (r[:-1]+r[1:])/2, (z[:-1]+z[1:])/2
        jj, ii = np.meshgrid(np.arange(nz-1), np.arange(nr-1), indexing='ij')
        inside = (rc[ii] < a) & (zc[jj] > end) & (zc[jj] < top)
        jj, ii = jj[~inside], ii[~inside]
        n00, n10 = node[jj, ii], node[jj, ii+1]
        n01, n11 = node[jj+1, ii], node[jj+1, ii+1]
        triangles = np.concatenate([np.column_stack([n00, n10, n11]), np.column_stack([n00, n11, n01])])
        cells_r = np.concatenate([rc[ii], rc[ii]])
        cells_z = np.concatenate([zc[jj], zc[jj]])
        # Region per cell: dielectric k between metals k and k+1, then air.
        heights = np.array(self._heights)
        layer = np.searchsorted(-heights, -cells_z)-1
        air = len(self.dielectrics)
        regions = np.where((cells_z > top) | (cells_z < 0), air, layer)
        if self.backdrill is not None:
            regions[(cells_r < self.backdrill.diameter/2) & (cells_z < end)] = air
        eps = [d.eps_r for d in self.dielectrics]+[1.]
        tan = np.array([d.tan_delta for d in self.dielectrics]+[0.])
        used = np.unique(triangles)
        renumber = -np.ones(nr*nz, dtype=int)
        renumber[used] = np.arange(len(used))
        coords = np.column_stack([np.tile(r, nz), np.repeat(z, nr)])[used]
        grid_r, grid_z = np.tile(np.arange(nr), nz)[used], np.repeat(np.arange(nz), nr)[used]
        fixed_signal = (grid_r <= ri[a]) & (grid_z >= zi[end]) & (grid_z <= zi[top])
        for name, diameter in self.pads.items():
            fixed_signal |= (grid_z == zi[self.heights()[name]]) & (grid_r <= ri[diameter/2])
        fixed_ground = grid_r == ri[wall]
        for name, diameter in self.antipads.items():
            fixed_ground |= (grid_z == zi[self.heights()[name]]) & (grid_r >= ri[diameter/2])
        if np.any(fixed_signal & fixed_ground):
            raise ValueError('signal and ground conductors touch')
        solution = solve_axisymmetric(coords, renumber[triangles], regions, eps,
                                      np.flatnonzero(fixed_signal), np.flatnonzero(fixed_ground))
        return coords, renumber[triangles], regions, tan, fixed_signal, solution

    def analyze(self, frequency, *, z_ref=50., refinement=0):
        """Return a ViaResult whose network has ports ('entry', 'exit').

        frequency: increasing nonnegative Hz samples, all <= f_max (else
        ValueError naming f_max and its rule). refinement 0-3 halves the
        axisymmetric and 2D mesh sizes per step.
        """
        f = _frequencies(frequency)
        z_ref = _scalar('z_ref', z_ref)
        refinement = _refinement(refinement)
        f_max, basis = _check_band(self, f)
        radius = self.equivalent_radius(refinement=refinement)
        solved = self.capacitance(radius.radius, refinement=refinement)
        a = self.drill_diameter/2
        inductance = mu_0/(2*np.pi)*math.log(radius.radius/a)
        bounds = self.section_boundaries()
        heights = self.heights()
        ports = sorted((self.entry, self.exit), key=lambda name: -heights[name])
        upper, lower = (bounds.index(heights[p]) for p in ports)
        sections = []
        for k, (charge, loss, excess) in enumerate(zip(solved.sections, solved.loss_tangents, solved.excess)):
            role = 'through' if upper <= k < lower else 'stub'
            length = bounds[k]-bounds[k+1]
            sections.append(ViaSection(bounds[k], bounds[k+1], role, charge, inductance*length, loss, excess))
        network = _assemble(f, sections, upper, lower, inductance, z_ref)
        if ports[0] == self.entry:
            network = LineNetwork(f, network.s, network.z_ref, ('entry', 'exit'))
        else:
            network = _swap(network, ('entry', 'exit'))
        return ViaResult(network, tuple(sections), solved.capacitance, solved.energy_capacitance, radius,
                         inductance, f_max, tuple(basis), solved.mesh_nodes, refinement, solved.end_capacitance,
                         self.model_warnings())

    def capacitance(self, wall_radius, *, refinement=0):
        """Axisymmetric barrel capacitance inside a grounded wall of wall_radius [m].

        Section values split the nodal charge of the 1 V barrel and pads by
        height; charge on a shared section boundary goes half to each side.
        Loss tangents weight each dielectric by the field energy whose cell
        centroid lies in the section's height band (air beyond the barrel
        ends counts towards the end sections).
        """
        wall = _positive(wall_radius, 'wall_radius')
        refinement = _refinement(refinement)
        coords, triangles, regions, tan, signal, solution = self._solve(wall, refinement)
        bounds = self.section_boundaries()
        count = len(bounds)-1
        charge = np.zeros(count)
        zs, qs = coords[signal, 1], solution.charge[signal]
        for k in range(count):
            hi, lo = bounds[k], bounds[k+1]
            charge[k] += qs[(zs < hi) & (zs > lo)].sum()
            for edge in (hi, lo):
                at = qs[zs == edge].sum()
                charge[k] += at if edge in (bounds[0], bounds[-1]) else at/2
        centroid = coords[triangles, 1].mean(axis=1)
        section = np.clip(np.searchsorted(-np.array(bounds), -centroid)-1, 0, count-1)
        weights = np.bincount(section, solution.cell_energy, count)
        lossy = np.bincount(section, solution.cell_energy*tan[regions], count)
        loss = np.divide(lossy, weights, out=np.zeros(count), where=weights > 0)
        if not np.all(charge > 0):
            raise ValueError('every barrel section needs a positive capacitance')
        end = self._end_charge(coords, triangles, signal, solution)
        log = math.log(wall/(self.drill_diameter/2))
        coaxial = tuple(2*np.pi*epsilon_0*eps*(bounds[k]-bounds[k+1])/log
                        for k, eps in enumerate(self.section_permittivity()))
        return ViaCapacitance(float(qs.sum()), 2*float(solution.cell_energy.sum()),
                              tuple(map(float, charge)), tuple(map(float, loss)), len(coords), coaxial, end)

    def _end_charge(self, coords, triangles, signal, solution):
        """Signal charge carried by the cells beyond the top and the bottom barrel end."""
        cell = _cell_charge(coords, triangles, signal, solution)
        centroid = coords[triangles, 1].mean(axis=1)
        return tuple(float(np.sum(cell[beyond])) for beyond in
                     (centroid > self.thickness, centroid < self.barrel_bottom))

    def section_permittivity(self):
        """eps_r of the dielectric each barrel section runs through (one layer each)."""
        bounds = self.section_boundaries()
        heights = np.array(self._heights)
        out = []
        for k in range(len(bounds)-1):
            middle = (bounds[k]+bounds[k+1])/2
            out.append(self.dielectrics[int(np.searchsorted(-heights, -middle))-1].eps_r)
        return tuple(out)


def _cell_charge(coords, triangles, signal, solution):
    """Signal-conductor charge [C] each cell contributes.

    For P1 cells the nodal charge is sum_e -D_e . grad N_i 2 pi r_c A_e (exact:
    D and grad N are constant, the measure linear in r), so these values sum to
    the total signal charge.
    """
    p = coords[triangles]
    x, y = p[:, :, 0], p[:, :, 1]
    area2 = (x[:, 1]-x[:, 0])*(y[:, 2]-y[:, 0])-(x[:, 2]-x[:, 0])*(y[:, 1]-y[:, 0])
    grad = np.stack([np.stack([y[:, (i+1) % 3]-y[:, (i+2) % 3], x[:, (i+2) % 3]-x[:, (i+1) % 3]], axis=1)
                     for i in range(3)], axis=1)/area2[:, None, None]
    weight = 2*np.pi*x.mean(axis=1)*abs(area2)/2
    local = -np.einsum('ec,eic->ei', solution.flux_density, grad)*weight[:, None]
    return np.sum(np.where(signal[triangles], local, 0.), axis=1)


def _line(f, section, inductance, z_ref, name):
    length = section.length
    c = section.capacitance/length
    g = 2*np.pi*f*c*section.loss_tangent
    return rlgc_network(f, R=[[0.]], L=[[inductance]], G=g[:, None, None], C=[[c]],
                        length=length, z_ref=z_ref, names=(name,))


def _chain(f, sections, indices, inductance, z_ref):
    lines = [_line(f, sections[k], inductance, z_ref, f's{k}') for k in indices]
    out = lines[0]
    for line in lines[1:]:
        out = cascade_networks(out, line)
    return out


def _open_stub(f, sections, indices, inductance, z_ref, port_at_start):
    """One-port stub seen from its port end; the other end is an open circuit."""
    chain = _chain(f, sections, indices, inductance, z_ref)
    near, far = chain.port_names
    port, open_end = (near, far) if port_at_start else (far, near)
    opened = LineNetwork(f, np.ones((len(f), 1, 1)), z_ref, ('open',))
    return connect_networks(chain, opened, [(open_end, 'open')], port_names=(port,))


def _attach(f, network, port, stub, z_ref, name):
    junction = ideal_junction(f, port_names=(name, 'j:stub', 'j:line'), z_ref=z_ref)
    joined = connect_networks(junction, stub, [('j:stub', stub.port_names[0])])
    rest = [p for p in network.port_names if p != port]
    return connect_networks(joined, network, [('j:line', port)], port_names=(name, *rest))


def _swap(network, names):
    return LineNetwork(network.frequency, network.s[:, ::-1, ::-1], network.z_ref[::-1], names)


def _assemble(f, sections, upper, lower, inductance, z_ref):
    """Ports ('upper', 'lower'): the through chain with open stubs joined at its ends."""
    through = _chain(f, sections, range(upper, lower), inductance, z_ref)
    network = LineNetwork(f, through.s, through.z_ref, ('upper', 'lower'))
    if upper > 0:
        stub = _open_stub(f, sections, range(0, upper), inductance, z_ref, port_at_start=False)
        network = _attach(f, network, 'upper', stub, z_ref, 'upper')
    if lower < len(sections):
        stub = _open_stub(f, sections, range(lower, len(sections)), inductance, z_ref, port_at_start=True)
        # _attach puts the joined port first.
        network = _swap(_attach(f, network, 'lower', stub, z_ref, 'lower'), ('upper', 'lower'))
    return network


def _check_band(via, f):
    f_max, basis = via.frequency_limit()
    if f[-1] > f_max:
        rule = min(basis, key=lambda x: x['limit_hz'])
        raise ValueError(f"frequency {f[-1]:.6g} Hz exceeds this via model's f_max {f_max:.6g} Hz "
                         f"({rule['criterion']}: {rule['rule']})")
    return f_max, basis


# ---------------------------------------------------------------- document

class ViaDocument:
    """Strict sipi.via/1 input snapshot; results are not stored.

    Units: frequency in Hz (saved as frequency_hz); z_ref in ohm (saved as
    reference_ohms); every via length in m. refinement is the integer mesh level,
    0 to 3.

    Errors: its own checks raise ValueError, for example "unsupported via schema or
    length unit", "nonfinite JSON number: …" or "via stackup … must be a list";
    TypeError, for example "via must be a …".
    """
    _schema = _SCHEMA
    _via_type = None    # Via; set after the class body
    _extra = ()

    def __init__(self, via, frequency, *, z_ref=50., refinement=0):
        if type(via) is not self._via_type:
            raise TypeError(f'via must be a {self._via_type.__name__}')
        self._assign(dict(
            schema=self._schema, length_unit='m', **{key: getattr(via, key) for key in self._extra},
            stackup=dict(metals=[dict(name=m.name, role=m.role) for m in via.metals],
                         dielectrics=[dict(thickness=d.thickness, eps_r=d.eps_r, tan_delta=d.tan_delta)
                                      for d in via.dielectrics]),
            drill_diameter=via.drill_diameter, pads=dict(via.pads), antipads=dict(via.antipads),
            backdrill=None if via.backdrill is None else dict(depth=via.backdrill.depth,
                                                              diameter=via.backdrill.diameter),
            ground_vias=dict(count=via.ground_vias.count, ring_radius=via.ground_vias.ring_radius,
                             drill_diameter=via.ground_vias.drill_diameter),
            ports=dict(entry=via.entry, exit=via.exit),
            frequency_hz=np.asarray(frequency).tolist() if isinstance(frequency, np.ndarray) else frequency,
            reference_ohms=z_ref, mesh=dict(refinement=refinement)))

    def _assign(self, data):
        _keys(data, ('schema', 'length_unit', 'stackup', 'drill_diameter', 'pads', 'antipads', 'backdrill',
                     'ground_vias', 'ports', 'frequency_hz', 'reference_ohms', *self._extra), ('mesh',),
              where='via')
        if data['schema'] != self._schema or data['length_unit'] != 'm':
            raise ValueError('unsupported via schema or length unit')
        stackup = data['stackup']
        _keys(stackup, ('metals', 'dielectrics'), where='via stackup')
        for key in ('metals', 'dielectrics'):
            if not isinstance(stackup[key], list):
                raise ValueError(f'via stackup {key} must be a list')
        for row in stackup['metals']:
            _keys(row, ('name', 'role'), where='via metal')
        for row in stackup['dielectrics']:
            _keys(row, ('thickness', 'eps_r', 'tan_delta'), where='via dielectric')
        for key in ('pads', 'antipads'):
            if not isinstance(data[key], dict):
                raise ValueError(f'via {key} must be an object')
        if data['backdrill'] is not None:
            _keys(data['backdrill'], ('depth', 'diameter'), where='via backdrill')
        _keys(data['ground_vias'], ('count', 'ring_radius', 'drill_diameter'), where='via ground_vias')
        _keys(data['ports'], ('entry', 'exit'), where='via ports')
        mesh = data.get('mesh', {})
        _keys(mesh, (), ('refinement',), where='via mesh')
        refinement = _refinement(mesh.get('refinement', 0))
        via = self._via_type(**{key: data[key] for key in self._extra},
                  metals=[ViaMetal(**row) for row in stackup['metals']],
                  dielectrics=[ViaDielectric(**row) for row in stackup['dielectrics']],
                  drill_diameter=data['drill_diameter'], pads=dict(data['pads']),
                  antipads=dict(data['antipads']), ground_vias=GroundViaRing(**data['ground_vias']),
                  entry=data['ports']['entry'], exit=data['ports']['exit'],
                  backdrill=None if data['backdrill'] is None else Backdrill(**data['backdrill']))
        f = _frequencies(data['frequency_hz'])
        z_ref = _scalar('z_ref', data['reference_ohms'])
        _check_band(via, f)
        self._via = via
        self._data = dict(
            schema=self._schema, length_unit='m', **{key: getattr(via, key) for key in self._extra},
            stackup=dict(metals=[dict(name=m.name, role=m.role) for m in via.metals],
                         dielectrics=[dict(thickness=d.thickness, eps_r=d.eps_r, tan_delta=d.tan_delta)
                                      for d in via.dielectrics]),
            drill_diameter=via.drill_diameter, pads=dict(via.pads), antipads=dict(via.antipads),
            backdrill=None if via.backdrill is None else dict(depth=via.backdrill.depth,
                                                              diameter=via.backdrill.diameter),
            ground_vias=dict(count=via.ground_vias.count, ring_radius=via.ground_vias.ring_radius,
                             drill_diameter=via.ground_vias.drill_diameter),
            ports=dict(entry=via.entry, exit=via.exit), frequency_hz=f.tolist(), reference_ohms=z_ref,
            mesh=dict(refinement=refinement))

    @classmethod
    def from_dict(cls, data):
        out = cls.__new__(cls)
        out._assign(data)
        return out

    @classmethod
    def loads(cls, text):
        def reject(value):
            raise ValueError(f'nonfinite JSON number: {value}')
        return cls.from_dict(json.loads(text, object_pairs_hook=_unique_object, parse_constant=reject))

    def dumps(self):
        return json.dumps(self._data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)

    def to_dict(self):
        return json.loads(self.dumps())

    @property
    def via(self):
        return self._via

    def analyze(self):
        data = self._data
        return self._via.analyze(data['frequency_hz'], z_ref=data['reference_ohms'],
                                 refinement=data['mesh']['refinement'])


ViaDocument._via_type = Via
