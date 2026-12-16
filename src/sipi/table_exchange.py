# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""CSV exchange for stackup inputs and result tables; standard library only.

Tables are a transport format next to the strict JSON documents, not a new
calculation input. Import produces an existing document (cross-section/1 or /2,
template-section/1 or /2, or transmission-line/2), which is then validated by that
document's own loader. Export accepts exactly those documents. Result tables
are read from complete sipi.execution/1 receipts; derived mode quantities use
the existing rlgc_propagation contract and no new field solve.

Unit conversion is decimal: '100' in um becomes the correctly rounded float of
1e-4, and exported values convert back to the identical float. The format is
described in docs/table-exchange.md.
"""
import csv
import decimal
import io
import json
import math
import re

__all__ = ['TABLE_HEADER', 'stackup_table_to_json', 'json_to_stackup_table',
           'receipt_to_result_table', 'read_result_table', 'TableError',
           'LENGTH_UNITS', 'FREQUENCY_UNITS']

TABLE_HEADER = '#sipi-table'
_STACKUP = 'stackup/1'
_RESULT = 'result/1'
LENGTH_UNITS = {'m': '1', 'mm': '1e-3', 'um': '1e-6', 'mil': '2.54e-5', 'in': '0.0254'}
FREQUENCY_UNITS = {'Hz': '1', 'kHz': '1e3', 'MHz': '1e6', 'GHz': '1e9'}
_CONDUCTIVITY_UNITS = {'S/m': '1', 'MS/m': '1e6'}
_UNITLESS = {'': '1', '-': '1'}
_FAMILIES = {'length': LENGTH_UNITS, 'frequency': FREQUENCY_UNITS,
             'conductivity': _CONDUCTIVITY_UNITS, 'unitless': _UNITLESS,
             'ohm': {'ohm': '1'}, 'degree': {'deg': '1'}}
_HINTS = {'oz': 'oz is a copper weight, not a thickness; convert with the fabricator\'s nominal um value',
          'μm': 'write um for micrometres', 'µm': 'write um for micrometres',
          'mils': 'write mil', 'inch': 'write in', 'ghz': 'unit names are case-sensitive: GHz',
          'mhz': 'unit names are case-sensitive: MHz', 'S/mm': 'use S/m or MS/m'}
_CTX = decimal.Context(prec=60)
_NUMBER = re.compile(r'^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$')


class TableError(ValueError):
    """A rejected table, with a one-based CSV line where one applies."""


def _fail(line, message):
    raise TableError(message if line is None else f'line {line}: {message}')


# --- reading ---------------------------------------------------------------

def _rows(text):
    if text.startswith('﻿'):
        text = text[1:]  # Spreadsheet UTF-8 export.
    try:
        rows = list(csv.reader(io.StringIO(text, newline=''), strict=True))
    except csv.Error as exc:
        raise TableError(f'malformed CSV: {exc}') from exc
    out = []
    for number, row in enumerate(rows, 1):
        cells = [cell.strip() for cell in row]
        while cells and cells[-1] == '':
            cells.pop()
        out.append((number, cells))
    return out


def _sections(text, kind):
    rows = _rows(text)
    first = next(((n, r) for n, r in rows if r), None)
    if first is None or first[1][:1] != [TABLE_HEADER]:
        if first is not None and len(first[1]) == 1 and ';' in first[1][0]:
            _fail(first[0], 'cells must be comma-separated; semicolon CSV is not accepted')
        _fail(None if first is None else first[0], f'first row must be {TABLE_HEADER},{kind}')
    if len(first[1]) != 2 or first[1][1] != kind:
        _fail(first[0], f'unsupported table version {",".join(first[1][1:])!r}; expected {kind}')
    sections, current = {}, None
    for number, cells in rows:
        if number <= first[0] or not cells or cells[0].startswith('#'):
            continue
        if cells[0].startswith('[') and cells[0].endswith(']'):
            if len(cells) != 1:
                _fail(number, 'a section row must contain only [name]')
            name = cells[0][1:-1]
            if name in sections:
                _fail(number, f'duplicate section [{name}]')
            current = sections[name] = dict(line=number, header=None, rows=[])
        elif current is None:
            _fail(number, 'data before the first [section]')
        elif current['header'] is None:
            current['header'] = (number, cells)
        else:
            current['rows'].append((number, cells))
    for name, section in sections.items():
        if section['header'] is None:
            _fail(section['line'], f'section [{name}] has no header row')
    return sections


def _column(cell, line):
    match = re.fullmatch(r'([A-Za-z_][A-Za-z0-9_]*)(?:\[([^\]]*)\])?', cell)
    if match is None:
        _fail(line, f'invalid column header {cell!r}; use name or name[unit]')
    return match.group(1), match.group(2)


def _scale(unit, family, line, where):
    table = _FAMILIES[family]
    unit = '' if unit is None else unit
    if unit not in table:
        hint = _HINTS.get(unit)
        allowed = ', '.join(u for u in table if u) or '(none)'
        _fail(line, f'{where}: unsupported unit {unit!r} for {family}; allowed: {allowed}'
              + (f' ({hint})' if hint else ''))
    return decimal.Decimal(table[unit])


def _decimal(text, line, where):
    if not _NUMBER.match(text):
        hint = ' (use . as decimal point, no thousands separators)' if ',' in text else ''
        _fail(line, f'{where}: {text!r} is not a finite decimal number{hint}')
    return decimal.Decimal(text)


def _value(text, unit, family, line, where):
    scaled = _CTX.multiply(_decimal(text, line, where), _scale(unit, family, line, where))
    value = float(scaled)
    if not math.isfinite(value):
        _fail(line, f'{where}: value is out of range')
    return value


def _boolean(text, line, where):
    lowered = text.lower()
    if lowered not in ('true', 'false'):
        _fail(line, f'{where}: expected true or false, not {text!r}')
    return lowered == 'true'


_ROW_COLUMNS = {
    'layers': {'name': 'text', 'thickness': 'length', 'eps_r': 'unitless', 'tan_delta': 'unitless'},
    'traces': {'name': 'text', 'x': 'length', 'width': 'length', 'top_width': 'length',
               'y': 'length', 'layer': 'text', 'face': 'text', 'thickness': 'length',
               'ground': 'bool'},
    'frequencies': {'frequency': 'frequency'},
}
_REQUIRED_COLUMNS = {'layers': ('name', 'thickness', 'eps_r', 'tan_delta'),
                     'traces': ('name', 'x', 'width', 'thickness', 'ground'),
                     'frequencies': ('frequency',)}
_KEYS = {
    'box': {'width': 'length', 'bottom': 'text', 'top': 'text', 'sides': 'text', 'layer_order': 'text'},
    'mesh': {'edge_size': 'length', 'far_size': 'length', 'grade': 'unitless', 'min_angle': 'degree'},
    'line': {'length': 'length', 'reference': 'ohm'},
    'conductor': {'kind': 'text', 'conductivity': 'conductivity', 'relative_permeability': 'unitless',
                  'ground_thickness': 'length', 'roughness': 'text', 'roughness_rms': 'length',
                  'rz_10point': 'length'},
}


def _table(sections, name):
    section = sections[name]
    line, cells = section['header']
    columns = [_column(cell, line) for cell in cells]
    names = [c[0] for c in columns]
    allowed = _ROW_COLUMNS[name]
    for column, unit in columns:
        if column not in allowed:
            _fail(line, f'[{name}] has unknown column {column!r}; allowed: {", ".join(allowed)}')
        if allowed[column] in ('text', 'bool') and unit is not None:
            _fail(line, f'[{name}] column {column!r} takes no unit')
        if allowed[column] not in ('text', 'bool'):
            _scale(unit, allowed[column], line, f'[{name}] {column}')
    if len(set(names)) != len(names):
        _fail(line, f'[{name}] has a duplicate column')
    missing = [c for c in _REQUIRED_COLUMNS[name] if c not in names]
    if missing:
        _fail(line, f'[{name}] is missing column(s): {", ".join(missing)}')
    if not section['rows']:
        _fail(line, f'[{name}] has no data rows')
    out = []
    for number, cells in section['rows']:
        if len(cells) > len(columns):
            _fail(number, f'[{name}] row has more cells than the header')
        cells = cells + [''] * (len(columns) - len(cells))
        record = {}
        for (column, unit), text in zip(columns, cells):
            where = f'[{name}] {column}'
            kind = allowed[column]
            if text == '':
                continue
            if kind == 'text':
                record[column] = text
            elif kind == 'bool':
                record[column] = _boolean(text, number, where)
            else:
                record[column] = _value(text, unit, kind, number, where)
        out.append((number, record))
    return out


def _pairs(sections, name):
    section = sections[name]
    line, cells = section['header']
    if cells not in (['key', 'value'], ['key', 'value', 'unit']):
        _fail(line, f'[{name}] header must be key,value,unit')
    allowed = _KEYS.get(name)
    out = {}
    for number, row in section['rows']:
        if len(row) > 3:
            _fail(number, f'[{name}] rows are key,value[,unit]')
        row = row + [''] * (3 - len(row))  # Trailing empty cells were trimmed.
        key, text, unit = row[0], row[1], (row[2] or None)
        if key in out:
            _fail(number, f'[{name}] duplicate key {key!r}')
        if allowed is not None:
            if key not in allowed:
                _fail(number, f'[{name}] unknown key {key!r}; allowed: {", ".join(allowed)}')
            if allowed[key] == 'text':
                if unit:
                    _fail(number, f'[{name}] {key} takes no unit')
                out[key] = (number, text)
            else:
                out[key] = (number, _value(text, unit, allowed[key], number, f'[{name}] {key}'))
        else:
            out[key] = (number, text, unit)
    return out


def _require(pairs, name, keys, line):
    missing = [k for k in keys if k not in pairs]
    if missing:
        _fail(line, f'[{name}] is missing key(s): {", ".join(missing)}')


def _template_parameter(number, text, unit, key):
    if text == '':
        return None
    family = 'length' if unit in LENGTH_UNITS else ('frequency' if unit in FREQUENCY_UNITS else 'unitless')
    return _value(text, unit, family, number, f'[template] {key}')


def _template_document(sections):
    from .template_document import TemplateSectionDocument
    pairs = _pairs(sections, 'template')
    line = sections['template']['line']
    if 'template' not in pairs:
        _fail(line, '[template] needs a template row naming the section template')
    number, name, unit = pairs.pop('template')
    if unit:
        _fail(number, '[template] template takes no unit')
    # The box rule changes the geometry, so the table states it explicitly:
    # v1 is template-section/1, v2 is template-section/2 (resolved boxes).
    if 'box_rule' not in pairs:
        _fail(line, '[template] needs a box_rule row: v1 (template-section/1) or v2 (template-section/2)')
    rule_line, rule, rule_unit = pairs.pop('box_rule')
    if rule_unit or rule not in ('v1', 'v2'):
        _fail(rule_line, '[template] box_rule must be v1 or v2, without a unit')
    schema = 'sipi.template-section/1' if rule == 'v1' else 'sipi.template-section/2'
    parameters = {key: _template_parameter(n, text, unit, key) for key, (n, text, unit) in pairs.items()}
    mesh = _mesh(sections)
    try:
        return TemplateSectionDocument(name, parameters, mesh=mesh, schema=schema).dumps()
    except (TypeError, ValueError) as exc:
        _fail(line, f'[template] rejected by the template-section document: {exc}')


def _mesh(sections):
    if 'mesh' not in sections:
        return None
    return {key: value for key, (_, value) in _pairs(sections, 'mesh').items()}


def _section(sections):
    from .crosssection import CrossSection, Layer, Trace
    for name in ('layers', 'traces', 'box'):
        if name not in sections:
            _fail(None, f'a stackup table needs [layers], [traces] and [box] (or [template]); missing [{name}]')
    box = _pairs(sections, 'box')
    _require(box, 'box', ('width', 'bottom', 'top', 'sides', 'layer_order'), sections['box']['line'])
    order_line, order = box.pop('layer_order')
    if order not in ('top-down', 'bottom-up'):
        _fail(order_line, '[box] layer_order must be top-down or bottom-up')
    layers = []
    for number, row in _table(sections, 'layers'):
        missing = [c for c in _REQUIRED_COLUMNS['layers'] if c not in row]
        if missing:
            _fail(number, f'[layers] row is missing {", ".join(missing)}')
        try:
            layers.append(Layer(row['name'], row['thickness'], row['eps_r'], row['tan_delta']))
        except (TypeError, ValueError) as exc:
            _fail(number, f'[layers] {exc}')
    if order == 'top-down':
        layers.reverse()
    bottoms, y = {}, 0.0
    for layer in layers:
        bottoms[layer.name] = (y, y + layer.thickness)
        y += layer.thickness
    traces = []
    for number, row in _table(sections, 'traces'):
        missing = [c for c in _REQUIRED_COLUMNS['traces'] if c not in row]
        if missing:
            _fail(number, f'[traces] row is missing {", ".join(missing)}')
        if 'y' in row:
            if 'layer' in row or 'face' in row:
                _fail(number, '[traces] give either y or layer+face, not both')
            y = row['y']
        elif 'layer' in row and 'face' in row:
            if row['layer'] not in bottoms:
                _fail(number, f'[traces] unknown layer {row["layer"]!r}')
            if row['face'] not in ('bottom', 'top'):
                _fail(number, '[traces] face must be bottom or top')
            y = bottoms[row['layer']][row['face'] == 'top']
        else:
            _fail(number, '[traces] each trace needs y, or layer and face')
        try:
            traces.append(Trace(row['name'], row['x'], row['width'], y, row['thickness'],
                                row['ground'], row.get('top_width')))
        except (TypeError, ValueError) as exc:
            _fail(number, f'[traces] {exc}')
    values = {key: value for key, (_, value) in box.items()}
    try:
        return CrossSection(layers, traces, values['width'], bottom=values['bottom'],
                            top=values['top'], sides=values['sides'])
    except (TypeError, ValueError) as exc:
        _fail(sections['box']['line'], f'cross-section rejected: {exc}')


def _conductor(sections):
    pairs = _pairs(sections, 'conductor')
    line = sections['conductor']['line']
    _require(pairs, 'conductor', ('kind',), line)
    kind_line, kind = pairs['kind']
    if kind == 'perfect':
        if len(pairs) != 1:
            _fail(line, '[conductor] kind perfect takes no other keys')
        return {'kind': 'perfect'}
    if kind != 'surface':
        _fail(kind_line, '[conductor] kind must be perfect or surface (other conductor models: use JSON)')
    _require(pairs, 'conductor', ('conductivity', 'relative_permeability', 'ground_thickness', 'roughness'), line)
    rough_line, rough = pairs['roughness']
    needs = {'smooth': None, 'hammerstad': 'roughness_rms', 'groiss': 'roughness_rms',
             'cannonball-huray': 'rz_10point'}
    if rough not in needs:
        _fail(rough_line, '[conductor] roughness must be smooth, hammerstad, groiss or '
              'cannonball-huray (causal-huray lists: use JSON)')
    extra = set(pairs) - {'kind', 'conductivity', 'relative_permeability', 'ground_thickness',
                          'roughness'} - ({needs[rough]} if needs[rough] else set())
    if extra:
        _fail(line, f'[conductor] key(s) {", ".join(sorted(extra))} do not apply to roughness {rough}')
    if needs[rough]:
        _require(pairs, 'conductor', (needs[rough],), line)
    roughness = {'kind': rough}
    if rough in ('hammerstad', 'groiss'):
        roughness['rms_m'] = pairs['roughness_rms'][1]
    elif rough == 'cannonball-huray':
        roughness['rz_10point_m'] = pairs['rz_10point'][1]
    return dict(kind='surface', conductivity=pairs['conductivity'][1],
                relative_permeability=pairs['relative_permeability'][1],
                ground_thickness=pairs['ground_thickness'][1], roughness=roughness)


def stackup_table_to_json(text):
    """Return canonical JSON of the document a stackup/1 table describes.

    Raises TableError (a ValueError) naming the CSV line for table problems;
    the target document's own validation runs last and its message is kept.
    """
    if not isinstance(text, str):
        raise TypeError('table text must be str')
    sections = _sections(text, _STACKUP)
    known = {'layers', 'traces', 'box', 'mesh', 'template', 'line', 'frequencies', 'conductor'}
    unknown = sorted(set(sections) - known)
    if unknown:
        _fail(sections[unknown[0]]['line'], f'unknown section [{unknown[0]}]; allowed: '
              + ', '.join(f'[{k}]' for k in sorted(known)))
    line_parts = [k for k in ('line', 'frequencies', 'conductor') if k in sections]
    if 'template' in sections:
        clash = [k for k in ('layers', 'traces', 'box', *line_parts) if k in sections]
        if clash:
            _fail(sections[clash[0]]['line'], f'[template] cannot be combined with [{clash[0]}]')
        return _template_document(sections)
    from .document import CrossSectionDocument
    section = _section(sections)
    mesh = _mesh(sections)  # its row errors carry their own line, outside the document check
    try:
        cross = CrossSectionDocument(section, mesh=mesh)
    except (TypeError, ValueError) as exc:
        _fail(None, f'cross-section document rejected: {exc}')
    header = [_column(c, sections['traces']['header'][0])[0] for c in sections['traces']['header'][1]]
    if 'top_width' in header and cross.to_dict()['schema'] == 'sipi.cross-section/1':
        # An explicit top-width column keeps the tapered schema, as exported.
        data = cross.to_dict()
        data['schema'] = 'sipi.cross-section/2'
        for row in data['traces']:
            row['top_width'] = row['width']
        cross = CrossSectionDocument.from_dict(data)
    if not line_parts:
        return cross.dumps()
    if len(line_parts) != 3:
        missing = [k for k in ('line', 'frequencies', 'conductor') if k not in sections]
        _fail(None, 'a transmission line needs [line], [frequencies] and [conductor]; missing '
              + ', '.join(f'[{k}]' for k in missing))
    pairs = _pairs(sections, 'line')
    _require(pairs, 'line', ('length', 'reference'), sections['line']['line'])
    frequency = [row['frequency'] for _, row in _table(sections, 'frequencies')]
    from .line_model import TransmissionLineDocument
    try:
        return TransmissionLineDocument(cross, frequency, materials={}, conductor=_conductor(sections),
            length=pairs['length'][1], z_ref=pairs['reference'][1],
            schema='sipi.transmission-line/2').dumps()
    except (TypeError, ValueError) as exc:
        _fail(None, f'transmission-line document rejected: {exc}')


# --- writing ---------------------------------------------------------------

def _format(value, unit=None, family=None):
    """Shortest text that reads back to exactly this float in the given unit."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise TableError('cannot write a nonfinite or nonnumeric value')
    value = float(value)
    text = repr(value)
    if unit is None or _FAMILIES[family][unit] == '1':
        return text
    scale = decimal.Decimal(_FAMILIES[family][unit])
    exact = _CTX.divide(decimal.Decimal(text), scale)
    # Reading multiplies by the same scale with correct rounding; choose the
    # fewest significant digits that reproduce the float, at most 60.
    for digits in range(1, 61):
        candidate = decimal.Context(prec=digits).plus(exact)
        if float(_CTX.multiply(candidate, scale)) == value:
            break
    candidate = candidate.normalize(_CTX)
    return format(candidate, 'f') if -15 < candidate.adjusted() < 15 else str(candidate)


