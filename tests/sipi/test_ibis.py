# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Experimental IBIS reader on synthetic files written here: values, extraction, drafts."""
import math

import numpy as np
import pytest

from sipi import NetworkAssemblyDocument
from sipi.ibis import edge_times, eye_tx_draft, loads_ibis, output_resistance, package_draft

TAU = 0.25e-9           # exponential edge time constant
R_PD = 20.0             # pulldown small-signal resistance
K = 1e-3                # pulldown curvature, I = V/R + K V^2


def vi_rows(r, k):
    return '\n'.join(f'{v:8.3f} {v/r + k*v*v:.12e} {v/(1.2*r):.12e} {v/(.8*r):.12e}'
                     for v in np.linspace(-1., 1., 21))


def exp_rows():
    rows = []
    for t in np.linspace(0, 4e-9, 801):
        v = 3.3*(1 - math.exp(-t/TAU))
        rows.append(f'{t:.6e} {v:.12e} {v:.12e} NA')
    return '\n'.join(rows)


def synthetic(comment='|', extra=''):
    c = comment
    return f"""[IBIS Ver]   7.1
{'[Comment Char] ' + comment + '_char' if comment != '|' else ''}
{c} synthetic file written for the tests
[File Name]  synth.ibs
[File Rev]   1.0
[Date]       2026-11-29
[Source]     generated
[Copyright]  none, synthetic
[Component]  SYNTH
[Manufacturer] Nobody
[Package]
{c} variable  typ     min     max
R_pkg        0.25    0.2     0.3
L_pkg        2.0nH   1.5nH   NA
C_pkg        0.5pF   0.4pF   0.6pF
[Pin]  signal_name  model_name  R_pin  L_pin  C_pin
1      DQ0          drv         0.3    2.5nH  0.6pF
2      VSS          GND         NA     NA     NA
[Diff Pin]  inv_pin  vdiff  tdelay_typ tdelay_min tdelay_max
1  3  0.1  0  NA  NA
[Model]  drv
Model_type   I/O
Polarity     Non-Inverting
Vinl = 0.8V
Vinh = 2.0V
C_comp       1.5pF  1.2pF  1.8pF
Cref = 0
Vmeas = 1.65V
Rref_diff = 100
[Voltage Range]  3.3V  3.0V  3.6V
[Pulldown]
{c} voltage  I(typ)  I(min)  I(max)
{vi_rows(R_PD, K)}
[Pullup]
{vi_rows(25.0, 0.)}
[GND Clamp]
-1.0  -50mA  -40mA  -60mA
 0.0   0     0      0
[POWER Clamp]
-1.0   50mA   40mA   60mA
 0.0   0      0      0
[Ramp]
dV/dt_r   1.98/0.6n   1.8/0.8n   2.1/0.5n
dV/dt_f   1.98/0.7n   NA         2.1/0.6n
R_load = 50
[Rising Waveform]
R_fixture = 50
V_fixture = 0.0
V_fixture_min = 0.0
V_fixture_max = 0.0
{exp_rows()}
[Falling Waveform]
R_fixture = 50
V_fixture = 3.3
0.0     3.3   3.3   3.3
1.0n    0.0   0.0   0.0
[Algorithmic Model]
Executable  Linux_gcc_x86_64  synth.so  synth.ami
[End Algorithmic Model]
{extra}[End]
"""


def test_values_scales_na_and_unsupported_keywords_are_reported():
    ibis = loads_ibis(synthetic())
    assert ibis.version == '7.1' and ibis.header['file name'] == 'synth.ibs'
    part = ibis.components['SYNTH']
    assert part.manufacturer == 'Nobody'
    assert part.package['R_pkg'] == (.25, .2, .3)
    assert part.package['L_pkg'] == (2e-9, 1.5e-9, None)
    assert part.package['C_pkg'][0] == pytest.approx(.5e-12, rel=1e-15)
    assert part.pins[0].l_pin == 2.5e-9 and part.pins[1].r_pin is None
    model = ibis.models['drv']
    assert model.model_type == 'I/O' and model.parameters['polarity'] == 'Non-Inverting'
    assert model.parameters['vinl'][0] == .8 and model.parameters['c_comp'][2] == pytest.approx(1.8e-12)
    assert model.ranges['voltage range'] == (3.3, 3.0, 3.6)
    assert model.vi['GND Clamp'][0].tolist() == [-1., -.05, -.04, -.06]
    assert model.ramp['rise'][0] == (1.98, .6e-9) and model.ramp['fall'][1] is None
    assert model.waveforms[0]['fixture']['R_fixture'] == 50 and np.isnan(model.waveforms[0]['table'][0, 3])
    reported = {name: (line, count) for name, line, count in ibis.unsupported}
    assert set(reported) == {'[Diff Pin]', '[Model] parameter Rref_diff', '[Algorithmic Model]',
                             '[End Algorithmic Model]'}
    assert reported['[Algorithmic Model]'][1] == 1


