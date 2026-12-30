"""IBIS-AMI step A: .ami parameter files and [Algorithmic Model] lines.

Pre-registered criteria A2-A8 (sipi-lab notes/ibis-ami-step-a-2026-12-27).
Every fixture here is hand-written for these tests; no vendor or third-party
model file is used, and nothing is loaded or executed.
"""
import ast
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import pytest

from sipi import ibis_ami
from sipi.ibis import loads_ibis
from sipi.ibis_ami import (AmiParameter, ami_capabilities, ami_parameters_in, default_value, dumps_ami, loads_ami,
                           parse_parameter_string)

# --- A2 fixtures: together they cover every Format, Usage and Type ---------

MINIMAL = """\
| Smallest useful model: Init only, one In and one InOut parameter.
(minimal
  (Reserved_Parameters
    (AMI_Version (Usage Info) (Type String) (Value "7.1"))
    (Init_Returns_Impulse (Usage Info) (Type Boolean) (Value True))
    (GetWave_Exists (Usage Info) (Type Boolean) (Value False))
  )
  (Model_Specific
    (gain (Usage In) (Type Float) (Value 1.5))
    (mode (Usage InOut) (Type Integer) (Value 2))
  )
)
"""

TX_TAPS = """\
(tx_taps
  (Description "FFE with three taps")
  (Reserved_Parameters
    (AMI_Version (Usage Info) (Type String) (Value "6.1"))
    (Init_Returns_Impulse (Usage Info) (Type Boolean) (Value True))
    (GetWave_Exists (Usage Info) (Type Boolean) (Value True))
    (Max_Init_Aggressors (Usage Info) (Type Integer) (Value 4))
  )
  (Model_Specific
    (tx_taps
      (Description "tap weights")
      (-1 (Usage In) (Type Tap) (Range -0.1 -0.25 0))
      (0 (Usage In) (Type Tap) (Range 0.8 0.5 1.0))
      (1 (Usage InOut) (Type Tap) (Increment -0.1 -0.3 0 0.05) (Default -0.15))
    )
  )
)
"""

LISTS = """\
(lists
  (Reserved_Parameters
    (AMI_Version (Usage Info) (Type String) (Value "7.0"))
    (Init_Returns_Impulse (Usage Info) (Type Boolean) (Value True))
    (GetWave_Exists (Usage Info) (Type Boolean) (Value True))
  )
  (Model_Specific
    (strength (Usage In) (Type Integer) (List 0 1 2 3) (Default 2)
      (List_Tip "weak" "medium" "strong" "max") (Description "drive strength"))
    (swing (Usage In) (Type Float) (Corner 0.8 0.7 0.9))
    (label (Usage In) (Type String) (Value "lane a"))
    (enable (Usage InOut) (Type Boolean) (List True False))
    (pattern (Usage In) (Type String) (List "prbs7" "prbs15") (List_Tip "short" "long"))
  )
)
"""

STEPS = """\
(steps
  (Reserved_Parameters
    (AMI_Version (Usage Info) (Type String) (Value "7.1"))
    (Init_Returns_Impulse (Usage Info) (Type Boolean) (Value False))
    (GetWave_Exists (Usage Info) (Type Boolean) (Value True))
    (Ignore_Bits (Usage Info) (Type Integer) (Value 2e3))
  )
  (Model_Specific
    (peak_db (Usage In) (Type Float) (Steps 6 0 12 4))
    (offset (Usage InOut) (Type UI) (Increment 0 -0.5 0.5 0.125))
    (count (Usage In) (Type Integer) (Format Range 10 1 1e2))
    (scale (Usage In) (Type UI) (Format Value 0.25))
  )
)
"""

