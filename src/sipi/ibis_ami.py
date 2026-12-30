# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Experimental reader for IBIS-AMI parameter definition (.ami) files.

An IBIS-AMI model ships three parts: an .ibs file whose [Model] holds an
[Algorithmic Model] block (read by sipi.ibis.loads_ibis), an .ami parameter
definition file (read here) and compiled executables. This module only reads
and checks text. It never loads or runs an executable model.

loads_ami parses the parameter tree and checks it against the IBIS 8.0
chapter 10 rules for the tree, the Usage/Type/Format words, the Format/Type
combinations and Default. Malformed files raise ValueError naming the line
and column. ami_parameters_in builds the AMI_parameters_in string an EDA tool
passes to AMI_Init from default values and user selections;
parse_parameter_string reads such a string back. ami_capabilities reports
whether the model returns an impulse from Init and whether it has GetWave.

The API is experimental and is not exported from the top-level sipi package.
It uses only the standard library, so it also runs in the browser engine.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import decimal
import math
import re

__all__ = ['AmiParameter', 'AmiGroup', 'AmiFile', 'AmiCapabilities', 'AmiExecutable', 'loads_ami', 'dumps_ami',
           'default_value', 'ami_parameters_in', 'parse_parameter_string', 'ami_capabilities',
           'RESERVED_PARAMETER_NAMES', 'MAX_AMI_BYTES', 'MAX_AMI_DEPTH']

MAX_AMI_BYTES = 4 * 1024 * 1024
MAX_AMI_DEPTH = 64

USAGES = ('In', 'Out', 'Info', 'InOut', 'Dep')
TYPES = ('Float', 'Integer', 'String', 'Boolean', 'Tap', 'UI')
FORMATS = ('Value', 'Range', 'List', 'Corner', 'Increment', 'Steps', 'Table', 'Gaussian', 'Dual-Dirac', 'DjRj')
_LEAVES = ('Usage', 'Type', 'Format', 'Default', 'List_Tip', 'Description') + FORMATS
_NUMERIC = ('Float', 'UI', 'Integer', 'Tap')
_ALLOWED_TYPES = {
    'Value': TYPES, 'List': TYPES, 'Corner': TYPES,
    'Range': _NUMERIC, 'Increment': _NUMERIC, 'Steps': _NUMERIC,
    'Gaussian': ('Float', 'UI'), 'Dual-Dirac': ('Float', 'UI'), 'DjRj': ('Float', 'UI'),
    'Table': ('Float', 'UI', 'Integer', 'String', 'Boolean'),
}
_DATA_COUNT = {'Value': 1, 'Range': 3, 'Corner': 3, 'Increment': 4, 'Steps': 4,
               'Gaussian': 2, 'Dual-Dirac': 3, 'DjRj': 3}
_NO_DEFAULT = ('Table', 'Gaussian', 'Dual-Dirac', 'DjRj')
_CORNERS = ('typ', 'slow', 'fast')

#: Reserved parameter names defined by IBIS 8.0 chapter 10. Other names under
#: Reserved_Parameters are accepted and reported by ami_capabilities.
RESERVED_PARAMETER_NAMES = frozenset((
    'AMI_Version', 'Adaptation_Valid', 'BCI_ID', 'BCI_Message_Interval_UI', 'BCI_Protocol', 'BCI_State',
    'BCI_Training_Mode', 'BCI_Training_UI', 'Component_Name', 'DC_Offset', 'DLL_ID', 'DLL_Path',
    'GetWave_Exists', 'Ignore_Bits', 'Init_Returns_Impulse', 'Max_Init_Aggressors', 'Model_Name',
    'Modulation', 'Modulation_Levels', 'PAM4_Mapping', 'PAM_Thresholds', 'Repeater_Type', 'Resolve_Exists',
    'Rx_Clock_PDF', 'Rx_Clock_Recovery_DCD', 'Rx_Clock_Recovery_Dj', 'Rx_Clock_Recovery_Mean',
    'Rx_Clock_Recovery_Rj', 'Rx_Clock_Recovery_Sj', 'Rx_DCD', 'Rx_Decision_Time', 'Rx_Dj',
    'Rx_GaussianNoise', 'Rx_Noise', 'Rx_Port_Order', 'Rx_R', 'Rx_Receiver_Sensitivity', 'Rx_Rj', 'Rx_Sj',
    'Rx_UniformNoise', 'Rx_Use_Clock_Input', 'Signal_Name', 'Special_Param_Names', 'Supporting_Files',
    'Ts4file', 'Tx_DCD', 'Tx_Dj', 'Tx_Impulse_Input', 'Tx_Jitter', 'Tx_Port_Order', 'Tx_R', 'Tx_Rj',
    'Tx_Sj', 'Tx_Sj_Frequency', 'Tx_V', 'Use_Init_Output'))

_FLOAT = re.compile(r'[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?')
_INTEGER = re.compile(r'[+-]?\d+(?:[eE]\+?\d+)?')


