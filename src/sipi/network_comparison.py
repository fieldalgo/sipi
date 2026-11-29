# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Saved measurement-to-model S-parameter comparison under explicit conditions.

The document records how a measured network and a model network were matched:
port correspondence, reference impedances, optional per-port delay removal,
frequency alignment, output basis, compared quantities, summary bands and
optional limits. Nothing is guessed: unmatched ports, unequal references
without an explicit renormalization, extrapolation and undefined dB/phase
values are rejected. Results are differences on stored samples only; they do
not establish causality, passivity, uncertainty or a fit.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math

import numpy as np

from .band import _metadata as _band_metadata
from .circuit_document import _GATED, _json_copy
from .document import _keys, _unique_object
from .network import LineNetwork, _real, _references

__all__ = ['NetworkComparisonDocument', 'NetworkComparisonResult']

_SCHEMA = 'sipi.network-comparison/1'
_MEASURED_KINDS = ('touchstone', 'rlgc', 'lumped-network')
_KINDS = {'complex': '1', 'magnitude_db': 'dB', 'phase_deg': 'deg', 'group_delay_s': 's'}
_PROVENANCE = ('label', 'file_name', 'sha256', 'instrument', 'date', 'notes')
_MIXED = ('d_near', 'd_far', 'c_near', 'c_far')


def _text(value, where, *, single_line=True, optional=False):
    if optional and value is None:
        return None
    if (not isinstance(value, str) or not value.strip()
            or (single_line and ('\n' in value or '\r' in value)) or len(value) > 4096):
        raise ValueError(f'{where} must be a nonempty{" single-line" if single_line else ""} string')
    return value


def _provenance(value, measured):
    if not isinstance(value, dict):
        raise ValueError('measured provenance must be an object with at least a label')
    _keys(value, ('label',), _PROVENANCE[1:], where='measured provenance')
    out = dict(label=_text(value['label'], 'provenance label'))
    for key in _PROVENANCE[1:]:
        if key in value:
            out[key] = _text(value[key], 'provenance '+key, single_line=key != 'notes')
    if 'sha256' in out:
        if measured['kind'] != 'touchstone':
            raise ValueError('provenance sha256 applies to Touchstone text only')
        if out['sha256'] != _sha256(measured['text']):
            raise ValueError('provenance sha256 does not match the UTF-8 Touchstone text')
    return out


