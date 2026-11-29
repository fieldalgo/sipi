# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""0 Hz samples from saved network models (time-domain ``dc: "model"``).

``with_dc_sample`` returns a copy of a saved network object whose model
frequency lists start at 0 Hz, so the same model is evaluated at DC and the
time-domain engine uses that sample as given. Every nested model must have a
defined 0 Hz response; anything else is refused before any calculation with
the path and the reason. Not exported from the ``sipi`` namespace.

0 Hz is available from: ``rlgc`` (constant R, L, G, C), ``lumped-network``
(exact open/short limits), ``volume-line`` (current diffusion with an exact
DC branch: finite-thickness DC resistance and DC inductance), transmission
lines with a ``perfect`` conductor, ``ideal-junction``, and transformations
or assemblies whose parts all have one. Not available: Touchstone data (no
model), transmission lines with surface-impedance conductors (Rs grows as
sqrt(f) to 0 and the internal inductance as 1/sqrt(f) to infinity; the
model has no DC), and terminating loads given per frequency.
"""
from __future__ import annotations

import copy

__all__ = ['with_dc_sample', 'has_surface_conductor', 'SURFACE_DC_NOTE']

SURFACE_DC_NOTE = ('surface-impedance conductors have no DC response (Rs ~ sqrt(f) -> 0, internal '
                   'inductance ~ 1/sqrt(f)), so DC is extrapolated from the data; for an exact DC '
                   "use a volume-line (dc 'model') or data with a 0 Hz sample (dc 'given')")


class _Refused(ValueError):
    pass


def _refuse(path, why):
    raise _Refused(f"dc 'model': {path}: {why}")


def _prepend(holder, path):
    f = holder.get('frequency_hz')
    if not isinstance(f, list) or not f:
        _refuse(path, 'frequency_hz must be a nonempty list')
    if f[0] != 0:
        holder['frequency_hz'] = [0.]+f


def _loads(loads, path):
    if not isinstance(loads, dict):
        return
    for name, load in loads.items():
        values = load.values() if isinstance(load, dict) else (load,)
        if any(isinstance(v, list) for v in values):
            _refuse(f'{path}.loads.{name}', 'a load given per frequency has no 0 Hz value; '
                    'give a constant load')


def _walk(value, path):
    if not isinstance(value, dict):
        _refuse(path, 'network must be an object')
    kind = value.get('kind')
    if kind in ('rlgc', 'ideal-junction'):
        _prepend(value, path)
    elif kind == 'touchstone':
        _refuse(path, "Touchstone data hold no model to evaluate at 0 Hz; give data with a 0 Hz "
                "sample (dc 'given') or use dc 'extrapolate'")
    elif kind in ('lumped-network', 'volume-line'):
        _prepend(value.get('document') or {}, path+'.document')
    elif kind == 'transmission-line':
        doc = value.get('document')
        if not isinstance(doc, dict):
            _refuse(path, 'document must be an object')
        conductor = doc.get('conductor')
        if not (isinstance(conductor, dict) and conductor.get('kind') == 'perfect'):
            _refuse(path+'.document.conductor',
                    'surface-impedance conductors have no DC response (Rs ~ sqrt(f) -> 0, internal '
                    "inductance ~ 1/sqrt(f)); use dc 'extrapolate', a volume-line, or data with a "
                    '0 Hz sample')
        _prepend(doc, path+'.document')
    elif kind == 'network-transform':
        doc = value.get('document') or {}
        _walk(doc.get('network'), path+'.document.network')
        for i, step in enumerate(doc.get('operations') or []):
            where = f'{path}.document.operations[{i}]'
            if not isinstance(step, dict):
                continue
            if step.get('kind') == 'cascade':
                _walk(step.get('network'), where+'.network')
            elif step.get('kind') == 'deembed':
                for side in ('left', 'right'):
                    if step.get(side) is not None:
                        _walk(step[side], f'{where}.{side}')
            elif step.get('kind') == 'terminate-ports':
                _loads(step.get('loads'), where)
    elif kind == 'network-assembly':
        doc = value.get('document') or {}
        _walk(doc.get('network'), path+'.document.network')
        for i, step in enumerate(doc.get('connections') or []):
            if isinstance(step, dict):
                _walk(step.get('network'), f'{path}.document.connections[{i}].network')
    else:
        _refuse(path, f'unsupported network kind {kind!r}')


def with_dc_sample(network, *, admit=()):
    """Copy of the saved ``network`` with 0 Hz first in every model
    frequency list, checked by decoding it (no meshing). Returns
    ``(network, decoded)`` where ``decoded`` is ``_network_input``'s tuple.
    Raises ValueError naming the path that has no 0 Hz response."""
    from .circuit_document import _network_input
    out = copy.deepcopy(network)
    _walk(out, 'network')
    try:
        decoded = _network_input(out, admit=admit)
    except _Refused:
        raise
    except ValueError as exc:
        raise ValueError(f"dc 'model': network: the model cannot be evaluated at 0 Hz: {exc}") from exc
    if decoded[2][0] != 0:
        raise ValueError("dc 'model': network: the decoded model has no 0 Hz sample")
    return out, decoded


def has_surface_conductor(value):
    """True when a nested transmission line uses a non-perfect conductor."""
    if isinstance(value, dict):
        if value.get('kind') == 'transmission-line' and isinstance(value.get('document'), dict):
            conductor = value['document'].get('conductor')
            if not (isinstance(conductor, dict) and conductor.get('kind') == 'perfect'):
                return True
        return any(has_surface_conductor(v) for v in value.values())
    if isinstance(value, list):
        return any(has_surface_conductor(v) for v in value)
    return False