@dataclass(frozen=True)
class AmiParameter:
    """One AMI parameter: a branch whose children are leaves.

    path is the tuple of branch names from below the root, starting with
    'Reserved_Parameters' or 'Model_Specific'. types holds one Type, or one
    per column for a Table. format is the Format word (Value when only a
    Default is given, which then becomes the value). data holds the typed format values: one
    value for Value, (typ, min, max) for Range, (typ, slow, fast) for Corner,
    (typ, min, max, delta) for Increment, (typ, min, max, steps) for Steps,
    the entries for List, (mean, sigma) for Gaussian, (mean, mean, sigma) for
    Dual-Dirac, (minDj, maxDj, sigma) for DjRj, and a tuple of rows for Table.
    default is the Default leaf value or None. Floats are Python floats,
    Integer values int, Boolean values bool and strings str without quotes.
    line is the 1-based line of the parameter name (not compared).
    """
    name: str
    path: tuple
    usage: str
    types: tuple
    format: str
    data: tuple
    default: object = None
    list_tip: tuple | None = None
    labels: tuple | None = None
    description: str | None = None
    line: int = field(default=0, compare=False)


@dataclass(frozen=True)
class AmiGroup:
    """A branch that groups parameters or other branches, in file order."""
    name: str
    path: tuple
    children: tuple
    description: str | None = None
    line: int = field(default=0, compare=False)


@dataclass(frozen=True)
class AmiFile:
    """A parsed .ami file.

    root_name is the first name in the file. reserved is the
    Reserved_Parameters group; model_specific the Model_Specific group or
    None. order lists the root children by name in file order.
    ami_version is the AMI_Version value or None when absent.
    """
    root_name: str
    reserved: AmiGroup
    model_specific: AmiGroup | None
    description: str | None
    order: tuple
    ami_version: str | None

    def parameters(self):
        """Return every AmiParameter in file order, depth first."""
        found = []

        def walk(group):
            for child in group.children:
                if isinstance(child, AmiParameter):
                    found.append(child)
                else:
                    walk(child)
        for name in self.order:
            if name == 'Reserved_Parameters':
                walk(self.reserved)
            elif name == 'Model_Specific':
                walk(self.model_specific)
        return tuple(found)

    def parameter(self, path):
        """Return the AmiParameter at path (a tuple of names); KeyError if absent."""
        path = tuple(path)
        for parameter in self.parameters():
            if parameter.path == path:
                return parameter
        raise KeyError(path)


@dataclass(frozen=True)
class AmiCapabilities:
    """What a model declares about itself, without running it.

    platforms lists (direction, os, compiler, bits) of the executables
    passed in, in input order.
    """
    ami_version: str | None
    init_returns_impulse: bool
    getwave_exists: bool
    unrecognised_reserved: tuple
    platforms: tuple = ()


@dataclass(frozen=True)
class AmiExecutable:
    """One Executable, Executable_Tx or Executable_Rx line of [Algorithmic Model].

    direction is 'tx' or 'rx' for Executable_Tx/Executable_Rx and None for
    Executable, whose direction follows the [Model] Model_type. platform is
    the Platform_Compiler_Bits text and os, compiler and bits its three
    fields (bits is 32 or 64). executable and ami_file are paths relative to
    the .ibs file's folder, as written. Nothing here is loaded or run.
    """
    kind: str
    direction: str | None
    platform: str
    os: str
    compiler: str
    bits: int
    executable: str
    ami_file: str
    line: int = field(default=0, compare=False)


# --- lexing -----------------------------------------------------------------

@dataclass(frozen=True)
class _Token:
    kind: str           # '(' ')' 'atom' 'string'
    text: str
    line: int
    column: int


@dataclass
class _Node:
    name: str | None        # the first token when it is a bare word, else None
    items: list
    line: int
    column: int
    name_token: _Token | None = None


def _where(line, column):
    return f'line {line}, column {column}'


def _tokens(text):
    out, line, column, i, n = [], 1, 1, 0, len(text)
    while i < n:
        c = text[i]
        if c == '\n':
            line, column, i = line + 1, 1, i + 1
            continue
        if c in ' \t\r':
            i, column = i + 1, column + 1
            continue
        if c == '|':
            while i < n and text[i] != '\n':
                i += 1
            continue
        if c in '()':
            out.append(_Token(c, c, line, column))
            i, column = i + 1, column + 1
            continue
        if c == '"':
            start_line, start_column = line, column
            j = i + 1
            while j < n and text[j] != '"':
                if text[j] == '\n':
                    line, column = line + 1, 0
                j += 1
                column += 1
            if j >= n:
                raise ValueError(f'{_where(start_line, start_column)}: unterminated string')
            out.append(_Token('string', text[i + 1:j], start_line, start_column))
            column += 1
            i = j + 1
            continue
        j = i
        while j < n and text[j] not in ' \t\r\n()"|':
            j += 1
        out.append(_Token('atom', text[i:j], line, column))
        column += j - i
        i = j
    return out


