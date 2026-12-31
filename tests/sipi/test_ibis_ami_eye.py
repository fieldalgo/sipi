"""IBIS-AMI on the command line: the eye of a sipi.eye/1 document with AMI_Init models.

Pre-registered criteria C1-C11 (sipi-lab notes/ibis-ami-cli-local-2026-12-31).
The only model run here is our own Apache-2.0 fixture,
tests/sipi/ami_fixture/sipi_ami_fixture.c, compiled into a temporary folder by
the first C compiler found. Without a compiler the tests that need the model
are skipped, and the criteria they cover are "not shown" for that system.
"""
import json
import subprocess
import sys
import warnings

import numpy as np
import pytest

from sipi import cli
from sipi.eye_document import EyeDocument
from sipi.eye_engine import (TimeGrid, gaussian_limit, impulse_response, resample_transfer,
                             terminated_transfer)
from sipi.eye_diagram import ctle_spectrum
from sipi.network import rlgc_network

from test_ibis_ami_run import HERE, SUFFIX, _compiler

FREQUENCY = (np.arange(1, 401)*50e6).tolist()
LINES = dict(R=[[8., 1., .5], [1., 8., 1.], [.5, 1., 8.]],
             L=[[300e-9, 60e-9, 20e-9], [60e-9, 310e-9, 60e-9], [20e-9, 60e-9, 320e-9]],
             G=[[1e-3, -1e-4, -2e-5], [-1e-4, 1e-3, -1e-4], [-2e-5, -1e-4, 1e-3]],
             C=[[110e-12, -20e-12, -5e-12], [-20e-12, 105e-12, -20e-12], [-5e-12, -20e-12, 100e-12]])
TERMINATIONS = {f'{end}:{n}': 50. for end in ('near', 'far') for n in 'abc'}
CTLE = dict(dc_gain_db=-4., fz_hz=2e9, fp1_hz=8e9, fp2_hz=20e9)
DFE = dict(taps=2, phase='main-cursor')
AGGRESSORS = [dict(name='b-lane', drive={'near:b': 1.}, pattern=dict(kind='bits', bits='0110100111'),
                   offset_ui=.5, swing_v=.6),
              dict(name='c-lane', drive={'near:c': 1.}, pattern=dict(kind='bits', bits='1100101'),
                   offset_ui=1.25, swing_v=.5)]
RISE = 30e-12


def network():
    return dict(kind='rlgc', frequency_hz=FREQUENCY, length_m=.1, reference_ohms=50., names=['a', 'b', 'c'],
                **LINES)


def document(*, ffe=None, ctle=None, dfe=None, aggressors=0, modulation='nrz'):
    signal = dict(bit_rate_bps=10e9, modulation=modulation, samples_per_ui=16,
                  pattern=dict(kind='prbs', order=7, bits=None), swing_v=.8)
    if modulation == 'pam4':
        signal['pam4'] = dict(inner_level=1/3)
    return EyeDocument(
        network(), signal=signal,
        link=dict(drive={'near:a': 1.}, observe={'far:a': 1.}, terminations_ohms=TERMINATIONS,
                  aggressors=AGGRESSORS[:aggressors]),
        tx=dict(model='builtin', rise=dict(kind='gaussian', t20_80_s=RISE), ffe=ffe),
        rx=dict(ctle=ctle, dfe=dfe),
        time_domain=dict(window_ui=64, pre_ui=4, post_cursors=40, dc='extrapolate', band_taper=.1,
                         causality='report', passivity='report'),
        analysis=dict(bit_eye=dict(voltage_bins=128, block_bits=4096),
                      statistical_eye=dict(target_ber=1e-12, noise_sigma_v=1e-3, rj_ui=.01, dj_ui=.03, sj_ui=0.,
                                           voltage_bins=256, isi_oversample=16)),
        budgets=dict(max_waveform_samples=2**20, max_seconds=60.))


