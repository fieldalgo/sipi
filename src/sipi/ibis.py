# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Experimental read-only IBIS (.ibs) reader for basic I/O models.

Reads the header, [Component] with [Package] and [Pin] RLC, and [Model] with
its parameters, [Voltage Range], V-I tables ([Pulldown], [Pullup],
[GND Clamp], [POWER Clamp]), [Ramp] and [Rising/Falling Waveform] tables, with
typ/min/max columns. [Algorithmic Model] (IBIS-AMI) executable lines are read
into ``IbisModel.algorithmic`` as AmiExecutable entries; a block that breaks
the file rules is reported (see loads_ibis). The files they name are never
opened or run (sipi.ibis_ami reads the .ami parameter file). Every
other keyword, including [External Model], [Submodel], package-model and
board-description keywords, is not read but listed in ``unsupported`` with its
line number; nothing is dropped silently. [Comment Char] is honoured and lines longer than the limit are
refused. Keyword names follow the IBIS file format; no specification text is
reproduced. Standard library and NumPy only; no file I/O.

The helpers extract 20-80 % edge times (from [Ramp] and from the waveform
tables, reported separately), a small-signal output resistance from a V-I
table, and drafts: a ``tx`` fragment for the eye document and a package
network-assembly. Drafts are data to review; nothing is run.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import decimal
import math
import re

import numpy as np

from .ibis_ami import AmiExecutable

__all__ = ['IbisFile', 'IbisComponent', 'IbisModel', 'IbisPin', 'loads_ibis',
           'edge_times', 'output_resistance', 'eye_tx_draft', 'package_draft']

CORNERS = ('typ', 'min', 'max')
_SCALE = {'T': 'E12', 'G': 'E9', 'M': 'E6', 'k': 'E3', 'm': 'E-3', 'u': 'E-6', 'n': 'E-9', 'p': 'E-12', 'f': 'E-15'}
_NUMBER = re.compile(r'^([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)([TGMkmunpf]?)([A-Za-z]*)$')
_TEXT = {'file name', 'file rev', 'date', 'source', 'notes', 'disclaimer', 'copyright', 'manufacturer'}
_VI = {'pulldown': 'Pulldown', 'pullup': 'Pullup', 'gnd clamp': 'GND Clamp', 'power clamp': 'POWER Clamp'}
_MODEL_RANGES = {'voltage range', 'temperature range', 'pullup reference', 'pulldown reference',
                 'power clamp reference', 'gnd clamp reference'}
_MODEL_PARAMETERS = {'model_type', 'polarity', 'enable', 'vinl', 'vinh', 'vmeas', 'cref', 'rref', 'vref',
                     'c_comp', 'c_comp_pullup', 'c_comp_pulldown', 'c_comp_power_clamp', 'c_comp_gnd_clamp'}


def _number(token, where):
    """IBIS number with optional scale letter and ignored unit letters; NA is None."""
    if token.upper() == 'NA':
        return None
    match = _NUMBER.match(token)
    if not match:
        raise ValueError(f'{where}: {token!r} is not an IBIS number')
    value, scale, _ = match.groups()  # unit letters after the scale are ignored
    # Decimal scaling: '1.5n' is the correctly rounded 1.5e-9, not 1.5*1e-9.
    mantissa, _, exponent = value.lower().partition('e')
    result = float(decimal.Decimal(mantissa + _SCALE.get(scale, 'E0'))
                   .scaleb(int(exponent or 0)))
    if not math.isfinite(result):
        raise ValueError(f'{where}: {token!r} is not finite')
    return result


def _corners(tokens, where, *, typ_required=True):
    if len(tokens) != 3:
        raise ValueError(f'{where}: needs typ, min and max columns')
    values = tuple(_number(t, where) for t in tokens)
    if typ_required and values[0] is None:
        raise ValueError(f'{where}: the typ column cannot be NA')
    return values


@dataclass(frozen=True)
class IbisPin:
    pin: str
    signal: str
    model: str
    r_pin: float | None
    l_pin: float | None
    c_pin: float | None