def _tree(text):
    if not isinstance(text, str):
        raise TypeError('AMI input must be text')
    if len(text.encode('utf-8')) > MAX_AMI_BYTES:
        raise ValueError(f'line 1, column 1: file larger than {MAX_AMI_BYTES} bytes')
    for number, raw in enumerate(text.split('\n'), 1):
        for column, c in enumerate(raw, 1):
            if ord(c) > 126 or (ord(c) < 32 and c not in '\t\r'):
                raise ValueError(f'{_where(number, column)}: AMI files are ASCII text')
    tokens = _tokens(text)
    if not tokens:
        raise ValueError('line 1, column 1: empty AMI file')
    if tokens[0].kind != '(':
        t = tokens[0]
        raise ValueError(f'{_where(t.line, t.column)}: the file must start with "(" and the root name')
    stack, root = [], None
    for t in tokens:
        if root is not None:
            raise ValueError(f'{_where(t.line, t.column)}: text after the end of the root group')
        if t.kind == '(':
            if len(stack) >= MAX_AMI_DEPTH:
                raise ValueError(f'{_where(t.line, t.column)}: nesting deeper than {MAX_AMI_DEPTH}')
            stack.append(_Node(None, [], t.line, t.column))
        elif t.kind == ')':
            if not stack:
                raise ValueError(f'{_where(t.line, t.column)}: unbalanced ")"')
            node = stack.pop()
            if stack:
                stack[-1].items.append(node)
            else:
                root = node
        else:
            node = stack[-1]
            if node.name is None and not node.items and t.kind == 'atom':
                node.name, node.name_token = t.text, t
            else:
                node.items.append(t)
    if stack:
        node = stack[-1]
        raise ValueError(f'{_where(node.line, node.column)}: "(" is never closed')
    return root


# --- typed values -----------------------------------------------------------

def _scalar(token, type_name, where):
    if isinstance(token, _Node):
        raise ValueError(f'{where}: expected a {type_name} value, found a group')
    text = token.text
    if type_name == 'String':
        if token.kind != 'string':
            raise ValueError(f'{where}: String values are double-quoted')
        return text
    if token.kind == 'string':
        raise ValueError(f'{where}: a {type_name} value cannot be quoted')
    if type_name == 'Boolean':
        if text not in ('True', 'False'):
            raise ValueError(f'{where}: Boolean values are True or False')
        return text == 'True'
    if type_name == 'Integer':
        if not _INTEGER.fullmatch(text):
            raise ValueError(f'{where}: {text!r} is not an Integer')
        value = decimal.Decimal(text)
        if not -2147483648 <= value <= 2147483647:
            raise ValueError(f'{where}: Integer {text} is outside the 32-bit range')
        return int(value)
    if not _FLOAT.fullmatch(text):
        raise ValueError(f'{where}: {text!r} is not a number (scale suffixes are not allowed)')
    value = float(text)
    if not math.isfinite(value):
        raise ValueError(f'{where}: {text!r} is not finite')
    return value


def _check_value(value, type_name, where):
    """Check a Python value supplied by a caller against a Type; return it."""
    if type_name == 'String':
        if not isinstance(value, str) or '"' in value or any(
                ord(c) > 126 or (ord(c) < 32 and c not in '\t\r\n') for c in value):
            raise ValueError(f'{where}: String values are ASCII text without double quotes')
        return value
    if type_name == 'Boolean':
        if not isinstance(value, bool):
            raise ValueError(f'{where}: Boolean values are True or False')
        return value
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f'{where}: {type_name} values are numbers')
    if type_name == 'Integer':
        if isinstance(value, float):
            if not value.is_integer():
                raise ValueError(f'{where}: {value!r} is not an Integer')
            value = int(value)
        if not -2147483648 <= value <= 2147483647:
            raise ValueError(f'{where}: Integer {value} is outside the 32-bit range')
        return value
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f'{where}: {value!r} is not finite')
    return value


def _format_value(value, type_name):
    if type_name == 'String':
        return f'"{value}"'
    if type_name == 'Boolean':
        return 'True' if value else 'False'
    if type_name == 'Integer':
        return str(int(value))
    return repr(float(value))


def _on_grid(value, typ, delta):
    steps = (value - typ) / delta
    return abs(steps - round(steps)) <= 1e-9 * max(1., abs(steps))


def _allowed(parameter, value, where):
    """Raise ValueError unless value belongs to the parameter's allowed set."""
    fmt, data, kind = parameter.format, parameter.data, parameter.types[0]
    if fmt == 'List' and value not in data:
        raise ValueError(f'{where}: {value!r} is not in the List {list(data)}')
    if fmt == 'Corner' and value not in data:
        raise ValueError(f'{where}: {value!r} is not one of the Corner values')
    if fmt in ('Range', 'Increment', 'Steps'):
        typ, low, high = data[:3]
        if not low <= value <= high:
            raise ValueError(f'{where}: {value!r} is outside [{low}, {high}]')
        if fmt != 'Range':
            delta = data[3] if fmt == 'Increment' else (high - low) / data[3]
            if not _on_grid(value, typ, delta):
                raise ValueError(f'{where}: {value!r} is not typ + N*{delta!r}')
    if kind == 'Integer' and isinstance(value, float):
        raise ValueError(f'{where}: Integer expected')


