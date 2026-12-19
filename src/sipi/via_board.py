# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Signal via on a board with plane-pair cavities: sipi.via/2, exp(+j omega t), SI.

Version 2 of the single via adds an optional ``board``: the board outline, its
rim condition and where the via and its ground vias sit on it. Without a board
the model and its results are those of sipi.via/1.

With a board, every barrel section that runs between two planes adjacent in the
stackup (a cavity, signal layers between them included) takes its series
impedance from the plane pair instead of the coaxial inductance. The cavity is a
``PlanePair`` of thickness d (the sum of its dielectric layers) and permittivity

    eps_eff = d / sum(t_i / eps_i),   eps_i = eps_r,i (1 - j tan_delta_i),

the series combination of its layers. The barrel is a conductor port (drill
circle, one potential) and the ground vias are shorts (V = 0 on their drill
circles); the rim is shorted, open or matched as the board says. Its port
impedance Z_c(f) is the voltage between the two planes at the barrel per unit
barrel current. A section of height h inside the cavity is the pi network

    shunt Y/2,  series Z_c h / d,  shunt Y/2,     Y = j omega C (1 - j tan_delta),

with C and tan_delta the section's capacitance and loss tangent from the same
axisymmetric solve as version 1. At low frequency Z_c / (j omega) tends to
mu0 d / (2 pi) ln(r_eq / a), the coaxial inductance of version 1, so the two
versions agree away from the cavity's resonances. Sections outside cavities, and
sections in a cavity the barrel enters but does not cross (a backdrill ending
between two planes), keep the version 1 coaxial line.

Not included: the three-dimensional field where the barrel crosses a plane
(antipad hole, current crowding), recorded as ``local_crossing_correction``
"none", and the coupling of the cavity to other vias, capacitors and sources on
the same planes.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from numbers import Real
import warnings

import numpy as np
import shapely
from scipy.constants import c as SPEED_OF_LIGHT, mu_0

from ._validation import _keys, _number
from .network import LineNetwork, _frequencies, _scalar
from .plane import COPPER_CONDUCTIVITY, circle
from .plane_pair import PlanePair, PlanePairWarning, PlanePort
from .via import (CAVITY_WARNING, Backdrill, GroundViaRing, Via, ViaDielectric, ViaDocument, ViaMetal, ViaResult,
                  ViaSection, _WAVELENGTH_FRACTION, _attach, _line, _positive, _refinement, _swap)
from .connection import cascade_networks, connect_networks

__all__ = ['Board', 'PlaneConductor', 'BoardVia', 'Cavity', 'BoardViaResult', 'BoardViaDocument', 'RIMS']

_SCHEMA = 'sipi.via/2'
RIMS = ('shorted', 'open', 'matched')
#: Plane-pair mesh: cells per wavelength at the frequency the cavity is solved for.
CELLS_PER_WAVELENGTH = 20.
#: Polygon vertices of the board outline circle and of the drill circles.
_OUTLINE_VERTICES = 128
_DRILL_VERTICES = 32
OPEN_RIM_WARNING = (
    'The board rim is open and the cavity is lossless: the radiation loss of a real open board edge is '
    'outside this model, so the cavity resonances have no damping and their peaks are overstated.')
PARTIAL_CAVITY_WARNING = (
    'The barrel ends between two planes (cavity {top} to {bottom}); that part keeps the coaxial return '
    'model of sipi.via/1 and its plane-pair cavity is not represented.')
LOCAL_CROSSING = 'none'