@dataclass(frozen=True)
class IbisComponent:
    name: str
    manufacturer: str | None
    package: dict           # R_pkg/L_pkg/C_pkg -> (typ, min, max)
    pins: tuple


@dataclass(frozen=True)
class IbisModel:
    name: str
    model_type: str | None
    parameters: dict        # lower-case name -> (typ, min, max), or text for model_type/polarity/enable
    ranges: dict            # 'voltage range' etc. -> (typ, min, max)
    vi: dict                # 'Pulldown' etc. -> (n, 4) array: V, I typ, I min, I max (NaN for NA)
    ramp: dict | None       # {'rise': ((dv, dt) per corner), 'fall': ..., 'r_load': ohms or None}
    waveforms: tuple        # dicts: kind, fixture {name: value}, table (n, 4) t, V typ, V min, V max
    algorithmic: tuple = () # AmiExecutable per [Algorithmic Model] line; empty without the keyword


@dataclass(frozen=True)
class IbisFile:
    version: str
    header: dict
    components: dict
    models: dict
    unsupported: tuple      # (keyword, first line, occurrences)
    comment_char: str = field(default='|')
    problems: tuple = ()    # '[Algorithmic Model] (line N: reason)' for each block not read


_IO_TYPES = {'i/o', 'i/o_open_drain', 'i/o_open_sink', 'i/o_open_source', 'i/o_ecl'}
_NO_AMI_TYPES = {'terminator', 'series', 'series_switch'}
_EXECUTABLE = {'executable': ('Executable', None), 'executable_tx': ('Executable_Tx', 'tx'),
               'executable_rx': ('Executable_Rx', 'rx')}


def _relative(path, where):
    if re.match(r'^([A-Za-z]:|[/\\])', path) or '..' in re.split(r'[/\\]', path):
        raise ValueError(f'{where}: {path!r} must be a relative path under the .ibs folder')
    return path


def _algorithmic(lines, model_type, where):
    kind = (model_type or '').lower()
    if not kind:
        raise ValueError(f'{where}: the [Model] needs Model_type before [Algorithmic Model]')
    if kind in _NO_AMI_TYPES:
        raise ValueError(f'{where}: [Algorithmic Model] is not allowed for Model_type {model_type}')
    found, seen = [], set()
    for n, line in lines:
        tokens = line.split()
        name = tokens[0].lower()
        if name not in _EXECUTABLE:
            raise ValueError(f'line {n}: [Algorithmic Model] accepts Executable, Executable_Tx and Executable_Rx')
        display, direction = _EXECUTABLE[name]
        if len(tokens) != 4:
            raise ValueError(f'line {n}: {display} needs Platform_Compiler_Bits, the executable and the .ami file')
        if (direction is None) == (kind in _IO_TYPES):
            raise ValueError(f'line {n}: Model_type {model_type} takes '
                             + ('Executable_Tx/Executable_Rx' if kind in _IO_TYPES else 'Executable') + f', not {display}')
        platform, executable, ami_file = tokens[1:]
        fields = platform.split('_')
        if len(fields) != 3 or not all(fields) or fields[2] not in ('32', '64'):
            raise ValueError(f'line {n}: Platform_Compiler_Bits {platform!r} is os_compiler_bits with bits 32 or 64')
        _relative(executable, f'line {n}')
        _relative(ami_file, f'line {n}')
        if not ami_file.lower().endswith('.ami'):
            raise ValueError(f'line {n}: {ami_file!r} needs the .ami extension')
        if (direction, platform) in seen:
            raise ValueError(f'line {n}: {display} {platform} repeated')
        seen.add((direction, platform))
        found.append(AmiExecutable(display, direction, platform, fields[0], fields[1], int(fields[2]),
                                   executable, ami_file, n))
    if not found:
        raise ValueError(f'{where}: [Algorithmic Model] needs at least one executable line')
    tx = {e.ami_file for e in found if e.direction == 'tx'}
    if tx & {e.ami_file for e in found if e.direction == 'rx'}:
        raise ValueError(f'{where}: Executable_Tx and Executable_Rx need different .ami files')
    return tuple(found)


