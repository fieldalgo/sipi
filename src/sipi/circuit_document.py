# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Versioned, self-contained inputs from line extraction to terminal response.

No file I/O, implicit port mapping, network access or executable expressions.
Existing extraction and termination validity checks remain in force.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import re

import numpy as np

from ._validation import _json_loads
from ._validation import _keys, _unique_object, _json_copy
from .network import LineNetwork, rlgc_network
from .termination import Crosstalk, TerminatedNetwork, loaded_crosstalk, terminate_network
from .touchstone import loads_touchstone

__all__ = ['CircuitDocument', 'CircuitResult']

_SCHEMAS = ('sipi.circuit/1', 'sipi.circuit/2', 'sipi.circuit/3', 'sipi.circuit/4', 'sipi.circuit/5',
            'sipi.circuit/6', 'sipi.circuit/7', 'sipi.circuit/8')
# Nested schemas that only newer container versions admit. Older containers
# keep refusing them, so a deployed reader never meets a document it rejects.
_LINE8 = 'sipi.transmission-line/8'
_LINE9 = 'sipi.transmission-line/9'
_LINES = (_LINE8, _LINE9)
_ASSEMBLY2 = 'sipi.network-assembly/2'
_TRANSFORMS3 = 'sipi.network-transforms/3'
_GATED = (_LINE8, _LINE9, _ASSEMBLY2, _TRANSFORMS3)
_CONTAINERS = ('circuit/2, network-assembly/2, network-transforms/3, network-band/2 '
               'or line-length-design/3')
# The second generation: transmission-line/10 and the containers that admit it.
# Each new container admits everything its predecessor admits; the earlier
# containers and their admitted sets above are unchanged.
_LINE10 = 'sipi.transmission-line/10'
_LINES_V2 = (*_LINES, _LINE10)
_ASSEMBLY3 = 'sipi.network-assembly/3'
_TRANSFORMS4 = 'sipi.network-transforms/4'
_GATED_V2 = (*_GATED, _LINE10, _ASSEMBLY3, _TRANSFORMS4)
_CONTAINERS_V2 = ('circuit/3, network-assembly/3, network-transforms/4, network-band/3 '
                  'or line-length-design/4')
_ADMIT = {'sipi.circuit/2': _GATED, 'sipi.circuit/3': _GATED_V2}
# Via documents and the container version that admits them form a third gate:
# network-assembly/4 admits everything network-assembly/3 admits plus vias;
# every other container version refuses them.
_VIA = 'sipi.via/1'
_DIFFERENTIAL_VIA = 'sipi.differential-via/1'
_VIAS = (_VIA, _DIFFERENTIAL_VIA)
_ASSEMBLY4 = 'sipi.network-assembly/4'
_VIA_GATED = (*_VIAS, _ASSEMBLY4)
# A fourth gate: the network-result kind (a stored network with its origin)
# and the container versions that admit it, each its predecessor plus that
# kind. Every version number of this generation is set here.
_RESULT = 'sipi.network-result'  # admit token of the kind, not a saved schema
_CIRCUIT4 = 'sipi.circuit/4'
_ASSEMBLY5 = 'sipi.network-assembly/5'
_TRANSFORMS5 = 'sipi.network-transforms/5'
_BAND4 = 'sipi.network-band/4'
_RESULT_GATED = (_RESULT, _ASSEMBLY5, _TRANSFORMS5)
_CONTAINERS_RESULT = 'circuit/4, network-assembly/5, network-transforms/5 or network-band/4'
# Containers of this generation also nest the newest assemblies (which may
# hold vias or results) and transformations.
_NEWEST_NESTED = (_ASSEMBLY4, _ASSEMBLY5, _TRANSFORMS5)
_ADMIT[_CIRCUIT4] = (*_GATED_V2, _RESULT, *_NEWEST_NESTED)
# A fifth gate: transmission-line/11 (per-face metals on the bottom-ground panel
# path) and the container versions that admit it, each the newest predecessor
# plus that line (and the new assembly and transformation versions where those
# nest). Every version number of this generation is set here.
_LINE11 = 'sipi.transmission-line/11'
_LINES_V3 = (*_LINES_V2, _LINE11)
_CIRCUIT5 = 'sipi.circuit/5'
_ASSEMBLY6 = 'sipi.network-assembly/6'
_TRANSFORMS6 = 'sipi.network-transforms/6'
_BAND5 = 'sipi.network-band/5'
_LENGTH5 = 'sipi.line-length-design/5'
_LINE11_GATED = (_LINE11, _ASSEMBLY6, _TRANSFORMS6)
_CONTAINERS_LINE11 = ('circuit/5, network-assembly/6, network-transforms/6, network-band/5 '
                      'or line-length-design/5')