TABLES = """\
(tables
  (Reserved_Parameters
    (AMI_Version (Usage Info) (Type String) (Value "7.1"))
    (Init_Returns_Impulse (Usage Info) (Type Boolean) (Value True))
    (GetWave_Exists (Usage Info) (Type Boolean) (Value False))
  )
  (Model_Specific
    (poles (Usage InOut) (Type Integer Float Float)
      (Table
        (Labels "kind" "real" "imag")
        (1 -5e8 0)
        (2 -9.4e8 8.3e8)
      )
    )
    (bits (Usage In) (Type Integer) (Table (1 0 1 1)))
    (names (Usage In) (Type String Boolean) (Table ("a" True) ("b" False)))
    (pdf (Usage Out) (Type Integer Float) (Table (1 1e-5)))
  )
)
"""

JITTER = """\
(jitter
  (Reserved_Parameters
    (AMI_Version (Usage Info) (Type String) (Value "7.1"))
    (Init_Returns_Impulse (Usage Info) (Type Boolean) (Value True))
    (GetWave_Exists (Usage Info) (Type Boolean) (Value True))
    (Tx_Rj (Usage Info) (Type UI) (Gaussian 0 0.01))
    (Tx_DCD (Usage Info) (Type Float) (Dual-Dirac -1e-12 1e-12 0))
    (Tx_Dj (Usage Info) (Type UI) (DjRj -0.02 0.02 0.005))
  )
  (Model_Specific
    (tune (Usage In) (Type Float) (Value 0))
    (spread (Usage InOut) (Type UI) (Gaussian 0 0.02))
  )
)
"""

NESTED = """\
(nested
  (Description "depth four")
  (Reserved_Parameters
    (AMI_Version (Usage Info) (Type String) (Value "7.1"))
    (Init_Returns_Impulse (Usage Info) (Type Boolean) (Value True))
    (GetWave_Exists (Usage Info) (Type Boolean) (Value True))
  )
  (Model_Specific
    (rx
      (ctle
        (bypass (Usage In) (Type Boolean) (Value False))
        (stage1
          (gain_db (Usage In) (Type Float) (Range 3 0 12))
          (zero_hz (Usage InOut) (Type Float) (Value 2.5e9))
        )
        (Description "first stage")
      )
      (adapted (Usage Out) (Type Float) (Value 0))
      (note (Usage Info) (Type String) (Value "read only"))
    )
  )
)
"""

DEPENDENT = """\
(dependent
  (Reserved_Parameters
    (AMI_Version (Usage Info) (Type String) (Value "7.1"))
    (Init_Returns_Impulse (Usage Info) (Type Boolean) (Value False))
    (GetWave_Exists (Usage Info) (Type Boolean) (Value True))
    (Resolve_Exists (Usage Info) (Type Boolean) (Value True))
    (Vendor_Extra (Usage Info) (Type Integer) (Value 3))
  )
  (Model_Specific
    (rate (Usage In) (Type Float) (List 10e9 25e9))
    (derived (Usage Dep) (Type Float) (Value 0))
    (state (Usage InOut) (Type String) (Value "idle"))
  )
)
"""

FIXTURES = {'minimal': MINIMAL, 'tx_taps': TX_TAPS, 'lists': LISTS, 'steps': STEPS, 'tables': TABLES,
            'jitter': JITTER, 'nested': NESTED, 'dependent': DEPENDENT}


def _all_parameters():
    for name, text in FIXTURES.items():
        yield from ((name, p) for p in loads_ami(text).parameters())


def test_fixtures_cover_every_format_usage_type_and_depth():
    params = [p for _, p in _all_parameters()]
    assert {p.format for p in params} >= set(ibis_ami.FORMATS)
    assert {p.usage for p in params} == set(ibis_ami.USAGES)
    assert {t for p in params for t in p.types} == set(ibis_ami.TYPES)
    depths = {len(p.path) - 1 for p in params}
    assert {1, 2, 3, 4} <= depths
    assert any(p.list_tip for p in params) and any(p.labels for p in params)
    assert any(len(p.types) > 1 for p in params if p.format == 'Table')