AMI_TEXT = (HERE / 'sipi_ami_fixture.ami').read_text(encoding='utf-8')
VARIANTS = {  # .ami files written next to the library; each model of the .ibs below names one
    'base.ami': AMI_TEXT,
    'claims.ami': AMI_TEXT.replace('    (close_log', '    (allow_native_code (Usage In) (Type Boolean) (Value True))\n'
                                   '    (close_log'),
    'io_tx.ami': AMI_TEXT,
    'io_rx.ami': AMI_TEXT,
    'max_absent.ami': AMI_TEXT.replace('    (Max_Init_Aggressors (Usage Info) (Type Integer) (Value 4))\n', ''),
    'max1.ami': AMI_TEXT.replace('(Max_Init_Aggressors (Usage Info) (Type Integer) (Value 4))',
                                 '(Max_Init_Aggressors (Usage Info) (Type Integer) (Value 1))'),
    'max2.ami': AMI_TEXT.replace('(Max_Init_Aggressors (Usage Info) (Type Integer) (Value 4))',
                                 '(Max_Init_Aggressors (Usage Info) (Type Integer) (Value 2))'),
    'getwave.ami': AMI_TEXT.replace('(GetWave_Exists (Usage Info) (Type Boolean) (Value False))',
                                    '(GetWave_Exists (Usage Info) (Type Boolean) (Value True))'),
    'no_init.ami': AMI_TEXT.replace('(Init_Returns_Impulse (Usage Info) (Type Boolean) (Value True))',
                                    '(Init_Returns_Impulse (Usage Info) (Type Boolean) (Value False))')
                           .replace('(GetWave_Exists (Usage Info) (Type Boolean) (Value False))',
                                    '(GetWave_Exists (Usage Info) (Type Boolean) (Value True))'),
}
PLATFORMS = ('Linux_gcc_64', 'Darwin_clang_64', 'Windows_gcc_64')
LIBRARIES = ('lib.so', 'lib.dylib', 'lib.dll')


def _algorithmic(kind, ami):
    return '\n'.join(f'{kind} {p} {lib} {ami}' for p, lib in zip(PLATFORMS, LIBRARIES))


def _model(name, model_type, lines):
    return f'[Model] {name}\nModel_type {model_type}\nC_comp 1p 1p 1p\n[Algorithmic Model]\n{lines}\n[End Algorithmic Model]\n'


IBS = ('[IBIS Ver]   7.1\n[File Name]  fixture.ibs\n[File Rev]   1\n'
       '[Source]     Hand-written test file for SIPI (no vendor data).\n'
       '[Component]  sipi_fixture\n[Manufacturer] none\n[Pin] signal_name model_name\n'
       '1 txp tx\n2 rxp rx\n3 io io\n'
       + _model('tx', 'Output', _algorithmic('Executable', 'base.ami'))
       + _model('rx', 'Input', _algorithmic('Executable', 'base.ami'))
       + _model('io', 'I/O', _algorithmic('Executable_Tx', 'io_tx.ami') + '\n'
                + _algorithmic('Executable_Rx', 'io_rx.ami'))
       + ''.join(_model(name, model_type, _algorithmic('Executable', f'{name}.ami'))
                 for name, model_type in (('claims', 'Output'), ('max_absent', 'Input'), ('max1', 'Input'), ('max2', 'Input'),
                                          ('getwave', 'Output'), ('no_init', 'Output')))
       + _model('twice', 'Output', _algorithmic('Executable', 'base.ami') + '\n' + '\n'.join(
           f'Executable {p.split("_")[0]}_other_64 {lib} base.ami' for p, lib in zip(PLATFORMS, LIBRARIES)))
       + '[End]\n')


