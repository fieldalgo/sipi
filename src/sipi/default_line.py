# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Saved transmission lines whose conductor currents default to the panel method.

``sipi.transmission-line/8`` holds the same fields as transmission-line/7 plus
the conductor-current method. Normalization always writes ``current_method``
and, for the panel method, the panel controls into the saved document, so a
stored line never depends on a later change of defaults. Calculation reuses the
delegation of ``sipi.method-transmission-line/1``; this module adds no
numerical path. Transmission-line/1-7 documents are not changed.

``sipi.transmission-line/9`` holds the same fields and also admits
``current_method='volume-p1-recovered'`` when it is named, delegating to
``sipi.method-transmission-line/2``. The default stays ``panel``; version 8
keeps its two values.

``sipi.transmission-line/10`` holds the same fields as version 9 and delegates
to ``sipi.method-transmission-line/3``. Between two grounds with open sides it
also runs ``surface-faces`` (per-face metal) conductors with the panel method,
which is then their default: each signal face (bottom, top, left, right), each
plane and each ground trace keeps its own roughness model. Versions 8 and 9
keep refusing that combination; every other input of version 10 runs exactly
what version 9 runs.

``sipi.transmission-line/11`` holds the same fields as version 10 and delegates
to ``sipi.method-transmission-line/4``. It also runs ``surface-faces``
conductors with the panel method under a bottom ground with open top and sides
(microstrip, single or coupled), where panel is then their default too, through
``sipi.grounded-face-panel-transmission-line/1``. Version 10 keeps refusing that
combination; every other input of version 11 runs exactly what version 10 runs.

``sipi.transmission-line/12`` holds the same fields as version 11 and delegates
to ``sipi.method-transmission-line/5``. Under a bottom ground with open top and
sides its panel default for ``surface-faces`` conductors runs corner-power face
panels, two-level extrapolated
(``sipi.grounded-corner-face-panel-transmission-line/1``), with the controls of
``default_corner_face_controls``. Version 11 keeps the constant panels there;
every other input of version 12 runs exactly what version 11 runs.

``sipi.transmission-line/13`` holds the same fields as version 12 and delegates
to ``sipi.method-transmission-line/6``: that combination runs three-level
extrapolated corner-power face panels
(``sipi.grounded-corner-face-panel-transmission-line/2``) with the same default
controls. Version 12 keeps two levels; every other input of version 13 runs
exactly what version 12 runs.