# --- parsing ----------------------------------------------------------------

def _version(text):
    match = re.fullmatch(r'(\d+)\.(\d+)', text or '')
    return (int(match.group(1)), int(match.group(2))) if match else None


def _description(node, where):
    if len(node.items) != 1 or isinstance(node.items[0], _Node) or node.items[0].kind != 'string':
        raise ValueError(f'{where}: Description takes one double-quoted string')
    return node.items[0].text


def _parameter(node, path, version):
    where = _where(node.line, node.column)
    leaves, format_node, format_name = {}, None, None
    for item in node.items:
        if not isinstance(item, _Node):
            raise ValueError(f'{_where(item.line, item.column)}: parameter {node.name!r} holds a bare value; '
                             'leaves are written (Name value)')
        if item.name not in _LEAVES:
            raise ValueError(f'{_where(item.line, item.column)}: {item.name!r} is not a leaf word '
                             f'(parameter {node.name!r} mixes leaves and branches)')
        name = item.name
        if name == 'Format':
            if not item.items or isinstance(item.items[0], _Node) or item.items[0].text not in FORMATS:
                raise ValueError(f'{_where(item.line, item.column)}: Format must name one of {", ".join(FORMATS)}')
            if item.items[0].text == 'List_Tip':
                raise ValueError(f'{_where(item.line, item.column)}: List_Tip is not a Format')
            item = _Node(item.items[0].text, item.items[1:], item.line, item.column)
            name = item.name
        if name in FORMATS:
            if format_node is not None:
                raise ValueError(f'{_where(item.line, item.column)}: parameter {node.name!r} has two formats')
            format_node, format_name = item, name
            continue
        if name in leaves:
            raise ValueError(f'{_where(item.line, item.column)}: leaf {name} repeated in {node.name!r}')
        leaves[name] = item
    for required in ('Usage', 'Type'):
        if required not in leaves:
            raise ValueError(f'{where}: parameter {node.name!r} needs ({required} ...)')
    usage_node = leaves['Usage']
    if len(usage_node.items) != 1 or isinstance(usage_node.items[0], _Node) \
            or usage_node.items[0].text not in USAGES:
        raise ValueError(f'{_where(usage_node.line, usage_node.column)}: Usage is one of {", ".join(USAGES)}')
    usage = usage_node.items[0].text
    if usage == 'Dep' and (version is None or version < (6, 1)):
        raise ValueError(f'{_where(usage_node.line, usage_node.column)}: Usage Dep needs AMI_Version 6.1 or later')
    type_node = leaves['Type']
    types = []
    for item in type_node.items:
        if isinstance(item, _Node) or item.text not in TYPES:
            raise ValueError(f'{_where(type_node.line, type_node.column)}: Type is one of {", ".join(TYPES)}')
        types.append(item.text)
    if not types:
        raise ValueError(f'{_where(type_node.line, type_node.column)}: Type needs a value')
    if len(types) > 1 and format_name != 'Table':
        raise ValueError(f'{_where(type_node.line, type_node.column)}: several Types are only allowed with Table')
    types = tuple(types)
    if format_name is not None and any(t not in _ALLOWED_TYPES[format_name] for t in types):
        raise ValueError(f'{_where(format_node.line, format_node.column)}: Format {format_name} does not take '
                         f'Type {"/".join(types)}')
    kind = types[0]
    default = None
    if 'Default' in leaves:
        default_node = leaves['Default']
        dwhere = _where(default_node.line, default_node.column)
        if usage == 'Out':
            raise ValueError(f'{dwhere}: Default is not allowed for Usage Out')
        if format_name == 'Value':
            raise ValueError(f'{dwhere}: Value and Default cannot both be given')
        if format_name in _NO_DEFAULT:
            raise ValueError(f'{dwhere}: Default is not allowed with {format_name}')
        if len(default_node.items) != 1:
            raise ValueError(f'{dwhere}: Default takes one value')
        default = _scalar(default_node.items[0], kind, dwhere)
    if format_name == 'Corner' and usage == 'Out':
        raise ValueError(f'{_where(format_node.line, format_node.column)}: Corner is not allowed for Usage Out')
    labels = None
    if format_name is None:
        if 'Default' not in leaves:
            raise ValueError(f'{where}: parameter {node.name!r} needs a Format (or Value/Default)')
        format_name, data = 'Value', (default,)
        default = None
    elif format_name == 'Table':
        fwhere = _where(format_node.line, format_node.column)
        rows, items = [], list(format_node.items)
        if items and isinstance(items[0], _Node) and items[0].name == 'Labels':
            label_node = items.pop(0)
            if any(isinstance(i, _Node) or i.kind != 'string' for i in label_node.items):
                raise ValueError(f'{_where(label_node.line, label_node.column)}: Labels are double-quoted strings')
            labels = tuple(i.text for i in label_node.items)
        for item in items:
            if not isinstance(item, _Node):
                raise ValueError(f'{_where(item.line, item.column)}: Table rows are written in parentheses')
            # A row's first bare entry was read as the node name; it is data here.
            cells = ([item.name_token] if item.name_token is not None else []) + item.items
            if not cells:
                raise ValueError(f'{_where(item.line, item.column)}: empty Table row')
            rows.append(cells)
        if not rows:
            raise ValueError(f'{fwhere}: a Table needs at least one row')
        width = len(rows[0])
        if any(len(r) != width for r in rows):
            raise ValueError(f'{fwhere}: Table rows need the same number of columns')
        if len(types) not in (1, width):
            raise ValueError(f'{fwhere}: Type lists {len(types)} column types for {width} columns')
        if labels is not None and len(labels) != width:
            raise ValueError(f'{fwhere}: Labels has {len(labels)} entries for {width} columns')
        column_types = types if len(types) == width else types * width
        data = tuple(tuple(_scalar(c, column_types[k], fwhere) for k, c in enumerate(row)) for row in rows)
    else:
        fwhere = _where(format_node.line, format_node.column)
        items = format_node.items
        expected = _DATA_COUNT.get(format_name)
        if expected is not None and len(items) != expected:
            raise ValueError(f'{fwhere}: {format_name} takes {expected} values, found {len(items)}')
        if format_name == 'List' and not items:
            raise ValueError(f'{fwhere}: List needs at least one value')
        if format_name == 'Steps':
            data = tuple(_scalar(i, kind, fwhere) for i in items[:3])
            count = _scalar(items[3], 'Integer', fwhere)
            if count <= 0:
                raise ValueError(f'{fwhere}: Steps needs a positive number of steps')
            data += (count,)
        elif format_name in ('Gaussian', 'Dual-Dirac', 'DjRj'):
            data = tuple(_scalar(i, 'Float', fwhere) for i in items)
            if data[-1] < 0:
                raise ValueError(f'{fwhere}: sigma cannot be negative')
        else:
            data = tuple(_scalar(i, kind, fwhere) for i in items)
        if format_name in ('Range', 'Increment', 'Steps'):
            typ, low, high = data[:3]
            if not low <= typ <= high:
                raise ValueError(f'{fwhere}: {format_name} needs min <= typ <= max')
        if format_name == 'Increment' and not data[3] > 0:
            raise ValueError(f'{fwhere}: Increment needs a positive delta')
        if format_name == 'Steps' and data[2] == data[1]:
            raise ValueError(f'{fwhere}: Steps needs min < max')
    list_tip = None
    if 'List_Tip' in leaves:
        tip_node = leaves['List_Tip']
        twhere = _where(tip_node.line, tip_node.column)
        if format_name != 'List':
            raise ValueError(f'{twhere}: List_Tip is only allowed with List')
        if any(isinstance(i, _Node) or i.kind != 'string' or not i.text for i in tip_node.items):
            raise ValueError(f'{twhere}: List_Tip entries are non-empty double-quoted strings')
        list_tip = tuple(i.text for i in tip_node.items)
        if len(list_tip) != len(data):
            raise ValueError(f'{twhere}: List_Tip has {len(list_tip)} entries for {len(data)} List values')
        for i in range(len(data)):
            for j in range(i + 1, len(data)):
                if (list_tip[i] == list_tip[j]) != (data[i] == data[j]):
                    raise ValueError(f'{twhere}: List_Tip entries must be unique except for repeated List values')
    description = _description(leaves['Description'], _where(leaves['Description'].line,
                                                            leaves['Description'].column)) \
        if 'Description' in leaves else None
    parameter = AmiParameter(node.name, path, usage, types, format_name, data, default, list_tip, labels,
                             description, node.line)
    if default is not None:
        _allowed(parameter, default, _where(leaves['Default'].line, leaves['Default'].column))
    return parameter