def _key(name):
    return re.sub(r'[ _]+', ' ', name.strip()).lower()


def loads_ibis(text, *, max_line_length=120, algorithmic='report'):
    """Parse IBIS text into IbisFile; malformed files raise ValueError with a line.

    max_line_length (default 120 characters) refuses longer lines; None
    disables the check. [IBIS Ver] must come first and [End] last.

    algorithmic says what to do with an [Algorithmic Model] block that breaks
    the file rules: 'report' (default) does not read it, lists it in
    ``unsupported`` as before and adds '[Algorithmic Model] (line N: reason)'
    to ``problems``; 'strict' raises ValueError. A valid block is read into
    ``IbisModel.algorithmic`` in both modes and is not listed.
    """
    if not isinstance(text, str):
        raise TypeError('IBIS input must be text')
    if algorithmic not in ('report', 'strict'):
        raise ValueError("algorithmic must be 'report' or 'strict'")
    if any(ord(c) > 126 or (ord(c) < 32 and c not in '\t\r\n') for c in text):
        raise ValueError('IBIS files are ASCII text')
    comment = '|'
    blocks = []          # (keyword key, keyword display, argument, lines[(number, tokens text)])
    for number, raw in enumerate(text.splitlines(), 1):
        if max_line_length is not None and len(raw) > max_line_length:
            raise ValueError(f'line {number}: longer than {max_line_length} characters')
        line = raw.split(comment, 1)[0].rstrip() if comment in raw else raw.rstrip()
        if not line.strip():
            continue
        if line.startswith('['):
            match = re.match(r'^\[([^\]]+)\]\s*(.*)$', line)
            if not match:
                raise ValueError(f'line {number}: malformed keyword')
            key, argument = _key(match.group(1)), match.group(2).strip()
            if key == 'comment char':
                found = re.fullmatch(r'(\S)_char', argument)
                if not found:
                    raise ValueError(f'line {number}: [Comment Char] needs <char>_char')
                comment = found.group(1)
                continue
            blocks.append([key, match.group(1).strip(), argument, number, []])
        elif not blocks:
            raise ValueError(f'line {number}: content before [IBIS Ver]')
        else:
            blocks[-1][4].append((number, line.strip()))
    if not blocks or blocks[0][0] != 'ibis ver':
        raise ValueError('[IBIS Ver] must be the first keyword')
    if blocks[-1][0] != 'end':
        raise ValueError('[End] must be the last keyword')
    version = blocks[0][2]
    if not re.fullmatch(r'\d+\.\d+', version):
        raise ValueError(f'line {blocks[0][3]}: [IBIS Ver] needs a version such as 7.1')
    header, components, models, unsupported = {}, {}, {}, {}
    if not 5 <= float(version) < 8:
        unsupported['IBIS Ver ' + version] = [blocks[0][3], 1]
    component = model = None
    in_submodel = False
    pending = None          # (line, read) of an [Algorithmic Model] awaiting its end keyword
    problems = []

    def problem(message, unread_line):
        """Raise in strict mode; else record the reason and list the unread block."""
        if algorithmic == 'strict':
            raise ValueError(message)
        match = re.match(r'^line (\d+)(?: \[[^\]]*\])?: (.*)$', message, re.S)
        n, reason = (match.group(1), match.group(2)) if match else (str(unread_line), message)
        problems.append(f'[Algorithmic Model] (line {n}: {reason})')
        if unread_line is not None:
            unsupported.setdefault('[Algorithmic Model]', [unread_line, 0])[1] += 1

    for key, display, argument, number, lines in blocks[1:-1]:
        where = f'line {number} [{display}]'
        if pending is not None:
            block_line, read = pending
            pending = None
            if key == 'end algorithmic model':
                if lines or argument:
                    if read is not None:
                        read['algorithmic'] = None
                    problem(f'{where}: [End Algorithmic Model] takes no content', block_line if read else None)
                    read = None
                if read is None:
                    unsupported.setdefault('[End Algorithmic Model]', [number, 0])[1] += 1
                continue
            if read is not None:
                read['algorithmic'] = None
            problem(f'{where}: [Algorithmic Model] must be closed by [End Algorithmic Model]',
                    block_line if read else None)
        if key in _TEXT:
            text_value = '\n'.join([argument] + [l for _, l in lines]).strip()
            if key == 'manufacturer' and component is not None:
                component['manufacturer'] = text_value
            else:
                header[key] = text_value
        elif key == 'component':
            if not argument:
                raise ValueError(f'{where}: needs a component name')
            component, model = dict(name=argument, manufacturer=None, package={}, pins=[]), None
            components[argument] = component
        elif key == 'package' and component is not None:
            for n, line in lines:
                tokens = line.split()
                name = tokens[0]
                if name.lower() not in ('r_pkg', 'l_pkg', 'c_pkg'):
                    raise ValueError(f'line {n}: [Package] accepts R_pkg, L_pkg and C_pkg')
                component['package'][name[0].upper() + '_pkg'] = _corners(tokens[1:], f'line {n} {name}')
        elif key == 'pin' and component is not None:
            columns = argument.lower().split()
            if columns[:2] != ['signal_name', 'model_name'] or columns[2:] not in ([], ['r_pin', 'l_pin', 'c_pin']):
                raise ValueError(f'{where}: header must be signal_name model_name [R_pin L_pin C_pin]')
            for n, line in lines:
                tokens = line.split()
                if len(tokens) != 3 + len(columns[2:]):
                    raise ValueError(f'line {n}: [Pin] row needs {3 + len(columns[2:])} columns')
                rlc = [_number(t, f'line {n}') for t in tokens[3:]] or [None]*3
                component['pins'].append(IbisPin(tokens[0], tokens[1], tokens[2], *rlc))
        elif key == 'model':
            if not argument:
                raise ValueError(f'{where}: needs a model name')
            if argument in models:
                raise ValueError(f'{where}: duplicate model {argument!r}')
            component, in_submodel = None, False
            model = dict(name=argument, model_type=None, parameters={}, ranges={}, vi={}, ramp=None, waveforms=[],
                         algorithmic=None, ami_blocks=0)
            models[argument] = model
            for n, line in lines:
                tokens = re.split(r'\s*=\s*|\s+', line, maxsplit=1)
                name = tokens[0].lower()
                rest = tokens[1].split() if len(tokens) > 1 else []
                if name not in _MODEL_PARAMETERS:
                    unsupported.setdefault(f'[Model] parameter {tokens[0]}', [n, 0])[1] += 1
                    continue
                if name == 'model_type':
                    model['model_type'] = ' '.join(rest)
                elif name in ('polarity', 'enable'):
                    model['parameters'][name] = ' '.join(rest)
                elif len(rest) == 1:
                    value = _number(rest[0], f'line {n} {tokens[0]}')
                    model['parameters'][name] = (value, None, None)
                else:
                    model['parameters'][name] = _corners(rest, f'line {n} {tokens[0]}')
        elif key == 'algorithmic model':
            read = None
            try:
                if model is None or in_submodel:
                    raise ValueError(f'{where}: [Algorithmic Model] belongs inside a [Model], not a [Submodel]')
                if model['ami_blocks']:
                    raise ValueError(f'{where}: a [Model] holds at most one [Algorithmic Model]')
                model['ami_blocks'] += 1
                if argument:
                    raise ValueError(f'{where}: executable lines go below the keyword')
                model['algorithmic'] = _algorithmic(lines, model['model_type'], where)
                read = model
            except ValueError as error:
                problem(str(error), number)
            pending = (number, read)
        elif key == 'end algorithmic model':
            problem(f'{where}: [End Algorithmic Model] without [Algorithmic Model]', None)
            unsupported.setdefault('[End Algorithmic Model]', [number, 0])[1] += 1
        elif model is not None and key in _MODEL_RANGES:
            values = argument.split() or (lines[0][1].split() if lines else [])
            model['ranges'][key] = _corners(values, where)
        elif model is not None and key in _VI:
            rows = []
            for n, line in lines:
                tokens = line.split()
                if len(tokens) != 4:
                    raise ValueError(f'line {n}: V-I rows need voltage and typ, min, max currents')
                v = _number(tokens[0], f'line {n}')
                if v is None:
                    raise ValueError(f'line {n}: voltage cannot be NA')
                rows.append([v] + [np.nan if x is None else x for x in _corners(tokens[1:], f'line {n}')])
            table = np.array(rows, dtype=float).reshape(-1, 4)
            if len(table) < 2 or np.any(np.diff(table[:, 0]) <= 0):
                raise ValueError(f'{where}: needs at least two rows with increasing voltage')
            if _VI[key] in model['vi']:
                raise ValueError(f'{where}: duplicate table')
            model['vi'][_VI[key]] = table
        elif model is not None and key == 'ramp':
            ramp = dict(rise=None, fall=None, r_load=None)
            for n, line in lines:
                tokens = re.split(r'\s*=\s*|\s+', line, maxsplit=1)
                name = tokens[0].lower()
                rest = tokens[1].split() if len(tokens) > 1 else []
                if name == 'r_load':
                    ramp['r_load'] = _number(rest[0], f'line {n}') if len(rest) == 1 else None
                elif name in ('dv/dt_r', 'dv/dt_f'):
                    if len(rest) != 3:
                        raise ValueError(f'line {n}: {tokens[0]} needs typ, min, max')
                    pairs = []
                    for token in rest:
                        if token.upper() == 'NA':
                            pairs.append(None)
                            continue
                        parts = token.split('/')
                        if len(parts) != 2:
                            raise ValueError(f'line {n}: ramp values are dV/dt fractions')
                        dv, dt = (_number(p, f'line {n}') for p in parts)
                        if dv is None or dt is None or dt <= 0:
                            raise ValueError(f'line {n}: ramp needs a positive dt')
                        pairs.append((abs(dv), dt))
                    if pairs[0] is None:
                        raise ValueError(f'line {n}: the typ ramp cannot be NA')
                    ramp['rise' if name.endswith('_r') else 'fall'] = tuple(pairs)
                else:
                    raise ValueError(f'line {n}: [Ramp] accepts dV/dt_r, dV/dt_f and R_load')
            model['ramp'] = ramp
        elif model is not None and key in ('rising waveform', 'falling waveform'):
            fixture, rows = {}, []
            for n, line in lines:
                if '=' in line:
                    name, value = (part.strip() for part in line.split('=', 1))
                    fixture[name] = _number(value.split()[0], f'line {n} {name}')
                    continue
                tokens = line.split()
                if len(tokens) != 4:
                    raise ValueError(f'line {n}: waveform rows need time and typ, min, max voltages')
                t = _number(tokens[0], f'line {n}')
                rows.append([t] + [np.nan if x is None else x for x in _corners(tokens[1:], f'line {n}')])
            table = np.array(rows, dtype=float).reshape(-1, 4)
            if len(table) < 2 or np.any(np.diff(table[:, 0]) <= 0):
                raise ValueError(f'{where}: needs at least two rows with increasing time')
            model['waveforms'].append(dict(kind=key.split()[0], fixture=fixture, table=table))
        else:
            if key == 'submodel':
                in_submodel = True
            unsupported.setdefault(f'[{display}]', [number, 0])[1] += 1
    if pending is not None:
        block_line, read = pending
        if read is not None:
            read['algorithmic'] = None
        problem(f'line {blocks[-1][3]} [End]: [Algorithmic Model] must be closed by [End Algorithmic Model]',
                block_line if read else None)
    for table_owner in models.values():
        for value in table_owner['vi'].values():
            value.setflags(write=False)
        for wave in table_owner['waveforms']:
            wave['table'].setflags(write=False)
    return IbisFile(version, header,
        {k: IbisComponent(v['name'], v['manufacturer'], dict(v['package']), tuple(v['pins']))
         for k, v in components.items()},
        {k: IbisModel(v['name'], v['model_type'], dict(v['parameters']), dict(v['ranges']), dict(v['vi']),
                      v['ramp'], tuple(v['waveforms']), v['algorithmic'] or ()) for k, v in models.items()},
        tuple((k, v[0], v[1]) for k, v in unsupported.items()), comment, tuple(problems))