@pytest.mark.parametrize('name', FIXTURES)
def test_round_trip(name):  # A2
    parsed = loads_ami(FIXTURES[name])
    assert loads_ami(dumps_ami(parsed)) == parsed


@pytest.mark.parametrize('name', FIXTURES)
def test_crlf_and_lf_give_the_same_tree(name):  # A8
    assert loads_ami(FIXTURES[name].replace('\n', '\r\n')) == loads_ami(FIXTURES[name])


def test_typed_values_and_defaults():
    taps = loads_ami(TX_TAPS)
    pre = taps.parameter(('Model_Specific', 'tx_taps', '-1'))
    assert pre.types == ('Tap',) and pre.data == (-0.1, -0.25, 0.0) and default_value(pre) == -0.1
    post = taps.parameter(('Model_Specific', 'tx_taps', '1'))
    assert post.data == (-0.1, -0.3, 0.0, 0.05) and default_value(post) == -0.15
    lists = loads_ami(LISTS)
    strength = lists.parameter(('Model_Specific', 'strength'))
    assert strength.data == (0, 1, 2, 3) and default_value(strength) == 2
    assert strength.list_tip == ('weak', 'medium', 'strong', 'max')
    assert default_value(lists.parameter(('Model_Specific', 'pattern'))) == 'prbs7'
    swing = lists.parameter(('Model_Specific', 'swing'))
    assert [default_value(swing, c) for c in ('typ', 'slow', 'fast')] == [0.8, 0.7, 0.9]
    steps = loads_ami(STEPS)
    assert steps.parameter(('Reserved_Parameters', 'Ignore_Bits')).data == (2000,)
    assert steps.parameter(('Model_Specific', 'count')).data == (10, 1, 100)
    tables = loads_ami(TABLES)
    poles = tables.parameter(('Model_Specific', 'poles'))
    assert poles.labels == ('kind', 'real', 'imag')
    assert poles.data == ((1, -5e8, 0.0), (2, -9.4e8, 8.3e8)) and isinstance(poles.data[0][0], int)
    assert tables.parameter(('Model_Specific', 'names')).data == (('a', True), ('b', False))
    nested = loads_ami(NESTED)
    adapted = nested.parameter(('Model_Specific', 'rx', 'adapted'))
    assert adapted.format == 'Value' and adapted.data == (0.0,)
    assert nested.description == 'depth four'


# --- A3: rejection with line and column ---------------------------------------

def _replace(text, old, new):
    assert old in text
    return text.replace(old, new, 1)