def _is_parameter(node):
    return any(isinstance(i, _Node) and i.name in ('Usage', 'Type') for i in node.items)


def _group(node, path, version):
    where = _where(node.line, node.column)
    children, names, description = [], set(), None
    for item in node.items:
        if not isinstance(item, _Node):
            raise ValueError(f'{_where(item.line, item.column)}: branch {node.name!r} holds a bare value')
        if item.name is None:
            raise ValueError(f'{_where(item.line, item.column)}: "(" must be followed by a name')
        if item.name == 'Description':
            if description is not None:
                raise ValueError(f'{_where(item.line, item.column)}: Description repeated in {node.name!r}')
            description = _description(item, _where(item.line, item.column))
            continue
        if item.name in names:
            raise ValueError(f'{_where(item.line, item.column)}: duplicate name {item.name!r} in {node.name!r}')
        names.add(item.name)
        child_path = path + (item.name,)
        if _is_parameter(item):
            children.append(_parameter(item, child_path, version))
        elif item.name in _LEAVES:
            raise ValueError(f'{_where(item.line, item.column)}: leaf {item.name} outside a parameter '
                             '(a parameter needs Usage and Type)')
        elif not item.items:
            raise ValueError(f'{_where(item.line, item.column)}: empty branch {item.name!r}')
        else:
            children.append(_group(item, child_path, version))
    if not children and node.name not in ('Reserved_Parameters', 'Model_Specific'):
        raise ValueError(f'{where}: empty branch {node.name!r}')
    return AmiGroup(node.name, path, tuple(children), description, node.line)