def test_comment_char_and_keyword_spelling_variants():
    hashed = synthetic(comment='#').replace('[GND Clamp]', '[gnd_clamp]').replace('[Pulldown]', '[PULLDOWN]')
    ibis = loads_ibis(hashed)
    assert ibis.comment_char == '#' and 'GND Clamp' in ibis.models['drv'].vi
    assert ibis.models['drv'].vi['Pulldown'].shape == (21, 4)
    # After the change, '|' is ordinary text: a '|' comment line now breaks a table row.
    with pytest.raises(ValueError, match='not an IBIS number'):
        loads_ibis(hashed.replace('[POWER Clamp]\n', '[POWER Clamp]\n| old style comment\n'))


def test_edge_times_from_ramp_and_waveforms_reported_separately():
    model = loads_ibis(synthetic()).models['drv']
    times = edge_times(model, 'typ')
    assert times['ramp'] == dict(rise=.6e-9, fall=.7e-9, r_load=50)
    rising, falling = times['waveforms']
    # Exponential edge: t20_80 = tau*ln(4); 5 ps sampling, linear interpolation.
    assert rising['t20_80_s'] == pytest.approx(TAU*math.log(4), rel=1e-4)
    assert falling['t20_80_s'] == pytest.approx(.6e-9, rel=1e-12)   # linear 1 ns fall
    differences = {d['kind']: d['waveform_minus_ramp_s'] for d in times['difference']}
    assert differences['rising'] == pytest.approx(TAU*math.log(4) - .6e-9, rel=1e-3)
    assert differences['falling'] == pytest.approx(-.1e-9, rel=1e-9)
    slow = edge_times(model, 'min')
    assert slow['ramp']['fall'] is None and slow['ramp']['rise'] == .8e-9
    assert len(edge_times(model, 'max')['waveforms']) == 1   # NA column of the rising table is skipped


def test_output_resistance_from_the_operating_point_slope():
    model = loads_ibis(synthetic()).models['drv']
    # Central difference of I = V/R + K V^2 at V = 0 is exact: dI/dV = 1/R.
    assert output_resistance(model, 'Pulldown') == pytest.approx(R_PD, rel=1e-10)
    assert output_resistance(model, 'Pulldown', corner='min') == pytest.approx(1.2*R_PD, rel=1e-10)
    assert output_resistance(model, 'Pullup') == pytest.approx(25., rel=1e-10)
    assert output_resistance(model, 'Pulldown', at_v=.05) == pytest.approx(
        .1/((.1/R_PD + K*.01) - 0), rel=1e-9)   # secant between 0 and 0.1 V
    with pytest.raises(ValueError, match='outside the table'):
        output_resistance(model, 'Pulldown', at_v=2.)
    with pytest.raises(ValueError, match='no \\[Driver\\] table'):
        output_resistance(model, 'Driver')


def test_drafts_are_validated_but_not_run():
    ibis = loads_ibis(synthetic())
    draft = eye_tx_draft(ibis.models['drv'])
    assert draft['status'] == 'draft-needs-review'
    assert draft['tx'] == dict(model='builtin', rise=dict(kind='gaussian', t20_80_s=.6e-9), ffe=None)
    assert eye_tx_draft(ibis.models['drv'], source='waveform')['tx']['rise']['t20_80_s'] == pytest.approx(
        TAU*math.log(4), rel=1e-4)
    package = package_draft(ibis, 'SYNTH', [0., 1e9, 5e9], pin='1')
    assert package['status'] == 'draft-needs-review' and any('pin 1' in r for r in package['review'])
    document = NetworkAssemblyDocument.from_dict(package['document'])
    assert document.port_names == ('die', 'pin')
    # The user may run it after review: at DC the capacitors are open and only R_pin remains.
    network = document.analyze().network
    s21 = network.s[0, 1, 0]
    assert s21 == pytest.approx(2*50/(2*50 + .3), rel=1e-12)
    corner = package_draft(ibis, 'SYNTH', [0., 1e9], corner='max')
    assert any('L is not given' in r for r in corner['review'])