REJECTED = {
    'unbalanced': (MINIMAL[:-2], r'never closed'),
    'extra close': (MINIMAL + ')\n', r'after the end of the root|unbalanced'),
    'root not a group': ('minimal (Reserved_Parameters)', r'must start with'),
    'empty root name': (_replace(MINIMAL, '(minimal', '("minimal"'), r'root name'),
    'unknown root child': (_replace(MINIMAL, '  (Model_Specific', '  (Extra_Branch (x (Usage In) (Type Float) '
                                                                 '(Value 1)))\n  (Model_Specific'), r'root only holds'),
    'unknown usage': (_replace(MINIMAL, '(gain (Usage In)', '(gain (Usage Input)'), r'Usage is one of'),
    'unknown type': (_replace(MINIMAL, '(gain (Usage In) (Type Float)', '(gain (Usage In) (Type Double)'),
                     r'Type is one of'),
    'format type pair': (_replace(LISTS, '(Type String) (Value "lane a")', '(Type String) (Range "a" "a" "b")'),
                         r'does not take Type'),
    'default outside list': (_replace(LISTS, '(Default 2)', '(Default 7)'), r'not in the List'),
    'default outside range': (_replace(TX_TAPS, '(Default -0.15)', '(Default 0.5)'), r'outside'),
    'value and default': (_replace(MINIMAL, '(Value 1.5)', '(Value 1.5) (Default 1.5)'), r'Value and Default'),
    'duplicate sibling': (_replace(MINIMAL, '(mode (Usage InOut)', '(gain (Usage InOut)'), r'duplicate name'),
    'repeated leaf': (_replace(MINIMAL, '(gain (Usage In)', '(gain (Usage In) (Usage In)'), r'repeated'),
    'missing init returns impulse': (_replace(MINIMAL, '    (Init_Returns_Impulse (Usage Info) (Type Boolean) '
                                                       '(Value True))\n', ''), r'needs Init_Returns_Impulse'),
    'missing getwave exists': (_replace(MINIMAL, '    (GetWave_Exists (Usage Info) (Type Boolean) '
                                                 '(Value False))\n', ''), r'needs GetWave_Exists'),
    'non ascii': (_replace(MINIMAL, '"7.1"', '"7.1\u00b5"'), r'ASCII'),
    'too deep': ('(r (Reserved_Parameters ' + '(g ' * 70 + '(p (Usage In) (Type Float) (Value 1))'
                 + ')' * 70 + '))', r'nesting deeper'),
    'scale suffix': (_replace(MINIMAL, '(Value 1.5)', '(Value 1.5n)'), r'scale suffixes'),
    'integer fraction': (_replace(MINIMAL, '(Value 2)', '(Value 2.5)'), r'not an Integer'),
    'integer range': (_replace(MINIMAL, '(Value 2)', '(Value 3000000000)'), r'32-bit'),
    'dep before 6.1': (_replace(DEPENDENT, '"7.1"', '"6.0"'), r'Usage Dep needs'),
    'default with out': (_replace(NESTED, '(adapted (Usage Out) (Type Float) (Value 0))',
                                  '(adapted (Usage Out) (Type Float) (Default 1))'), r'Usage Out'),
    'corner with out': (_replace(NESTED, '(adapted (Usage Out) (Type Float) (Value 0))',
                                 '(adapted (Usage Out) (Type Float) (Corner 1 0 2))'), r'Corner is not allowed'),
    'no format': (_replace(NESTED, '(adapted (Usage Out) (Type Float) (Value 0))',
                           '(adapted (Usage Out) (Type Float))'), r'needs a Format'),
    'list tip count': (_replace(LISTS, '(List_Tip "short" "long")', '(List_Tip "short")'), r'List_Tip has'),
    'list tip without list': (_replace(MINIMAL, '(Value 1.5)', '(Value 1.5) (List_Tip "a")'), r'only allowed with List'),
    'table ragged': (_replace(TABLES, '(2 -9.4e8 8.3e8)', '(2 -9.4e8)'), r'same number of columns'),
    'table with tap': (_replace(TABLES, '(Type Integer) (Table (1 0 1 1))', '(Type Tap) (Table (1 0 1 1))'),
                       r'does not take Type'),
    'range order': (_replace(TX_TAPS, '(Range 0.8 0.5 1.0)', '(Range 1.2 0.5 1.0)'), r'min <= typ <= max'),
    'increment delta': (_replace(TX_TAPS, '(Increment -0.1 -0.3 0 0.05)', '(Increment -0.1 -0.3 0 -0.05)'),
                        r'positive delta'),
    'model specific first': ('(r\n  (Model_Specific (g (Usage In) (Type Float) (Value 1)))\n'
                             '  (Reserved_Parameters\n'
                             '    (AMI_Version (Usage Info) (Type String) (Value "7.1"))\n'
                             '    (Init_Returns_Impulse (Usage Info) (Type Boolean) (Value True))\n'
                             '    (GetWave_Exists (Usage Info) (Type Boolean) (Value False))))\n',
                             r'Reserved_Parameters comes before'),
    'unterminated string': (_replace(MINIMAL, '"7.1"', '"7.1'), r'unterminated|never closed'),
    'bare value': (_replace(MINIMAL, '(gain (Usage In)', '(gain 3 (Usage In)'), r'bare value'),
}


def test_large_file_is_rejected():
    text = MINIMAL[:-2] + ' ' * (ibis_ami.MAX_AMI_BYTES + 1) + ')\n'
    with pytest.raises(ValueError, match=r'^line \d+, column \d+: file larger'):
        loads_ami(text)


