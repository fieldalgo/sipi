# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Saved transmission lines with an explicitly selected conductor-current method.

``sipi.method-transmission-line/1`` wraps a canonical transmission-line
document and records which existing calculation supplies the surface
currents. Each method runs an existing document unchanged, so its result is
the result of that document; this module adds no numerical path.
``sipi.method-transmission-line/2`` admits the same methods with the same
meaning plus ``volume-p1-recovered``, which runs
``sipi.recovered-transmission-line/1``. Version 1 keeps its two values.
``sipi.method-transmission-line/3`` admits the methods of version 2 and, for
two grounds with open sides, also runs ``surface-faces`` (per-face metal)
conductors with the panel method through
``sipi.two-ground-face-panel-transmission-line/1``. Versions 1 and 2 keep
refusing that combination.
``sipi.method-transmission-line/4`` admits what version 3 admits and also runs
``surface-faces`` conductors with the panel method under a bottom ground with
open top and sides (microstrip, single or coupled) through
``sipi.grounded-face-panel-transmission-line/1``. Version 3 keeps refusing that
combination; every other input of version 4 runs what version 3 runs.
``sipi.method-transmission-line/5`` admits what version 4 admits; under a
bottom ground with open top and sides its ``panel`` method runs
``surface-faces`` conductors on corner-power panels through
``sipi.grounded-corner-face-panel-transmission-line/1``, whose controls add
``extrapolate``. Version 4 keeps the constant panels there; every other input
of version 5 runs what version 4 runs.
``sipi.method-transmission-line/6`` admits what version 5 admits and runs that
combination through ``sipi.grounded-corner-face-panel-transmission-line/2``
(three extrapolation levels); every other input of version 6 runs what
version 5 runs.
``sipi.method-transmission-line/7`` admits what version 6 admits, runs it the
same way, and adds an optional ``ground_bands`` field, admitted only for that
corner face combination with the panel method: it runs the line through
``sipi.grounded-corner-face-panel-transmission-line/3`` with those bands (the
bottom plane split into metal bands about the signals). Without the field a
version 7 document runs exactly what version 6 runs.
"""
import dataclasses
import json

from ._validation import _json_loads
from .document import _keys, _unique_object
from .grounded_corner_conductor import _CONTROLS as _CORNER_KEYS
from .grounded_corner_face_panel_line import GroundedCornerFacePanelTransmissionLineDocument
from .grounded_face_panel_line import GroundedFacePanelTransmissionLineDocument
from .line_model import TransmissionLineDocument
from .open_panel_line import OpenPanelTransmissionLineDocument
from .panel_line import PanelTransmissionLineDocument
from .recovered_line import RecoveredTransmissionLineDocument
from .two_ground_face_panel_line import TwoGroundFacePanelTransmissionLineDocument
from .two_ground_panel_line import TwoGroundPanelTransmissionLineDocument


__all__ = ['MethodTransmissionLineDocument', 'CURRENT_METHODS', 'METHODS_BY_SCHEMA', 'RECOVERED_METHOD',
           'FACE_PANEL_SCHEMAS', 'FACE_PANEL_BOUNDARIES', 'CORNER_FACE_SCHEMAS']

_SCHEMA = 'sipi.method-transmission-line/1'
CURRENT_METHODS = ('panel', 'volume-p1')  # the values of version 1, unchanged
RECOVERED_METHOD = 'volume-p1-recovered'
METHODS_BY_SCHEMA = {_SCHEMA: CURRENT_METHODS,
                     'sipi.method-transmission-line/2': CURRENT_METHODS+(RECOVERED_METHOD,),
                     'sipi.method-transmission-line/3': CURRENT_METHODS+(RECOVERED_METHOD,),
                     'sipi.method-transmission-line/4': CURRENT_METHODS+(RECOVERED_METHOD,),
                     'sipi.method-transmission-line/5': CURRENT_METHODS+(RECOVERED_METHOD,),
                     'sipi.method-transmission-line/6': CURRENT_METHODS+(RECOVERED_METHOD,),
                     'sipi.method-transmission-line/7': CURRENT_METHODS+(RECOVERED_METHOD,)}
_TWO_GROUND = ('ground', 'ground', 'open')
_GROUNDED = ('ground', 'open', 'open')
# Versions whose panel method also admits surface-faces (per-face metal)
# conductors, and the boundaries (bottom, top, sides) where each admits them.
FACE_PANEL_BOUNDARIES = {'sipi.method-transmission-line/3': (_TWO_GROUND,),
                         'sipi.method-transmission-line/4': (_TWO_GROUND, _GROUNDED),
                         'sipi.method-transmission-line/5': (_TWO_GROUND, _GROUNDED),
                         'sipi.method-transmission-line/6': (_TWO_GROUND, _GROUNDED),
                         'sipi.method-transmission-line/7': (_TWO_GROUND, _GROUNDED)}
FACE_PANEL_SCHEMAS = tuple(FACE_PANEL_BOUNDARIES)
# Versions whose bottom-ground surface-faces panel method uses corner-power panels,
# and the corner face line version each runs (two and three extrapolation levels).
CORNER_FACE_LINE = {'sipi.method-transmission-line/5': 'sipi.grounded-corner-face-panel-transmission-line/1',
                    'sipi.method-transmission-line/6': 'sipi.grounded-corner-face-panel-transmission-line/2',
                    'sipi.method-transmission-line/7': 'sipi.grounded-corner-face-panel-transmission-line/2'}
CORNER_FACE_SCHEMAS = tuple(CORNER_FACE_LINE)
# Versions with the optional ground_bands field and the corner face line that runs it.
BANDED_LINE = {'sipi.method-transmission-line/7': 'sipi.grounded-corner-face-panel-transmission-line/3'}
_BANDS_WHERE = ('ground_bands requires the panel method with surface-faces under a bottom ground '
                'with open top and sides')
_FACES_ONLY_TWO_GROUND = ('the panel current method supports surface-faces (per-face metal) only between '
                          'two grounds with open sides; the bottom-ground and open-box panel solves '
                          'return whole-conductor currents only')
_FACES_NOT_OPEN = ('the panel current method supports surface-faces (per-face metal) only between '
                   'two grounds with open sides or under a bottom ground with open top and sides; '
                   'the open-box panel solve returns whole-conductor currents only')
_PANEL_KEYS = ('panels_per_edge', 'ground_modes', 'interpolation_degree')
_OPEN_PANEL_KEYS = ('panels_per_edge', 'interpolation_degree')  # no ground plane, no ground modes
_OPEN = ('open', 'open', 'open')


def _metal(conductor):
    """The whole-surface metal record equivalent to a ``surface`` conductor."""
    if 'roughness_rms' in conductor:  # transmission-line/1 Hammerstad RMS, zero included
        roughness = dict(kind='hammerstad', rms_m=conductor['roughness_rms'])
    else:
        roughness = conductor['roughness']
    return dict(conductivity=conductor['conductivity'],
                relative_permeability=conductor['relative_permeability'], roughness=roughness)


def _boundary_line(line, section):
    """A line whose conductor is perfect or surface-boundaries, or a refusal."""
    conductor = line['conductor']
    if conductor['kind'] in ('perfect', 'surface-boundaries'):
        return line
    if conductor['kind'] != 'surface':
        raise ValueError('panel current method supports perfect, surface and surface-boundaries conductors')
    metal = _metal(conductor)
    out = dict(line)
    if out['schema'] in ('sipi.transmission-line/1', 'sipi.transmission-line/2'):
        out['schema'] = 'sipi.transmission-line/3'
    out['conductor'] = dict(kind='surface-boundaries', ground_thickness=conductor['ground_thickness'],
        conductors={t.name: metal for t in section.traces if not t.ground}, reference=metal)
    return TransmissionLineDocument.from_dict(out).to_dict()


def _two_ground(line, section, panel):
    conductor = line['conductor']
    if conductor['kind'] == 'surface':
        signals = {t.name: _metal(conductor) for t in section.traces if not t.ground}
        reference = _metal(conductor)
    elif conductor['kind'] == 'surface-boundaries':
        signals, reference = conductor['conductors'], conductor['reference']
    else:
        raise ValueError('two-ground panel current method requires surface or surface-boundaries conductors')
    surfaces = dict(kind='surfaces', bottom=reference, top=reference, sides=None,
                    conductors={t.name: reference for t in section.traces if t.ground})
    return TwoGroundPanelTransmissionLineDocument.from_dict(dict(
        schema='sipi.two-ground-panel-transmission-line/1', cross_section=line['cross_section'],
        frequency_hz=line['frequency_hz'], materials=line['materials'], conductors=signals,
        reference=surfaces, ground_thickness_m=conductor['ground_thickness'], length_m=line['length_m'],
        reference_ohms=line['reference_ohms'], panel=panel))


def _two_ground_faces(line, section, panel):
    """The two-ground face panel line with the same per-face metals.

    A single reference metal is applied to both planes and to every ground
    trace, as ``_two_ground`` does for whole-conductor metals; explicit
    reference surfaces pass through unchanged.
    """
    conductor = line['conductor']
    reference = conductor['reference']
    if not (isinstance(reference, dict) and reference.get('kind') == 'surfaces'):
        reference = dict(kind='surfaces', bottom=reference, top=reference, sides=None,
                         conductors={t.name: reference for t in section.traces if t.ground})
    return TwoGroundFacePanelTransmissionLineDocument.from_dict(dict(
        schema='sipi.two-ground-face-panel-transmission-line/1', cross_section=line['cross_section'],
        frequency_hz=line['frequency_hz'], materials=line['materials'], conductors=conductor['conductors'],
        reference=reference, ground_thickness_m=conductor['ground_thickness'], length_m=line['length_m'],
        reference_ohms=line['reference_ohms'], panel=panel))


def _grounded_faces(line, section, panel):
    """The bottom-ground face panel line with the same per-face metals.

    A single reference metal is applied to the bottom plane and to every ground
    trace, as the whole-conductor panel line does; explicit reference surfaces
    pass through unchanged.
    """
    conductor = line['conductor']
    reference = conductor['reference']
    if not (isinstance(reference, dict) and reference.get('kind') == 'surfaces'):
        reference = dict(kind='surfaces', bottom=reference, top=None, sides=None,
                         conductors={t.name: reference for t in section.traces if t.ground})
    return GroundedFacePanelTransmissionLineDocument.from_dict(dict(
        schema='sipi.grounded-face-panel-transmission-line/1', cross_section=line['cross_section'],
        frequency_hz=line['frequency_hz'], materials=line['materials'], conductors=conductor['conductors'],
        reference=reference, ground_thickness_m=conductor['ground_thickness'], length_m=line['length_m'],
        reference_ohms=line['reference_ohms'], panel=panel))


def _grounded_corner_faces(line, section, panel, schema='sipi.grounded-corner-face-panel-transmission-line/1',
                           ground_bands=None):
    """The bottom-ground corner face panel line with the same per-face metals.

    The metals pass on exactly as in ``_grounded_faces``; only the current
    solve (corner-power panels, extrapolated by default) and its controls differ.
    """
    conductor = line['conductor']
    reference = conductor['reference']
    if not (isinstance(reference, dict) and reference.get('kind') == 'surfaces'):
        reference = dict(kind='surfaces', bottom=reference, top=None, sides=None,
                         conductors={t.name: reference for t in section.traces if t.ground})
    data = dict(
        schema=schema, cross_section=line['cross_section'],
        frequency_hz=line['frequency_hz'], materials=line['materials'], conductors=conductor['conductors'],
        reference=reference, ground_thickness_m=conductor['ground_thickness'], length_m=line['length_m'],
        reference_ohms=line['reference_ohms'], panel=panel)
    if ground_bands is not None:
        data['ground_bands'] = ground_bands
    return GroundedCornerFacePanelTransmissionLineDocument.from_dict(data)


def _corner_faces(schema, line):
    """Whether this method-line version runs the line on bottom-ground corner face panels."""
    section = line.cross_section.section
    return (schema in CORNER_FACE_SCHEMAS and line.to_dict()['conductor']['kind'] == 'surface-faces'
            and (section.bottom, section.top, section.sides) == _GROUNDED)


def _equivalent(data):
    """The existing document that performs the selected calculation."""
    line = TransmissionLineDocument.from_dict(data['line'])
    if data['current_method'] == 'volume-p1':
        return line
    if data['current_method'] == RECOVERED_METHOD:
        return RecoveredTransmissionLineDocument.from_dict(dict(
            schema='sipi.recovered-transmission-line/1', line=line.to_dict(), recovery=data['recovery']))
    section = line.cross_section.section
    value = line.to_dict()
    boundaries = (section.bottom, section.top, section.sides)
    if value['conductor']['kind'] == 'surface-faces' and data['schema'] in FACE_PANEL_SCHEMAS:
        if boundaries not in FACE_PANEL_BOUNDARIES[data['schema']]:
            raise ValueError(_FACES_ONLY_TWO_GROUND if data['schema'] == 'sipi.method-transmission-line/3'
                             else _FACES_NOT_OPEN)
        if boundaries == _GROUNDED and data['schema'] in CORNER_FACE_SCHEMAS:
            if 'ground_bands' in data:
                return _grounded_corner_faces(value, section, data['panel'], BANDED_LINE[data['schema']],
                                              data['ground_bands'])
            return _grounded_corner_faces(value, section, data['panel'], CORNER_FACE_LINE[data['schema']])
        if boundaries == _GROUNDED:
            return _grounded_faces(value, section, data['panel'])
        return _two_ground_faces(value, section, data['panel'])
    if boundaries == ('ground', 'open', 'open'):
        nested = _boundary_line(value, section)
        version = 2 if nested['schema'] == 'sipi.transmission-line/7' else 1
        return PanelTransmissionLineDocument.from_dict(dict(
            schema=f'sipi.panel-transmission-line/{version}', line=nested, panel=data['panel']))
    if boundaries == ('ground', 'ground', 'open'):
        return _two_ground(value, section, data['panel'])
    if boundaries == _OPEN:
        return OpenPanelTransmissionLineDocument.from_dict(dict(
            schema='sipi.open-panel-transmission-line/1', line=_boundary_line(value, section),
            panel=data['panel']))
    raise ValueError('panel current method requires a bottom ground with open top and sides, '
                     'two grounds with open sides, or open bottom, top and sides')


class MethodTransmissionLineDocument:
    """Strict saved line whose conductor-current method is explicit.

    ``current_method`` has no default. ``volume-p1`` runs the nested line as
    it is (the P1 volume-mesh surface currents of transmission-line/1-7).
    ``panel`` runs the existing panel line: a bottom ground with open top and
    sides uses ``sipi.panel-transmission-line``; two grounds with open sides use
    ``sipi.two-ground-panel-transmission-line``; open bottom, top and sides
    (grounded traces only) use ``sipi.open-panel-transmission-line``. A
    ``surface`` conductor is passed on as the same metal on every boundary. The
    panel controls are required and saved: panels_per_edge, ground_modes and
    interpolation_degree, without ground_modes for an open box. Anything the panel documents refuse is refused here;
    there is no fallback to the other method. Normalization performs no field
    solve; shared panel admission and refinement checks run in analyze().

    Version 2 (``schema='sipi.method-transmission-line/2'``) also admits
    ``volume-p1-recovered`` with required ``recovery`` controls
    (``support_fraction``); it runs ``sipi.recovered-transmission-line/1`` on the
    nested line's own mesh. Its refusals (perfect or per-face conductors,
    uncharacterised corners, supports meeting other conductors or open walls)
    are not replaced by another method. Version 1 refuses that value.

    Version 3 (``schema='sipi.method-transmission-line/3'``) admits the methods
    of version 2. Its ``panel`` method also runs a ``surface-faces`` conductor
    between two grounds with open sides as
    ``sipi.two-ground-face-panel-transmission-line/1``: each signal face, both
    planes and each ground trace (whole or per face) keep their own metal and
    roughness, applied to the face currents of one shared solve. A single
    reference metal applies to both planes and every ground trace. Other
    boundaries refuse ``surface-faces`` with the panel method. Every other
    combination runs the same document as version 2.

    Version 4 (``schema='sipi.method-transmission-line/4'``) admits what
    version 3 admits and also runs a ``surface-faces`` conductor under a bottom
    ground with open top and sides as
    ``sipi.grounded-face-panel-transmission-line/1``: each signal face, the
    bottom plane and each ground trace (whole or per face) keep their own metal
    on one shared bottom-ground panel solve. A single reference metal applies
    to the plane and every ground trace. Open boxes still refuse
    ``surface-faces`` with the panel method. Every other combination runs the
    same document as version 3.

    Version 5 (``schema='sipi.method-transmission-line/5'``) admits what
    version 4 admits; a ``surface-faces`` conductor under a bottom ground with
    open top and sides runs as
    ``sipi.grounded-corner-face-panel-transmission-line/1`` instead: the same
    metals on corner-power face currents, two-level extrapolated by default.
    Its panel controls are panels_per_edge, ground_modes, interpolation_degree
    and extrapolate. A corner refusal is reported, never replaced by the
    constant panels of version 4. Every other combination runs the same
    document as version 4.

    Version 6 (``schema='sipi.method-transmission-line/6'``) runs that
    combination as ``sipi.grounded-corner-face-panel-transmission-line/2``
    (three extrapolation levels; with extrapolation panels_per_edge is a
    multiple of 4 in 32..256). Every other combination runs the same document
    as version 5.

    Version 7 (``schema='sipi.method-transmission-line/7'``) runs what version 6
    runs and admits an optional ``ground_bands`` list (inner to outer, at most
    16, each ``{"half_width_m", "metal"}``) only for that bottom-ground corner
    face combination with the panel method; with it the line runs as
    ``sipi.grounded-corner-face-panel-transmission-line/3``. Anywhere else the
    field is refused, never ignored.
    """
    def __init__(self, line, *, current_method, panel=None, recovery=None, schema=_SCHEMA, ground_bands=None):
        if not isinstance(line, TransmissionLineDocument):
            raise TypeError('line must be a TransmissionLineDocument')
        data = dict(schema=schema, line=line.to_dict(), current_method=current_method)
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
            raise ValueError('method transmission line must be an object')
        schema = data.get('schema')
        if not isinstance(schema, str) or schema not in METHODS_BY_SCHEMA:
            raise ValueError('unsupported method-transmission-line schema')
        method = data.get('current_method')
        if not isinstance(method, str) or method not in METHODS_BY_SCHEMA[schema]:
            if schema == _SCHEMA:
                hint = (f"; {RECOVERED_METHOD!r} requires sipi.method-transmission-line/2"
                        if method == RECOVERED_METHOD else '')
                raise ValueError("current_method must be 'panel' or 'volume-p1'" + hint)
            raise ValueError('current_method must be ' + ', '.join(repr(m) for m in METHODS_BY_SCHEMA[schema]))
        extra = {'panel': ('panel',), RECOVERED_METHOD: ('recovery',)}.get(method, ())
        keys = ('schema', 'line', 'current_method') + extra
        banded = schema in BANDED_LINE and 'ground_bands' in data
        if banded:
            keys += ('ground_bands',)
        _keys(data, keys, where='method transmission line')
        if banded and (method != 'panel'
                       or not _corner_faces(schema, TransmissionLineDocument.from_dict(data['line']))):
            raise ValueError(_BANDS_WHERE)
        out = dict(schema=schema, line=TransmissionLineDocument.from_dict(data['line']).to_dict(),
                   current_method=method)
        if method == RECOVERED_METHOD:
            out['recovery'] = data['recovery']
            out['recovery'] = _equivalent(out).to_dict()['recovery']
        if method == 'panel':
            if not isinstance(data['panel'], dict):
                raise ValueError('panel controls must be an object')
            nested = TransmissionLineDocument.from_dict(data['line'])
            section = nested.cross_section.section
            _keys(data['panel'], _CORNER_KEYS if _corner_faces(schema, nested)
                  else _OPEN_PANEL_KEYS if (section.bottom, section.top, section.sides) == _OPEN
                  else _PANEL_KEYS, where='panel controls')
            out['panel'] = dict(data['panel'])
            if banded:
                out['ground_bands'] = data['ground_bands']
            equivalent = _equivalent(out).to_dict()
            out['panel'] = equivalent['panel']
            if banded:
                out['ground_bands'] = equivalent['ground_bands']
        return out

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
        return json.dumps(self._data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)

    def to_dict(self):
        return json.loads(self.dumps())

    @property
    def line(self):
        return TransmissionLineDocument.from_dict(self.to_dict()['line'])

    @property
    def current_method(self):
        return self._data['current_method']

    def equivalent_document(self):
        """A fresh copy of the existing document that this input runs."""
        return _equivalent(self.to_dict())

    def analyze(self):
        """Run the equivalent document; the result retains this input."""
        return dataclasses.replace(self.equivalent_document().analyze(), input_json=self.dumps())