@dataclass(frozen=True)
class Board:
    """Board outline (m), rim condition and the via's position on it.

    outline: a ``sipi.circle`` or polygon vertices (m). rim: 'shorted' (a via
    fence or metal wall joins the planes along the outline), 'open' (a bare edge,
    its radiation loss left out) or 'matched' (no reflection from the outline: an
    infinite plane pair; only a circle centred on the via). via_position: (x, y)
    of the signal via centre. ground_start_angle_deg: direction of the first
    ground via from the signal via, degrees from +x; the others follow at equal
    steps counter-clockwise.

    Errors: its own checks raise ValueError, for example "board rim must be 'shorted',
    'open' or 'matched' (no default)", "board via_position must be [x, y] in m" or
    "board outline polygon needs at least three finite [x, y] vertices".
    """
    outline: object
    rim: str
    via_position: tuple
    ground_start_angle_deg: float = 0.

    def __post_init__(self):
        if self.rim not in RIMS:
            raise ValueError("board rim must be 'shorted', 'open' or 'matched' (no default)")
        try:
            position = tuple(_number(v, 'board via_position') for v in self.via_position)
        except TypeError as exc:
            raise ValueError('board via_position must be [x, y] in m') from exc
        if len(position) != 2:
            raise ValueError('board via_position must be [x, y] in m')
        object.__setattr__(self, 'via_position', position)
        object.__setattr__(self, 'ground_start_angle_deg',
                           _number(self.ground_start_angle_deg, 'ground start_angle_deg'))
        outline = self.outline
        if hasattr(outline, 'radius') and hasattr(outline, 'center'):
            centre = tuple(_number(v, 'board outline centre') for v in outline.center)
            outline = circle(centre, _positive(outline.radius, 'board outline radius'), _OUTLINE_VERTICES)
        else:
            try:
                outline = np.array(outline, dtype=float)
            except (TypeError, ValueError) as exc:
                raise ValueError('board outline must be a circle or polygon vertices [[x, y], ...] in m') from exc
            if outline.ndim != 2 or outline.shape[1] != 2 or len(outline) < 3 or not np.all(np.isfinite(outline)):
                raise ValueError('board outline polygon needs at least three finite [x, y] vertices')
            polygon = shapely.Polygon(outline)
            if not polygon.is_valid or polygon.area <= 0:
                raise ValueError('board outline polygon is not simple')
            outline.setflags(write=False)
        object.__setattr__(self, 'outline', outline)
        if self.rim == 'matched':
            if not self.is_circle or math.hypot(outline.center[0]-position[0],
                                                outline.center[1]-position[1]) > 1e-9*outline.radius:
                raise ValueError("board rim 'matched' needs a circular outline centred on the via")

    @property
    def is_circle(self):
        return not isinstance(self.outline, np.ndarray)

    def outline_data(self):
        if self.is_circle:
            return dict(circle=dict(center=list(self.outline.center), radius=self.outline.radius))
        return dict(polygon=self.outline.tolist())


@dataclass(frozen=True)
class PlaneConductor:
    """Plane copper: conductivity [S/m] and thickness [m] of each plane.

    Errors: the functions it calls raise ValueError, for example "plane conductivity
    must be > 0" or "plane thickness must be a finite real number".
    """
    conductivity: float = COPPER_CONDUCTIVITY
    thickness: float = 35e-6

    def __post_init__(self):
        object.__setattr__(self, 'conductivity', _positive(self.conductivity, 'plane conductivity'))
        object.__setattr__(self, 'thickness', _positive(self.thickness, 'plane thickness'))


@dataclass(frozen=True)
class _ConstantPermittivity:
    """eps' - j eps'' independent of frequency (the constant loss tangent of version 1)."""
    value: complex

    def permittivity(self, frequency):
        return np.full(np.shape(frequency), self.value, dtype=complex)


@dataclass(frozen=True)
class Cavity:
    """One plane-pair cavity the barrel crosses: planes `top`, `bottom` (heights [m]).

    sections are the barrel section indices inside it; impedance is Z_c [ohm] at the
    analysis frequencies; resonances [Hz] are the pair's modes with the barrel
    open-circuited and the ground vias shorted (none for a matched rim).

    Fields: top_plane and bottom_plane name the two planes; eps_eff is the complex
    effective permittivity d / sum(t_i / eps_i) of the dielectrics between them;
    mesh_nodes counts the plane-pair mesh nodes; solved_to_hz [Hz] is the highest
    frequency the modes were solved to; warnings lists the plane-pair warnings as
    text.

    Example: docs/packages/sipi/via_board.md runs BoardVia.analyze; the cavities of
    its result are these.
    """
    top_plane: str
    bottom_plane: str
    top: float
    bottom: float
    eps_eff: complex
    sections: tuple
    impedance: np.ndarray
    resonances: tuple
    mesh_nodes: int
    solved_to_hz: float
    warnings: tuple = ()

    @property
    def thickness(self):
        return self.top-self.bottom


