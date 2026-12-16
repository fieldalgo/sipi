# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Workbook (.xlsx) form of sipi tables and an IPC-2581 stackup reader.

The workbook form holds exactly the rows of a ``#sipi-table`` CSV: the first
sheet, ``sipi``, has the version row and leading comments, and every further
sheet is one ``[section]`` named after it. Conversion goes through the CSV
text, so the CSV parser stays the only validator. It needs the optional extra
``sipi[xlsx]`` (openpyxl); without it a clear ImportError says how to install it.

The IPC-2581 reader extracts the stackup only: layer order, thicknesses,
dielectric constant and loss tangent, and copper thickness. It writes a
``stackup/1`` draft whose conductor placements, trace widths and spacing must
be completed by the user. Every element or value it does not use is listed,
never dropped silently. Only the Python standard library XML parser is used,
and documents with a DTD or entity declarations are refused.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
import decimal
import io
import math
import re
import zipfile
import xml.etree.ElementTree as ET

from .table_exchange import TableError, TABLE_HEADER, _rows, stackup_table_to_json, json_to_stackup_table

__all__ = ['table_to_xlsx', 'xlsx_to_table', 'stackup_xlsx_to_json', 'json_to_stackup_xlsx',
           'Ipc2581Stackup', 'read_ipc2581_stackup', 'XLSX_EXTRA']

XLSX_EXTRA = "pip install 'sipi[xlsx]'  (openpyxl==3.1.5, MIT)"
_FIRST_SHEET = 'sipi'
_MAX_UNPACKED = 64*1024*1024


def _openpyxl():
    try:
        import openpyxl
    except ModuleNotFoundError as exc:
        raise ImportError('reading or writing .xlsx needs the optional extra: ' + XLSX_EXTRA) from exc
    return openpyxl


# --- workbook form ---------------------------------------------------------------

def _cell_text(value):
    """Text of a numeric cell as the CSV would hold it."""
    if value.is_integer() and abs(value) < 1e16:
        return str(int(value))
    return repr(value)


def _as_cell(text):
    """Write a number only when reading the cell gives back the same text."""
    try:
        value = float(text)
    except ValueError:
        return text
    # Spreadsheet numbers keep 15 significant digits (openpyxl writes them that way
    # too); longer values stay text cells, so no digit is ever lost.
    if (math.isfinite(value) and re.fullmatch(r'[+-]?[0-9.eE+-]+', text) and _cell_text(value) == text
            and float(f'{value:.15g}') == value):
        return value
    return text


def table_to_xlsx(text):
    """Return .xlsx bytes holding the rows of a sipi table (any kind)."""
    openpyxl = _openpyxl()
    rows = [(n, cells) for n, cells in _rows(text) if cells]
    if not rows or rows[0][1][:1] != [TABLE_HEADER]:
        raise TableError(f'first row must be {TABLE_HEADER},<kind>')
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = _FIRST_SHEET
    for _, cells in rows:
        if cells[0].startswith('[') and cells[0].endswith(']') and len(cells) == 1:
            name = cells[0][1:-1]
            if not re.fullmatch(r'[A-Za-z0-9_]{1,31}', name) or name == _FIRST_SHEET or name in book.sheetnames:
                raise TableError(f'section [{name}] cannot be a worksheet name')
            sheet = book.create_sheet(name)
            continue
        sheet.append([_as_cell(c) for c in cells])
    stream = io.BytesIO()
    book.save(stream)
    return stream.getvalue()


def _check_archive(data):
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError('xlsx input must be bytes')
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if sum(info.file_size for info in archive.infolist()) > _MAX_UNPACKED:
                raise TableError('xlsx content unpacks to more than 64 MiB')
    except zipfile.BadZipFile as exc:
        raise TableError('input is not an .xlsx workbook (zip archive)') from exc


def _xlsx_rows(data):
    """[(sheet, [(row number, cells)])] in workbook order; formulas and dates refused."""
    openpyxl = _openpyxl()
    _check_archive(data)
    book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=False)
    try:
        if not book.sheetnames or book.sheetnames[0] != _FIRST_SHEET:
            raise TableError(f'the first worksheet must be named {_FIRST_SHEET!r} and hold the version row')
        out = []
        for name in book.sheetnames:
            sheet_rows = []
            out.append((name, sheet_rows))
            for number, row in enumerate(book[name].iter_rows(), 1):
                cells = []
                for cell in row:
                    value = cell.value
                    where = f'sheet {name!r} row {number}'
                    if cell.data_type == 'f' or (isinstance(value, str) and value.startswith('=')):
                        raise TableError(f'{where}: formulas are not read; paste values instead')
                    if value is None:
                        cells.append('')
                    elif isinstance(value, bool):
                        cells.append('true' if value else 'false')
                    elif isinstance(value, (int, float)):
                        cells.append(_cell_text(float(value)))
                    elif isinstance(value, str):
                        cells.append(value.strip())
                    else:
                        raise TableError(f'{where}: unsupported cell type {type(value).__name__}; use text or numbers')
                while cells and cells[-1] == '':
                    cells.pop()
                sheet_rows.append((number, cells))
        return out
    finally:
        book.close()