def build_kit(folder, criteria):
    """Compile the fixture into folder with fixture.ibs and its .ami files; return the .ibs path.

    Without a compiler it warns and skips, naming the criteria as not shown."""
    compiler = _compiler()
    if compiler is None:
        reason = f'no C compiler on PATH: {criteria} are NOT SHOWN on this system'
        warnings.warn(reason)  # listed in pytest's warnings summary, so a skip cannot pass for a pass
        pytest.skip(reason)
    library = folder / ('lib' + SUFFIX)
    command = [compiler, '-shared', '-O1', str(HERE / 'sipi_ami_fixture.c'), '-o', str(library)]
    if sys.platform != 'win32':
        command[2:2] = ['-fPIC']
        command.append('-lm')
    built = subprocess.run(command, capture_output=True, text=True)
    assert built.returncode == 0, built.stderr
    for name, text in VARIANTS.items():
        (folder / name).write_text(text, encoding='utf-8')
    (folder / 'fixture.ibs').write_text(IBS, encoding='utf-8')
    return folder / 'fixture.ibs'


@pytest.fixture(scope='module')
def kit(tmp_path_factory):
    """A folder with the compiled fixture, fixture.ibs and its .ami files."""
    return build_kit(tmp_path_factory.mktemp('ami_kit'), 'C3, C4, C6, C7, C8, C9, C10 and C11')


def side(kit, which, model, mode='fir', taps=(0., 1., 0.), offset=None):
    from sipi.ibis_ami_eye import ami_side
    settings = [f'Model_Specific.mode={mode}', f'Model_Specific.tap_m1={taps[0]}',
                f'Model_Specific.tap_0={taps[1]}', f'Model_Specific.tap_p1={taps[2]}']
    if offset is not None:
        settings.append(f'Model_Specific.adapt_offset_ui={offset}')
    return ami_side(kit, which, model, settings=settings)


def run(doc, **sides):
    from sipi.ibis_ami_eye import ami_eye
    return ami_eye(doc, allow_native_code=True, timeout=60., **sides)


def close(a, b, rel=1e-9):
    return abs(a - b) <= rel*max(abs(a), abs(b), 1e-300)


def same_eye(result, native, rel=1e-9):
    eye, ref = result['eye'], native.to_dict()
    for key in ('statistical_eye', 'bit_eye'):
        got, want = eye[key], ref[key]
        if 'eyes' in want:
            pairs = [(g, w) for g, w in zip(got['eyes'], want['eyes'])]
        else:
            pairs = [(got, want)]
        for g, w in pairs:
            assert close(g['height_v'], w['height_v'], rel), (key, g['height_v'], w['height_v'])
            assert close(g['width_ui'], w['width_ui'], rel), (key, g['width_ui'], w['width_ui'])
    got = np.array(eye['pulse']['cursors']['response_v_per_v'])
    want = np.array(ref['pulse']['cursors']['response_v_per_v'])
    assert np.max(np.abs(got - want)) <= rel*np.max(np.abs(want))


# --- independent closed forms -------------------------------------------------

def step1(drive='near:a'):
    """The channel x rise impulse of one lane, from the engine functions."""
    net = rlgc_network(np.array(FREQUENCY), length=.1, z_ref=50., names=['a', 'b', 'c'], **LINES)
    grid = TimeGrid(1e-10, 16, 64, 4)
    h = terminated_transfer(net, drive={drive: 1.}, observe={'far:a': 1.}, terminations=TERMINATIONS)
    r = resample_transfer(net.frequency, h.transfer, grid, dc='extrapolate', band_taper=.1)
    return grid, r.transfer*gaussian_limit(grid.frequency, RISE).spectrum


def values(grid, spectrum):
    return np.asarray(impulse_response(grid, spectrum).values)


def adapt_k(c, s=16):  # s: the zero-forced cursor's distance from the peak, in samples
    p = int(np.argmax(np.abs(c)))
    return -c[(p + s) % len(c)]/c[p]


def k_of(result, which):
    text = result['ami'][which]['parameters_out']
    return float(text.split('adapt_k ')[1].rstrip(')'))


# --- C3, C4: identity and the closed form through the eye ---------------------

@pytest.mark.parametrize('aggressors, modulation', [(0, 'nrz'), (2, 'nrz'), (0, 'pam4')],
                         ids=['nrz', 'nrz-2-aggressors', 'pam4'])