_ADMIT[_CIRCUIT5] = (*_ADMIT[_CIRCUIT4], *_LINE11_GATED)
# A sixth gate: transmission-line/12 (corner-power face panels by default under
# a bottom ground) and the container versions that admit it, each the newest
# predecessor plus that line (and the new assembly and transformation versions
# where those nest). Every version number of this generation is set here.
_LINE12 = 'sipi.transmission-line/12'
_LINES_V4 = (*_LINES_V3, _LINE12)
_CIRCUIT6 = 'sipi.circuit/6'
_ASSEMBLY7 = 'sipi.network-assembly/7'
_TRANSFORMS7 = 'sipi.network-transforms/7'
_BAND6 = 'sipi.network-band/6'
_LENGTH6 = 'sipi.line-length-design/6'
_LINE12_GATED = (_LINE12, _ASSEMBLY7, _TRANSFORMS7)
_CONTAINERS_LINE12 = ('circuit/6, network-assembly/7, network-transforms/7, network-band/6 '
                      'or line-length-design/6')
_ADMIT[_CIRCUIT6] = (*_ADMIT[_CIRCUIT5], *_LINE12_GATED)
# A seventh gate: transmission-line/13 (three-level extrapolated corner-power
# face panels) and the container versions that admit it, built as the sixth.
_LINE13 = 'sipi.transmission-line/13'
_LINES_V5 = (*_LINES_V4, _LINE13)
_CIRCUIT7 = 'sipi.circuit/7'
_ASSEMBLY8 = 'sipi.network-assembly/8'
_TRANSFORMS8 = 'sipi.network-transforms/8'
_BAND7 = 'sipi.network-band/7'
_LENGTH7 = 'sipi.line-length-design/7'
_LINE13_GATED = (_LINE13, _ASSEMBLY8, _TRANSFORMS8)
_CONTAINERS_LINE13 = ('circuit/7, network-assembly/8, network-transforms/8, network-band/7 '
                      'or line-length-design/7')
_ADMIT[_CIRCUIT7] = (*_ADMIT[_CIRCUIT6], *_LINE13_GATED)
# An eighth gate: transmission-line/14 (optional metal bands of the bottom plane
# under corner-power face panels) and the container versions that admit it.
_LINE14 = 'sipi.transmission-line/14'
_LINES_V6 = (*_LINES_V5, _LINE14)
_CIRCUIT8 = 'sipi.circuit/8'
_ASSEMBLY9 = 'sipi.network-assembly/9'
_TRANSFORMS9 = 'sipi.network-transforms/9'
_BAND8 = 'sipi.network-band/8'
_LENGTH8 = 'sipi.line-length-design/8'
_LINE14_GATED = (_LINE14, _ASSEMBLY9, _TRANSFORMS9)
_CONTAINERS_LINE14 = ('circuit/8, network-assembly/9, network-transforms/9, network-band/8 '
                      'or line-length-design/8')
_ADMIT[_CIRCUIT8] = (*_ADMIT[_CIRCUIT7], *_LINE14_GATED)
_SHA256 = re.compile(r'[0-9a-f]{64}')
_NODE = re.compile(r'[A-Za-z0-9._:-]{1,128}')


