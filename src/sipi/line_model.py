# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""One reproducible input for geometry, materials, RLGC and uniform-line S.

The constitutive models keep their own validity limits. A document is not a
claim that quasi-TEM, surface perturbation or a material fit applies physically.
"""
from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

import numpy as np

from ._validation import _json_loads
from .document import CrossSectionDocument, _keys, _unique_object
from .dielectric import (DielectricSweep, dielectric_from_dict, dielectric_to_dict,
                         _material_samples, _dispersive_from_mesh)
from .conductor import ConductorLoss, _surface_samples, _surface_from_mesh
from .boundary_conductor import (SurfaceMetal, LayeredSurfaceMetal, BoundaryConductorLoss,
                                 _boundary_samples, _boundary_from_mesh)
from .layered_metal import MetalLayer
from .face_conductor import (TraceFaceMetals, ReferenceSurfaceMetals, FaceConductorLoss,
                             _face_samples, _face_from_mesh)
from .roughness import CausalHuray, GroissRMS, CannonballHuray
from .network import LineNetwork, _frequencies, _scalar, rlgc_network

__all__ = ['TransmissionLineDocument', 'TransmissionLineResult']


def _roughness(value):
    if not isinstance(value, dict):
        raise ValueError('roughness must explicitly select smooth, hammerstad, groiss, causal-huray or cannonball-huray')
    kind = value.get('kind')
    if kind == 'smooth':
        _keys(value, ('kind',), where='roughness')
        return {'kind':'smooth'}, 0.0, None
    if kind == 'hammerstad':
        _keys(value, ('kind','rms_m'), where='roughness')
        rms = _scalar('rms_m',value['rms_m'],zero=True)
        return {'kind':kind,'rms_m':rms}, rms, None
    if kind == 'causal-huray':
        _keys(value, ('kind','radii_m','surface_ratios'), where='roughness')
        model = CausalHuray(value['radii_m'],value['surface_ratios'])
        return dict(kind=kind,radii_m=list(model.radii_m),
                    surface_ratios=list(model.surface_ratios)), 0.0, model
    if kind == 'groiss':
        _keys(value, ('kind','rms_m'), where='roughness')
        model = GroissRMS(value['rms_m'])
        return dict(kind=kind, rms_m=model.rms_m), 0.0, model
    if kind == 'cannonball-huray':
        _keys(value, ('kind', 'rz_10point_m'), where='roughness')
        model = CannonballHuray(value['rz_10point_m'])
        return dict(kind=kind, rz_10point_m=model.rz_10point_m), 0.0, model
    raise ValueError('unknown roughness kind')


def _surface_metal(record, schema):
    if isinstance(record, dict) and record.get('kind') == 'layered':
        if schema != 'sipi.transmission-line/7':
            raise ValueError('layered surface metal requires transmission-line/7')
        _keys(record, ('kind', 'conductivity', 'relative_permeability', 'coatings'), where='layered surface metal')
        if not isinstance(record['coatings'], list) or len(record['coatings']) > 32:
            raise ValueError('coatings must be an explicit outside-in list of at most 32 layers')
        layers = []
        for layer in record['coatings']:
            _keys(layer, ('thickness_m', 'conductivity', 'relative_permeability'), where='metal coating')
            layers.append(MetalLayer(**layer))
        out = LayeredSurfaceMetal(record['conductivity'], record['relative_permeability'], coatings=layers)
        return out, dict(kind='layered', conductivity=out.conductivity,
            relative_permeability=out.relative_permeability,
            coatings=[dict(thickness_m=layer.thickness_m, conductivity=layer.conductivity,
                           relative_permeability=layer.relative_permeability) for layer in out.coatings])
    _keys(record, ('conductivity', 'relative_permeability', 'roughness'), where='surface metal')
    rough, rms, model = _roughness(record['roughness'])
    out = SurfaceMetal(record['conductivity'], record['relative_permeability'], rms, model)
    return out, dict(conductivity=out.conductivity,
                     relative_permeability=out.relative_permeability, roughness=rough)


def _ground_reference_metal(value, schema):
    if not isinstance(value, dict) or value.get('kind') != 'faces':
        return _surface_metal(value, schema)
    if schema not in ('sipi.transmission-line/6', 'sipi.transmission-line/7'):
        raise ValueError('ground trace faces require transmission-line/6 or /7')
    names = ('bottom', 'top', 'left', 'right')
    _keys(value, ('kind', *names), where='ground trace face metals')
    parsed = {name: _surface_metal(value[name], schema) for name in names}
    model = TraceFaceMetals(**{name: pair[0] for name, pair in parsed.items()})
    return model, dict(kind='faces', **{name: pair[1] for name, pair in parsed.items()})


def _reference_metal(value, *, faces, schema):
    if not isinstance(value, dict) or value.get('kind') != 'surfaces':
        return _surface_metal(value, schema)
    if not faces or schema not in ('sipi.transmission-line/5', 'sipi.transmission-line/6', 'sipi.transmission-line/7'):
        raise ValueError('reference surfaces require surface-faces in transmission-line/5, /6 or /7')
    _keys(value, ('kind', 'bottom', 'top', 'sides', 'conductors'), where='reference surfaces')
    if not isinstance(value['conductors'], dict):
        raise ValueError('reference conductors must be an object keyed by ground trace name')
    models, records = {}, dict(kind='surfaces')
    for name in ('bottom', 'top', 'sides'):
        models[name], records[name] = ((None, None) if value[name] is None else _surface_metal(value[name], schema))
    pairs = {name: _ground_reference_metal(metal, schema) for name, metal in value['conductors'].items()}
    models['conductors'] = {name: pair[0] for name, pair in pairs.items()}
    records['conductors'] = {name: pair[1] for name, pair in pairs.items()}
    return ReferenceSurfaceMetals(**models), records


def _conductor(value, section, frequency, schema):
    if not isinstance(value, dict):
        raise ValueError('conductor must explicitly select perfect, surface, surface-boundaries or surface-faces')
    kind = value.get('kind')
    if kind == 'perfect':
        _keys(value, ('kind',), where='conductor')
        return {'kind':'perfect'}, None
    if kind in ('surface-boundaries', 'surface-faces'):
        faces = kind == 'surface-faces'
        if faces and schema not in ('sipi.transmission-line/4', 'sipi.transmission-line/5',
                                    'sipi.transmission-line/6', 'sipi.transmission-line/7'):
            raise ValueError('surface-faces requires transmission-line/4, /5, /6 or /7')
        if not faces and schema not in ('sipi.transmission-line/3', 'sipi.transmission-line/4',
                                        'sipi.transmission-line/5', 'sipi.transmission-line/6', 'sipi.transmission-line/7'):
            raise ValueError('surface-boundaries requires transmission-line/3, /4, /5, /6 or /7')
        _keys(value, ('kind', 'conductors', 'reference', 'ground_thickness'), where='boundary surface conductor')
        if not isinstance(value['conductors'], dict):
            raise ValueError('conductors must be an object keyed by signal name')
        models, records = {}, {}
        for name, record in value['conductors'].items():
            if faces:
                face_names = ('bottom', 'top', 'left', 'right')
                _keys(record, face_names, where='signal face metals')
                parsed = {face: _surface_metal(record[face], schema) for face in face_names}
                models[name] = TraceFaceMetals(**{face: pair[0] for face, pair in parsed.items()})
                records[name] = {face: pair[1] for face, pair in parsed.items()}
            else:
                models[name], records[name] = _surface_metal(record, schema)
        reference, reference_record = _reference_metal(value['reference'], faces=faces, schema=schema)
        thickness = _scalar('ground_thickness', value['ground_thickness'])
        samples = (_face_samples if faces else _boundary_samples)(section, frequency, models, reference, thickness)
        return dict(kind=kind, conductors=records, reference=reference_record,
                    ground_thickness=thickness), samples
    if kind != 'surface':
        raise ValueError('conductor.kind must be perfect, surface, surface-boundaries or surface-faces')
    roughness_key = 'roughness_rms' if schema == 'sipi.transmission-line/1' else 'roughness'
    _keys(value, ('kind','conductivity','ground_thickness','relative_permeability',roughness_key),
          where='conductor')
    cleaned = {'kind':'surface'}
    for key in ('conductivity','ground_thickness','relative_permeability'):
        cleaned[key] = _scalar('conductor.'+key, value[key])
    if roughness_key == 'roughness_rms':
        rms = _scalar('conductor.roughness_rms',value['roughness_rms'],zero=True)
        cleaned['roughness_rms'], model = rms, None
    else:
        cleaned['roughness'], rms, model = _roughness(value['roughness'])
    samples = _surface_samples(section, frequency, cleaned['conductivity'],
        cleaned['ground_thickness'], cleaned['relative_permeability'], rms, model)
    return cleaned, samples


def _frozen(value):
    out = np.array(value, dtype=float, copy=True)
    out.setflags(write=False)
    return out


@dataclass(frozen=True)
class TransmissionLineResult:
    """A shared-mesh solve with retained inputs and extraction diagnostics.

    R/L/G/C properties are (F,N,N) SI matrices. A perfect conductor explicitly
    selects R=0 and internal L=0. A supplied result object is not a validation
    certificate; these fields retain the outputs of the actual extraction APIs.
    """
    dielectric: DielectricSweep
    conductor: ConductorLoss | BoundaryConductorLoss | FaceConductorLoss | None
    network: LineNetwork
    input_json: str
    mesh_settings: Mapping

    def __post_init__(self):
        object.__setattr__(self, 'mesh_settings', MappingProxyType(dict(self.mesh_settings)))

    @property
    def frequency(self):
        return self.dielectric.frequency

    @property
    def names(self):
        return self.dielectric.names

    @property
    def R(self):
        if self.conductor is not None:
            return self.conductor.R
        return _frozen(np.zeros_like(self.dielectric.C))

    @property
    def L(self):
        internal = 0 if self.conductor is None else self.conductor.L_internal
        return _frozen(np.broadcast_to(self.dielectric.L, self.dielectric.C.shape)+internal)

    @property
    def G(self):
        return _frozen(self.dielectric.G)

    @property
    def C(self):
        return self.dielectric.C

    def propagation(self):
        """Positive-frequency single/symmetric-pair traveling-wave diagnostics.

        General asymmetric modes and DC are rejected; no new field solve occurs.
        """
        from .propagation import rlgc_propagation
        return rlgc_propagation(self.frequency,R=self.R,L=self.L,G=self.G,C=self.C)

    def characteristic(self):
        """Full conductor-coordinate forward-wave matrices; no new field solve."""
        from .characteristic import rlgc_characteristic
        return rlgc_characteristic(self.frequency,R=self.R,L=self.L,G=self.G,C=self.C,names=self.names)

    def modes(self):
        """Distinct tracked forward modes and power losses; no new field solve."""
        from .modes import rlgc_modes
        return rlgc_modes(self.frequency,R=self.R,L=self.L,G=self.G,C=self.C,names=self.names)


class TransmissionLineDocument:
    """Strict sipi.transmission-line/1 through /7; no file I/O or implicit metal.

    cross_section is a CrossSectionDocument. materials maps existing layer and local-region
    names to supported dielectric model objects; other layers stay constant.
    conductor is an explicit {'kind':'perfect'} or a complete surface record.
    Geometry mesh defaults are resolved and saved at construction. Accessors
    return fresh inputs; mutating caller dictionaries cannot change the solve.
    Version 1 remains the constructor default; version 2 explicitly selects a
    roughness object instead of the legacy surface roughness_rms field.
    Version 3 also permits separate signal/reference surface metals.
    Version 4 additionally permits four signal-face laws and one reference law.
    Version 5 also permits explicit reference-plane/wall/ground-trace laws.
    Version 6 additionally permits four laws per finite ground trace.
    Version 7 also permits explicit planar coatings in boundary/face materials.
    """
    def __init__(self, cross_section, frequency, *, materials, conductor, length, z_ref=50.0,
                 schema='sipi.transmission-line/1'):
        if not isinstance(cross_section, CrossSectionDocument):
            raise TypeError('cross_section must be a CrossSectionDocument')
        if not isinstance(materials, Mapping):
            raise ValueError('materials must map layer names to dielectric models')
        data = dict(schema=schema, cross_section=cross_section.to_dict(),
            frequency_hz=_frequencies(frequency).tolist(),
            materials={k:dielectric_to_dict(v) for k,v in materials.items()},
            conductor=conductor, length_m=length, reference_ohms=z_ref)
        self._data = self._validate(data)

    @staticmethod
    def _validate(data):
        _keys(data, ('schema','cross_section','frequency_hz','materials','conductor',
                     'length_m','reference_ohms'), where='transmission line')
        if data['schema'] not in ('sipi.transmission-line/1','sipi.transmission-line/2',
                                  'sipi.transmission-line/3','sipi.transmission-line/4',
                                  'sipi.transmission-line/5','sipi.transmission-line/6',
                                  'sipi.transmission-line/7'):
            raise ValueError('unsupported transmission-line schema')
        doc = CrossSectionDocument.from_dict(data['cross_section'])
        section = doc.section
        # Store resolved geometry settings so future defaults do not change the input.
        geometry = doc.to_dict()
        geometry['mesh'] = section.mesh_settings(**doc.mesh_options)
        doc = CrossSectionDocument.from_dict(geometry)
        f = _frequencies(data['frequency_hz'])
        length = _scalar('length_m',data['length_m'],zero=True)
        reference = _scalar('reference_ohms',data['reference_ohms'])
        if not isinstance(data['materials'],dict):
            raise ValueError('materials must be an object keyed by layer name')
        materials = {name:dielectric_from_dict(value) for name,value in data['materials'].items()}
        _material_samples(section,f,materials)  # Includes table range, before meshing.
        conductor, _ = _conductor(data['conductor'],section,f,data['schema'])
        return dict(schema=data['schema'], cross_section=doc.to_dict(),
            frequency_hz=f.tolist(), materials={k:dielectric_to_dict(v) for k,v in materials.items()},
            conductor=conductor, length_m=length, reference_ohms=reference)

    @classmethod
    def from_dict(cls, data):
        out = cls.__new__(cls)
        out._data = cls._validate(data)
        return out

    @classmethod
    def loads(cls, text):
        def reject(value):
            raise ValueError(f'nonfinite JSON number: {value}')
        return cls.from_dict(_json_loads(text,object_pairs_hook=_unique_object,parse_constant=reject))

    def dumps(self):
        """Canonical input JSON; never writes a file or stores computed results."""
        return json.dumps(self._data,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)

    def to_dict(self):
        return json.loads(self.dumps())

    @property
    def cross_section(self):
        return CrossSectionDocument.from_dict(self.to_dict()['cross_section'])

    def analyze(self):
        """Mesh once, extract matched RLGC and propagate the uniform line."""
        data = self.to_dict()
        doc = CrossSectionDocument.from_dict(data['cross_section'])
        section = doc.section
        materials = {k:dielectric_from_dict(v) for k,v in data['materials'].items()}
        f, samples = _material_samples(section,data['frequency_hz'],materials)
        _, metal_samples = _conductor(data['conductor'],section,f,data['schema'])
        meshed = section.mesh(**doc.mesh_options)
        if metal_samples is None:
            loss = None
        elif data['conductor']['kind'] == 'surface-faces':
            loss = _face_from_mesh(meshed, *metal_samples)
        elif data['conductor']['kind'] == 'surface-boundaries':
            loss = _boundary_from_mesh(meshed, *metal_samples)
        else:
            loss = _surface_from_mesh(meshed, *metal_samples)
        c0 = None if loss is None else loss.factors.C0
        dielectric = _dispersive_from_mesh(meshed,f,samples,c0=c0)
        resistance = np.zeros_like(dielectric.C) if loss is None else loss.R
        inductance = dielectric.L if loss is None else dielectric.L+loss.L_internal
        net = rlgc_network(f,R=resistance,L=inductance,G=dielectric.G,C=dielectric.C,
                          length=data['length_m'],z_ref=data['reference_ohms'],names=dielectric.names)
        return TransmissionLineResult(dielectric,loss,net,self.dumps(),doc.mesh_options)