def test_identity_as_tx_and_as_rx(kit, aggressors, modulation):  # C3
    doc = document(ctle=CTLE, dfe=DFE, aggressors=aggressors, modulation=modulation)
    out = run(doc, tx=side(kit, 'tx', 'tx'))
    same_eye(out, doc.analyze())
    assert out['ami']['chain'] == ['channel', 'tx.rise', 'tx AMI_Init', 'rx.ctle', 'rx.dfe']  # C8
    doc = document(ffe=dict(taps=[1., -.12], main=0), aggressors=aggressors, modulation=modulation)
    out = run(doc, rx=side(kit, 'rx', 'rx'))
    same_eye(out, doc.analyze())
    assert out['ami']['chain'] == ['channel', 'tx.rise', 'tx.ffe', 'rx AMI_Init']  # C8


@pytest.mark.parametrize('aggressors', [0, 2], ids=['nrz', 'nrz-2-aggressors'])
def test_fixed_fir_equals_the_builtin_ffe(kit, aggressors):  # C4
    taps = (-.1, .8, -.1)
    out = run(document(ctle=CTLE, aggressors=aggressors), tx=side(kit, 'tx', 'tx', taps=taps))
    same_eye(out, document(ffe=dict(taps=list(taps), main=1), ctle=CTLE, aggressors=aggressors).analyze())


# --- C7: each Init gets its role's input --------------------------------------

def test_tx_model_sees_the_channel_without_receiver_equalization(kit):  # C7 (a)
    out = run(document(ctle=CTLE, dfe=DFE), tx=side(kit, 'tx', 'tx', mode='adapt'))
    grid, spectrum = step1()
    k = adapt_k(values(grid, spectrum))
    assert close(k_of(out, 'tx'), k)
    wrong = adapt_k(values(grid, spectrum*ctle_spectrum(grid.frequency, dc_gain_db=-4., fz=2e9, fp1=8e9,
                                                        fp2=20e9)))
    assert abs(wrong - k) > 1e-3*abs(k)  # the check can fail: CTLE in the Tx input changes k
    same_eye(out, document(ffe=dict(taps=[1., k], main=0), ctle=CTLE, dfe=DFE).analyze())


def test_rx_model_sees_the_transmitter_equalization(kit):  # C7 (b)
    ffe = [1., -.15]
    out = run(document(ffe=dict(taps=ffe, main=0)), rx=side(kit, 'rx', 'rx', mode='adapt'))
    grid, spectrum = step1()
    c = values(grid, spectrum)
    k = adapt_k(c + ffe[1]*np.roll(c, 16))
    assert close(k_of(out, 'rx'), k)
    assert abs(adapt_k(c) - k) > 1e-3*abs(k)  # without the FFE, k differs
    same_eye(out, document(ffe=dict(taps=[1., k + ffe[1], k*ffe[1]], main=0)).analyze())


def test_rx_model_sees_the_tx_model_output(kit):  # C7 (c): Tx k, eye and chain; its Rx k check is C7 (c')
    # Both models zero-force the cursor 1 UI after the peak, so the Rx k is exactly 0 in closed form, and
    # the registered relative comparison of it cannot be judged (C7 (c) not met; addendum C7 (c')).
    out = run(document(), tx=side(kit, 'tx', 'tx', mode='adapt'), rx=side(kit, 'rx', 'rx', mode='adapt'))
    grid, spectrum = step1()
    c = values(grid, spectrum)
    k1 = adapt_k(c)
    k2 = adapt_k(c + k1*np.roll(c, 16))
    assert close(k_of(out, 'tx'), k1)
    same_eye(out, document(ffe=dict(taps=[1., k1 + k2, k1*k2], main=0)).analyze())
    assert out['ami']['chain'] == ['channel', 'tx.rise', 'tx AMI_Init', 'rx AMI_Init']  # C8