def _gate(document, admit):
    schema = document.get('schema') if isinstance(document, dict) else None
    if schema in _GATED and schema not in admit:
        raise ValueError(f'nested {schema[5:]} requires {_CONTAINERS}')
    if schema in _GATED_V2 and schema not in admit:
        raise ValueError(f'nested {schema[5:]} requires {_CONTAINERS_V2}')
    if schema in _VIA_GATED and schema not in admit:
        raise ValueError(f'nested {schema[5:]} requires network-assembly/4')
    if schema in _RESULT_GATED and schema not in admit:
        raise ValueError(f'nested {schema[5:]} requires {_CONTAINERS_RESULT}')
    if schema in _LINE11_GATED and schema not in admit:
        raise ValueError(f'nested {schema[5:]} requires {_CONTAINERS_LINE11}')
    if schema in _LINE12_GATED and schema not in admit:
        raise ValueError(f'nested {schema[5:]} requires {_CONTAINERS_LINE12}')
    if schema in _LINE13_GATED and schema not in admit:
        raise ValueError(f'nested {schema[5:]} requires {_CONTAINERS_LINE13}')
    if schema in _LINE14_GATED and schema not in admit:
        raise ValueError(f'nested {schema[5:]} requires {_CONTAINERS_LINE14}')


def _touchstone(data, where):
    _keys(data, ('text', 'ports', 'port_names') if where != 'Touchstone network' else
          ('kind', 'text', 'ports', 'port_names'), where=where)
    if not isinstance(data['port_names'], list):
        raise ValueError('Touchstone port_names must be an explicit array')
    if (type(data['ports']) is not int or data['ports'] <= 0
            or len(data['port_names']) != data['ports']):
        raise ValueError('Touchstone ports must match the explicit names count')
    return loads_touchstone(data['text'], ports=data['ports'], port_names=data['port_names'])


def _network_input(data, *, admit=()):
    """Decode one saved network; ``admit`` lists gated nested schemas allowed here."""
    if not isinstance(data, dict):
        raise ValueError('network must be an object')
    kind = data.get('kind')
    if kind == 'rlgc':
        _keys(data, ('kind', 'frequency_hz', 'R', 'L', 'G', 'C', 'length_m',
                     'reference_ohms', 'names'), where='RLGC network')
        if not isinstance(data['names'], list):
            raise ValueError('RLGC names must be an explicit array')
        net = rlgc_network(data['frequency_hz'], R=data['R'], L=data['L'],
                           G=data['G'], C=data['C'], length=data['length_m'],
                           z_ref=data['reference_ohms'], names=data['names'])
        return net, data, net.frequency, net.port_names
    if kind == 'touchstone':
        net = _touchstone(data, 'Touchstone network')
        return net, data, net.frequency, net.port_names
    if kind == 'network-result':
        # A stored network and where it came from. The origin is recorded,
        # not verified; the network is read exactly as a Touchstone input.
        if _RESULT not in admit:
            raise ValueError(f'network-result requires {_CONTAINERS_RESULT}')
        _keys(data, ('kind', 'touchstone', 'provenance'), where='network-result input')
        net = _touchstone(data['touchstone'], 'network-result Touchstone')
        origin = data['provenance']
        _keys(origin, ('node', 'definition_sha256', 'request_id'), where='network-result provenance')
        if (not isinstance(origin['node'], str) or not _NODE.fullmatch(origin['node'])
                or any(not isinstance(origin[k], str) or not _SHA256.fullmatch(origin[k])
                       for k in ('definition_sha256', 'request_id'))):
            raise ValueError('network-result provenance needs a node ID and two SHA-256 hex digests')
        canonical = dict(kind=kind, touchstone={k: data['touchstone'][k] for k in ('text', 'ports', 'port_names')},
                         provenance={k: origin[k] for k in ('node', 'definition_sha256', 'request_id')})
        return net, canonical, net.frequency, net.port_names
    if kind == 'lumped-network':
        _keys(data, ('kind', 'document'), where='lumped network input')
        from .lumped import LumpedNetworkDocument
        doc = LumpedNetworkDocument.from_dict(data['document'])
        net = doc.analyze()
        return net, dict(kind=kind, document=doc.to_dict()), net.frequency, net.port_names
    if kind in ('transmission-line', 'volume-line'):
        _keys(data, ('kind', 'document'), where='line extraction network')
        _gate(data['document'], admit)
        if kind == 'transmission-line' and isinstance(data['document'], dict) \
                and data['document'].get('schema') in _LINES_V6:
            from .default_line import DefaultPanelTransmissionLineDocument
            doc = DefaultPanelTransmissionLineDocument.from_dict(data['document'])
        elif kind == 'transmission-line':
            from .line_model import TransmissionLineDocument
            doc = TransmissionLineDocument.from_dict(data['document'])
        else:
            from .volume_line import VolumeLineDocument
            doc = VolumeLineDocument.from_dict(data['document'])
        canonical = doc.to_dict()
        names = tuple(t.name for t in doc.cross_section.section.traces if not t.ground)
        ports = tuple('near:'+name for name in names) + tuple('far:'+name for name in names)
        return doc, dict(kind=kind, document=canonical), np.array(canonical['frequency_hz']), ports
    if kind == 'via':
        _keys(data, ('kind', 'document'), where='via network input')
        document = data['document']
        _gate(document, admit)
        schema = document.get('schema') if isinstance(document, dict) else None
        if schema not in _VIAS:
            raise ValueError('via network input needs a sipi.via/1 or sipi.differential-via/1 document')
        if schema == _VIA:
            from .via import ViaDocument as cls
            ports = ('entry', 'exit')
        else:
            from .via_pair import DifferentialViaDocument as cls, _PORTS as ports
        # Parsing checks the frequency samples against the via's f_max, so a
        # frequency above it is refused here, before any mesh, with its rule.
        doc = cls.from_dict(document)
        canonical = doc.to_dict()
        return doc, dict(kind=kind, document=canonical), np.array(canonical['frequency_hz']), ports
    if kind == 'network-transform':
        _keys(data, ('kind', 'document'), where='network transformation input')
        _gate(data['document'], admit)
        from .network_document import NetworkTransformDocument
        doc = NetworkTransformDocument.from_dict(data['document'])
        return doc, dict(kind=kind, document=doc.to_dict()), doc.frequency, doc.port_names
    if kind == 'network-assembly':
        _keys(data, ('kind', 'document'), where='network assembly input')
        _gate(data['document'], admit)
        from .assembly_document import NetworkAssemblyDocument
        doc = NetworkAssemblyDocument.from_dict(data['document'])
        return doc, dict(kind=kind, document=doc.to_dict()), doc.frequency, doc.port_names
    raise ValueError('unsupported network kind')