def _column(corner):
    if corner not in CORNERS:
        raise ValueError('corner must be typ, min or max')
    return CORNERS.index(corner)


def _crossing(t, v, level):
    """First time v crosses level, linear between samples."""
    sign = np.sign(v - level)
    for i in range(len(v) - 1):
        if sign[i] == 0:
            return float(t[i])
        if sign[i] != sign[i+1]:
            return float(t[i] + (level - v[i])*(t[i+1] - t[i])/(v[i+1] - v[i]))
    if sign[-1] == 0:
        return float(t[-1])
    raise ValueError('waveform does not cross the level')


def edge_times(model, corner='typ'):
    """20-80 % edge times from [Ramp] and from each waveform table, separately.

    The ramp's dt is its 20-80 % time. A waveform's 20 % and 80 % levels are
    taken between its first and last sample of the selected column, with the
    first linear-interpolated crossing. Returns a dict with 'ramp'
    (rise/fall seconds or None), 'waveforms' (kind, fixture, t20_80_s) and
    'difference' (waveform minus ramp per kind and fixture, seconds).
    """
    c = _column(corner)
    out = dict(corner=corner, ramp=dict(rise=None, fall=None, r_load=None), waveforms=[], difference=[])
    if model.ramp is not None:
        out['ramp']['r_load'] = model.ramp['r_load']
        for kind in ('rise', 'fall'):
            pairs = model.ramp[kind]
            if pairs is not None and pairs[c] is not None:
                out['ramp'][kind] = pairs[c][1]
    for wave in model.waveforms:
        t, v = wave['table'][:, 0], wave['table'][:, 1 + c]
        if np.any(np.isnan(v)):
            continue
        start, end = v[0], v[-1]
        if start == end:
            raise ValueError(f'{wave["kind"]} waveform has no swing in the {corner} column')
        t20 = _crossing(t, v, start + .2*(end - start))
        t80 = _crossing(t, v, start + .8*(end - start))
        entry = dict(kind=wave['kind'], fixture=dict(wave['fixture']), t20_80_s=t80 - t20)
        out['waveforms'].append(entry)
        ramp = out['ramp']['rise' if wave['kind'] == 'rising' else 'fall']
        if ramp is not None:
            out['difference'].append(dict(kind=wave['kind'], fixture=dict(wave['fixture']),
                                          waveform_minus_ramp_s=entry['t20_80_s'] - ramp))
    return out