def test_rx_model_sees_the_tx_model_output_at_another_cursor(kit):  # C7 (c'), addendum 2026-12-31
    out = run(document(), tx=side(kit, 'tx', 'tx', mode='adapt'), rx=side(kit, 'rx', 'rx', mode='adapt', offset=2))
    grid, spectrum = step1()
    c = values(grid, spectrum)
    k1 = adapt_k(c)                                 # Tx: 1 UI after the peak
    k2 = adapt_k(c + k1*np.roll(c, 16), s=32)       # Rx: 2 UI after the peak of the Tx output
    assert abs(k1) > 1e-3 and abs(k2) > 1e-3        # registered values 0.0121481 and 0.0055320
    assert close(k_of(out, 'tx'), k1) and close(k_of(out, 'rx'), k2)
    assert abs(adapt_k(c, s=32) - k2) > 1e-3*abs(k2)  # the Step 1 impulse would give a different k
    same_eye(out, document(ffe=dict(taps=[1., k1, k2, k1*k2], main=0)).analyze())
    assert out['ami']['chain'] == ['channel', 'tx.rise', 'tx AMI_Init', 'rx AMI_Init']


# --- C8: no silent double equalization ----------------------------------------

@pytest.mark.parametrize('which, changes, field', [
    ('tx', dict(ffe=dict(taps=[1., -.1], main=0)), 'tx.ffe'),
    ('rx', dict(ctle=CTLE), 'rx.ctle'),
    ('rx', dict(dfe=DFE), 'rx.dfe')])
def test_document_equalizers_of_a_model_side_are_refused(kit, monkeypatch, which, changes, field):
    from sipi.ibis_ami_eye import ami_eye
    chosen = side(kit, which, which)
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **k: pytest.fail('a process was started'))
    with pytest.raises(ValueError, match=field.replace('.', r'\.')):
        ami_eye(document(**changes), allow_native_code=True, **{which: chosen})


# --- C9: direction ------------------------------------------------------------

def test_direction_follows_the_file(kit):
    from sipi.ibis_ami_eye import ami_side
    assert ami_side(kit, 'tx', 'tx').executable.kind == 'Executable'
    assert ami_side(kit, 'rx', 'rx').side == 'rx'
    with pytest.raises(ValueError, match='Model_type Output.*no Rx executable'):
        ami_side(kit, 'rx', 'tx')
    with pytest.raises(ValueError, match='Model_type Input.*no Tx executable'):
        ami_side(kit, 'tx', 'rx')
    io_tx, io_rx = ami_side(kit, 'tx', 'io'), ami_side(kit, 'rx', 'io')
    assert (io_tx.executable.kind, io_rx.executable.kind) == ('Executable_Tx', 'Executable_Rx')
    assert io_tx.executable.ami_file == 'io_tx.ami' and io_rx.executable.ami_file == 'io_rx.ami'
    out = run(document(ctle=CTLE), tx=io_tx)
    assert out['ami']['tx']['direction'] == 'tx' and out['ami']['tx']['model_type'] == 'I/O'


def test_io_model_with_a_plain_executable_is_refused(kit, tmp_path):
    from sipi.ibis_ami_eye import ami_side
    folder = kit.parent
    bad = folder / 'bad_io.ibs'
    bad.write_text(IBS.replace('Executable_Tx', 'Executable', 3).replace(
        _algorithmic('Executable_Rx', 'io_rx.ami') + '\n', ''), encoding='utf-8')
    with pytest.raises(ValueError, match='Model_type I/O takes Executable_Tx/Executable_Rx'):
        ami_side(bad, 'tx', 'io')


# --- C10: crosstalk columns ---------------------------------------------------

