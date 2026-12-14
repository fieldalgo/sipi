# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Single signal via as a full-wave axisymmetric TM0 problem, exp(+j omega t), SI.

The `Via` (sipi.via/1 input) becomes an OpenPhysics ``em.tm0_axisymmetric``
document in the (r, z) meridian plane, solved with ``simcase.run``:

- the ground-via ring is the conducting wall r = r_eq of ``Via.equivalent_radius``,
  the same equivalent radius the quasi-static via model uses;
- dielectric layers are rectangles with eps_r (1 - j tan_delta); barrel, pads and
  planes (outside their antipads) are perfect conductors, every metal a slab of
  ``metal_thickness`` centred on its zero-thickness height (inner metals take
  half of it from each neighbouring dielectric, outer metals stand out by half);
- each port is the barrel continued as an air coaxial lead-in (inner radius
  drill/2, outer r_eq) of length 3 r_eq beyond the outer copper face of its
  layer; the solver's coaxial TEM ports sit at the lead-in ends.

The engine's S (exp(-i omega t), referred to the coaxial Z0 at the lead-in ends)
is kept on the result as ``engine_scattering``. The network is that S referred to
the outer copper faces with the analytic air line,

    S'_ij = S_ij exp(-i k (l_i + l_j)),   k = omega / c,

conjugated to exp(+j omega t), and renormalised from Z0 = eta0 ln(r_eq/a) / (2 pi)
to z_ref with real voltage waves: a' = P a + Q b, b' = Q a + P b,
P = (Z0 + z_ref) / (2 sqrt(Z0 z_ref)), Q = (Z0 - z_ref) / (2 sqrt(Z0 z_ref)),
so S'' = (Q + P S')(P + Q S')^-1.

Port reference: the sipi.via/1 port is the barrel at its pad layer with an open
barrel end beyond it (``ViaResult.end_capacitance``); here the barrel continues
as a matched coaxial line, so that open-end share is absent. Only ports on the
top and bottom metal can be reached by a lead-in: an exit on an inner layer and a
backdrilled via are refused. ``simcase`` (OpenPhysics) is imported only when a
document is solved.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from numbers import Integral

import numpy as np
from scipy.constants import c as SPEED_OF_LIGHT, mu_0, epsilon_0

from .network import LineNetwork, _frequencies, _scalar
from .via import Via

__all__ = ['ViaTM0Result', 'via_tm0_document', 'analyze_via_tm0', 'LEAD_IN_WALL_RADII']

#: Lead-in length in wall radii: the first evanescent TM0n field of the air coax
#: decays by at least exp(-pi * 3 r_eq / (r_eq - a)) < exp(-9) at the port.
LEAD_IN_WALL_RADII = 3.
#: Engine port names (domain sides), top first.
_PORTS = ('top', 'bottom')
_ETA0 = math.sqrt(mu_0/epsilon_0)


def _micrometres(value):
    """Metres as a micrometre number rounded to the picometre (the document grid)."""
    return round(value*1e6, 6)


def _level(value, name):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Integral) or not 0 <= value <= 3:
        raise ValueError(f'{name} must be an integer from 0 to 3')
    return int(value)


def _check_via(via, metal_thickness):
    if not isinstance(via, Via):
        raise TypeError('via must be a Via')
    if getattr(via, 'board', None) is not None:
        raise ValueError('a board outline (sipi.via/2) cannot be represented: the axisymmetric model closes '
                         'the return path with the ground-ring equivalent wall; use BoardVia.analyze for '
                         'plane-pair cavity resonances')
    if getattr(via, 'plane_conductor', None) is not None:
        raise ValueError('plane conductor loss is not modelled by the TM0 via: metals are perfect conductors')
    if via.backdrill is not None:
        raise ValueError('a backdrilled via cannot be represented: its exit is on an inner layer, which no '
                         'coaxial lead-in reaches')
    outer = {via.metals[0].name, via.metals[-1].name}
    if {via.entry, via.exit} != outer:
        raise ValueError('entry and exit must be the top and the bottom metal: a port on an inner layer (a '
                         'trace leaving the barrel there) has no axisymmetric coaxial-port equivalent')
    t = _scalar('metal_thickness', metal_thickness)
    if t >= min(d.thickness for d in via.dielectrics):
        raise ValueError('metal_thickness must be smaller than every dielectric thickness')
    return t