@pytest.mark.parametrize('case', REJECTED)
def test_malformed_files_are_rejected_with_line_and_column(case):  # A3
    text, pattern = REJECTED[case]
    with pytest.raises(ValueError, match=pattern) as error:
        loads_ami(text)
    assert re.match(r'^line \d+, column \d+: ', str(error.value)), str(error.value)


def test_rejection_count_meets_registration():
    assert len(REJECTED) + 1 >= 12


def test_non_text_input_is_a_type_error():
    with pytest.raises(TypeError):
        loads_ami(b'(x)')


# --- A5: the AMI_parameters_in string -----------------------------------------

def _alternate(p):
    fmt, data = p.format, p.data
    if fmt == 'List':
        return next(v for v in reversed(data) if v != default_value(p))
    if fmt == 'Corner':
        return data[2]
    if fmt == 'Range':
        return data[2] if data[2] != default_value(p) else data[1]
    if fmt in ('Increment', 'Steps'):
        delta = data[3] if fmt == 'Increment' else (data[2] - data[1]) / data[3]
        up = default_value(p) + delta
        return up if up <= data[2] else default_value(p) - delta
    if fmt == 'Table':
        rows = [list(r) for r in data]
        v = rows[0][0]
        rows[0][0] = (not v) if isinstance(v, bool) else (v + 'x') if isinstance(v, str) else v + 1
        return tuple(tuple(r) for r in rows)
    if fmt in ('Gaussian', 'Dual-Dirac', 'DjRj'):
        return tuple(data[:-1]) + (data[-1] * 2,)
    value = data[0]
    if isinstance(value, bool):
        return not value
    if isinstance(value, str):
        return value + ' b'
    return value + 1


def _passed(ami):
    return [p for p in ami.parameters() if p.usage in ('In', 'InOut')]


@pytest.mark.parametrize('name', FIXTURES)
def test_parameter_string_defaults_and_selections_read_back(name):  # A5
    ami = loads_ami(FIXTURES[name])
    passed = _passed(ami)
    assert {p.usage for p in passed} == {'In', 'InOut'}
    text = ami_parameters_in(ami)
    assert text.startswith(f'({ami.root_name}')
    assert 'Reserved_Parameters' not in text and 'Model_Specific' not in text
    for p in ami.parameters():
        if p.usage not in ('In', 'InOut'):
            assert not re.search(rf'\({re.escape(p.name)}[ )]', text), p.name
    assert parse_parameter_string(text, ami) == {p.path: default_value(p) for p in passed}
    chosen = {p.path: _alternate(p) for p in passed}
    assert all(chosen[p.path] != default_value(p) for p in passed)
    assert parse_parameter_string(ami_parameters_in(ami, chosen), ami) == chosen


def test_parameter_string_keeps_nesting_and_flattens_tables():
    assert ami_parameters_in(loads_ami(TX_TAPS)) == '(tx_taps (tx_taps (-1 -0.1) (0 0.8) (1 -0.15)))'
    assert ami_parameters_in(loads_ami(TABLES)) == (
        '(tables (poles 1 -500000000.0 0.0 2 -940000000.0 830000000.0) (bits 1 0 1 1) '
        '(names "a" True "b" False))')
    assert ami_parameters_in(loads_ami(NESTED)) == (
        '(nested (rx (ctle (bypass False) (stage1 (gain_db 3.0) (zero_hz 2500000000.0)))))')
    assert ami_parameters_in(loads_ami(LISTS), corner='slow').count('(swing 0.7)') == 1