@pytest.mark.parametrize('which', ['tx', 'rx'])
def test_crosstalk_columns_get_the_through_lane_filter(kit, monkeypatch, which):
    from sipi import eye_document
    seen = []
    original = eye_document._build_aggressors

    def spy(network, grid, data, pulses=None):
        seen.append(pulses)
        return original(network, grid, data, pulses=pulses)
    monkeypatch.setattr(eye_document, '_build_aggressors', spy)
    ffe = [1., -.15] if which == 'rx' else None
    doc = document(ffe=None if ffe is None else dict(taps=ffe, main=0), aggressors=2)
    out = run(doc, **{which: side(kit, which, which, mode='adapt')})
    k = k_of(out, which)
    grid, spectrum = step1()
    c = values(grid, spectrum)
    assert close(k, adapt_k(c if ffe is None else c + ffe[1]*np.roll(c, 16)))
    combined = [1., k] if ffe is None else [1., k + ffe[1], k*ffe[1]]
    reference = document(ffe=dict(taps=combined, main=0), aggressors=2)
    net = rlgc_network(np.array(FREQUENCY), length=.1, z_ref=50., names=['a', 'b', 'c'], **LINES)
    got = seen[0]
    for i, item in enumerate(AGGRESSORS):  # every lane: its own input plus k times it one UI later
        want = np.asarray(eye_document._aggressor_pulse(net, reference.to_dict(), item['drive'], grid).values)
        assert np.max(np.abs(np.asarray(got[i].values) - want)) <= 1e-9*np.max(np.abs(want))
    same_eye(out, reference.analyze())
    assert out['ami']['aggressor_tx'] == ('victim-copy' if which == 'tx' else None)


@pytest.mark.parametrize('model, runs', [('max_absent', False), ('max1', False), ('max2', True)])
def test_max_init_aggressors_is_honoured(kit, monkeypatch, model, runs):
    from sipi.ibis_ami_eye import ami_eye
    chosen = side(kit, 'rx', model)
    doc = document(aggressors=2)
    if runs:
        assert run(doc, rx=chosen)['ami']['rx']['model'] == model
        return
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **k: pytest.fail('a process was started'))
    limit = 0 if model == 'max_absent' else 1
    with pytest.raises(ValueError, match=f'takes {limit} aggressor columns .*the document has 2'):
        ami_eye(doc, rx=chosen, allow_native_code=True)


# --- C11: declared capabilities -----------------------------------------------

def test_declared_capabilities(kit, monkeypatch):
    from sipi.ibis_ami_eye import ami_side
    with pytest.raises(ValueError, match='Init_Returns_Impulse False: it needs time-domain simulation'):
        ami_side(kit, 'tx', 'no_init')
    out = run(document(ctle=CTLE), tx=side(kit, 'tx', 'getwave'))
    assert out['ami']['tx']['getwave_not_used'] is True
    assert any('AMI_GetWave was not used' in note for note in out['ami']['notes'])
    assert run(document(ctle=CTLE), tx=side(kit, 'tx', 'tx'))['ami']['tx']['getwave_not_used'] is False


# --- C1, C2, C5, C6: the command line ------------------------------------------

def _forbid_processes(monkeypatch):
    import multiprocessing
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **k: pytest.fail('a process was started'))
    monkeypatch.setattr(multiprocessing.Process, 'start', lambda self: pytest.fail('a process was started'))


def _saved(tmp_path, doc, name='eye.json'):
    path = tmp_path / name
    path.write_text(doc if isinstance(doc, str) else doc.dumps(), encoding='utf-8')
    return str(path)


@pytest.mark.parametrize('environment', [{}, {'SIPI_ALLOW_NATIVE_CODE': '1', 'ALLOW_NATIVE_CODE': '1'}],
                         ids=['plain', 'environment-set'])
def test_command_line_needs_the_flag_every_time(tmp_path, monkeypatch, capsys, environment):  # C1
    for key, value in environment.items():
        monkeypatch.setenv(key, value)
    _forbid_processes(monkeypatch)
    out = tmp_path / 'out.json'
    code = cli.main(['ami-eye', _saved(tmp_path, document(ctle=CTLE)), '--tx-ibs', str(tmp_path / 'x.ibs'),
                     '--tx-model', 'tx', '--output', str(out)])
    assert code == 2 and not out.exists()
    assert '--allow-native-code' in capsys.readouterr().err