def output_resistance(model, table='Pulldown', corner='typ', at_v=0.0):
    """Small-signal |dV/dI| of a V-I table at at_v (table voltage), in ohms.

    Uses the central difference of the samples around at_v when at_v is a
    sample, else the secant of the bracketing samples. Pullup tables are
    referenced to the pullup supply, so at_v=0 is the output at that supply.
    """
    if table not in model.vi:
        raise ValueError(f'model {model.name!r} has no [{table}] table')
    data = model.vi[table]
    v, i = data[:, 0], data[:, 1 + _column(corner)]
    if np.any(np.isnan(i)):
        raise ValueError(f'[{table}] {corner} column has NA values')
    if not v[0] <= at_v <= v[-1]:
        raise ValueError('at_v is outside the table voltage range')
    k = int(np.searchsorted(v, at_v))
    if k < len(v) and v[k] == at_v:
        lo, hi = max(k - 1, 0), min(k + 1, len(v) - 1)
    else:
        lo, hi = k - 1, k
    di = i[hi] - i[lo]
    if di == 0:
        raise ValueError('V-I table is flat at the operating point')
    return abs((v[hi] - v[lo])/di)


def eye_tx_draft(model, corner='typ', source='ramp', edge='rise'):
    """A reviewable ``tx`` fragment for sipi.eye/1 with the IBIS edge time.

    The eye's built-in transmitter is a Gaussian edge set by its 20-80 % time;
    an IBIS buffer is not Gaussian, so this is an approximation to confirm.
    Returns {'tx': ..., 'review': [...]}; nothing is run.
    """
    times = edge_times(model, corner)
    if source == 'ramp':
        value = times['ramp'][edge]
    elif source == 'waveform':
        kind = 'rising' if edge == 'rise' else 'falling'
        found = [w['t20_80_s'] for w in times['waveforms'] if w['kind'] == kind]
        value = found[0] if found else None
    else:
        raise ValueError('source must be ramp or waveform')
    if value is None:
        raise ValueError(f'model {model.name!r} has no {corner} {edge} edge from {source}')
    review = [f'IBIS model {model.name!r}, {corner} corner, {edge} edge from {source}: t20_80 = {value!r} s',
              'the eye transmitter is a Gaussian edge; check that this edge time represents the buffer',
              'ramp and waveform edges are measured into their own loads/fixtures; see edge_times differences']
    return dict(status='draft-needs-review',
                tx=dict(model='builtin', rise=dict(kind='gaussian', t20_80_s=value), ffe=None),
                review=review)