def _xlsx_table(data):
    stream = io.StringIO(newline='')
    writer = csv.writer(stream, lineterminator='\r\n')
    where, line = {}, 0
    for sheet, rows in _xlsx_rows(data):
        if sheet != _FIRST_SHEET:
            writer.writerows([[], [f'[{sheet}]']])
            line += 2
            where[line] = f'sheet {sheet!r}'
        for number, cells in rows:
            if sheet != _FIRST_SHEET and cells[:1] and cells[0].startswith('[') and cells[0].endswith(']'):
                raise TableError(f'sheet {sheet!r} row {number}: section rows belong in sheet names')
            if not cells:
                continue
            writer.writerow(cells)
            line += 1
            where[line] = f'sheet {sheet!r} row {number}'
    return stream.getvalue(), where


def xlsx_to_table(data):
    """Return the CSV text of a workbook written by table_to_xlsx (or by hand)."""
    return _xlsx_table(data)[0]


def stackup_xlsx_to_json(data):
    """Canonical input JSON from a stackup workbook; errors name sheet and row."""
    text, where = _xlsx_table(data)
    try:
        return stackup_table_to_json(text)
    except TableError as exc:
        message = str(exc)
        match = re.match(r'line (\d+): ', message)
        if match and int(match.group(1)) in where:
            message = where[int(match.group(1))] + ': ' + message[match.end():]
        raise TableError(message) from exc


def json_to_stackup_xlsx(text, **options):
    """Workbook form of json_to_stackup_table(text, **options)."""
    return table_to_xlsx(json_to_stackup_table(text, **options))


# --- IPC-2581 stackup ------------------------------------------------------------

_UNITS = {'MILLIMETER': '1e-3', 'MICRON': '1e-6', 'INCH': '0.0254'}
_DIELECTRIC = ('DIELCORE', 'DIELPREG', 'DIELBASE', 'DIELADHV')
_CONDUCTOR = ('SIGNAL', 'PLANE', 'MIXED', 'CONDUCTOR', 'CONDFILM', 'CONDFOIL')
_SPEC_TYPES = {'DIELECTRIC_CONSTANT': 'eps_r', 'LOSS_TANGENT': 'tan_delta'}


def _local(tag):
    return tag.rsplit('}', 1)[-1]


def _children(element, name):
    return [child for child in element if _local(child.tag) == name]