def _writer(header, comments=()):
    stream = io.StringIO(newline='')
    writer = csv.writer(stream, lineterminator='\r\n')
    writer.writerow([TABLE_HEADER, header])
    for comment in comments:
        writer.writerow(['# ' + comment])
    return stream, writer


def _check_unit(name, unit, family):
    if unit not in _FAMILIES[family]:
        raise ValueError(f'{name} must be one of {", ".join(_FAMILIES[family])}')


def json_to_stackup_table(text, *, length_unit='m', frequency_unit='Hz', layer_order='top-down'):
    """Write a stackup/1 table for cross-section/1-2, template-section/1-2 or
    transmission-line/2 (no dispersive materials, perfect or surface conductor).

    Reading the result reproduces the canonical input JSON exactly.
    """
    from .execution import normalize_saved
    _check_unit('length_unit', length_unit, 'length')
    _check_unit('frequency_unit', frequency_unit, 'frequency')
    if layer_order not in ('top-down', 'bottom-up'):
        raise ValueError('layer_order must be top-down or bottom-up')
    data = json.loads(normalize_saved(text, max_input_bytes=max(262144, len(text.encode('utf-8')))))
    schema = data['schema']
    L = lambda v: _format(v, length_unit, 'length')  # noqa: E731
    stream, writer = _writer(_STACKUP, [f'exported from {schema}'])
    if schema in ('sipi.template-section/1', 'sipi.template-section/2'):
        rule = 'v1' if schema == 'sipi.template-section/1' else data['box_rule']
        writer.writerows([[], ['[template]'], ['key', 'value', 'unit'], ['template', data['template']],
                          ['box_rule', rule]])
        for key, value in data['parameters'].items():
            if value is None:
                writer.writerow([key])  # no value cell: null
            else:
                writer.writerow([key, _format(value), '-'])
        _write_mesh(writer, data['cross_section']['mesh'], L, length_unit)
        return stream.getvalue()
    if schema == 'sipi.transmission-line/2':
        line = data
        if line['materials']:
            raise ValueError('dispersive materials have no table form; keep this document as JSON')
        if line['conductor']['kind'] not in ('perfect', 'surface'):
            raise ValueError('only perfect or surface conductors have a table form; keep this document as JSON')
        data = line['cross_section']
    elif schema not in ('sipi.cross-section/1', 'sipi.cross-section/2'):
        raise ValueError(f'{schema} has no stackup table form; supported: cross-section/1, /2, '
                         'template-section/1, /2, transmission-line/2')
    else:
        line = None
    layers = data['layers'][::-1] if layer_order == 'top-down' else data['layers']
    writer.writerows([[], ['[layers]'], ['name', f'thickness[{length_unit}]', 'eps_r', 'tan_delta']])
    for layer in layers:
        writer.writerow([layer['name'], L(layer['thickness']), _format(layer['eps_r']), _format(layer['tan_delta'])])
    tapered = data['schema'] == 'sipi.cross-section/2'
    header = ['name', f'x[{length_unit}]', f'width[{length_unit}]']
    header += [f'top_width[{length_unit}]'] if tapered else []
    header += [f'y[{length_unit}]', f'thickness[{length_unit}]', 'ground']
    writer.writerows([[], ['[traces]'], header])
    for t in data['traces']:
        row = [t['name'], L(t['x']), L(t['width'])] + ([L(t['top_width'])] if tapered else [])
        writer.writerow(row + [L(t['y']), L(t['thickness']), 'true' if t['ground'] else 'false'])
    box = data['box']
    writer.writerows([[], ['[box]'], ['key', 'value', 'unit'],
                      ['width', L(box['width']), length_unit], ['bottom', box['bottom']],
                      ['top', box['top']], ['sides', box['sides']], ['layer_order', layer_order]])
    _write_mesh(writer, data['mesh'], L, length_unit)
    if line is not None:
        writer.writerows([[], ['[line]'], ['key', 'value', 'unit'],
                          ['length', L(line['length_m']), length_unit],
                          ['reference', _format(line['reference_ohms']), 'ohm']])
        writer.writerows([[], ['[frequencies]'], [f'frequency[{frequency_unit}]']])
        writer.writerows([[_format(f, frequency_unit, 'frequency')] for f in line['frequency_hz']])
        c = line['conductor']
        writer.writerows([[], ['[conductor]'], ['key', 'value', 'unit'], ['kind', c['kind']]])
        if c['kind'] == 'surface':
            r = c['roughness']
            writer.writerows([['conductivity', _format(c['conductivity']), 'S/m'],
                              ['relative_permeability', _format(c['relative_permeability']), '-'],
                              ['ground_thickness', L(c['ground_thickness']), length_unit],
                              ['roughness', r['kind']]])
            if 'rms_m' in r:
                writer.writerow(['roughness_rms', L(r['rms_m']), length_unit])
            if 'rz_10point_m' in r:
                writer.writerow(['rz_10point', L(r['rz_10point_m']), length_unit])
    return stream.getvalue()