@dataclass(frozen=True)
class BoardViaResult(ViaResult):
    """ViaResult with the cavities a board puts in the model (empty without a board).

    As ViaResult: capacitance [F], f_max [Hz], inductance_per_length [H/m]; each Cavity
    holds its impedance [ohm] at the analysis frequencies and its resonances [Hz].

    Fields: network is the two-port (entry, exit) LineNetwork; sections,
    energy_capacitance, equivalent_radius, f_max_basis, mesh_nodes, refinement,
    end_capacitance and warnings are those of ViaResult, with each cavity's warnings
    added; rim is the board's rim condition (None without a board).

    Example: docs/packages/sipi/via_board.md runs BoardVia.analyze, which returns it.
    """
    cavities: tuple = ()
    rim: str | None = None

    def record(self):
        """JSON-ready model record (no S-parameters; use network.touchstone())."""
        out = super().record()
        out['schema'] = 'sipi.via-result/2'
        out['board_rim'] = self.rim
        out['local_crossing_correction'] = LOCAL_CROSSING if self.rim else None
        out['cavities'] = [dict(top_plane=c.top_plane, bottom_plane=c.bottom_plane, top_m=c.top, bottom_m=c.bottom,
                                thickness_m=c.thickness, eps_eff=dict(real=c.eps_eff.real, imag=c.eps_eff.imag),
                                sections=list(c.sections), resonances_hz=list(c.resonances),
                                impedance_ohm=dict(real=np.real(c.impedance).tolist(),
                                                   imag=np.imag(c.impedance).tolist()),
                                mesh_nodes=c.mesh_nodes, solved_to_hz=c.solved_to_hz, warnings=list(c.warnings))
                           for c in self.cavities]
        return out


def _ground_centres(board, ring):
    x, y = board.via_position
    start = math.radians(board.ground_start_angle_deg)
    return [(x+ring.ring_radius*math.cos(start+2*math.pi*k/ring.count),
             y+ring.ring_radius*math.sin(start+2*math.pi*k/ring.count)) for k in range(ring.count)]