@dataclass(frozen=True)
class _Layout:
    wall: object            # EquivalentRadius
    lead: float
    bottom: float           # domain z range [m]
    top: float
    document: dict


def _layout(via, frequency, t, refinement, ring_refinement):
    wall = via.equivalent_radius(refinement=ring_refinement)
    req = wall.radius
    largest = max([*via.pads.values(), *via.antipads.values()])/2
    if req <= largest:
        raise ValueError('the ground ring equivalent radius must exceed every pad and antipad radius; move '
                         'the ground vias out or add more of them')
    a = via.drill_diameter/2
    heights = via.heights()
    z = [heights[m.name] for m in via.metals]
    lead = LEAD_IN_WALL_RADII*req
    bottom, top = -t/2-lead, via.thickness+t/2+lead
    um = _micrometres

    def span(lo, hi):
        # Extents from the rounded end points, so shared edges coincide exactly.
        return round(um(hi)-um(lo), 6)
    materials = {'air': {}}
    features = []
    for k, layer in enumerate(via.dielectrics):
        name = f'dielectric_{k}'
        eps = layer.eps_r if layer.tan_delta == 0 else {'re': layer.eps_r, 'im': layer.eps_r*layer.tan_delta}
        materials[name] = {'relative_permittivity': eps}
        features.append(dict(name=name, type='rect', x=0, y=um(z[k+1]), w=um(req), h=span(z[k+1], z[k]),
                             material=name))
    features.append(dict(name='barrel', type='rect', x=0, y=um(bottom), w=um(a), h=span(bottom, top), material=None))
    for metal, height in zip(via.metals, z):
        if metal.name in via.pads:
            features.append(dict(name=f'pad_{metal.name}', type='rect', x=0, y=um(height-t/2),
                                 w=um(via.pads[metal.name]/2), h=span(height-t/2, height+t/2), material=None))
        if metal.name in via.antipads:
            inner = via.antipads[metal.name]/2
            features.append(dict(name=f'plane_{metal.name}', type='rect', x=um(inner), y=um(height-t/2),
                                 w=span(inner, req), h=span(height-t/2, height+t/2), material=None))
    # Mesh: element size r_eq/8 per level halving; distance gradings from every
    # interface between adjacent layers (each runs into the pad and antipad edges
    # of its metal) start at t per level halving.
    size = req/8/2**refinement
    near = t/2**refinement
    stack = ['background', *[f'dielectric_{k}' for k in range(len(via.dielectrics))], 'background']
    pairs = list(dict.fromkeys(tuple(p) for p in zip(stack[:-1], stack[1:])))
    controls = [dict(select={'between': list(pair)}, near=f'{um(near)} um', far=f'{um(size)} um',
                     refinement_distance=f'{um(8*size)} um') for pair in pairs]
    document = {
        'openphysics': '0.3', 'name': 'Signal via (axisymmetric TM0)',
        'geometry': {'version': 1, 'components': {'via': {
            'dimension': 'axisymmetric', 'length_unit': 'um',
            'domain': {'xmin': 0, 'xmax': um(req), 'ymin': um(bottom), 'ymax': um(top)},
            'background': {'material': 'air'}, 'features': features}}},
        'materials': materials,
        'physics': {'via': {'type': 'em.tm0_axisymmetric',
                            'frequency': {'unit': 'Hz', 'values': [float(x) for x in frequency]},
                            'ports': list(_PORTS)}},
        'mesh': {'element_size': f'{um(size)} um', 'minimum_angle': '28 deg', 'controls': controls},
        'results': {'save_fields': False},
    }
    return _Layout(wall, lead, bottom, top, document)


def _band(via, f):
    f_max, basis = via.frequency_limit()
    loop = next(x for x in basis if x['criterion'] == 'return_loop')
    if f[0] <= 0:
        raise ValueError('frequency must be > 0 Hz for the TM0 via (the coaxial ports need a wave)')
    if f[-1] > loop['limit_hz']:
        raise ValueError(f"frequency {f[-1]:.6g} Hz exceeds the return_loop limit {loop['limit_hz']:.6g} Hz "
                         f"({loop['rule']})")
    return loop['limit_hz'], basis


def via_tm0_document(via, frequency, *, metal_thickness, refinement=0, ring_refinement=0):
    """The em.tm0_axisymmetric document (a dict) that analyze_via_tm0 solves.

    metal_thickness [m] > 0 for every metal; refinement 0-3 halves the mesh sizes
    per step; ring_refinement 0-3 is passed to Via.equivalent_radius.
    """
    f = _frequencies(frequency)
    t = _check_via(via, metal_thickness)
    _band(via, f)
    return _layout(via, f, t, _level(refinement, 'refinement'), _level(ring_refinement, 'ring_refinement')).document