@pytest.mark.parametrize('selection, pattern', [
    ({('Model_Specific', 'strength'): 9}, r'not in the List'),
    ({('Model_Specific', 'swing'): 0.75}, r'not one of the Corner'),
    ({('Model_Specific', 'enable'): 'True'}, r'Boolean'),
    ({('Model_Specific', 'missing'): 1}, r'names no parameter'),
    ({('Reserved_Parameters', 'AMI_Version'): '8.0'}, r'only In and InOut'),
])
def test_bad_selections_are_rejected(selection, pattern):
    with pytest.raises(ValueError, match=pattern):
        ami_parameters_in(loads_ami(LISTS), selection)


def test_off_grid_and_out_of_range_selections_are_rejected():
    taps = loads_ami(TX_TAPS)
    with pytest.raises(ValueError, match=r'typ \+ N'):
        ami_parameters_in(taps, {('Model_Specific', 'tx_taps', '1'): -0.12})
    with pytest.raises(ValueError, match=r'outside'):
        ami_parameters_in(taps, {('Model_Specific', 'tx_taps', '0'): 1.5})


def test_output_string_reads_out_and_inout_parameters():
    ami = loads_ami(NESTED)
    values = parse_parameter_string('(nested (rx (adapted 0.25) (ctle (stage1 (zero_hz 3e9)))))', ami,
                                    usages=('Out', 'InOut'))
    assert values == {('Model_Specific', 'rx', 'adapted'): 0.25,
                      ('Model_Specific', 'rx', 'ctle', 'stage1', 'zero_hz'): 3e9}
    with pytest.raises(ValueError, match=r'not a passed parameter'):
        parse_parameter_string('(nested (rx (adapted 0.25)))', ami)
    with pytest.raises(ValueError, match=r'root name'):
        parse_parameter_string('(other)', ami)


# --- A6: capability report ----------------------------------------------------

@pytest.mark.parametrize('name, expected', [
    ('minimal', ('7.1', True, False, ())),      # Init only
    ('steps', ('7.1', False, True, ())),        # GetWave only
    ('tx_taps', ('6.1', True, True, ())),       # both
    ('dependent', ('7.1', False, True, ('Vendor_Extra',))),  # unrecognised reserved name
])
def test_capabilities(name, expected):  # A6
    report = ami_capabilities(loads_ami(FIXTURES[name]))
    assert (report.ami_version, report.init_returns_impulse, report.getwave_exists,
            report.unrecognised_reserved) == expected
    assert report.platforms == ()


# --- A4: [Algorithmic Model] in .ibs files ------------------------------------

def _ibs(model_type, body, extra=''):
    return f"""[IBIS Ver]   7.1
[File Name]  synthetic.ibs
[Component]  part
[Manufacturer] test
[Package]
R_pkg 0.1 0.05 0.2
[Pin] signal_name model_name
1 sig drv
[Model] drv
Model_type {model_type}
C_comp 1p 0.8p 1.2p
[Algorithmic Model]
{body}
[End Algorithmic Model]
{extra}[End]
"""


def test_algorithmic_model_lines_on_an_output_model():
    ibis = loads_ibis(_ibs('Output', 'Executable Linux_gcc12.2_64 lib/tx.so tx.ami\n'
                                     'Executable Windows_VisualStudio17.4_64 tx.dll tx.ami'))
    lines = ibis.models['drv'].algorithmic
    assert [(e.kind, e.direction, e.os, e.compiler, e.bits, e.executable, e.ami_file) for e in lines] == [
        ('Executable', None, 'Linux', 'gcc12.2', 64, 'lib/tx.so', 'tx.ami'),
        ('Executable', None, 'Windows', 'VisualStudio17.4', 64, 'tx.dll', 'tx.ami')]
    assert not [k for k, _, _ in ibis.unsupported if 'Algorithmic' in k]
    report = ami_capabilities(loads_ami(MINIMAL), lines)
    assert report.platforms == ((None, 'Linux', 'gcc12.2', 64), (None, 'Windows', 'VisualStudio17.4', 64))