def _complex_value(value, count):
    explicit_complex = isinstance(value, dict)
    if explicit_complex:
        _keys(value, ('real', 'imag'), where='complex value')
        real, imag = value['real'], value['imag']
    else:
        real, imag = value, None
    def component(x):
        raw = np.asarray(x)
        if (raw.dtype.kind not in 'iuf' or not np.all(np.isfinite(raw))
                or any(isinstance(v, (bool, np.bool_)) for v in np.asarray(x, dtype=object).flat)
                or (raw.ndim != 0 and raw.shape != (count,))):
            raise ValueError('complex components need finite real scalars or frequency arrays')
        return np.array(raw, dtype=float)
    re = component(real)
    im = component(imag) if explicit_complex else np.zeros_like(re)
    if im.shape != re.shape:
        raise ValueError('real and imag must have the same shape')
    return re+1j*im, dict(real=re.tolist(), imag=im.tolist())


def _table(data, frequency, ports, *, passive=False):
    if not isinstance(data, dict):
        raise ValueError('source/load values must be objects keyed by port names')
    decoded, canonical = {}, {}
    for name, value in data.items():
        if name not in ports:
            raise ValueError(f'unknown network port: {name!r}')
        number, encoded = _complex_value(value, len(frequency))
        if passive and np.any(number.real < 0):
            raise ValueError('terminations require real part >= 0')
        decoded[name], canonical[name] = number, encoded
    return decoded, canonical


@dataclass(frozen=True)
class CircuitResult:
    """Circuit output with exact canonical input and optional line extraction.

    ``crosstalk`` is present only for a crosstalk excitation. ``extraction`` is
    the existing line result for a geometry-backed input, a transformation
    result for network-transform inputs, an assembly result for network-assembly,
    otherwise None.
    """
    input_json: str
    response: TerminatedNetwork
    crosstalk: Crosstalk | None
    extraction: object | None

    @property
    def network(self):
        return self.response.network