@dataclass(frozen=True)
class BoardVia(Via):
    """A ``Via`` with an optional ``Board`` and plane copper (see module docstring).

    board None gives the sipi.via/1 model exactly. plane_conductor None treats the
    planes as lossless.

    Fields: metals, dielectrics, drill_diameter, pads, antipads, ground_vias, entry,
    exit and backdrill are those of Via.

    Errors: its own checks raise ValueError, for example "frequency … Hz exceeds this
    via model's f_max … Hz (…: …)", "a board needs the barrel to cross at least one
    plane-pair cavity (two adjacent planes)" or "board: … (the barrel and ground-via
    drill circles must lie strictly inside the outline)"; TypeError, for example
    "board must be a Board or None" or "plane_conductor must be a PlaneConductor or
    None".
    """
    board: Board | None = None
    plane_conductor: PlaneConductor | None = None

    def __post_init__(self):
        super().__post_init__()
        if self.board is not None and not isinstance(self.board, Board):
            raise TypeError('board must be a Board or None')
        if self.plane_conductor is not None and not isinstance(self.plane_conductor, PlaneConductor):
            raise TypeError('plane_conductor must be a PlaneConductor or None')
        if self.board is not None:
            if not self._cavity_spans():
                raise ValueError('a board needs the barrel to cross at least one plane-pair cavity '
                                 '(two adjacent planes)')
            # Placement of the barrel and ground vias on the outline: the plane pair checks it.
            self._plane_pair(self._cavity_spans()[0])

    # -- cavities
    def _cavity_spans(self):
        """[(upper plane index, lower plane index, fully crossed)] for every cavity the barrel enters."""
        z = self._heights
        planes = [k for k, m in enumerate(self.metals) if m.role == 'plane']
        end = self.barrel_bottom
        out = []
        for upper, lower in zip(planes[:-1], planes[1:]):
            if end < z[upper]:
                out.append((upper, lower, end <= z[lower]))
        return out

    def _eps_eff(self, upper, lower):
        layers = self.dielectrics[upper:lower]
        d = sum(x.thickness for x in layers)
        return d/sum(x.thickness/(x.eps_r*(1-1j*x.tan_delta)) for x in layers)

    def _plane_pair(self, span):
        upper, lower, _crossed = span
        board, ring = self.board, self.ground_vias
        d = self._heights[upper]-self._heights[lower]
        eps = self._eps_eff(upper, lower)
        dielectric = float(eps.real) if eps.imag == 0 else _ConstantPermittivity(complex(eps))
        conductor = self.plane_conductor
        shorts = [circle(c, ring.drill_diameter/2, _DRILL_VERTICES) for c in _ground_centres(board, ring)]
        barrel = PlanePort('barrel', circle(board.via_position, self.drill_diameter/2, _DRILL_VERTICES), 'conductor')
        try:
            return PlanePair(board.outline, d, dielectric, ports=[barrel], shorts=shorts, rim=board.rim,
                             conductivity=None if conductor is None else conductor.conductivity,
                             thickness=35e-6 if conductor is None else conductor.thickness,
                             surface_impedance='finite')
        except ValueError as exc:
            raise ValueError(f'board: {exc} (the barrel and ground-via drill circles must lie strictly inside '
                             'the outline)') from exc

    # -- frequency limit and warnings
    def _sections_in(self, upper, lower):
        z = self._heights
        bounds = self.section_boundaries()
        return tuple(k for k in range(len(bounds)-1) if bounds[k] <= z[upper] and bounds[k+1] >= z[lower])

    def _crossed_sections(self):
        out = set()
        for upper, lower, crossed in self._cavity_spans():
            if crossed:
                out.update(self._sections_in(upper, lower))
        return out

    def frequency_limit(self):
        """(f_max [Hz], basis); without a board those of sipi.via/1.

        With a board the ground-ring rule applies only when some barrel section
        keeps the coaxial return (outside the crossed cavities); each crossed cavity
        adds cavity_sheet (its thickness <= wavelength/10) and plane_mesh (the
        plane-pair mesh's largest cell <= wavelength/CELLS_PER_WAVELENGTH, always
        met because the mesh is sized at f_max).
        """
        f_max, basis = super().frequency_limit()
        if self.board is None:
            return f_max, basis
        eps = max(d.eps_r for d in self.dielectrics)
        speed = SPEED_OF_LIGHT/math.sqrt(eps)
        crossed = self._crossed_sections()
        coaxial = len(self.section_boundaries())-1 > len(crossed)
        rules = [dict(x) for x in basis if x['criterion'] != 'return_loop' or coaxial]
        z = self._heights
        for upper, lower, full in self._cavity_spans():
            if not full:
                continue
            d = z[upper]-z[lower]
            rules.append(dict(criterion='cavity_sheet', limit_hz=speed/(_WAVELENGTH_FRACTION*d), size_m=d,
                              rule=f'cavity {self.metals[upper].name}-{self.metals[lower].name} thickness <= '
                                   'wavelength/10 in the highest-permittivity dielectric; the plane-pair '
                                   'sheet model takes the field as uniform across the thickness'))
        f_max = min(x['limit_hz'] for x in rules)
        for upper, lower, full in self._cavity_spans():
            if not full:
                continue
            cell = self._far_size(f_max)
            rules.append(dict(criterion='plane_mesh', limit_hz=speed/(CELLS_PER_WAVELENGTH*cell), size_m=cell,
                              rule=f'cavity {self.metals[upper].name}-{self.metals[lower].name} plane-pair mesh '
                                   f'cell <= wavelength/{CELLS_PER_WAVELENGTH:g} in the highest-permittivity '
                                   'dielectric'))
        return min(x['limit_hz'] for x in rules), tuple(rules)

    def _extent(self):
        outline = self.board.outline
        v = outline.vertices() if self.board.is_circle else outline
        return float(np.max(np.ptp(np.asarray(v), axis=0)))

    def _far_size(self, frequency, refinement=0):
        eps = max(d.eps_r for d in self.dielectrics)
        wavelength = SPEED_OF_LIGHT/(math.sqrt(eps)*frequency)
        return min(self._extent()/30, wavelength/CELLS_PER_WAVELENGTH)/2**refinement

    def model_warnings(self):
        out = list(super().model_warnings())
        if self.board is None:
            return tuple(out)
        out.remove(CAVITY_WARNING)
        for upper, lower, full in self._cavity_spans():
            layers = self.dielectrics[upper:lower]
            if full and self.board.rim == 'open' and self.plane_conductor is None \
                    and all(x.tan_delta == 0 for x in layers):
                out.append(OPEN_RIM_WARNING)
            if not full:
                out.append(PARTIAL_CAVITY_WARNING.format(top=self.metals[upper].name, bottom=self.metals[lower].name))
        return tuple(dict.fromkeys(out))

    # -- analysis
    def _cavity_impedance(self, span, f, solve_to, refinement):
        """(Z_c at f, cavity record fields) for one crossed cavity."""
        pair = self._plane_pair(span)
        small = min(self.drill_diameter, self.ground_vias.drill_diameter)
        options = dict(edge_size=small/16/2**refinement, grade=.08/2**refinement,
                       far_size=self._far_size(solve_to, refinement))
        method = 'direct' if self.board.rim == 'matched' else 'modal'
        positive = f[f > 0]
        z = np.zeros(len(f), dtype=complex)
        messages = []
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always', PlanePairWarning)
            mesh = pair.mesh(**options)
            disc = pair._discretize(np.array([solve_to]), mesh, CELLS_PER_WAVELENGTH, {})
            if len(positive):
                result = pair.impedance(positive, method=method, mesh=mesh, max_frequency=solve_to)
                z[f > 0] = result.z[:, 0, 0]
            resonances = () if self.board.rim == 'matched' else tuple(
                float(x) for x in pair.modes(solve_to, mesh=mesh, mode_ratio=3.).frequency)
        for item in caught:
            text = str(item.message)
            # A constant loss tangent is the version-1 dielectric model throughout the via.
            if issubclass(item.category, PlanePairWarning) and 'Kramers-Kronig' not in text:
                messages.append(text)
        if np.any(f == 0) and self.plane_conductor is not None:
            # DC: the planes' sheet resistance 2 / (sigma t) spread through the static field.
            sheet = 2/(self.plane_conductor.conductivity*self.plane_conductor.thickness)
            z[f == 0] = sheet*float((disc.B.T @ disc._solver()(disc.B))[0, 0])
        return z, resonances, mesh.num_nodes, tuple(dict.fromkeys(messages))

    def analyze(self, frequency, *, z_ref=50., refinement=0):
        """Return a BoardViaResult whose network has ports ('entry', 'exit').

        frequency: increasing nonnegative Hz samples, all <= f_max (else ValueError
        naming f_max and its rule). refinement 0-3 halves the axisymmetric, ring and
        plane-pair mesh sizes per step.
        """
        f = _frequencies(frequency)
        z_ref = _scalar('z_ref', z_ref)
        refinement = _refinement(refinement)
        f_max, basis = self.frequency_limit()
        if f[-1] > f_max:
            rule = min(basis, key=lambda x: x['limit_hz'])
            raise ValueError(f"frequency {f[-1]:.6g} Hz exceeds this via model's f_max {f_max:.6g} Hz "
                             f"({rule['criterion']}: {rule['rule']})")
        return self._analyze(f, z_ref, refinement, f_max, basis)

    def _analyze(self, f, z_ref, refinement, f_max, basis):
        """analyze() without the band check: the cavities are solved up to max(f_max, f[-1])."""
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
        cavities, series = [], {}
        if self.board is not None:
            solve_to = max(f_max, float(f[-1]))
            for span in self._cavity_spans():
                top, bottom, full = span
                if not full:
                    continue
                impedance, resonances, nodes, messages = self._cavity_impedance(span, f, solve_to, refinement)
                inside = self._sections_in(top, bottom)
                d = self._heights[top]-self._heights[bottom]
                for k in inside:
                    series[k] = impedance*(sections[k].length/d)
                cavities.append(Cavity(self.metals[top].name, self.metals[bottom].name, self._heights[top],
                                       self._heights[bottom], complex(self._eps_eff(top, bottom)), inside,
                                       impedance, resonances, nodes, solve_to, messages))
        elements = [_pi(f, s, series[k], z_ref, f's{k}') if k in series else _line(f, s, inductance, z_ref, f's{k}')
                    for k, s in enumerate(sections)]
        network = _assemble(f, elements, upper, lower, z_ref)
        if ports[0] == self.entry:
            network = LineNetwork(f, network.s, network.z_ref, ('entry', 'exit'))
        else:
            network = _swap(network, ('entry', 'exit'))
        warns = list(self.model_warnings())
        for cavity in cavities:
            warns += [f'cavity {cavity.top_plane}-{cavity.bottom_plane}: {m}' for m in cavity.warnings]
        return BoardViaResult(network, tuple(sections), solved.capacitance, solved.energy_capacitance, radius,
                              inductance, f_max, tuple(basis), solved.mesh_nodes, refinement, solved.end_capacitance,
                              tuple(warns), tuple(cavities), None if self.board is None else self.board.rim)