def _write_mesh(writer, mesh, L, length_unit):
    if not mesh:
        return
    writer.writerows([[], ['[mesh]'], ['key', 'value', 'unit']])
    for key in sorted(mesh):
        if key in ('edge_size', 'far_size'):
            writer.writerow([key, L(mesh[key]), length_unit])
        else:
            writer.writerow([key, _format(mesh[key]), 'deg' if key == 'min_angle' else '-'])


# --- results ---------------------------------------------------------------

def _complex(value):
    import numpy as np
    if isinstance(value, dict):
        return np.asarray(value['real']) + 1j * np.asarray(value['imag'])
    return np.asarray(value, dtype=float)


def _modes(frequency, R, L, G, C):
    """Mode rows from the existing propagation contract; None with a reason otherwise."""
    from .constants import SPEED_OF_LIGHT
    from .propagation import rlgc_propagation
    try:
        p = rlgc_propagation(frequency, R=R, L=L, G=G, C=C)
    except ValueError as exc:
        return None, 'omitted: ' + str(exc)
    rows = []
    omega = 2 * math.pi * p.frequency
    for i, f in enumerate(p.frequency):
        for j, mode in enumerate(p.modes):
            delay = p.beta[i, j] / omega[i]
            z = p.z_characteristic[i, j]
            rows.append(dict(frequency=float(f), mode=mode, z_real=float(z.real), z_imag=float(z.imag),
                eps_eff=float((SPEED_OF_LIGHT * delay) ** 2), delay=float(delay),
                alpha=float(p.alpha[i, j]), loss_db=float(p.attenuation_db_per_m[i, j]),
                conductor_db=float(p.conductor_db_per_m[i, j]),
                dielectric_db=float(p.dielectric_db_per_m[i, j])))
    return rows, None