def _find_version(root):
    for item in root.items:
        if isinstance(item, _Node) and item.name == 'Reserved_Parameters':
            for child in item.items:
                if isinstance(child, _Node) and child.name == 'AMI_Version':
                    for leaf in child.items:
                        if isinstance(leaf, _Node) and leaf.name in ('Value', 'Default', 'Format') and leaf.items:
                            values = leaf.items[1:] if leaf.name == 'Format' else leaf.items
                            if values and not isinstance(values[0], _Node) and values[0].kind == 'string':
                                return values[0].text
                    raise ValueError(f'{_where(child.line, child.column)}: AMI_Version needs a quoted '
                                     'Value such as "7.1"')
    return None


def loads_ami(text):
    """Parse the text of an .ami parameter definition file.

    Args:
        text: the file contents as str (ASCII; LF or CRLF line ends).

    Returns:
        AmiFile with the Reserved_Parameters and Model_Specific trees.

    Raises:
        TypeError: text is not a str.
        ValueError: the file breaks a syntax or parameter rule; the message
            starts with the 1-based line and column.

    Example: docs/packages/sipi/ibis.md reads an .ami file with loads_ami.
    """
    root = _tree(text)
    where = _where(root.line, root.column)
    if not root.name or root.name in ('Reserved_Parameters', 'Model_Specific'):
        raise ValueError(f'{where}: the file must start with the root name')
    version_text = _find_version(root)
    version = _version(version_text)
    if version_text is not None and version is None:
        raise ValueError(f'{where}: AMI_Version {version_text!r} is not a version such as "7.1"')
    reserved = model_specific = description = None
    order = []
    for item in root.items:
        if not isinstance(item, _Node):
            raise ValueError(f'{_where(item.line, item.column)}: the root holds a bare value')
        iwhere = _where(item.line, item.column)
        if item.name == 'Description':
            if description is not None:
                raise ValueError(f'{iwhere}: Description repeated at the root')
            description = _description(item, iwhere)
        elif item.name == 'Reserved_Parameters':
            if reserved is not None:
                raise ValueError(f'{iwhere}: Reserved_Parameters repeated')
            reserved = _group(item, ('Reserved_Parameters',), version)
            order.append(item.name)
        elif item.name == 'Model_Specific':
            if model_specific is not None:
                raise ValueError(f'{iwhere}: Model_Specific repeated')
            if reserved is None and version is not None and version >= (5, 1):
                raise ValueError(f'{iwhere}: from AMI_Version 5.1 Reserved_Parameters comes before Model_Specific')
            model_specific = _group(item, ('Model_Specific',), version)
            order.append(item.name)
        else:
            raise ValueError(f'{iwhere}: the root only holds Reserved_Parameters, Model_Specific and Description, '
                             f'not {item.name!r}')
    if reserved is None:
        raise ValueError(f'{where}: Reserved_Parameters is required')
    direct = {c.name: c for c in reserved.children}
    for required in ('Init_Returns_Impulse', 'GetWave_Exists'):
        parameter = direct.get(required)
        if not isinstance(parameter, AmiParameter):
            raise ValueError(f'{_where(reserved.line, 1)}: Reserved_Parameters needs {required}')
        if parameter.types != ('Boolean',) or parameter.format != 'Value':
            raise ValueError(f'{_where(parameter.line, 1)}: {required} is a Boolean Value')
    return AmiFile(root.name, reserved, model_specific, description, tuple(order), version_text)


# --- writing ----------------------------------------------------------------

def _dump_parameter(p, indent):
    pad = '    ' * indent
    lines = [f'{pad}({p.name}', f'{pad}    (Usage {p.usage})', f'{pad}    (Type {" ".join(p.types)})']
    if p.format == 'Table':
        width = len(p.data[0])
        column_types = p.types if len(p.types) == width else p.types * width
        lines.append(f'{pad}    (Table')
        if p.labels is not None:
            lines.append(f'{pad}        (Labels {" ".join(chr(34) + x + chr(34) for x in p.labels)})')
        for row in p.data:
            lines.append(f'{pad}        ({" ".join(_format_value(v, column_types[k]) for k, v in enumerate(row))})')
        lines.append(f'{pad}    )')
    else:
        if p.format == 'Steps':
            values = [_format_value(v, p.types[0]) for v in p.data[:3]] + [str(p.data[3])]
        elif p.format in ('Gaussian', 'Dual-Dirac', 'DjRj'):
            values = [repr(float(v)) for v in p.data]
        else:
            values = [_format_value(v, p.types[0]) for v in p.data]
        lines.append(f'{pad}    ({p.format} {" ".join(values)})')
    if p.list_tip is not None:
        lines.append(f'{pad}    (List_Tip {" ".join(chr(34) + x + chr(34) for x in p.list_tip)})')
    if p.default is not None:
        lines.append(f'{pad}    (Default {_format_value(p.default, p.types[0])})')
    if p.description is not None:
        lines.append(f'{pad}    (Description "{p.description}")')
    lines.append(f'{pad})')
    return lines