def _pi(f, section, series, z_ref, name):
    """Two-port pi network: shunt Y/2, series impedance, shunt Y/2 (ports near:name, far:name)."""
    y = 2j*np.pi*f*section.capacitance*(1-1j*section.loss_tangent)/2
    a = 1+series*y
    b = series
    c = 2*y+series*y*y
    d = a
    den = a+b/z_ref+c*z_ref+d
    s = np.empty((len(f), 2, 2), dtype=complex)
    s[:, 0, 0] = (a+b/z_ref-c*z_ref-d)/den
    s[:, 1, 1] = (-a+b/z_ref-c*z_ref+d)/den
    s[:, 0, 1] = 2*(a*d-b*c)/den
    s[:, 1, 0] = 2/den
    return LineNetwork(f, s, z_ref, (f'near:{name}', f'far:{name}'))


def _chain(elements, indices):
    out = elements[indices[0]]
    for k in indices[1:]:
        out = cascade_networks(out, elements[k])
    return out


def _open_stub(f, elements, indices, z_ref, port_at_start):
    chain = _chain(elements, list(indices))
    near, far = chain.port_names
    port, open_end = (near, far) if port_at_start else (far, near)
    opened = LineNetwork(f, np.ones((len(f), 1, 1)), z_ref, ('open',))
    return connect_networks(chain, opened, [(open_end, 'open')], port_names=(port,))