@pytest.mark.parametrize('change,message', [
    (lambda t: t.replace('[IBIS Ver]   7.1\n', ''), r'\[IBIS Ver\] must be the first keyword'),
    (lambda t: t.replace('[End]\n', ''), r'\[End\] must be the last keyword'),
    (lambda t: t.replace('7.1', 'seven'), 'needs a version'),
    (lambda t: t.replace('C_pkg        0.5pF   0.4pF   0.6pF', 'C_pkg 0.5pF 0.4pF'), 'needs typ, min and max'),
    (lambda t: t.replace('R_pkg        0.25 ', 'R_pkg        abc '), 'not an IBIS number'),
    (lambda t: t.replace('dV/dt_r   1.98/0.6n', 'dV/dt_r   1.98'), 'dV/dt fractions'),
    (lambda t: t.replace('1      DQ0          drv         0.3    2.5nH  0.6pF', '1 DQ0 drv 0.3'), 'row needs 6 columns'),
    (lambda t: t.replace('0.0     3.3   3.3   3.3\n1.0n', '2.0n    3.3   3.3   3.3\n1.0n'), 'increasing time'),
    (lambda t: t.replace('[File Rev]   1.0', '[File Rev]   ' + 'x'*200), 'longer than 120'),
    (lambda t: t.replace('[File Name]  synth.ibs', '[File Name]  synth\N{MICRO SIGN}.ibs'), 'ASCII'),
    (lambda t: t.replace('[Model]  drv', '[Model]  drv\n[Model]  drv'), 'duplicate model'),
])
def test_malformed_files_are_refused(change, message):
    with pytest.raises(ValueError, match=message):
        loads_ibis(change(synthetic()))


def test_line_length_limit_can_be_lifted_and_old_versions_are_reported():
    long = synthetic().replace('[File Rev]   1.0', '[File Rev]   ' + 'x'*200)
    assert loads_ibis(long, max_line_length=None).header['file rev'] == 'x'*200
    old = loads_ibis(synthetic().replace('7.1', '4.2', 1))
    assert ('IBIS Ver 4.2', 1, 1) in old.unsupported


@pytest.mark.parametrize('change,message', [
    (lambda t: t.replace('R_pkg        0.25 ', 'R_pkg        1e999 '), 'is not finite'),
    (lambda t: t.replace('R_pkg        0.25 ', 'R_pkg        NA '), 'the typ column cannot be NA'),
    (lambda t: t.replace('[Package]', '[Package'), 'malformed keyword'),
    (lambda t: '[Comment Char] |\n' + t, r'\[Comment Char\] needs <char>_char'),
    (lambda t: 'preamble\n' + t, r'line 1: content before \[IBIS Ver\]'),
    (lambda t: t.replace('[Component]  SYNTH', '[Component]'), 'needs a component name'),
    (lambda t: t.replace('R_pkg        0.25', 'Z_pkg        0.25'), r'\[Package\] accepts R_pkg, L_pkg and C_pkg'),
    (lambda t: t.replace('[Pin]  signal_name  model_name', '[Pin]  model_name  signal_name'),
     'header must be signal_name model_name'),
    (lambda t: t.replace('[Model]  drv', '[Model]'), 'needs a model name'),
    (lambda t: t.replace('-1.0  -50mA  -40mA  -60mA', '-1.0  -50mA  -40mA'), 'V-I rows need voltage and typ, min, max'),
    (lambda t: t.replace('-1.0  -50mA  -40mA  -60mA', 'NA  -50mA  -40mA  -60mA'), 'voltage cannot be NA'),
    (lambda t: t.replace('-1.0  -50mA  -40mA  -60mA\n', ''), 'at least two rows with increasing voltage'),
    (lambda t: t.replace('[POWER Clamp]', '[GND Clamp]'), 'duplicate table'),
    (lambda t: t.replace('dV/dt_r   1.98/0.6n   1.8/0.8n   2.1/0.5n', 'dV/dt_r   1.98/0.6n   1.8/0.8n'),
     'dV/dt_r needs typ, min, max'),
    (lambda t: t.replace('1.8/0.8n', '1.8/0'), 'ramp needs a positive dt'),
    (lambda t: t.replace('dV/dt_r   1.98/0.6n', 'dV/dt_r   NA'), 'the typ ramp cannot be NA'),
    (lambda t: t.replace('R_load = 50', 'C_load = 5p'), r'\[Ramp\] accepts dV/dt_r, dV/dt_f and R_load'),
    (lambda t: t.replace('1.0n    0.0   0.0   0.0', '1.0n    0.0   0.0'), 'waveform rows need time and typ, min, max'),
])
def test_more_malformed_files_are_refused_with_the_line(change, message):
    with pytest.raises(ValueError, match=message):
        loads_ibis(change(synthetic()))