@dataclass(frozen=True)
class Ipc2581Stackup:
    """Stackup layers top to bottom, with what was not used or not found."""
    revision: str
    units: str
    stackup_name: str
    layers: tuple
    unsupported: tuple
    missing: tuple

    def to_dict(self):
        return dict(revision=self.revision, units=self.units, stackup_name=self.stackup_name,
                    layers=[dict(layer) for layer in self.layers], unsupported=list(self.unsupported),
                    missing=list(self.missing))

    def to_table(self, *, length_unit='um'):
        """A stackup/1 draft: dielectric [layers]; traces and box left to the user.

        The draft does not import until the user adds traces (copper layers are
        listed as comments with their thickness and a suggested layer/face),
        the box width and any missing Dk/Df. That is deliberate: the stackup
        does not say which conductors form the line or their widths.
        """
        from .table_exchange import _format, LENGTH_UNITS
        if length_unit not in LENGTH_UNITS:
            raise ValueError(f'length_unit must be one of {", ".join(LENGTH_UNITS)}')
        L = lambda v: _format(v, length_unit, 'length')  # noqa: E731
        stream = io.StringIO(newline='')
        w = csv.writer(stream, lineterminator='\r\n')
        w.writerow([TABLE_HEADER, 'stackup/1'])
        w.writerow([f'# draft from IPC-2581 revision {self.revision} stackup {self.stackup_name!r}; '
                    'complete [traces] and [box] before importing'])
        for item in self.unsupported:
            w.writerow(['# not used: ' + item])
        for item in self.missing:
            w.writerow(['# missing: ' + item])
        w.writerows([[], ['[layers]'], ['name', f'thickness[{length_unit}]', 'eps_r', 'tan_delta']])
        dielectrics = [layer for layer in self.layers if layer['kind'] == 'dielectric']
        for layer in dielectrics:
            w.writerow([layer['name'], '' if layer['thickness_m'] is None else L(layer['thickness_m']),
                        '' if layer['eps_r'] is None else repr(layer['eps_r']),
                        '' if layer['tan_delta'] is None else repr(layer['tan_delta'])])
        w.writerows([[], ['[traces]'],
                     ['name', f'x[{length_unit}]', f'width[{length_unit}]', 'layer', 'face',
                      f'thickness[{length_unit}]', 'ground']])
        for index, layer in enumerate(self.layers):
            if layer['kind'] != 'conductor':
                continue
            below = next((d for d in self.layers[index+1:] if d['kind'] == 'dielectric'), None)
            above = next((d for d in reversed(self.layers[:index]) if d['kind'] == 'dielectric'), None)
            place = (f'layer={below["name"]}, face=top' if below is not None else
                     f'layer={above["name"]}, face=bottom' if above is not None else 'no dielectric neighbour')
            thickness = ('missing' if layer['thickness_m'] is None else
                         f'{L(layer["thickness_m"])} {length_unit}')
            w.writerow([f'# copper {layer["name"]} ({layer["function"]}), thickness '
                        f'{thickness}: {place}; set x and width'])
        w.writerows([[], ['[box]'], ['key', 'value', 'unit'],
                     ['# set width, and bottom/top/sides to ground or open (planes as ground)'],
                     ['layer_order', 'top-down']])
        return stream.getvalue()


def _length(text, scale, where, missing):
    if text is None:
        missing.append(f'{where}: thickness')
        return None
    try:
        value = decimal.Decimal(text.strip())
    except decimal.InvalidOperation:
        raise ValueError(f'{where}: thickness {text!r} is not a number') from None
    result = float(decimal.Context(prec=60).multiply(value, decimal.Decimal(scale)))
    if not math.isfinite(result) or result <= 0:
        raise ValueError(f'{where}: thickness must be positive')
    return result