def _sha256(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _receipt_network(record):
    """Rebuild the network a complete run receipt recorded; no recomputation."""
    from .execution_request import _canonical
    _keys(record, ('kind', 'receipt'), where='execution-receipt model')
    receipt = record['receipt']
    if not isinstance(receipt, dict) or receipt.get('schema') != 'sipi.execution-receipt/1':
        raise ValueError('model receipt must be a sipi.execution-receipt/1 object')
    _keys(receipt, ('schema', 'request', 'execution'), where='execution receipt')
    request, execution = receipt['request'], receipt['execution']
    _keys(request, ('schema', 'request_id', 'input_sha256', 'input', 'controls'), where='receipt request')
    if not isinstance(execution, dict) or execution.get('status') != 'complete':
        raise ValueError('model receipt must record a complete execution')
    if execution.get('input') != request['input']:
        raise ValueError('model receipt execution input differs from its request')
    input_json = json.dumps(request['input'], sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)
    envelope = dict(schema='sipi.execution-request/1', input=request['input'], controls=request['controls'])
    if (request['input_sha256'] != _sha256(input_json)
            or request['request_id'] != _sha256(_canonical(envelope))):
        raise ValueError('model receipt request identity does not match its input and controls')
    result = execution.get('result')
    network = result.get('network') if isinstance(result, dict) else None
    if not isinstance(network, dict):
        raise ValueError('model receipt result has no recorded network')
    _keys(network, ('frequency_hz', 'port_names', 'basis', 'reference_ohms', 's'), where='receipt network')
    s = network['s']
    if not isinstance(s, dict):
        raise ValueError('receipt network S must be a real/imag object')
    _keys(s, ('real', 'imag'), where='receipt network S')
    values = np.asarray(s['real'], dtype=float) + 1j*np.asarray(s['imag'], dtype=float)
    net = LineNetwork(network['frequency_hz'], values, network['reference_ohms'],
                      tuple(network['port_names']), network['basis'])
    return net, dict(kind='execution-receipt', receipt=_json_copy(receipt)), request['request_id']


def _source(value, *, measured):
    """Return (source, canonical, frequency, ports, references, receipt_id)."""
    if not isinstance(value, dict):
        raise ValueError('network must be an object')
    if measured and value.get('kind') not in _MEASURED_KINDS:
        raise ValueError('measured network must be touchstone, rlgc or lumped-network sample data')
    if not measured and value.get('kind') == 'execution-receipt':
        net, canonical, receipt_id = _receipt_network(value)
        return net, canonical, net.frequency, net.port_names, net.z_ref, receipt_id
    source, canonical, frequency, ports, refs = _band_metadata(value, () if measured else _GATED)
    return source, canonical, np.asarray(frequency, dtype=float), tuple(ports), np.asarray(refs, dtype=float), None


def _ports(value, measured_ports, model_ports):
    if not isinstance(value, list) or not value:
        raise ValueError('ports must list every measured/model port pair explicitly')
    out, seen_measured, seen_model = [], set(), set()
    for pair in value:
        _keys(pair, ('measured', 'model'), where='port pair')
        a, b = pair['measured'], pair['model']
        if a not in measured_ports or b not in model_ports:
            raise ValueError(f'port pair {a!r}->{b!r} names a port the networks do not have')
        if a in seen_measured or b in seen_model:
            raise ValueError('each measured and model port may appear in only one pair')
        seen_measured.add(a); seen_model.add(b)
        out.append(dict(measured=a, model=b))
    if len(out) != len(measured_ports) or len(out) != len(model_ports):
        raise ValueError('ports must pair every measured and every model port; '
                         f'measured has {len(measured_ports)}, model has {len(model_ports)}')
    return out


def _reference(value, n, measured_refs, model_refs):
    _keys(value, ('kind',), ('reference_ohms',), where='reference')
    if value['kind'] == 'require-equal':
        _keys(value, ('kind',), where='reference')
        if not np.array_equal(measured_refs, model_refs):
            raise ValueError('measured and model reference impedances differ; '
                             'select an explicit renormalize reference to compare them')
        return dict(kind='require-equal'), np.array(model_refs)
    if value['kind'] != 'renormalize':
        raise ValueError('reference kind must be require-equal or renormalize')
    _keys(value, ('kind', 'reference_ohms'), where='reference')
    target = _references(value['reference_ohms'], n)
    raw = value['reference_ohms']
    saved = float(target[0]) if not isinstance(raw, list) else target.tolist()
    return dict(kind='renormalize', reference_ohms=saved), target


def _delays(value, n):
    if value is None:
        return None, np.zeros(n), np.zeros(n)
    _keys(value, ('measured_s', 'model_s'), where='port delay removal')
    out = {}
    for key in ('measured_s', 'model_s'):
        delay = _real(key, value[key])
        if delay.shape != (n,):
            raise ValueError(f'{key} needs one delay in seconds per port pair, in pair order')
        out[key] = delay
    return {k: v.tolist() for k, v in out.items()}, out['measured_s'], out['model_s']


def _frequency(value):
    _keys(value, ('grid', 'interpolation', 'outside'), where='frequency alignment')
    if value['grid'] not in ('model', 'measured'):
        raise ValueError('frequency grid must be model or measured')
    if value['interpolation'] not in ('none', 'linear'):
        raise ValueError('interpolation must be none or linear')
    if value['outside'] not in ('reject', 'drop'):
        raise ValueError('outside must be reject or drop; extrapolation is never performed')
    return dict(value)


def _quantities(value, ports):
    if not isinstance(value, list) or not 1 <= len(value) <= 64:
        raise ValueError('quantities must contain 1..64 explicit entries')
    out, names = [], set()
    for q in value:
        _keys(q, ('name', 'kind', 'output_port', 'input_port', 'limit'), ('magnitude_floor',), where='quantity')
        name = _text(q['name'], 'quantity name')
        if name in names:
            raise ValueError('quantity names must be unique')
        names.add(name)
        if q['kind'] not in _KINDS:
            raise ValueError('quantity kind must be complex, magnitude_db, phase_deg or group_delay_s')
        floor = None
        if q['kind'] == 'group_delay_s':
            if 'magnitude_floor' not in q:
                raise ValueError('group_delay_s needs an explicit magnitude_floor (0 marks only exact zeros)')
            floor = _real('magnitude_floor', q['magnitude_floor'])
            if floor.ndim or floor < 0:
                raise ValueError('magnitude_floor must be a nonnegative finite scalar')
            floor = float(floor)
        elif 'magnitude_floor' in q:
            raise ValueError('magnitude_floor applies to group_delay_s only')
        for key in ('output_port', 'input_port'):
            if q[key] not in ports:
                raise ValueError(f'quantity {name!r} {key} must be one of {", ".join(ports)}')
        limit = q['limit']
        if limit is not None:
            limit = _real('limit', limit)
            if limit.ndim or limit < 0:
                raise ValueError('quantity limit must be a nonnegative finite scalar or null')
            limit = float(limit)
        entry = dict(name=name, kind=q['kind'], output_port=q['output_port'],
                     input_port=q['input_port'], limit=limit)
        if floor is not None:
            entry['magnitude_floor'] = floor
        out.append(entry)
    return out


def _bands(value):
    if not isinstance(value, list) or len(value) > 16:
        raise ValueError('bands must be an array of at most 16 named frequency ranges')
    out, names = [], set()
    for band in value:
        _keys(band, ('name', 'frequency_hz'), where='band')
        name = _text(band['name'], 'band name')
        if name in names:
            raise ValueError('band names must be unique')
        names.add(name)
        edges = _real('band frequency_hz', band['frequency_hz'])
        if edges.shape != (2,) or edges[0] < 0 or edges[0] >= edges[1]:
            raise ValueError('band frequency_hz must be two increasing nonnegative values')
        out.append(dict(name=name, frequency_hz=edges.tolist()))
    return out


def _sample(network, grid, interpolation):
    """Values of network on grid; None rows where the grid point is unavailable."""
    f = network.frequency
    flat = network.s.reshape(len(f), -1)
    available = np.zeros(len(grid), dtype=bool)
    out = np.zeros((len(grid), flat.shape[1]), dtype=complex)
    if interpolation == 'none':
        index = np.searchsorted(f, grid)
        inside = index < len(f)
        exact = np.zeros(len(grid), dtype=bool)
        exact[inside] = f[index[inside]] == grid[inside]
        available = exact
        out[exact] = flat[index[exact]]
    else:
        available = (grid >= f[0]) & (grid <= f[-1])
        for column in range(flat.shape[1]):
            out[available, column] = (np.interp(grid[available], f, flat[:, column].real)
                                      + 1j*np.interp(grid[available], f, flat[:, column].imag))
    n = len(network.port_names)
    return available, out.reshape(len(grid), n, n)


def _remove_delay(network, delays):
    if not np.any(delays):
        return network
    omega = 2*np.pi*network.frequency
    phase = np.exp(1j*omega[:, None, None]*(delays[None, :, None]+delays[None, None, :]))
    return LineNetwork(network.frequency, network.s*phase, network.z_ref, network.port_names, network.basis)


def _diagnostics(network):
    s = network.s
    singular = np.linalg.svd(s, compute_uv=False)
    reciprocity = np.max(np.abs(s - s.swapaxes(1, 2)), axis=(1, 2))
    i = int(np.argmax(singular[:, 0]))
    j = int(np.argmax(reciprocity))
    return dict(max_singular_value=float(singular[i, 0]), max_singular_value_frequency_hz=float(network.frequency[i]),
                samples_with_singular_value_above_one=int(np.sum(singular[:, 0] > 1)),
                max_reciprocity_residual=float(reciprocity[j]),
                max_reciprocity_residual_frequency_hz=float(network.frequency[j]),
                note='raw values on aligned samples; no passivity or reciprocity tolerance is applied')


@dataclass(frozen=True)
class NetworkComparisonResult:
    """Aligned measured/model networks and per-quantity differences (model minus measured)."""
    measured: LineNetwork
    model: LineNetwork
    record: dict
    input_json: str

    @property
    def passed(self):
        return self.record['passed']

    def to_dict(self):
        return json.loads(json.dumps(self.record, allow_nan=False))


class NetworkComparisonDocument:
    """sipi.network-comparison/1: an explicit measured-versus-model S comparison.

    Fields: measured (touchstone, rlgc or lumped-network sample data) with
    provenance (label; optional file_name, sha256 of the Touchstone text,
    instrument, date, notes); model (any saved network the circuit containers
    accept, including transmission-line/8-9, network-assembly/2 and
    network-transforms/3, or a complete execution-receipt whose recorded
    network is used without recomputation); ports (every measured/model port
    paired once; output order and names follow the pairs and the model names);
    reference (require-equal, or renormalize both to explicit reference_ohms);
    port_delay_s (null, or per-pair delays removed as S_ij*exp(j*w*(t_i+t_j)));
    frequency (grid model|measured, interpolation none|linear on real/imag
    against Hz, outside reject|drop; no extrapolation); basis single-ended or
    mixed-mode (four pairs ordered near+, near-, far+, far-); quantities
    (complex, magnitude_db, phase_deg or group_delay_s of S[output, input],
    group delay with an explicit magnitude_floor; optional limit on
    the absolute difference); bands (named ranges for summaries).

    Validation never meshes or solves. analyze() evaluates both networks.
    """
    def __init__(self, measured, model, *, provenance, ports, reference, frequency,
                 quantities, port_delay_s=None, basis='single-ended', bands=()):
        self._assign(dict(schema=_SCHEMA, measured=dict(network=measured, provenance=provenance),
            model=model, ports=ports, reference=reference, port_delay_s=port_delay_s,
            frequency=frequency, basis=basis, quantities=quantities, bands=list(bands)))

    def _assign(self, data):
        data = _json_copy(data)
        _keys(data, ('schema', 'measured', 'model', 'ports', 'reference', 'port_delay_s',
                     'frequency', 'basis', 'quantities', 'bands'), where='network comparison')
        if data['schema'] != _SCHEMA:
            raise ValueError('unsupported network-comparison schema')
        _keys(data['measured'], ('network', 'provenance'), where='measured')
        _, measured, _, m_ports, m_refs, _ = _source(data['measured']['network'], measured=True)
        provenance = _provenance(data['measured']['provenance'], measured)
        _, model, _, n_ports, n_refs, _ = _source(data['model'], measured=False)
        pairs = _ports(data['ports'], m_ports, n_ports)
        m_index = [m_ports.index(p['measured']) for p in pairs]
        n_index = [n_ports.index(p['model']) for p in pairs]
        reference, target = _reference(data['reference'], len(pairs), m_refs[m_index], n_refs[n_index])
        delays, _, _ = _delays(data['port_delay_s'], len(pairs))
        frequency = _frequency(data['frequency'])
        if data['basis'] == 'mixed-mode':
            if len(pairs) != 4 or not np.all(target == target[0]):
                raise ValueError('mixed-mode needs four pairs (near+, near-, far+, far-) with one common reference')
            names = _MIXED
        elif data['basis'] == 'single-ended':
            names = tuple(p['model'] for p in pairs)
        else:
            raise ValueError('basis must be single-ended or mixed-mode')
        self._data = dict(schema=_SCHEMA, measured=dict(network=measured, provenance=provenance),
            model=model, ports=pairs, reference=reference, port_delay_s=delays, frequency=frequency,
            basis=data['basis'], quantities=_quantities(data['quantities'], names), bands=_bands(data['bands']))

    @classmethod
    def from_dict(cls, data):
        out = cls.__new__(cls); out._assign(data); return out

    @classmethod
    def loads(cls, text):
        def reject(value):
            raise ValueError(f'nonfinite JSON number: {value}')
        return cls.from_dict(json.loads(text, object_pairs_hook=_unique_object, parse_constant=reject))

    def dumps(self):
        return json.dumps(self._data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)

    def to_dict(self):
        return json.loads(self.dumps())

    @staticmethod
    def _evaluate(value, *, measured):
        source, _, frequency, ports, refs, receipt_id = _source(value, measured=measured)
        if isinstance(source, LineNetwork):
            network = source
        else:
            network = source.analyze().network
        if (network.port_names != ports or not np.array_equal(network.frequency, frequency)
                or not np.array_equal(network.z_ref, refs) or network.basis != 'single-ended'):
            raise ValueError('network evaluation changed the saved frequency/ports/references/basis')
        return network, receipt_id

    def analyze(self):
        data = self._data
        pairs = data['ports']
        measured, _ = self._evaluate(data['measured']['network'], measured=True)
        model, receipt_id = self._evaluate(data['model'], measured=False)
        names = tuple(p['model'] for p in pairs)
        nets = []
        for net, key in ((measured, 'measured'), (model, 'model')):
            order = [net.port_names.index(p[key]) for p in pairs]
            nets.append(LineNetwork(net.frequency, net.s[:, order][:, :, order], net.z_ref[order], names))
        n = len(pairs)
        if data['reference']['kind'] == 'renormalize':
            target = _references(data['reference']['reference_ohms'], n)
            nets = [net.renormalized(target) for net in nets]
        _, measured_delay, model_delay = _delays(data['port_delay_s'], n)
        nets = [_remove_delay(nets[0], measured_delay), _remove_delay(nets[1], model_delay)]
        alignment = data['frequency']
        grid_net = nets[1] if alignment['grid'] == 'model' else nets[0]
        other_index = 0 if alignment['grid'] == 'model' else 1
        grid = grid_net.frequency
        available, other = _sample(nets[other_index], grid, alignment['interpolation'])
        if not available.all() and alignment['outside'] == 'reject':
            missing = grid[~available]
            how = 'absent from' if alignment['interpolation'] == 'none' else 'outside the range of'
            raise ValueError(f'{int(missing.size)} {alignment["grid"]} grid frequencies are {how} the other network '
                             f'(first {missing[0]:.17g} Hz); select outside drop or a different grid')
        if not available.any():
            raise ValueError('no aligned frequency samples remain')
        kept = grid[available]
        sampled = LineNetwork(kept, other[available], nets[other_index].z_ref, names)
        own = LineNetwork(kept, grid_net.s[available], grid_net.z_ref, names)
        aligned_measured, aligned_model = (sampled, own) if alignment['grid'] == 'model' else (own, sampled)
        if data['basis'] == 'mixed-mode':
            aligned_measured, aligned_model = aligned_measured.mixed_mode(), aligned_model.mixed_mode()
        ports = aligned_model.port_names
        quantities, passed = [], None
        for q in data['quantities']:
            o, i = ports.index(q['output_port']), ports.index(q['input_port'])
            a, b = aligned_measured.s[:, o, i], aligned_model.s[:, o, i]
            entry = dict(name=q['name'], kind=q['kind'], unit=_KINDS[q['kind']],
                         output_port=q['output_port'], input_port=q['input_port'], limit=q['limit'])
            defined = np.ones(len(kept), dtype=bool)
            if q['kind'] == 'group_delay_s':
                from .group_delay import group_delay
                ga = group_delay(aligned_measured, q['output_port'], q['input_port'],
                                 magnitude_floor=q['magnitude_floor']).group_delay_s
                gb = group_delay(aligned_model, q['output_port'], q['input_port'],
                                 magnitude_floor=q['magnitude_floor']).group_delay_s
                defined = np.isfinite(ga) & np.isfinite(gb)
                if not defined.any():
                    raise ValueError(f'quantity {q["name"]!r}: group delay is undefined at every aligned sample')
                delta = np.where(defined, gb - ga, 0.)
                metric = np.abs(delta)
                listed = lambda v: [float(x) if ok else None for x, ok in zip(v, defined)]  # noqa: E731
                entry.update(measured=listed(ga), model=listed(gb), difference=listed(delta),
                             magnitude_floor=q['magnitude_floor'],
                             undefined_frequency_hz=kept[~defined].tolist())
            elif q['kind'] == 'complex':
                delta = b - a
                metric = np.abs(delta)
                entry.update(measured=dict(real=a.real.tolist(), imag=a.imag.tolist()),
                             model=dict(real=b.real.tolist(), imag=b.imag.tolist()),
                             difference=dict(real=delta.real.tolist(), imag=delta.imag.tolist()))
            else:
                zero = (np.abs(a) == 0) | (np.abs(b) == 0)
                if zero.any():
                    f0 = kept[np.argmax(zero)]
                    raise ValueError(f'quantity {q["name"]!r}: {q["kind"]} is undefined for zero S at {f0:.17g} Hz')
                if q['kind'] == 'magnitude_db':
                    ma, mb = 20*np.log10(np.abs(a)), 20*np.log10(np.abs(b))
                    delta = mb - ma
                else:
                    ma, mb = np.degrees(np.angle(a)), np.degrees(np.angle(b))
                    # Wrapped to [-180, 180); identical values give exactly 0, which
                    # angle(b*conj(a)) does not guarantee after complex rounding.
                    delta = np.degrees((np.angle(b) - np.angle(a) + np.pi) % (2*np.pi) - np.pi)
                metric = np.abs(delta)
                entry.update(measured=ma.tolist(), model=mb.tolist(), difference=delta.tolist())
            if not np.all(np.isfinite(metric)):
                raise ValueError(f'quantity {q["name"]!r} difference is not finite')
            # Summaries and limits use the samples where the quantity is defined.
            worst = int(np.argmax(np.where(defined, metric, -1.)))
            entry.update(abs_difference=[float(x) if ok else None for x, ok in zip(metric, defined)],
                         max_abs_difference=float(metric[worst]),
                         rms_difference=float(math.sqrt(float(np.mean(metric[defined]**2)))),
                         worst_frequency_hz=float(kept[worst]), defined_samples=int(defined.sum()))
            bands = []
            for band in data['bands']:
                low, high = band['frequency_hz']
                inside = (kept >= low) & (kept <= high)
                if not inside.any():
                    raise ValueError(f'band {band["name"]!r} contains no aligned frequency sample')
                inside &= defined
                if not inside.any():
                    raise ValueError(f'quantity {q["name"]!r} is undefined at every sample of band {band["name"]!r}')
                values = metric[inside]
                bands.append(dict(name=band['name'], frequency_hz=[low, high], samples=int(inside.sum()),
                                  max_abs_difference=float(values.max()),
                                  rms_difference=float(math.sqrt(float(np.mean(values**2))))))
            entry['bands'] = bands
            if q['limit'] is not None:
                entry['passed'] = bool(np.all(metric[defined] <= q['limit']))
                entry['minimum_margin'] = float(q['limit'] - metric[worst])
                passed = entry['passed'] if passed is None else passed and entry['passed']
            else:
                entry['passed'] = None
            quantities.append(entry)
        dropped = grid[~available].tolist()
        record = dict(basis=data['basis'], port_names=list(ports),
            reference_ohms=aligned_model.z_ref.tolist(), frequency_hz=kept.tolist(),
            alignment=dict(alignment, dropped_frequency_hz=dropped),
            provenance=dict(data['measured']['provenance'],
                            **({'text_sha256': _sha256(data['measured']['network']['text'])}
                               if data['measured']['network']['kind'] == 'touchstone' else {})),
            model_receipt_request_id=receipt_id, quantities=quantities, passed=passed,
            diagnostics=dict(measured=_diagnostics(aligned_measured), model=_diagnostics(aligned_model)),
            coverage='aligned-frequency-samples-only')
        return NetworkComparisonResult(aligned_measured, aligned_model, record, self.dumps())