def _result_sections(receipt):
    import numpy as np
    schema = receipt['input']['schema']
    result = receipt['result']
    out = []  # (name, header, rows, note)
    if schema in ('sipi.cross-section/1', 'sipi.cross-section/2', 'sipi.cross-section/3',
                  'sipi.template-section/1', 'sipi.template-section/2'):
        names = result['names']
        n = len(names)
        C, C0, CL, L = (np.asarray(result[k], dtype=float).reshape(n, n) for k in
                        ('C_f_per_m', 'C0_f_per_m', 'C_loss_f_per_m', 'L_h_per_m'))
        out.append(('matrices', ['row', 'column', 'C[F/m]', 'C0[F/m]', 'C_loss[F/m]', 'L[H/m]'],
                    [[a, b, _format(C[i, j]), _format(C0[i, j]), _format(CL[i, j]), _format(L[i, j])]
                     for i, a in enumerate(names) for j, b in enumerate(names)], None))
        header = ['mode', 'z[ohm]', 'eps_eff', 'delay[s/m]']
        if n == 1:
            out.append(('modes', header, [['single', _format(result['z0_ohm']),
                        _format(result['eps_eff']), _format(result['delay_s_per_m'])]], None))
        else:
            # Lossless static modes: frequency cancels from sqrt(L/C) and beta/omega.
            zero = np.zeros((1, n, n))
            rows, reason = _modes([1.0], zero, L[None], zero, C[None])
            out.append(('modes', header, [] if rows is None else
                        [[r['mode'], _format(r['z_real']), _format(r['eps_eff']), _format(r['delay'])]
                         for r in rows], reason))
    elif schema in tuple(f'sipi.transmission-line/{v}' for v in range(1, 8)):
        names = result['names']
        f = np.asarray(result['frequency_hz'], dtype=float)
        n = len(names)
        R, L, G, C = (np.asarray(result[k], dtype=float).reshape(len(f), n, n)
                      for k in ('R_ohm_per_m', 'L_h_per_m', 'G_s_per_m', 'C_f_per_m'))
        out.append(('rlgc', ['frequency[Hz]', 'row', 'column', 'R[ohm/m]', 'L[H/m]', 'G[S/m]', 'C[F/m]'],
                    [[_format(f[k]), a, b, _format(R[k, i, j]), _format(L[k, i, j]),
                      _format(G[k, i, j]), _format(C[k, i, j])]
                     for k in range(len(f)) for i, a in enumerate(names) for j, b in enumerate(names)], None))
        positive = f > 0
        header = ['frequency[Hz]', 'mode', 'z_real[ohm]', 'z_imag[ohm]', 'eps_eff', 'delay[s/m]',
                  'alpha[Np/m]', 'loss[dB/m]', 'conductor_loss[dB/m]', 'dielectric_loss[dB/m]']
        if not positive.any():
            rows, reason = None, 'omitted: no positive frequency'
        else:
            rows, reason = _modes(f[positive], R[positive], L[positive], G[positive], C[positive])
            if rows is not None and not positive.all():
                reason = 'DC rows omitted; propagation excludes DC'
        out.append(('propagation', header, [] if rows is None else
                    [[_format(r['frequency']), r['mode']] + [_format(r[k]) for k in
                     ('z_real', 'z_imag', 'eps_eff', 'delay', 'alpha', 'loss_db', 'conductor_db', 'dielectric_db')]
                     for r in rows], reason))
    elif schema in tuple(f'sipi.impedance-study/{v}' for v in range(1, 5)):
        keys = sorted({k for row in result['rows'] for k in row['parameters']})
        header = ['index'] + [f'parameter:{k}' for k in keys] + ['impedance[ohm]', 'error_type', 'error']
        rows = [[str(row['index'])] + ['' if row['parameters'].get(k) is None
                else _format(row['parameters'][k]) for k in keys] + [('' if row['value'] is None else _format(row['value'])),
                row['error_type'] or '', row['error'] or ''] for row in result['rows']]
        out.append(('study', header, rows, 'parameter columns keep the saved SI values; blank is null'))
        summary = result['summary'] or {}
        out.append(('summary', ['key', 'value', 'unit'],
                    [['quantity', result['quantity'], ''], ['failed', str(result['failed']), '']]
                    + [[k, _format(summary[k]), 'ohm'] for k in sorted(summary)], None))
    elif schema in tuple(f'sipi.impedance-design/{v}' for v in range(1, 5)):
        # parameter is the solved variable value, in the saved (SI) unit.
        rows = [['quantity', result['quantity'], ''], ['parameter', _format(result['parameter']), '']]
        for key in ('target', 'value', 'refined_value', 'residual', 'refined_residual'):
            rows.append([key, _format(result[key]), 'ohm'])
        out.append(('design', ['key', 'value', 'unit'], rows, None))
        out.append(('history', ['parameter', 'impedance[ohm]', 'stage'],
                    [[_format(h['parameter']), _format(h['value']), str(h['stage'])]
                     for h in result['history']], None))
    else:
        raise ValueError(f'no result table for {schema}; keep the JSON receipt '
                         '(supported: cross-section, template-section, transmission-line, '
                         'impedance-study, impedance-design)')
    return out