def package_draft(ibis, component, frequency_hz, *, pin=None, model=None, corner='typ', z_ref=50.):
    """A reviewable sipi.network-assembly/1 for C_comp, R/L and C of the package.

    die --[C_comp to ground]--[R + L series]--[C to ground]-- pin. Pin RLC from
    [Pin] replace [Package] values when given; C_comp comes from the model.
    Missing (NA) values are left out and listed. Returns {'document': ...,
    'review': [...]} after validating the document; nothing is run.
    """
    from .assembly_document import NetworkAssemblyDocument
    from .lumped import LumpedNetworkDocument
    if component not in ibis.components:
        raise ValueError(f'no component {component!r}')
    part, c = ibis.components[component], _column(corner)
    values, review = {}, []
    for key in ('R_pkg', 'L_pkg', 'C_pkg'):
        triple = part.package.get(key)
        values[key[0]] = None if triple is None else triple[c]
    chosen = None
    if pin is not None:
        chosen = next((p for p in part.pins if p.pin == pin), None)
        if chosen is None:
            raise ValueError(f'component {component!r} has no pin {pin!r}')
        for key, value in (('R', chosen.r_pin), ('L', chosen.l_pin), ('C', chosen.c_pin)):
            if value is not None:
                values[key] = value
        review.append(f'pin {pin} ({chosen.signal}) RLC used where given')
        model = model or chosen.model
    c_comp = None
    if model is not None:
        if model not in ibis.models:
            raise ValueError(f'no model {model!r}')
        triple = ibis.models[model].parameters.get('c_comp')
        c_comp = None if triple is None else (triple[c] if triple[c] is not None else triple[0])
    for name, value in (('R', values['R']), ('L', values['L']), ('C', values['C']), ('C_comp', c_comp)):
        if value is None:
            review.append(f'{name} is not given for this {corner} corner and is left out')
    f = list(frequency_hz)
    parts = []
    if c_comp:
        parts.append(LumpedNetworkDocument(f, capacitance=c_comp, placement='shunt', z_ref=z_ref,
                                           port_names=('die', 'die_node')).to_dict())
    if values['R'] or values['L']:
        parts.append(LumpedNetworkDocument(f, resistance=values['R'] or 0., inductance=values['L'] or 0.,
                                           z_ref=z_ref, port_names=('pkg_in', 'pkg_out')).to_dict())
    if values['C']:
        parts.append(LumpedNetworkDocument(f, capacitance=values['C'], placement='shunt', z_ref=z_ref,
                                           port_names=('pin_in', 'pin')).to_dict())
    if len(parts) < 2:
        raise ValueError('fewer than two package elements are given; nothing to assemble')
    first, *rest = parts
    connections, last_out = [], first['port_names'][1]
    for item in rest:
        connections.append(dict(network=dict(kind='lumped-network', document=item),
                                ports=[[last_out, item['port_names'][0]]]))
        last_out = item['port_names'][1]
    document = NetworkAssemblyDocument(dict(kind='lumped-network', document=first),
                                       connections=connections).to_dict()
    review.insert(0, f'IBIS component {component!r}, {corner} corner; check values and the topology '
                     'die - C_comp - R/L - C - pin before running')
    return dict(status='draft-needs-review', document=document, review=review)