class CircuitDocument:
    """Strict sipi.circuit/1 or /2 input snapshot; SI units and peak phasors.

    Build from JSON-compatible dictionaries; complex numbers use {real,imag}.
    Construction validates all port names and counts without creating a mesh.
    Analyze keeps the nested model's mesh, material and skin-depth gates.
    Explicit version 2 has the same fields and also admits a nested
    transmission-line/8 or /9, network-assembly/2 or network-transforms/3;
    version 1 keeps refusing them. Version 3 also admits transmission-line/10,
    network-assembly/3 and network-transforms/4; versions 1 and 2 refuse them.
    Version 4 also admits network-result inputs. Version 5 also admits
    transmission-line/11, network-assembly/6 and network-transforms/6;
    versions 1 to 4 refuse them. Version 6 also admits transmission-line/12,
    network-assembly/7 and network-transforms/7; versions 1 to 5 refuse them.
    Version 7 also admits transmission-line/13, network-assembly/8 and
    network-transforms/8; versions 1 to 6 refuse them. Version 8 also admits
    transmission-line/14, network-assembly/9 and network-transforms/9;
    versions 1 to 7 refuse them.
    """
    def __init__(self, network, *, excitation, terminations, schema='sipi.circuit/1'):
        self._data = self._validate(dict(schema=schema, network=network,
                                         excitation=excitation, terminations=terminations))

    @staticmethod
    def _validate(data):
        # Copies before checking; callers cannot mutate nested documents afterward.
        data = _json_copy(data)
        _keys(data, ('schema', 'network', 'excitation', 'terminations'), where='circuit')
        if data['schema'] not in _SCHEMAS:
            raise ValueError('unsupported circuit schema')
        admit = _ADMIT.get(data['schema'], ())
        _, network, frequency, ports = _network_input(data['network'], admit=admit)
        excitation = data['excitation']
        if not isinstance(excitation, dict):
            raise ValueError('excitation must be an object')
        if excitation.get('kind') == 'sources':
            _keys(excitation, ('kind', 'voltages'), where='source excitation')
            decoded, canonical = _table(excitation['voltages'], frequency, ports)
            if not decoded:
                raise ValueError('sources excitation needs at least one named voltage')
            excitation = dict(kind='sources', voltages=canonical)
        elif excitation.get('kind') == 'crosstalk':
            keys = ('aggressor', 'near_victim', 'far_victim')
            _keys(excitation, ('kind', *keys), where='crosstalk excitation')
            names = [excitation[k] for k in keys]
            if (any(not isinstance(name, str) or name not in ports for name in names)
                    or len(set(names)) != 3):
                raise ValueError('crosstalk needs three distinct named network ports')
        else:
            raise ValueError('unsupported excitation kind')
        _, terminations = _table(data['terminations'], frequency, ports, passive=True)
        return dict(schema=data['schema'], network=network,
                    excitation=excitation, terminations=terminations)

    @classmethod
    def from_dict(cls, data):
        out = cls.__new__(cls)
        out._data = cls._validate(data)
        return out

    @classmethod
    def loads(cls, text):
        def reject(value):
            raise ValueError(f'nonfinite JSON number: {value}')
        return cls.from_dict(_json_loads(text, object_pairs_hook=_unique_object, parse_constant=reject))

    def dumps(self):
        return json.dumps(self._data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)

    def to_dict(self):
        return json.loads(self.dumps())

    def analyze(self):
        data = self.to_dict()
        admit = _ADMIT.get(data['schema'], ())
        source, _, frequency, ports = _network_input(data['network'], admit=admit)
        extraction = None if isinstance(source, LineNetwork) else source.analyze()
        network = source if extraction is None else extraction.network
        if tuple(network.port_names) != ports or not np.array_equal(network.frequency, frequency):
            raise ValueError('extraction changed the documented frequency or port order')
        terminations, _ = _table(data['terminations'], frequency, ports, passive=True)
        excitation = data['excitation']
        crosstalk = None
        if excitation['kind'] == 'sources':
            voltages, _ = _table(excitation['voltages'], frequency, ports)
            response = terminate_network(network, source_voltages=voltages, terminations=terminations)
        else:
            crosstalk = loaded_crosstalk(network, aggressor=excitation['aggressor'],
                near_victim=excitation['near_victim'], far_victim=excitation['far_victim'],
                terminations=terminations)
            response = crosstalk.response
        return CircuitResult(self.dumps(), response, crosstalk, extraction)