def test_non_text_input_is_a_type_error():
    with pytest.raises(TypeError, match='IBIS input must be text'):
        loads_ibis(synthetic().encode())


def test_edge_time_crossings_on_samples_and_flat_waveforms():
    # 0 -> 5 V through samples 1 V and 4 V: the 20 % (1 V) and 80 % (4 V)
    # levels are samples themselves, so t20_80 is their time difference exactly.
    hit = synthetic().replace('0.0     3.3   3.3   3.3\n1.0n    0.0   0.0   0.0',
                              '0.0  0.0 0.0 0.0\n1.0n  1.0 1.0 1.0\n2.0n  4.0 4.0 4.0\n3.0n  5.0 5.0 5.0')
    falling = [w for w in edge_times(loads_ibis(hit).models['drv'])['waveforms'] if w['kind'] == 'falling']
    assert falling[0]['t20_80_s'] == 1e-9
    flat = synthetic().replace('1.0n    0.0   0.0   0.0', '1.0n    3.3   3.3   3.3')
    with pytest.raises(ValueError, match='falling waveform has no swing in the typ column'):
        edge_times(loads_ibis(flat).models['drv'])
    with pytest.raises(ValueError, match='corner must be typ, min or max'):
        edge_times(loads_ibis(synthetic()).models['drv'], 'nominal')


def test_output_resistance_refuses_na_and_flat_tables():
    na = synthetic().replace('-1.0   50mA   40mA   60mA', '-1.0   50mA   NA   60mA')
    with pytest.raises(ValueError, match=r'\[POWER Clamp\] min column has NA values'):
        output_resistance(loads_ibis(na).models['drv'], 'POWER Clamp', corner='min')
    flat = synthetic().replace('-1.0   50mA   40mA   60mA', '-1.0   0   0   0')
    with pytest.raises(ValueError, match='V-I table is flat at the operating point'):
        output_resistance(loads_ibis(flat).models['drv'], 'POWER Clamp', at_v=-.5)


def test_draft_refusals():
    ibis = loads_ibis(synthetic())
    model = ibis.models['drv']
    with pytest.raises(ValueError, match='source must be ramp or waveform'):
        eye_tx_draft(model, source='table')
    with pytest.raises(ValueError, match="model 'drv' has no min fall edge from ramp"):
        eye_tx_draft(model, corner='min', edge='fall')
    with pytest.raises(ValueError, match="no component 'OTHER'"):
        package_draft(ibis, 'OTHER', [0., 1e9])
    with pytest.raises(ValueError, match="component 'SYNTH' has no pin '9'"):
        package_draft(ibis, 'SYNTH', [0., 1e9], pin='9')
    with pytest.raises(ValueError, match="no model 'GND'"):
        package_draft(ibis, 'SYNTH', [0., 1e9], pin='2')      # VSS points at a model not in the file
    only_r = synthetic().replace('L_pkg        2.0nH   1.5nH   NA\n', '').replace('C_pkg        0.5pF   0.4pF   0.6pF\n', '')
    with pytest.raises(ValueError, match='fewer than two package elements are given'):
        package_draft(loads_ibis(only_r), 'SYNTH', [0., 1e9])