``sipi.transmission-line/14`` holds the fields of version 13 and an optional
``ground_bands`` field, and delegates to ``sipi.method-transmission-line/7``.
Without ``ground_bands`` it runs exactly what version 13 runs. With it (only
for surface-faces with the panel method under a bottom ground with open top
and sides) the bottom plane is split into metal bands about the signals:
``sipi.grounded-corner-face-panel-transmission-line/3``.
"""
import dataclasses
import math
import json

from ._validation import _json_loads
from .document import _keys, _unique_object
from .line_model import TransmissionLineDocument
from .method_line import (MethodTransmissionLineDocument, METHODS_BY_SCHEMA, RECOVERED_METHOD,
                          FACE_PANEL_BOUNDARIES, CORNER_FACE_SCHEMAS, BANDED_LINE, _BANDS_WHERE)

__all__ = ['DefaultPanelTransmissionLineDocument', 'DEFAULT_PANEL_CONTROLS', 'DEFAULT_RECOVERY_CONTROLS',
           'default_panel_controls', 'DEFAULT_CORNER_FACE_CONTROLS', 'default_corner_face_controls']

_SCHEMA = 'sipi.transmission-line/8'
# Each line version and the method-line version its calculation delegates to.
_METHOD_SCHEMA = {_SCHEMA: 'sipi.method-transmission-line/1',
                  'sipi.transmission-line/9': 'sipi.method-transmission-line/2',
                  'sipi.transmission-line/10': 'sipi.method-transmission-line/3',
                  'sipi.transmission-line/11': 'sipi.method-transmission-line/4',
                  'sipi.transmission-line/12': 'sipi.method-transmission-line/5',
                  'sipi.transmission-line/13': 'sipi.method-transmission-line/6',
                  'sipi.transmission-line/14': 'sipi.method-transmission-line/7'}
# Where each per-face version admits surface-faces with the panel method, in words.
_FACE_WHERE = {'sipi.method-transmission-line/3': 'between two grounds with open sides',
               'sipi.method-transmission-line/4': ('between two grounds with open sides or under a bottom '
                                                   'ground with open top and sides'),
               'sipi.method-transmission-line/5': ('between two grounds with open sides or under a bottom '
                                                   'ground with open top and sides'),
               'sipi.method-transmission-line/6': ('between two grounds with open sides or under a bottom '
                                                   'ground with open top and sides'),
               'sipi.method-transmission-line/7': ('between two grounds with open sides or under a bottom '
                                                   'ground with open top and sides')}
_LINE_KEYS = ('schema', 'cross_section', 'frequency_hz', 'materials', 'conductor', 'length_m', 'reference_ohms')
_DEFAULT_KINDS = ('surface', 'surface-boundaries')
_VOLUME = "set current_method 'volume-p1' to use the P1 volume-mesh surface currents"

# Default panel controls by boundary combination (bottom, top, sides), set
# from a measurement on all 72 templates with typical inputs: from 64 to 128
# panels per edge C0 changed by at most 1.5e-6 and the current Gram parts by
# at most 5.2e-3 of their largest entry, at a median 1.05 times the P1
# default-mesh time. 128 panels per edge is a precision option, not a default.
# Every default lives here; saved documents record the values they used.
DEFAULT_PANEL_CONTROLS = {
    ('ground', 'open', 'open'): dict(panels_per_edge=64, ground_modes=512, interpolation_degree=14),
    ('ground', 'ground', 'open'): dict(panels_per_edge=64, ground_modes=512, interpolation_degree=14),
    ('open', 'open', 'open'): dict(panels_per_edge=64, interpolation_degree=12),
}
# With one bottom ground the panel solver requires the bottom-ground current from
# M and 2M Fourier modes to agree to 1e-10. That series converges more slowly as
# box width / height of the lowest conductor above the ground grows: measured,
# 512 modes pass at 80 with ~1e-15, 1024 are needed at 200 and 2048 at 400. The
# default is therefore the next power of two >= 5 x that ratio, 512 to 4096.
# On the typical inputs of all 76 templates this changes only
# cutout_reference_microstrip with v2 boxes (ratio 200 -> 1024).
_GROUND_MODES_PER_RATIO = 5
_GROUND_MODES_RANGE = (512, 4096)


def default_panel_controls(section):
    """Panel controls written for a section when a document omits them.

    DEFAULT_PANEL_CONTROLS by boundary combination, except that with a bottom
    ground and open top and sides ground_modes is the next power of two at
    least 5 x (box width / height of the lowest conductor bottom above the
    ground), kept within 512 to 4096. Explicit controls are never changed.
    """
    boundaries = (section.bottom, section.top, section.sides)
    controls = dict(DEFAULT_PANEL_CONTROLS[boundaries])
    if boundaries == ('ground', 'open', 'open'):
        lowest = min(trace.y for trace in section.traces)
        if lowest > 0:
            needed = _GROUND_MODES_PER_RATIO * section.width / lowest
            low, high = _GROUND_MODES_RANGE
            controls['ground_modes'] = min(high, max(low, 2 ** math.ceil(math.log2(needed))))
    return controls


# Corner-power face controls written by transmission-line/12 for surface-faces
# under a bottom ground with open top and sides: 64 and 128 cubic subdivisions
# per edge, extrapolated as 2*value(128) - value(64), at the engine's fixed
# interpolation degree. ground_modes follows default_panel_controls.
DEFAULT_CORNER_FACE_CONTROLS = dict(panels_per_edge=64, interpolation_degree=24, extrapolate=True)


def default_corner_face_controls(section):
    """Corner face controls written for a bottom-ground section when a /12 document omits them.

    ``DEFAULT_CORNER_FACE_CONTROLS`` with the ``ground_modes`` that
    ``default_panel_controls`` chooses for the same section.
    """
    return dict(DEFAULT_CORNER_FACE_CONTROLS, ground_modes=default_panel_controls(section)['ground_modes'])


# Recovered-current controls written when transmission-line/9 names the method
# without them; 0.4 is the support fraction the recovery was characterised with.
DEFAULT_RECOVERY_CONTROLS = dict(support_fraction=0.4)


def _line7(data):
    """The canonical transmission-line/7 document with the same content."""
    line = {key: data[key] for key in _LINE_KEYS if key != 'schema'}
    return TransmissionLineDocument.from_dict(dict(line, schema='sipi.transmission-line/7'))


def _method(line, method, panel, schema=_SCHEMA, recovery=None, ground_bands=None):
    data = dict(schema=_METHOD_SCHEMA[schema], line=line.to_dict(), current_method=method)
    if ground_bands is not None:
        data['ground_bands'] = ground_bands
    if panel is not None:
        data['panel'] = panel
    if recovery is not None:
        data['recovery'] = recovery
    return MethodTransmissionLineDocument.from_dict(data)


class DefaultPanelTransmissionLineDocument:
    """Strict ``sipi.transmission-line/8``; panel conductor currents by default.

    The line fields are those of transmission-line/7. ``current_method`` is
    ``'panel'`` or ``'volume-p1'``. When it is omitted, ``surface`` and
    ``surface-boundaries`` conductors use ``'panel'``; ``perfect`` conductors
    have no default and ``surface-faces`` conductors (per-face metals) are
    refused for the panel method, so ``'volume-p1'`` must be named for them.
    Omitted panel controls take ``default_panel_controls(section)``: the
    ``DEFAULT_PANEL_CONTROLS`` entry for the boundary combination (a bottom
    ground with open top and sides, two grounds with open sides, or open
    bottom, top and sides), with ground_modes raised under one bottom ground
    when a conductor sits low in a wide box. Other combinations are refused for
    the panel method. Normalization checks what it can decide without a field
    solve (boundaries, conductor kind, thickness, controls, panel count);
    kernel range and refinement checks run in analyze(). A panel refusal never
    falls back to the P1 method.

    ``schema='sipi.transmission-line/9'`` also admits ``'volume-p1-recovered'``,
    only when named, with optional ``recovery`` controls (``support_fraction``,
    written out as ``DEFAULT_RECOVERY_CONTROLS`` when omitted). Its refusals
    are reported, never replaced by another method.

    ``schema='sipi.transmission-line/10'`` admits what version 9 admits and, for
    two grounds with open sides, ``surface-faces`` conductors with the panel
    method (also their default there, with the same default controls). Each
    face's metal and roughness apply to that face's share of the panel current
    Gram. Other boundaries still refuse ``surface-faces`` for the panel method.

    ``schema='sipi.transmission-line/11'`` admits what version 10 admits and
    also, under a bottom ground with open top and sides, ``surface-faces``
    conductors with the panel method (also their default there, with the
    ``default_panel_controls`` of that section). Open boxes still refuse them.

    ``schema='sipi.transmission-line/12'`` admits what version 11 admits; under
    a bottom ground with open top and sides a ``surface-faces`` conductor with
    the panel method runs on corner-power face panels, and its omitted controls
    are ``default_corner_face_controls(section)`` (panels_per_edge 64,
    ground_modes as above, interpolation_degree 24, extrapolate true). What
    the corner solve refuses is refused (at normalization for clearance and
    panel budget, in analyze() for the field checks), never run on the
    constant panels of version 11.

    ``schema='sipi.transmission-line/13'`` admits what version 12 admits and
    runs that combination with three extrapolation levels
    (``sipi.grounded-corner-face-panel-transmission-line/2``; with extrapolation,
    panels_per_edge is a multiple of 4 in 32..256). Its omitted controls are
    the same ``default_corner_face_controls(section)``.

    ``schema='sipi.transmission-line/14'`` admits what version 13 admits and
    runs it the same way; its optional ``ground_bands`` (inner to outer, at
    most 16, each ``{"half_width_m", "metal"}``) is admitted only for that
    bottom-ground surface-faces panel combination and splits the bottom plane
    into metal bands about the signals
    (``sipi.grounded-corner-face-panel-transmission-line/3``). Anywhere else it
    is refused.
    """
    def __init__(self, cross_section, frequency, *, materials, conductor, length, z_ref=50.0,
                 current_method=None, panel=None, recovery=None, schema=_SCHEMA, ground_bands=None):
        line = TransmissionLineDocument(cross_section, frequency, materials=materials, conductor=conductor,
                                        length=length, z_ref=z_ref, schema='sipi.transmission-line/7')
        data = dict(line.to_dict(), schema=schema)
        if current_method is not None:
            data['current_method'] = current_method
        if panel is not None:
            data['panel'] = panel
        if recovery is not None:
            data['recovery'] = recovery
        if ground_bands is not None:
            data['ground_bands'] = ground_bands
        self._data = self._validate(data)

    @staticmethod
    def _validate(data):
        if not isinstance(data, dict):
            raise ValueError('transmission line must be an object')
        schema = data.get('schema')
        if not isinstance(schema, str) or schema not in _METHOD_SCHEMA:
            raise ValueError('unsupported transmission-line schema')
        methods = METHODS_BY_SCHEMA[_METHOD_SCHEMA[schema]]
        controls = ('current_method', 'panel') + (('recovery',) if RECOVERED_METHOD in methods else ())
        if _METHOD_SCHEMA[schema] in BANDED_LINE:
            controls += ('ground_bands',)
        present = tuple(key for key in controls if key in data)
        _keys(data, _LINE_KEYS + present, where='transmission line')
        line = _line7(data)
        kind = line.to_dict()['conductor']['kind']
        section = line.cross_section.section
        boundaries = (section.bottom, section.top, section.sides)
        # Boundaries where this version admits per-face metals with the panel method.
        face_boundaries = FACE_PANEL_BOUNDARIES.get(_METHOD_SCHEMA[schema], ())
        faces = bool(face_boundaries)
        method = data.get('current_method')
        if method is None:
            if kind == 'surface-faces' and faces and boundaries not in face_boundaries:
                raise ValueError(f'surface-faces (per-face metal) has a panel default in {schema[5:]} only '
                                 + _FACE_WHERE[_METHOD_SCHEMA[schema]] + '; ' + _VOLUME)
            if kind == 'surface-faces' and not faces:
                raise ValueError(f'surface-faces (per-face metal) has no panel default in {schema[5:]}; '
                                 + _VOLUME + ', or use a face panel line document')
            if kind not in _DEFAULT_KINDS + (('surface-faces',) if faces else ()):
                raise ValueError(f'{kind} conductors have no default current_method in {schema[5:]}; '
                                 "set current_method 'panel' or 'volume-p1'")
            method = 'panel'
        if not isinstance(method, str) or method not in methods:
            hint = (f'; {RECOVERED_METHOD!r} requires sipi.transmission-line/9'
                    if method == RECOVERED_METHOD else '')
            raise ValueError('current_method must be ' + ' or '.join(repr(m) for m in methods) + hint)
        bands = data.get('ground_bands')
        if 'ground_bands' in data and method != 'panel':
            raise ValueError(_BANDS_WHERE)
        if method != RECOVERED_METHOD and 'recovery' in data:
            raise ValueError(f"recovery controls require current_method {RECOVERED_METHOD!r}")
        if method == RECOVERED_METHOD:
            if 'panel' in data:
                raise ValueError("panel controls require current_method 'panel'")
            recovery = data['recovery'] if 'recovery' in data else dict(DEFAULT_RECOVERY_CONTROLS)
            normalized = _method(line, method, None, schema, recovery).to_dict()['recovery']
            return dict(line.to_dict(), schema=schema, current_method=method, recovery=normalized)
        if method != 'panel':
            if 'panel' in data:
                raise ValueError("panel controls require current_method 'panel'")
            _method(line, method, None, schema)
            return dict(line.to_dict(), schema=schema, current_method=method)
        if kind == 'surface-faces' and boundaries not in face_boundaries:
            where = '' if not faces else ' outside ' + _FACE_WHERE[_METHOD_SCHEMA[schema]].removeprefix('between ')
            raise ValueError('the panel current method does not support surface-faces (per-face metal)'
                             + where + '; ' + _VOLUME + ', or use a face panel line document')
        if boundaries not in DEFAULT_PANEL_CONTROLS:
            raise ValueError('panel current method requires a bottom ground with open top and sides, '
                             'two grounds with open sides, or open bottom, top and sides; ' + _VOLUME)
        if 'panel' in data:
            panel = data['panel']
        elif (_METHOD_SCHEMA[schema] in CORNER_FACE_SCHEMAS and kind == 'surface-faces'
              and boundaries == ('ground', 'open', 'open')):
            panel = default_corner_face_controls(section)
        else:
            panel = default_panel_controls(section)
        if bands is not None:
            normalized = _method(line, method, panel, schema, None, bands).to_dict()
            return dict(line.to_dict(), schema=schema, current_method=method, panel=normalized['panel'],
                        ground_bands=normalized['ground_bands'])
        try:
            normalized = _method(line, method, panel, schema).to_dict()['panel']
        except ValueError as error:
            raise ValueError(f'{error}; {_VOLUME}') from error
        return dict(line.to_dict(), schema=schema, current_method=method, panel=normalized)

    @classmethod
    def from_dict(cls, data):
        out = cls.__new__(cls)
        out._data = cls._validate(data)
        return out

    @classmethod
    def loads(cls, text):
        def reject(value):
            raise ValueError('nonfinite JSON number: ' + value)
        return cls.from_dict(_json_loads(text, object_pairs_hook=_unique_object, parse_constant=reject))

    def dumps(self):
        """Canonical input JSON with the method and panel controls written out."""
        return json.dumps(self._data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)

    def to_dict(self):
        return json.loads(self.dumps())

    @property
    def current_method(self):
        return self._data['current_method']

    @property
    def line(self):
        """The transmission-line/7 document with the same line content."""
        return _line7(self.to_dict())

    def method_document(self):
        """The method-line document (/1-/7 for line/8-/14) with the same content."""
        data = self.to_dict()
        return _method(_line7(data), data['current_method'], data.get('panel'), data['schema'],
                       data.get('recovery'), data.get('ground_bands'))

    def equivalent_document(self):
        """A fresh copy of the existing document that this input runs."""
        return self.method_document().equivalent_document()

    @property
    def cross_section(self):
        return self.line.cross_section

    def analyze(self):
        """Run the equivalent document; the result retains this input."""
        return dataclasses.replace(self.equivalent_document().analyze(), input_json=self.dumps())