def _dump_group(group, indent):
    pad = '    ' * indent
    lines = [f'{pad}({group.name}']
    if group.description is not None:
        lines.append(f'{pad}    (Description "{group.description}")')
    for child in group.children:
        lines += _dump_parameter(child, indent + 1) if isinstance(child, AmiParameter) \
            else _dump_group(child, indent + 1)
    lines.append(f'{pad})')
    return lines


def dumps_ami(ami):
    """Write an AmiFile as .ami text; loads_ami of the result equals ami.

    Args:
        ami: an AmiFile from loads_ami.

    Returns:
        The .ami text (LF line ends, no comments).

    Raises:
        TypeError: ami is not an AmiFile.
    """
    if not isinstance(ami, AmiFile):
        raise TypeError('dumps_ami needs an AmiFile')
    lines = [f'({ami.root_name}']
    if ami.description is not None:
        lines.append(f'    (Description "{ami.description}")')
    for name in ami.order:
        lines += _dump_group(ami.reserved if name == 'Reserved_Parameters' else ami.model_specific, 1)
    lines.append(')')
    return '\n'.join(lines) + '\n'


# --- parameter strings ------------------------------------------------------

def default_value(parameter, corner='typ'):
    """Return the value an EDA tool uses when the user selects nothing.

    Args:
        parameter: an AmiParameter.
        corner: 'typ', 'slow' or 'fast'; used only by Format Corner.

    Returns:
        The Default if given, else the Value, the first List entry, or typ
        for Range/Increment/Steps; the chosen Corner value; the table rows
        for Table; the format numbers for Gaussian, Dual-Dirac and DjRj.

    Raises:
        ValueError: corner is not 'typ', 'slow' or 'fast'.
    """
    if corner not in _CORNERS:
        raise ValueError("corner must be 'typ', 'slow' or 'fast'")
    if parameter.default is not None:
        return parameter.default
    fmt, data = parameter.format, parameter.data
    if fmt in ('Value', 'List', 'Range', 'Increment', 'Steps'):
        return data[0]
    if fmt == 'Corner':
        return data[_CORNERS.index(corner)]
    return data


def _encode(parameter, value):
    if parameter.format == 'Table':
        width = len(parameter.data[0])
        types = parameter.types if len(parameter.types) == width else parameter.types * width
        return ' '.join(_format_value(v, types[k]) for row in value for k, v in enumerate(row))
    if parameter.format in ('Gaussian', 'Dual-Dirac', 'DjRj'):
        return ' '.join(repr(float(v)) for v in value)
    return _format_value(value, parameter.types[0])


def _selected(parameter, value):
    where = f'parameter {"/".join(parameter.path)}'
    if parameter.format == 'Table':
        width = len(parameter.data[0])
        types = parameter.types if len(parameter.types) == width else parameter.types * width
        rows = tuple(tuple(row) for row in value) if not isinstance(value, str) else None
        if not rows or any(len(r) != width for r in rows):
            raise ValueError(f'{where}: a Table value is a non-empty list of rows with {width} columns')
        return tuple(tuple(_check_value(v, types[k], where) for k, v in enumerate(r)) for r in rows)
    if parameter.format in ('Gaussian', 'Dual-Dirac', 'DjRj'):
        values = tuple(_check_value(v, 'Float', where) for v in value)
        if len(values) != len(parameter.data):
            raise ValueError(f'{where}: {parameter.format} takes {len(parameter.data)} numbers')
        return values
    value = _check_value(value, parameter.types[0], where)
    _allowed(parameter, value, where)
    return value