def test_algorithmic_model_tx_and_rx_on_an_io_model():
    ibis = loads_ibis(_ibs('I/O', 'Executable_Tx Linux_gcc_64 io.so io_tx.ami\n'
                                  'Executable_Rx Linux_gcc_64 io.so io_rx.ami',
                           extra='[External Model]\nLanguage SPICE\n[End External Model]\n'))
    lines = ibis.models['drv'].algorithmic
    assert [(e.direction, e.ami_file) for e in lines] == [('tx', 'io_tx.ami'), ('rx', 'io_rx.ami')]
    reported = {k for k, _, _ in ibis.unsupported}
    assert '[External Model]' in reported and not [k for k in reported if 'Algorithmic' in k]


def test_models_without_algorithmic_model_have_no_lines():
    text = _ibs('Output', 'Executable Linux_gcc_64 tx.so tx.ami')
    text = text.replace('[Algorithmic Model]\nExecutable Linux_gcc_64 tx.so tx.ami\n[End Algorithmic Model]\n', '')
    assert loads_ibis(text).models['drv'].algorithmic == ()


@pytest.mark.parametrize('model_type, body, extra, pattern', [
    ('I/O', 'Executable Linux_gcc_64 io.so io.ami', '', r'takes Executable_Tx/Executable_Rx'),
    ('Output', 'Executable_Tx Linux_gcc_64 tx.so tx.ami', '', r'takes Executable, not'),
    ('Output', 'Executable Linux_gcc_x86_64 tx.so tx.ami', '', r'Platform_Compiler_Bits'),
    ('Output', 'Executable Linux_gcc_16 tx.so tx.ami', '', r'Platform_Compiler_Bits'),
    ('Output', 'Executable Linux_gcc_64 /opt/tx.so tx.ami', '', r'relative path'),
    ('Output', 'Executable Linux_gcc_64 tx.so ../tx.ami', '', r'relative path'),
    ('Output', 'Executable Windows_VS_64 C:\\m\\tx.dll tx.ami', '', r'relative path'),
    ('Output', 'Executable Linux_gcc_64 tx.so tx.txt', '', r'\.ami extension'),
    ('Output', 'Executable Linux_gcc_64 tx.so tx.ami\nExecutable Linux_gcc_64 tx2.so tx.ami', '', r'repeated'),
    ('Output', 'Executable Linux_gcc_64 tx.so', '', r'needs Platform_Compiler_Bits'),
    ('I/O', 'Executable_Tx Linux_gcc_64 io.so io.ami\nExecutable_Rx Linux_gcc_64 io.so io.ami', '',
     r'different \.ami'),
    ('Terminator', 'Executable Linux_gcc_64 t.so t.ami', '', r'not allowed for Model_type'),
    ('Output', 'Executable Linux_gcc_64 tx.so tx.ami',
     '[Algorithmic Model]\nExecutable Linux_gcc_64 b.so b.ami\n[End Algorithmic Model]\n', r'at most one'),
])
def test_algorithmic_model_rule_breaks_are_rejected_or_reported(model_type, body, extra, pattern):  # A4
    text = _ibs(model_type, body, extra)
    with pytest.raises(ValueError, match=pattern):
        loads_ibis(text, algorithmic='strict')
    ibis = loads_ibis(text)
    assert len(ibis.problems) == 1 and re.match(rf'^\[Algorithmic Model\] \(line \d+: .*{pattern}', ibis.problems[0])
    reported = {k: (line, n) for k, line, n in ibis.unsupported}
    assert '[Algorithmic Model]' in reported and '[End Algorithmic Model]' in reported
    if 'at most one' not in pattern:
        assert ibis.models['drv'].algorithmic == ()
    else:  # the first, valid block is still read
        assert [e.executable for e in ibis.models['drv'].algorithmic] == ['tx.so']