@dataclass(frozen=True)
class ViaTM0Result:
    """Two-port network (entry, exit) at the outer copper faces, and the engine data.

    engine_scattering (F, 2, 2) is simcase's S under exp(-i omega t) for ports
    engine_ports ('top', 'bottom') at the lead-in ends, referred to
    coax_impedance [ohm]; lead_in_length [m]. f_max [Hz] is the return_loop
    limit (the wall stands for the ring only below it); f_max_basis is
    Via.frequency_limit()'s basis (section_length is recorded, not enforced:
    it is a rule of the quasi-static model).
    """
    network: LineNetwork
    engine_scattering: np.ndarray
    engine_ports: tuple
    document: dict
    equivalent_radius: object
    coax_impedance: float
    lead_in_length: float
    metal_thickness: float
    refinement: int
    mesh_nodes: int
    f_max: float
    f_max_basis: tuple
    warnings: tuple

    def record(self):
        """JSON-ready model record (no S-parameters; use network.touchstone())."""
        return dict(schema='sipi.via-tm0-result/1', engine_kind='em.tm0_axisymmetric',
                    equivalent_radius_m=self.equivalent_radius.radius,
                    equivalent_radius_method=self.equivalent_radius.method,
                    coax_impedance_ohm=self.coax_impedance, lead_in_length_m=self.lead_in_length,
                    metal_thickness_m=self.metal_thickness, refinement=self.refinement,
                    mesh_nodes=self.mesh_nodes, f_max_hz=self.f_max,
                    f_max_basis=[dict(x) for x in self.f_max_basis], warnings=list(self.warnings))


def refer_and_renormalise(frequency, engine_s, coax_impedance, lead, z_ref):
    """Engine S (exp(-i omega t), Z0, lead-in ends) -> exp(+j omega t) S at the copper faces on z_ref."""
    f = np.asarray(frequency, dtype=float)
    k = 2*np.pi*f/SPEED_OF_LIGHT
    shift = np.exp(-1j*k*2*lead)[:, None, None]
    s = np.conj(np.asarray(engine_s)*shift)
    root = 2*math.sqrt(coax_impedance*z_ref)
    p, q = (coax_impedance+z_ref)/root, (coax_impedance-z_ref)/root
    eye = np.eye(s.shape[1])
    return np.stack([np.linalg.solve((p*eye+q*x).T, (q*eye+p*x).T).T for x in s])


def analyze_via_tm0(via, frequency, *, metal_thickness, z_ref=50., refinement=0, ring_refinement=0):
    """Solve the via as an em.tm0_axisymmetric document; ports ('entry', 'exit').

    frequency: increasing Hz samples, 0 < f <= the return_loop limit of
    Via.frequency_limit(). Needs the OpenPhysics simcase package with the
    em.tm0_axisymmetric kind.
    """
    f = _frequencies(frequency)
    z_ref = _scalar('z_ref', z_ref)
    t = _check_via(via, metal_thickness)
    f_max, basis = _band(via, f)
    refinement = _level(refinement, 'refinement')
    layout = _layout(via, f, t, refinement, _level(ring_refinement, 'ring_refinement'))
    try:
        import simcase
    except ImportError as exc:      # pragma: no cover - depends on the installation
        raise ImportError('analyze_via_tm0 needs the OpenPhysics simcase package') from exc
    solved = simcase.run(simcase.Document(layout.document), verbose=False)
    if tuple(solved.ports) != _PORTS:
        raise RuntimeError(f'unexpected engine port order {solved.ports}')
    engine = np.array(solved.scattering_parameter, dtype=complex)
    engine.setflags(write=False)
    z0 = _ETA0*math.log(layout.wall.radius/(via.drill_diameter/2))/(2*np.pi)
    s = refer_and_renormalise(f, engine, z0, layout.lead, z_ref)
    if via.entry != via.metals[0].name:
        s = s[:, ::-1, ::-1]
    network = LineNetwork(f, s, z_ref, ('entry', 'exit'))
    return ViaTM0Result(network, engine, _PORTS, layout.document, layout.wall, z0, layout.lead, t, refinement,
                        int(len(solved.mesh.nodes)), f_max, tuple(basis), via.model_warnings())