def ami_parameters_in(ami, selections=None, *, corner='typ'):
    """Build the AMI_parameters_in string an EDA tool passes to AMI_Init.

    The string holds the root name and every Usage In and InOut parameter as
    a leaf (name value), keeping group nesting and file order, without the
    Reserved_Parameters and Model_Specific wrappers. Table rows are
    flattened into one value list.

    Args:
        ami: an AmiFile.
        selections: optional mapping from a parameter path (tuple of names,
            starting with 'Reserved_Parameters' or 'Model_Specific') to the
            value the user chose; unselected parameters use default_value.
        corner: 'typ', 'slow' or 'fast' for Format Corner parameters.

    Returns:
        The parameter string.

    Raises:
        ValueError: a selection names an unknown path or a parameter that is
            not Usage In or InOut, or its value is not allowed; a Usage In or
            InOut parameter has no value; two passed parameters would share a
            path once the wrappers are removed; corner is not valid.
    """
    selections = dict(selections or {})
    by_path = {p.path: p for p in ami.parameters()}
    for path in selections:
        parameter = by_path.get(tuple(path))
        if parameter is None:
            raise ValueError(f'selection {path!r} names no parameter')
        if parameter.usage not in ('In', 'InOut'):
            raise ValueError(f'selection {path!r} is Usage {parameter.usage}; only In and InOut are passed')
    selections = {tuple(k): v for k, v in selections.items()}
    seen = set()

    def body(group):
        parts = []
        for child in group.children:
            if isinstance(child, AmiParameter):
                if child.usage not in ('In', 'InOut'):
                    continue
                key = child.path[1:]
                if key in seen:
                    raise ValueError(f'parameter {"/".join(key)} appears in both branches')
                seen.add(key)
                if child.path in selections:
                    value = _selected(child, selections[child.path])
                else:
                    value = default_value(child, corner)
                if value is None:
                    raise ValueError(f'parameter {"/".join(child.path)} has no value to pass')
                parts.append(f'({child.name} {_encode(child, value)})')
            else:
                inner = body(child)
                if inner:
                    key = child.path[1:]
                    parts.append(f'({child.name} {" ".join(inner)})')
        return parts
    if corner not in _CORNERS:
        raise ValueError("corner must be 'typ', 'slow' or 'fast'")
    parts = []
    for name in ami.order:
        parts += body(ami.reserved if name == 'Reserved_Parameters' else ami.model_specific)
    return f'({ami.root_name}' + (' ' + ' '.join(parts) if parts else '') + ')'


def parse_parameter_string(text, ami, *, usages=('In', 'InOut')):
    """Read an AMI parameter string back into typed values.

    Args:
        text: a string such as ami_parameters_in returns (or a model's
            AMI_parameters_out string, with usages=('Out', 'InOut')).
        ami: the AmiFile that defines the parameters.
        usages: the Usage values the string may hold.

    Returns:
        dict mapping each parameter path (with its Reserved_Parameters or
        Model_Specific wrapper) to its typed value; Table values are tuples
        of rows.

    Raises:
        TypeError: text is not a str.
        ValueError: the string is malformed, has the wrong root name, names
            an unknown parameter or one with another Usage, or a value does
            not match the parameter's Type.
    """
    root = _tree(text)
    if root.name != ami.root_name:
        raise ValueError(f'root name {root.name!r} differs from {ami.root_name!r}')
    index = {}
    for p in ami.parameters():
        if p.usage in usages:
            index.setdefault(p.path[1:], p)
    values = {}

    def walk(node, prefix):
        for item in node.items:
            if not isinstance(item, _Node):
                raise ValueError(f'{_where(item.line, item.column)}: bare value under {node.name!r}')
            key = prefix + (item.name,)
            parameter = index.get(key)
            if parameter is None:
                if all(isinstance(i, _Node) for i in item.items) and item.items:
                    walk(item, key)
                    continue
                raise ValueError(f'{_where(item.line, item.column)}: {"/".join(key)} is not a passed parameter')
            if parameter.path in values:
                raise ValueError(f'{_where(item.line, item.column)}: {"/".join(key)} repeated')
            where = _where(item.line, item.column)
            if parameter.format == 'Table':
                width = len(parameter.data[0])
                types = parameter.types if len(parameter.types) == width else parameter.types * width
                if not item.items or len(item.items) % width:
                    raise ValueError(f'{where}: Table values come in rows of {width}')
                flat = [_scalar(t, types[k % width], where) for k, t in enumerate(item.items)]
                values[parameter.path] = tuple(tuple(flat[i:i + width]) for i in range(0, len(flat), width))
            elif parameter.format in ('Gaussian', 'Dual-Dirac', 'DjRj'):
                values[parameter.path] = tuple(_scalar(t, 'Float', where) for t in item.items)
            else:
                if len(item.items) != 1:
                    raise ValueError(f'{where}: {"/".join(key)} takes one value')
                values[parameter.path] = _scalar(item.items[0], parameter.types[0], where)
    walk(root, ())
    return values


def ami_capabilities(ami, executables=()):
    """Report what a model declares, without loading any executable.

    Args:
        ami: an AmiFile.
        executables: optional AmiExecutable entries from
            sipi.ibis.IbisModel.algorithmic for the same model.

    Returns:
        AmiCapabilities: AMI_Version, the Init_Returns_Impulse and
        GetWave_Exists values, the Reserved_Parameters names this module
        does not recognise (sorted), and (direction, os, compiler, bits)
        for each executable.
    """
    direct = {c.name: c for c in ami.reserved.children}
    unknown = tuple(sorted(n for n in direct if n not in RESERVED_PARAMETER_NAMES))
    platforms = tuple((e.direction, e.os, e.compiler, e.bits) for e in executables)
    return AmiCapabilities(ami.ami_version, bool(direct['Init_Returns_Impulse'].data[0]),
                           bool(direct['GetWave_Exists'].data[0]), unknown, platforms)