@pytest.mark.parametrize('where', ['top', 'tx', 'rx'])
@pytest.mark.parametrize('key', ['allow_native_code', 'ami', 'ibis_ami'])
@pytest.mark.parametrize('flag', [False, True])
def test_a_document_cannot_enable_a_run(tmp_path, monkeypatch, capsys, where, key, flag):  # C2
    _forbid_processes(monkeypatch)
    data = document(ctle=CTLE).to_dict()
    (data if where == 'top' else data[where])[key] = True
    with pytest.raises(ValueError):
        EyeDocument.from_dict(data)
    code = cli.main(['ami-eye', _saved(tmp_path, json.dumps(data)), '--tx-ibs', str(tmp_path / 'x.ibs'),
                     '--tx-model', 'tx'] + (['--allow-native-code'] if flag else []))
    assert code == 2


def test_an_ami_parameter_cannot_enable_a_run(kit, tmp_path, monkeypatch, capsys):  # C2
    from sipi.ibis_ami_eye import ami_side
    assert 'allow_native_code True' in ami_side(kit, 'tx', 'claims').parameters_in
    _forbid_processes(monkeypatch)
    code = cli.main(['ami-eye', _saved(tmp_path, document(ctle=CTLE)), '--tx-ibs', str(kit), '--tx-model', 'claims'])
    assert code == 2 and '--allow-native-code' in capsys.readouterr().err


def _refusals():
    search = document(ctle=CTLE).to_dict()
    search['analysis']['equalization_search'] = dict(ctle_dc_gain_db=[-6., -3.], ffe=None,
                                                     objective='peak-distortion')
    jitter = document(ctle=CTLE).to_dict()
    jitter['time_domain'] = dict(jitter['time_domain'], window_ui=127, post_cursors=120)
    jitter['tx']['edge_jitter'] = dict(rj_ui=0., dj_ui=0., sj_ui=0., sj_frequency_hz=0., seed=0)
    free = document(ctle=CTLE, aggressors=1).to_dict()
    free['link']['aggressors'][0]['bit_rate_bps'] = 7.7e9
    return [(json.dumps(search), [], 'analysis.equalization_search'),
            (json.dumps(jitter), [], 'tx.edge_jitter'),
            (json.dumps(free), [], r'link.aggressors\[0\] is free-running'),
            (None, ['--tx-param', 'Model_Specific.nothing=1'], "'Model_Specific.nothing' names no parameter"),
            (None, ['--tx-param', 'Model_Specific.tap_0=2'], 'tap_0'),
            (None, ['--tx-model', 'twice'], 'several Tx executables')]


@pytest.mark.parametrize('case', range(6), ids=['search', 'edge-jitter', 'free-running', 'unknown-param',
                                               'out-of-range', 'ambiguous-executable'])
def test_command_line_refusals_name_the_reason(kit, tmp_path, monkeypatch, capsys, case):  # C5
    text, extra, reason = _refusals()[case]
    _forbid_processes(monkeypatch)
    args = ['ami-eye', _saved(tmp_path, text or document(ctle=CTLE)), '--allow-native-code',
            '--tx-ibs', str(kit), '--tx-model', 'tx'] + extra
    assert cli.main(args) == 2
    assert __import__('re').search(reason, capsys.readouterr().err)


@pytest.mark.parametrize('how', ['nuitka', 'frozen', 'emscripten'])
def test_compiled_programs_and_the_browser_refuse(tmp_path, monkeypatch, capsys, how):  # C5
    from sipi import ibis_ami_eye, ibis_ami_run
    _forbid_processes(monkeypatch)
    if how == 'nuitka':
        monkeypatch.setitem(ibis_ami_run.__dict__, '__compiled__', object())
    elif how == 'frozen':
        monkeypatch.setattr(sys, 'frozen', True, raising=False)
    else:
        monkeypatch.setattr(sys, 'platform', 'emscripten')
    with pytest.raises(ibis_ami_run.AmiNativeCodeUnavailable, match='regular Python installation'):
        ibis_ami_eye.ami_side(tmp_path / 'x.ibs', 'tx', 'tx')
    with pytest.raises(ibis_ami_run.AmiNativeCodeUnavailable, match='regular Python installation'):
        ibis_ami_eye.ami_eye(document(ctle=CTLE), allow_native_code=True)
    if how != 'emscripten':
        code = cli.main(['ami-eye', _saved(tmp_path, document(ctle=CTLE)), '--allow-native-code',
                         '--tx-ibs', str(tmp_path / 'x.ibs'), '--tx-model', 'tx'])
        assert code == 2 and 'regular Python installation' in capsys.readouterr().err


