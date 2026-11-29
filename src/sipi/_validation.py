# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Internal standard-library validation shared by domain and product documents.

No geometry, solver, document registry or host dependencies. Historical error
messages (including the circuit-labelled JSON-copy message) are retained for
compatibility. Domain semantics and byte-budget checks stay with their callers.
"""
import json
import math
from numbers import Real


def _keys(value, required, optional=(), *, where):
    if not isinstance(value, dict):
        raise ValueError(f'{where} must be an object')
    if set(value) - set(required) - set(optional) or set(required) - set(value):
        raise ValueError(f'{where} has missing or unknown fields')


def _number(value, where):
    try:
        finite = not isinstance(value, bool) and isinstance(value, Real) and math.isfinite(value)
    except OverflowError:  # An integer beyond the float range is not finite.
        finite = False
    if not finite:
        raise ValueError(f'{where} must be a finite real number')
    return float(value)


def _name(value, where):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{where} must be a nonempty string')
    return value


def _unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f'duplicate JSON field: {key}')
        out[key] = value
    return out


def _json_copy(value):
    try:
        text = json.dumps(value, allow_nan=False)
        def check_keys(item):
            if isinstance(item, dict):
                if any(not isinstance(key, str) for key in item):
                    raise ValueError('JSON object keys must be strings')
                for child in item.values():
                    check_keys(child)
            elif isinstance(item, (list, tuple)):
                for child in item:
                    check_keys(child)
        check_keys(value)
        return json.loads(text)
    except (TypeError, ValueError) as exc:
        raise ValueError('circuit input must contain only finite JSON values') from exc


def _integer(name, value, minimum, maximum=None):
    if (isinstance(value, bool) or not isinstance(value, int) or value < minimum
            or (maximum is not None and value > maximum)):
        raise ValueError(f'{name} must be an integer >= {minimum}'
                         + ('' if maximum is None else f' and <= {maximum}'))
    return value


def _reject_number(value):
    raise ValueError(f'nonfinite JSON number: {value}')


def _float(value):
    result = float(value)
    if not math.isfinite(result):
        _reject_number(value)
    return result


# Saved text is bounded before any domain validation. Objects and arrays may nest
# at most _MAX_JSON_DEPTH levels and arrays directly inside arrays at most
# _MAX_JSON_ARRAY_DEPTH levels (NumPy's dimension limit), so recursive
# validators and array conversions only ever see shapes they can reject.
# Strings must be valid Unicode: an escaped unpaired surrogate (for example
# "\ud800") would otherwise load but leave canonical text that UTF-8 cannot encode.
_MAX_JSON_DEPTH = 64
_MAX_JSON_ARRAY_DEPTH = 32


def _unicode(value):
    try:
        value.encode('utf-8')
    except UnicodeEncodeError:
        raise ValueError('saved JSON strings must not contain unpaired surrogates') from None


def _json_loads(text, **options):
    """json.loads with the caller's hooks, bounded nesting and valid Unicode (ValueError)."""
    try:
        data = json.loads(text, **options)
    except RecursionError:
        raise ValueError('saved JSON nesting is too deep') from None
    stack = [(data, 1, 1)]
    while stack:
        value, depth, arrays = stack.pop()
        if isinstance(value, dict):
            children = value.values()
            for key in value:
                _unicode(key)
        elif isinstance(value, list):
            children = value
        else:
            if isinstance(value, str):
                _unicode(value)
            continue
        if depth > _MAX_JSON_DEPTH or arrays > _MAX_JSON_ARRAY_DEPTH:
            raise ValueError(f'saved JSON nests deeper than {_MAX_JSON_DEPTH} levels '
                             f'or {_MAX_JSON_ARRAY_DEPTH} directly nested arrays')
        for child in children:
            stack.append((child, depth + 1,
                          arrays + 1 if isinstance(value, list) and isinstance(child, list) else 1))
    return data