def read_ipc2581_stackup(text, *, stackup=None):
    """Read the stackup of an IPC-2581 (revision B or C) document.

    Supported subset (element local names; namespaces are ignored):
    IPC-2581@revision; Ecad/CadHeader@units (MILLIMETER, MICRON, INCH) and its
    Spec@name with Dielectric@type DIELECTRIC_CONSTANT/LOSS_TANGENT and
    Conductor@type CONDUCTIVITY, each with Property@value; CadData/Layer
    @name/@layerFunction/@side; CadData/Stackup@name with StackupGroup and
    StackupLayer@layerOrGroupRef/@thickness/@sequence and SpecRef@id.
    Layers are ordered by sequence, else document order, top first; a
    sequence that is not a number is refused with the layer name. Anything
    else is reported in ``unsupported``; absent values in ``missing``.
    stackup selects a Stackup by name when there are several.
    """
    if isinstance(text, (bytes, bytearray)):
        text = bytes(text).decode('utf-8')
    if not isinstance(text, str):
        raise TypeError('IPC-2581 input must be text or UTF-8 bytes')
    if re.search(r'<!\s*(DOCTYPE|ENTITY)', text, re.I):
        raise ValueError('IPC-2581 input with a DTD or entity declarations is refused')
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError(f'IPC-2581 input is not well-formed XML: {exc}') from exc
    if _local(root.tag) != 'IPC-2581':
        raise ValueError('root element must be IPC-2581')
    revision = root.get('revision', '')
    unsupported, missing = [], []
    if revision not in ('B', 'B1', 'C'):
        unsupported.append(f'revision {revision!r} (read as B/C)')
    for child in root:
        if _local(child.tag) != 'Ecad':
            unsupported.append(f'{_local(child.tag)} (outside the stackup)')
    ecads = _children(root, 'Ecad')
    if len(ecads) != 1:
        raise ValueError('expected exactly one Ecad element')
    ecad = ecads[0]
    headers, datas = _children(ecad, 'CadHeader'), _children(ecad, 'CadData')
    if len(headers) != 1 or len(datas) != 1:
        raise ValueError('expected one CadHeader and one CadData in Ecad')
    header, data = headers[0], datas[0]
    for child in ecad:
        if _local(child.tag) not in ('CadHeader', 'CadData'):
            unsupported.append(f'Ecad/{_local(child.tag)}')
    units = header.get('units')
    if units not in _UNITS:
        raise ValueError(f'CadHeader units {units!r} not supported; expected MILLIMETER, MICRON or INCH')
    specs = {}
    for child in header:
        if _local(child.tag) != 'Spec':
            unsupported.append(f'CadHeader/{_local(child.tag)}')
            continue
        name = child.get('name')
        values = specs.setdefault(name, {})
        for item in child:
            kind, type_ = _local(item.tag), item.get('type', '')
            properties = _children(item, 'Property')
            key = (_SPEC_TYPES.get(type_) if kind == 'Dielectric' else
                   'conductivity' if kind == 'Conductor' and type_ == 'CONDUCTIVITY' else None)
            if key is None or len(properties) != 1 or properties[0].get('value') is None:
                unsupported.append(f'Spec {name!r}/{kind}' + (f'@type={type_}' if type_ else ''))
                continue
            try:
                values[key] = float(properties[0].get('value'))
            except ValueError:
                raise ValueError(f'Spec {name!r} {type_}: value is not a number') from None
            if not math.isfinite(values[key]):
                raise ValueError(f'Spec {name!r} {type_}: value must be finite')
    functions = {}
    stackups = []
    for child in data:
        tag = _local(child.tag)
        if tag == 'Layer':
            functions[child.get('name')] = (child.get('layerFunction', ''), child.get('side', ''))
        elif tag == 'Stackup':
            stackups.append(child)
        else:
            unsupported.append(f'CadData/{tag}')
    if stackup is not None:
        stackups = [s for s in stackups if s.get('name') == stackup]
    if len(stackups) != 1:
        names = ', '.join(repr(s.get('name')) for s in _children(data, 'Stackup'))
        raise ValueError(f'select one Stackup by name; found {names or "none"}')
    chosen = stackups[0]
    scale = _UNITS[units]
    entries = []
    for group in chosen:
        if _local(group.tag) != 'StackupGroup':
            unsupported.append(f'Stackup/{_local(group.tag)}')
            continue
        for layer in group:
            if _local(layer.tag) != 'StackupLayer':
                unsupported.append(f'StackupGroup/{_local(layer.tag)}')
                continue
            entries.append(layer)
    if not entries:
        raise ValueError('the Stackup has no StackupLayer elements')
    if all(e.get('sequence') is not None for e in entries):
        order = {}
        for e in entries:
            text = e.get('sequence')
            try:
                value = float(text)
            except ValueError:
                value = math.nan
            if math.isnan(value):
                raise ValueError(f'StackupLayer {e.get("layerOrGroupRef")!r}: sequence {text!r} is not a number')
            order[id(e)] = value
        entries.sort(key=lambda e: order[id(e)])
    layers = []
    for entry in entries:
        name = entry.get('layerOrGroupRef')
        if not name:
            raise ValueError('StackupLayer needs layerOrGroupRef')
        function, side = functions.get(name, ('', ''))
        if not function:
            missing.append(f'{name}: Layer layerFunction')
        kind = ('dielectric' if function in _DIELECTRIC else 'conductor' if function in _CONDUCTOR else None)
        refs = [r.get('id') for r in _children(entry, 'SpecRef')]
        for extra in entry:
            if _local(extra.tag) != 'SpecRef':
                unsupported.append(f'StackupLayer/{_local(extra.tag)}')
        if kind is None:
            unsupported.append(f'layer {name!r} with layerFunction {function or "?"} (not a dielectric or conductor)')
            continue
        values = {}
        for ref in refs:
            if ref not in specs:
                missing.append(f'{name}: Spec {ref!r}')
            values.update(specs.get(ref, {}))
        thickness = _length(entry.get('thickness'), scale, f'layer {name!r}', missing)
        record = dict(name=name, function=function, side=side, kind=kind, thickness_m=thickness,
                      eps_r=values.get('eps_r'), tan_delta=values.get('tan_delta'),
                      conductivity_s_per_m=values.get('conductivity'))
        if kind == 'dielectric':
            for key in ('eps_r', 'tan_delta'):
                if record[key] is None:
                    missing.append(f'{name}: {key}')
        layers.append(record)
    return Ipc2581Stackup(revision, units, chosen.get('name', ''), tuple(layers),
                          tuple(dict.fromkeys(unsupported)), tuple(dict.fromkeys(missing)))