def test_command_line_result_and_messages(kit, tmp_path, capsys):  # C6
    import hashlib
    out = tmp_path / 'result.json'
    code = cli.main(['ami-eye', _saved(tmp_path, document(aggressors=2)), '--allow-native-code',
                     '--tx-ibs', str(kit), '--tx-model', 'tx', '--tx-param', 'Model_Specific.mode=adapt',
                     '--rx-ibs', str(kit), '--rx-model', 'max2', '--output', str(out)])
    err = capsys.readouterr().err
    assert code == 0, err
    result = json.loads(out.read_text(encoding='utf-8'))
    assert result['schema'] == 'sipi.ibis-ami-eye/1'
    assert set(result) == {'schema', 'eye', 'ami'}
    ami = result['ami']
    assert ami['chain'] == ['channel', 'tx.rise', 'tx AMI_Init', 'rx AMI_Init']
    assert ami['aggressor_tx'] == 'victim-copy'
    library = kit.parent / ('lib' + SUFFIX)
    for which, model in (('tx', 'tx'), ('rx', 'max2')):
        record = ami[which]
        assert record['model'] == model and record['direction'] == which
        assert record['ibs_sha256'] == hashlib.sha256(kit.read_bytes()).hexdigest()
        assert record['library_sha256'] == hashlib.sha256(library.read_bytes()).hexdigest()
        assert record['executable'] == 'lib' + SUFFIX and record['close_returned'] == 1
        assert '(input_area ' in record['parameters_out']
    assert ami['statement'] in err and 'not a sandbox' in ami['statement']
    assert 'copies of the victim transmitter' in err  # shown, not only in the JSON
    assert 'chain: channel -> tx.rise -> tx AMI_Init -> rx AMI_Init' in err
    assert str(library.resolve()) in err and ami['tx']['library_sha256'] in err
    assert result['eye']['statistical_eye']['height_v'] > 0
    for command in ('validate', 'run'):  # the result is never an input
        assert cli.main([command, str(out)]) == 2
    assert cli.main(['ami-eye', str(out), '--allow-native-code', '--tx-ibs', str(kit), '--tx-model', 'tx']) == 2


# --- aggressor transmitter jitter with an AMI model ---------------------------

def test_timing_jitter_of_a_synchronous_aggressor_with_an_ami_model(kit):
    # timing_jitter moves a synchronous aggressor's timing; the statistical eye mixes that lane's
    # distribution over offset shifts of its final (here AMI-equalized) pulse. AMI_Init returns
    # a linear equalization, so this is defined: the Tx fixed FIR with a jittered aggressor gives
    # the eye of the built-in FFE with the same taps and the same kernel, and jitter changes it.
    # Aggressor edge_jitter needs tx.edge_jitter, which AMI runs refuse, so it never reaches AMI.
    taps = (-.1, .8, -.1)
    lanes = [dict(AGGRESSORS[0], timing_jitter=dict(rj_ui=.02, dj_ui=.04, sj_ui=0.)), AGGRESSORS[1]]

    def jittered(ffe=None):
        data = document(ffe=ffe, ctle=CTLE, aggressors=2).to_dict()
        data['link']['aggressors'] = lanes
        return EyeDocument.from_dict(data)
    out = run(jittered(), tx=side(kit, 'tx', 'tx', taps=taps))
    same_eye(out, jittered(dict(taps=list(taps), main=1)).analyze())
    plain = run(document(ctle=CTLE, aggressors=2), tx=side(kit, 'tx', 'tx', taps=taps))
    assert out['eye']['statistical_eye']['ber'] != plain['eye']['statistical_eye']['ber']
    assert out['eye']['bit_eye'] == plain['eye']['bit_eye']
    assert "aggressor 'b-lane': timing_jitter is used by the statistical eye only" in out['eye']['diagnostics']['notes']