def receipt_to_result_table(text, *, section=None):
    """Write a result/1 table from a complete run receipt.

    Accepts sipi.execution-receipt/1 (sipi run output) or its sipi.execution/1.

    With section, write only that table as plain CSV (one header row, no
    version or section rows) for direct spreadsheet or plotting use.
    Values are SI, with the unit in each header, as shortest round-trip text.
    """
    from ._validation import _unique_object, _reject_number
    try:
        receipt = json.loads(text, object_pairs_hook=_unique_object, parse_constant=_reject_number)
    except json.JSONDecodeError as exc:
        raise ValueError(f'receipt is not JSON: {exc}') from exc
    if isinstance(receipt, dict) and receipt.get('schema') == 'sipi.execution-receipt/1':
        receipt = receipt.get('execution')  # sipi run output wraps the execution.
    if not isinstance(receipt, dict) or receipt.get('schema') != 'sipi.execution/1':
        raise ValueError('result tables are written from sipi run receipts '
                         '(sipi.execution-receipt/1 or sipi.execution/1)')
    if receipt.get('status') != 'complete' or receipt.get('result') is None:
        raise ValueError(f'receipt status is {receipt.get("status")!r}; only complete receipts have result tables')
    try:
        parts = _result_sections(receipt)
    except (KeyError, TypeError, IndexError) as exc:
        raise ValueError(f'receipt result is not in the expected form: {exc!r}') from exc
    if section is not None:
        chosen = [p for p in parts if p[0] == section]
        if not chosen:
            raise ValueError(f'no [{section}] table; available: {", ".join(p[0] for p in parts)}')
        name, header, rows, note = chosen[0]
        if not rows:
            raise ValueError(f'[{name}] is empty: {note}')
        stream = io.StringIO(newline='')
        writer = csv.writer(stream, lineterminator='\r\n')
        writer.writerows([header, *rows])
        return stream.getvalue()
    stream, writer = _writer(_RESULT, [f'from {receipt["input"]["schema"]} execution receipt; SI units'])
    for name, header, rows, note in parts:
        writer.writerows([[], [f'[{name}]']])
        if note:
            writer.writerow(['# ' + note])
        writer.writerows([header, *rows])
    return stream.getvalue()


def read_result_table(text):
    """Parse a result/1 table into {section: [dict(column -> text)]}, for checks."""
    sections = _sections(text, _RESULT)
    out = {}
    for name, section in sections.items():
        header = section['header'][1]
        out[name] = [dict(zip(header, cells + [''] * (len(header) - len(cells))))
                     for _, cells in section['rows']]
    return out