def _structure_cases():
    good = _ibs('Output', 'Executable Linux_gcc_64 tx.so tx.ami')
    return {
        'missing end': (good.replace('[End Algorithmic Model]\n', ''), r'closed by \[End Algorithmic Model\]'),
        'end without start': (good.replace('[Algorithmic Model]\nExecutable Linux_gcc_64 tx.so tx.ami\n', ''),
                              r'without \[Algorithmic Model\]'),
        'under submodel': (good.replace('[Model] drv\nModel_type Output\nC_comp 1p 0.8p 1.2p\n',
                                        '[Model] drv\nModel_type Output\nC_comp 1p 0.8p 1.2p\n'
                                        '[Submodel] sub\nSubmodel_type Dynamic_clamp\n'), r'Submodel'),
        'end with content': (good.replace('[End Algorithmic Model]\n', '[End Algorithmic Model]\nExecutable x\n'),
                             r'takes no content'),
    }


@pytest.mark.parametrize('case', ['missing end', 'end without start', 'under submodel', 'end with content'])
def test_algorithmic_model_structure_is_rejected_or_reported(case):  # A4
    text, pattern = _structure_cases()[case]
    with pytest.raises(ValueError, match=pattern):
        loads_ibis(text, algorithmic='strict')
    ibis = loads_ibis(text)
    assert len(ibis.problems) == 1 and re.search(pattern, ibis.problems[0])
    assert re.match(r'^\[Algorithmic Model\] \(line \d+: ', ibis.problems[0])
    assert ibis.models['drv'].algorithmic == ()
    assert {k for k, _, _ in ibis.unsupported} & {'[Algorithmic Model]', '[End Algorithmic Model]'}


def test_valid_block_is_read_the_same_in_both_modes():
    text = _ibs('Output', 'Executable Linux_gcc_64 tx.so tx.ami')
    assert loads_ibis(text).models == loads_ibis(text, algorithmic='strict').models
    assert loads_ibis(text).problems == ()
    with pytest.raises(ValueError, match=r'report.*strict'):
        loads_ibis(text, algorithmic='lenient')


# --- A7: no execution ---------------------------------------------------------

FORBIDDEN_MODULES = {'ctypes', 'subprocess', 'multiprocessing', 'importlib.machinery', 'cffi'}
FORBIDDEN_OS = re.compile(r'^(system|exec\w*|spawn\w*|popen|startfile|fork\w*)$')


@pytest.mark.parametrize('module', ['ibis_ami.py', 'ibis.py'])
def test_readers_never_import_execution_machinery(module):  # A7
    source = Path(ibis_ami.__file__).with_name(module).read_text(encoding='utf-8')
    tree = ast.parse(source)
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported |= {node.module} | {f'{node.module}.{alias.name}' for alias in node.names}
        elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == 'os':
            assert not FORBIDDEN_OS.match(node.attr), node.attr
    roots = {name for name in imported} | {name.split('.')[0] for name in imported}
    assert not (roots & FORBIDDEN_MODULES), roots & FORBIDDEN_MODULES
    assert 'os' not in roots and '__import__' not in source and 'import_module' not in source


# --- A8: standard library only --------------------------------------------------

def test_ami_module_imports_without_numpy():  # A8
    code = ('import importlib.util, json, sys; '
            'spec = importlib.util.spec_from_file_location("ami_alone", sys.argv[1]); '
            'module = importlib.util.module_from_spec(spec); sys.modules[spec.name] = module; '
            'spec.loader.exec_module(module); '
            'print(json.dumps(sorted(m.split(".")[0] for m in sys.modules)))')
    out = subprocess.run([sys.executable, '-I', '-c', code, ibis_ami.__file__], capture_output=True, text=True,
                         check=True, env={k: v for k, v in os.environ.items() if k != 'PYTHONPATH'})
    loaded = set(json.loads(out.stdout))
    assert not loaded & {'numpy', 'scipy', 'sipi'}, loaded & {'numpy', 'scipy', 'sipi'}


def test_ami_module_is_not_exported_from_sipi():
    import sipi
    assert not {n for n in getattr(sipi, '__all__', ()) if 'ami' in n.lower()}
    assert isinstance(loads_ami(MINIMAL).parameters()[0], AmiParameter)
