# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Finite-metal volume meshes for longitudinal current diffusion.

This is a separate magnetic-domain contract: box grounds become finite-width
metal plates with explicit thickness, surrounded by explicit magnetic padding.
The existing dielectric-only cross-section mesh is not changed or reused.
"""
from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Mapping
from types import MappingProxyType

import numpy as np
from galerkin import from_mesher
from meshine import Domain, generate

from .crosssection import CrossSection, Trace
from ._mesh_input import close_coordinates, coincidence_message, explained, merge_distance, snap
from .polygons import PolygonTrace, polygon_domain, trace_shape
from .conductor_diffusion import conductor_impedance, _indices
from .constants import mu_0
from .network import _scalar

__all__ = ['MeshedConductors', 'mesh_conductor_section', 'skin_depth_metal_size', 'SKIN_DEPTH_FRACTION']

#: Fraction of the skin depth that ``skin_depth_metal_size`` and ``metal_size=None`` use.
#: Actual metal edges of these meshes reach about 1.25 times the target metal_size
#: (1.18-1.23 measured on thin-film coplanar lines), so 0.6 keeps them below 0.8 skin
#: depths, inside the impedance solve's gate of one skin depth.
SKIN_DEPTH_FRACTION = 0.6


@dataclass(frozen=True)
class MeshedConductors:
    """Full magnetic mesh, metal triangle groups and explicit construction inputs."""
    mesh: object
    signals: dict
    ground: np.ndarray
    magnetic_boundary: np.ndarray
    settings: dict
    layer_triangles: dict | None = None
    core_triangles: dict | None = None

    def __post_init__(self):
        def readonly(name,value,size,allow_empty=False):
            if allow_empty and np.asarray(value).shape == (0,):
                a = np.array([],dtype=int)
            else:
                a = _indices(name,value,size)
            a.setflags(write=False)
            return a
        object.__setattr__(self,'signals',MappingProxyType(
            {k:readonly(k,v,self.mesh.num_triangles) for k,v in self.signals.items()}))
        object.__setattr__(self,'ground',readonly('ground',self.ground,self.mesh.num_triangles))
        object.__setattr__(self,'magnetic_boundary',readonly(
            'magnetic_boundary',self.magnetic_boundary,self.mesh.num_nodes))
        object.__setattr__(self,'settings',MappingProxyType(dict(self.settings)))
        if self.layer_triangles is not None:
            object.__setattr__(self,'layer_triangles',MappingProxyType(
                {k:readonly(k,v,self.mesh.num_triangles,True) for k,v in self.layer_triangles.items()}))
        if self.core_triangles is not None:
            object.__setattr__(self,'core_triangles',MappingProxyType(
                {k:readonly(k,v,self.mesh.num_triangles) for k,v in self.core_triangles.items()}))

    def impedance(self, frequency, *, conductivity, relative_permeability=1.0, keep_fields=False):
        return conductor_impedance(self.mesh,frequency,signals=self.signals,ground=self.ground,
            magnetic_boundary=self.magnetic_boundary,conductivity=conductivity,
            relative_permeability=relative_permeability,keep_fields=keep_fields)


def skin_depth_metal_size(max_frequency, conductivity, relative_permeability=1.0, *,
                          fraction=SKIN_DEPTH_FRACTION):
    """Target metal_size (m): fraction times the skin depth at max_frequency (Hz).

    conductivity (S/m) and relative_permeability are positive scalars or arrays;
    the largest product, the thinnest skin depth, is used. The skin depth is
    sqrt(2/(omega*mu*sigma)). The default fraction 0.6 keeps the actual edges of a
    mesh_conductor_section mesh, about 1.25 times its target, inside the impedance
    solve's gate (every metal edge at most one skin depth). It is a resolution
    gate, not a convergence result: refine and compare as before.
    """
    f = _scalar('max_frequency',max_frequency)
    sigma = np.asarray(conductivity,dtype=float)
    mu_r = np.asarray(relative_permeability,dtype=float)
    if (sigma.size == 0 or mu_r.size == 0 or not np.all(np.isfinite(sigma)) or np.any(sigma <= 0)
            or not np.all(np.isfinite(mu_r)) or np.any(mu_r <= 0)):
        raise ValueError('conductivity and relative_permeability must be positive and finite')
    fraction = _scalar('fraction',fraction)
    if fraction > 1:
        raise ValueError('fraction must be in (0, 1]: the impedance solve refuses edges above one skin depth')
    depth = np.sqrt(2/(2*np.pi*f*mu_0*float(np.max(mu_r))*float(np.max(sigma))))
    if not np.isfinite(depth) or depth <= 0:
        raise ValueError('the skin depth is not representable for these inputs')
    return float(fraction*depth)


def _metal_cores(section, metal_cores):
    """Validate and copy strict core polygons without constructing a mesh."""
    cores = {}
    if metal_cores is not None:
        if not isinstance(metal_cores,Mapping):
            raise ValueError('metal_cores must map trace names to core polygon vertices')
        traces = {trace.name:trace for trace in section.traces}
        if not set(metal_cores) <= set(traces):
            raise ValueError('metal core names must identify existing traces')
        for name,vertices in metal_cores.items():
            core = PolygonTrace(name,vertices)
            outer = trace_shape(traces[name])
            if not outer.contains(core._shape) or not outer.boundary.disjoint(core._shape):
                raise ValueError('metal core must lie strictly inside its trace without boundary contact')
            cores[name] = core
    return cores


_PLATES = {'_bottom':'bottom plate','_top':'top plate'}


def _coincidence_hint(solids, layer_heights, dielectric_interfaces, faces, bounds, tol):
    """Describe distinct construction coordinates closer than the merge distance, or ''."""
    named = ([(f"layer boundary {k}","y",float(v)) for k,v in enumerate(layer_heights)]
             if dielectric_interfaces else [])
    for trace in solids:
        if isinstance(trace,PolygonTrace):
            continue
        label = _PLATES.get(trace.name) or (
            ('left' if trace.x < 0 else 'right')+' side plate' if trace.name == '_side'
            else f"trace {trace.name!r}")
        y0,y1 = faces(trace)
        named += [(f"{label} bottom","y",float(y0)),(f"{label} top","y",float(y1)),
                  (f"{label} left edge","x",float(trace.xmin)),(f"{label} right edge","x",float(trace.xmax))]
    xmin,ymin,xmax,ymax = bounds
    named += [("magnetic box left","x",float(xmin)),("magnetic box right","x",float(xmax)),
              ("magnetic box bottom","y",float(ymin)),("magnetic box top","y",float(ymax))]
    rule = ("With dielectric_interfaces=True and rectangular or tapered traces without metal "
            "cores, a trace face within that distance of an inner layer boundary is placed on "
            "the boundary; these coordinates are not covered by that rule.")
    return coincidence_message(
        close_coordinates(named,tol),tol,"the magnetic box diagonal, padding included",
        "Make such coordinates exactly equal (for example, compute a trace y from the layer "
        "thicknesses it sits on) or separate them by more than that distance.",rule)


def _point_limit_hint(solids, values, grade, bounds):
    """Say which setting drives a volume mesh that passed meshine's point limit."""
    xmin,ymin,xmax,ymax = bounds
    metal = sum(float(trace_shape(trace).area) for trace in solids)
    plates = sum(float(trace_shape(trace).area) for trace in solids if trace.name in ('_bottom','_top','_side'))
    size = values['metal_size']
    rule = values.get('metal_size_rule')
    origin = (f" metal_size is {rule['fraction']:g} skin depths at max_frequency {rule['max_frequency']:.4g} Hz;"
              " a lower max_frequency gives a larger metal_size." if rule else "")
    plate = ""
    if plates > 0.5*metal:
        plate = (f" The box-ground plates are {100*plates/metal:.0f} % of the metal area (each as wide as"
                 f" the section, {values['ground_thickness']:.4g} m thick), and every plate triangle has"
                 " the target metal_size too: a thinner ground_thickness or a narrower section width"
                 " shrinks them first. A plate several skin depths thick at the lowest frequency of"
                 " interest carries its current within those depths, so check R and L against a"
                 " thicker plate before relying on a thinner one. Or describe the return conductor as"
                 " ground traces instead of a full-width plate.")
    return (f"SIPI: this conductor volume mesh needs more points than the mesher allows, with "
            f"metal_size {size:.4g} m, far_size {values['far_size']:.4g} m, grade {grade:g}, "
            f"min_angle {values['min_angle']:g}, ground_thickness "
            f"{values['ground_thickness']:.4g} m, padding {values['padding']:.4g} m and a "
            f"{xmax-xmin:.4g} m x {ymax-ymin:.4g} m magnetic box. Every metal triangle, plates "
            f"included, has the target metal_size: the metal area is {metal:.4g} m^2, "
            f"{metal/size**2:.4g} times metal_size**2, and the point count grows with that "
            "ratio and with the box area / far_size**2 away from the metal. To fit, raise "
            "metal_size first, checking that max_edge_over_skin_depth stays at most 1 at the "
            "highest frequency (the impedance solve refuses larger metal edges); then raise "
            "far_size or grade; reduce ground_thickness or padding only after checking their "
            "effect on R and L."+origin+plate)