def _assemble(f, elements, upper, lower, z_ref):
    """Ports ('upper', 'lower'): sipi.via's assembly with one two-port element per section."""
    through = _chain(elements, list(range(upper, lower)))
    network = LineNetwork(f, through.s, through.z_ref, ('upper', 'lower'))
    if upper > 0:
        stub = _open_stub(f, elements, range(0, upper), z_ref, port_at_start=False)
        network = _attach(f, network, 'upper', stub, z_ref, 'upper')
    if lower < len(elements):
        stub = _open_stub(f, elements, range(lower, len(elements)), z_ref, port_at_start=True)
        network = _swap(_attach(f, network, 'lower', stub, z_ref, 'lower'), ('upper', 'lower'))
    return network


# ---------------------------------------------------------------- document

class BoardViaDocument(ViaDocument):
    """Strict sipi.via/2 input snapshot; results are not stored.

    The sipi.via/1 fields, with ``ground_vias.start_angle_deg`` (optional, default 0)
    and two optional objects: ``board`` {outline: {circle: {center, radius}} or
    {polygon: [[x, y], ...]}, rim, via_position} and ``plane_conductor``
    {conductivity, thickness}. Lengths in m, frequency in Hz, z_ref in ohm, conductivity in S/m.

    Fields: refinement is the integer mesh level, 0 to 3.

    Errors: its own checks raise ValueError, for example "unsupported via schema or
    length unit", "via ground_vias start_angle_deg needs a board" or "frequency … Hz
    exceeds this via model's f_max … Hz (…: …)"; TypeError, for example "via must be a
    BoardVia".
    """
    _schema = _SCHEMA

    def __init__(self, via, frequency, *, z_ref=50., refinement=0):
        if type(via) is not BoardVia:
            raise TypeError('via must be a BoardVia')
        self._assign(self._snapshot(via, frequency, z_ref, refinement))

    @staticmethod
    def _snapshot(via, frequency, z_ref, refinement):
        board = via.board
        ground = dict(count=via.ground_vias.count, ring_radius=via.ground_vias.ring_radius,
                      drill_diameter=via.ground_vias.drill_diameter)
        if board is not None:
            # Where the ground vias sit matters only on a board.
            ground['start_angle_deg'] = board.ground_start_angle_deg
        return dict(
            schema=_SCHEMA, length_unit='m',
            stackup=dict(metals=[dict(name=m.name, role=m.role) for m in via.metals],
                         dielectrics=[dict(thickness=d.thickness, eps_r=d.eps_r, tan_delta=d.tan_delta)
                                      for d in via.dielectrics]),
            drill_diameter=via.drill_diameter, pads=dict(via.pads), antipads=dict(via.antipads),
            backdrill=None if via.backdrill is None else dict(depth=via.backdrill.depth,
                                                              diameter=via.backdrill.diameter),
            ground_vias=ground, ports=dict(entry=via.entry, exit=via.exit),
            board=None if board is None else dict(outline=board.outline_data(), rim=board.rim,
                                                  via_position=list(board.via_position)),
            plane_conductor=None if via.plane_conductor is None else dict(
                conductivity=via.plane_conductor.conductivity, thickness=via.plane_conductor.thickness),
            frequency_hz=np.asarray(frequency).tolist() if isinstance(frequency, np.ndarray) else frequency,
            reference_ohms=z_ref, mesh=dict(refinement=refinement))

    def _assign(self, data):
        _keys(data, ('schema', 'length_unit', 'stackup', 'drill_diameter', 'pads', 'antipads', 'backdrill',
                     'ground_vias', 'ports', 'frequency_hz', 'reference_ohms'), ('mesh', 'board', 'plane_conductor'),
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
        ground = dict(data['ground_vias'])
        _keys(ground, ('count', 'ring_radius', 'drill_diameter'), ('start_angle_deg',), where='via ground_vias')
        angle = ground.pop('start_angle_deg', 0.)
        if 'start_angle_deg' in data['ground_vias'] and data.get('board') is None:
            raise ValueError('via ground_vias start_angle_deg needs a board')
        _keys(data['ports'], ('entry', 'exit'), where='via ports')
        mesh = data.get('mesh', {})
        _keys(mesh, (), ('refinement',), where='via mesh')
        refinement = _refinement(mesh.get('refinement', 0))
        board = data.get('board')
        if board is not None:
            _keys(board, ('outline', 'rim', 'via_position'), where='via board')
            outline = board['outline']
            if not isinstance(outline, dict) or len(outline) != 1 or next(iter(outline)) not in ('circle', 'polygon'):
                raise ValueError("via board outline must be {'circle': {...}} or {'polygon': [...]}")
            if 'circle' in outline:
                _keys(outline['circle'], ('center', 'radius'), where='via board outline circle')
                shape = _CircleInput(outline['circle']['center'], outline['circle']['radius'])
            else:
                if not isinstance(outline['polygon'], list):
                    raise ValueError('via board outline polygon must be a list of [x, y]')
                shape = outline['polygon']
            if not isinstance(board['via_position'], list):
                raise ValueError('via board via_position must be [x, y]')
            board = Board(shape, board['rim'], tuple(board['via_position']), angle)
        conductor = data.get('plane_conductor')
        if conductor is not None:
            _keys(conductor, ('conductivity', 'thickness'), where='via plane_conductor')
            conductor = PlaneConductor(**conductor)
        via = BoardVia(metals=[ViaMetal(**row) for row in stackup['metals']],
                       dielectrics=[ViaDielectric(**row) for row in stackup['dielectrics']],
                       drill_diameter=data['drill_diameter'], pads=dict(data['pads']),
                       antipads=dict(data['antipads']), ground_vias=GroundViaRing(**ground),
                       entry=data['ports']['entry'], exit=data['ports']['exit'],
                       backdrill=None if data['backdrill'] is None else Backdrill(**data['backdrill']),
                       board=board, plane_conductor=conductor)
        f = _frequencies(data['frequency_hz'])
        z_ref = _scalar('z_ref', data['reference_ohms'])
        f_max, basis = via.frequency_limit()
        if f[-1] > f_max:
            rule = min(basis, key=lambda x: x['limit_hz'])
            raise ValueError(f"frequency {f[-1]:.6g} Hz exceeds this via model's f_max {f_max:.6g} Hz "
                             f"({rule['criterion']}: {rule['rule']})")
        self._via = via
        self._data = self._snapshot(via, f.tolist(), z_ref, refinement)


@dataclass(frozen=True)
class _CircleInput:
    center: tuple
    radius: float

    def __post_init__(self):
        if not isinstance(self.center, (list, tuple)) or len(self.center) != 2:
            raise ValueError('via board outline circle center must be [x, y]')
        if isinstance(self.radius, bool) or not isinstance(self.radius, Real):
            raise ValueError('via board outline circle radius must be a number')