def mesh_conductor_section(section, *, ground_thickness, padding, metal_size=None,
                           far_size, grade=.2, min_angle=28.0,
                           dielectric_interfaces=False, metal_cores=None,
                           max_frequency=None, conductivity=None, relative_permeability=1.0):
    """Build a conforming volume mesh including finite trace/reference metal.

    Finite rectangular, centred tapered and simple polygon traces are supported.
    Bottom/top plates have the section width and extend out of its dielectric
    box; side grounds extend outward and join horizontal plates without overlap.
    Ground traces and all plates form one common longitudinal reference group.
    The magnetic box extends padding beyond every side of that construction.

    metal_size and far_size are target edge sizes (m), not an error estimate. The
    diffusion solver independently checks the actual metal edges against skin
    depth; they reach about 1.25 times metal_size. metal_size=None takes it from
    the skin depth instead: give max_frequency (Hz, the highest frequency the
    mesh will be solved at), conductivity (S/m) and optionally
    relative_permeability, and it is skin_depth_metal_size of them (0.6 skin
    depths). These three are used only for that rule and are refused with an
    explicit metal_size; the impedance solve still takes its own conductivity. Permeability follows conductor_impedance; dielectric eps is not used.
    dielectric_interfaces=True also resolves the finite dielectric box/layers
    and records their triangle sets; the exterior remains nonconducting space.
    Optional metal_cores maps existing trace names to simple polygon vertices
    strictly inside that trace. These interfaces split material regions while
    retaining one current group for the whole conductor. The trace is the
    finished outer metal boundary; no plating thickness is inferred.
    """
    if type(dielectric_interfaces) is not bool:
        raise ValueError('dielectric_interfaces must be boolean')
    if not isinstance(section,CrossSection):
        raise TypeError('section must be a CrossSection')
    rule = None
    if metal_size is None:
        if max_frequency is None or conductivity is None:
            raise ValueError('give metal_size, or metal_size=None with max_frequency and conductivity '
                             '(0.6 skin depths at max_frequency)')
        metal_size = skin_depth_metal_size(max_frequency,conductivity,relative_permeability)
        rule = MappingProxyType(dict(max_frequency=float(max_frequency),fraction=SKIN_DEPTH_FRACTION))
    elif (max_frequency is not None or conductivity is not None
          or not (np.ndim(relative_permeability) == 0 and relative_permeability == 1.0)):
        raise ValueError('max_frequency, conductivity and relative_permeability choose metal_size; '
                         'pass them with metal_size=None, not with an explicit metal_size')
    values = {k:_scalar(k,v) for k,v in dict(ground_thickness=ground_thickness,
              padding=padding,metal_size=metal_size,far_size=far_size,min_angle=min_angle).items()}
    if rule is not None:
        values['metal_size_rule'] = rule
    grade = _scalar('grade',grade,zero=True)
    if values['far_size'] < values['metal_size'] or values['min_angle'] >= 34:
        raise ValueError('need far_size >= metal_size and 0 < min_angle < 34')
    if any(trace.thickness <= 0 for trace in section.traces):
        raise ValueError('volume current diffusion requires finite-thickness traces')
    cores = _metal_cores(section,metal_cores)
    thickness,padding,metal_size,far_size,min_angle = (
        values[k] for k in ('ground_thickness','padding','metal_size','far_size','min_angle'))
    w,h = section.width,section.height
    solids = list(section.traces)
    bottom,top = section.bottom == 'ground',section.top == 'ground'
    low,high = -thickness if bottom else 0., h+thickness if top else h
    if bottom:
        solids.append(Trace('_bottom',0,w,-thickness,thickness,ground=True))
    if top:
        solids.append(Trace('_top',0,w,h,thickness,ground=True))
    sides = []
    if section.sides == 'ground':
        # low + (high - low) can round an ulp off high, which leaves a sliver
        # below the merge distance that meshine refuses. The side plates are
        # then meshed to end exactly on high (slabs: their top face; polygon
        # domains: an exact rectangle). Plates that already end on high are kept.
        for side in (-1,1):
            plate = Trace('_side',side*(w+thickness)/2,thickness,low,high-low,ground=True)
            if plate.y1 != high and (section.polygonal or cores):
                plate = PolygonTrace('_side',[(plate.xmin,low),(plate.xmax,low),
                                              (plate.xmax,high),(plate.xmin,high)],ground=True)
            sides.append(plate)
    solids += sides
    if not any(trace.ground for trace in solids):
        raise ValueError('at least one finite reference conductor is required')
    names = tuple(trace.name for trace in solids if not trace.ground)
    if not names:
        raise ValueError('at least one signal conductor is required')
    identifiers = {name:f'signal-{i}' for i,name in enumerate(names)}
    xmin = min(-w/2,*(trace.xmin for trace in solids))-padding
    xmax = max(w/2,*(trace.xmax for trace in solids))+padding
    ymin,ymax = low-padding,high+padding
    layer_heights = np.r_[0.,np.cumsum([layer.thickness for layer in section.layers])]
    merge = merge_distance(np.hypot(xmax-xmin,ymax-ymin))
    polygonal = section.polygonal or bool(cores)

    def faces(trace):
        """Bottom and top y at which a slab-built solid is meshed.

        With the layers resolved, a rectangular or tapered face strictly within
        the merge distance of an inner layer boundary would leave a refused
        sliver slab; it is placed on the boundary, as in CrossSection.
        """
        if polygonal:
            return trace.y,trace.y1
        if any(trace is plate for plate in sides):
            return trace.y,high
        if not dielectric_interfaces:
            return trace.y,trace.y1
        return tuple(snap(y,layer_heights[1:-1],merge) for y in (trace.y,trace.y1))

    ys = {ymin,ymax,*(y for trace in solids for y in faces(trace))}
    if dielectric_interfaces:
        ys.update(layer_heights)
    ys = sorted(ys)
    domain = Domain(size=far_size)
    tolerance = 1e-12*max(xmax-xmin,ymax-ymin)

    def region(name,left,right,y0,y1):
        widths = np.asarray(right)-left
        if np.min(widths) < -tolerance:
            raise ValueError('metal regions overlap in the magnetic construction')
        if np.max(widths) <= tolerance:
            return
        domain.add_region(name,[(left[0],y0),(right[0],y0),(right[1],y1),(left[1],y1)],
                          size=metal_size if name == 'reference' or name.startswith('signal-') else far_size)

    def space(left,right,y0,y1):
        midpoint = (y0+y1)/2
        if not dielectric_interfaces or midpoint < 0 or midpoint >= h:
            region('space',left,right,y0,y1)
            return
        layer = int(np.searchsorted(layer_heights,midpoint,side='right')-1)
        for lower,upper,name in ((-np.inf,-w/2,'space'),
                                 (-w/2,w/2,f'dielectric-{layer}'),
                                 (w/2,np.inf,'space')):
            lo,hi = np.maximum(left,lower),np.minimum(right,upper)
            if np.max(hi-lo) > tolerance:
                region(name,lo,hi,y0,y1)

    if polygonal:
        domain = polygon_domain(section, far_size, solids=solids, metal_size=metal_size,
                                bounds=(xmin,ymin,xmax,ymax),
                                dielectric_interfaces=dielectric_interfaces,
                                metal_cores={i:cores[t.name]._shape for i,t in enumerate(section.traces)
                                             if t.name in cores})
    else:
        # Slabs preserve all polygon interfaces, including tapered faces and plate
        # T-junctions. Unlike holes, the metal interiors are themselves regions.
        for y0,y1 in zip(ys[:-1],ys[1:]):
            midpoint = (y0+y1)/2
            active = sorted((trace for trace in solids if faces(trace)[0] < midpoint < faces(trace)[1]),
                            key=lambda t:t.x)
            left = np.array([xmin,xmin])
            for trace in active:
                halfwidth = trace.width_at(np.array([y0,y1]))/2
                lo,hi = trace.x-halfwidth,trace.x+halfwidth
                space(left,lo,y0,y1)
                region('reference' if trace.ground else identifiers[trace.name],lo,hi,y0,y1)
                left = hi
            space(left,np.array([xmax,xmax]),y0,y1)

    def size_fn(x,y):
        distance = np.min(np.stack([trace.distance(x,y) for trace in solids]),axis=0)
        return np.minimum(metal_size+grade*distance,far_size)

    with explained(lambda: _coincidence_hint(solids,layer_heights,dielectric_interfaces,faces,
                                             (xmin,ymin,xmax,ymax),merge),
                   lambda: _point_limit_hint(solids,values,grade,(xmin,ymin,xmax,ymax))):
        generated = generate(domain,'outer',size_fn=size_fn,min_angle=min_angle,candidate_order='stable')
    mesh = from_mesher(generated)
    labels = np.asarray(mesh.region_names)[mesh.regions]
    if section.polygonal or cores:
        signals = {trace.name:np.flatnonzero(np.isin(labels,[f'__sipi_metal_{i}',f'__sipi_core_{i}']))
                   for i,trace in enumerate(solids) if not trace.ground}
        ground = np.flatnonzero(np.isin(labels,[label for i,t in enumerate(solids) if t.ground
                                               for label in (f'__sipi_metal_{i}',f'__sipi_core_{i}')]))
        layers = ({material.name:np.flatnonzero(labels == f'__sipi_dielectric_{i}')
                   for i,material in enumerate(section.materials)} if dielectric_interfaces else None)
    else:
        signals = {name:np.flatnonzero(labels == identifier) for name,identifier in identifiers.items()}
        ground = np.flatnonzero(labels == 'reference')
        layers = ({layer.name:np.flatnonzero(labels == f'dielectric-{i}')
                   for i,layer in enumerate(section.layers)} if dielectric_interfaces else None)
    settings = dict(values,grade=grade,dielectric_interfaces=dielectric_interfaces)
    core_ids = None
    if cores:
        settings['metal_cores'] = MappingProxyType({name:core.vertices for name,core in cores.items()})
        core_ids = {t.name:np.flatnonzero(labels == f'__sipi_core_{i}')
                    for i,t in enumerate(section.traces) if t.name in cores}
    return MeshedConductors(mesh,signals,ground,mesh.boundary['outer'],settings,layers,core_ids)
