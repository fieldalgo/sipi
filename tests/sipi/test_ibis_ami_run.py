"""IBIS-AMI step B: AMI_Init and AMI_Close in a child process.

Pre-registered criteria B1-B9 (sipi-lab notes/ibis-ami-step-b-2026-12-31).
The only model run here is our own Apache-2.0 fixture,
tests/sipi/ami_fixture/sipi_ami_fixture.c, compiled into a temporary folder by
the first C compiler found. Without a compiler the tests that need the model
are skipped, and the criteria they cover are "not shown" for that system.
"""
import ast
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import time
import warnings

import numpy as np
import pytest

from sipi.eye_diagram import statistical_eye, tx_ffe
from sipi.eye_engine import TimeGrid, TimeResponse
from sipi.ibis import loads_ibis
from sipi.ibis_ami import AmiExecutable, ami_parameters_in, loads_ami

HERE = Path(__file__).with_name('ami_fixture')
SUFFIX = {'win32': '.dll', 'darwin': '.dylib'}.get(sys.platform, '.so')


def _compiler():
    names = ('gcc',) if sys.platform == 'win32' else ('cc', 'gcc', 'clang')
    for name in names:
        path = shutil.which(name)
        if path:
            return path
    return None


@pytest.fixture(scope='module')
def model(tmp_path_factory):
    """The compiled fixture: (folder, executable entry, AmiFile)."""
    compiler = _compiler()
    if compiler is None:
        reason = 'no C compiler on PATH: B1, B2, B3, B4, B5 and B9 are NOT SHOWN on this system'
        warnings.warn(reason)  # listed in pytest's warnings summary, so a skip cannot pass for a pass
        pytest.skip(reason)
    folder = tmp_path_factory.mktemp('ami_fixture')
    for name in ('sipi_ami_fixture.ibs', 'sipi_ami_fixture.ami'):
        shutil.copy(HERE / name, folder / name)
    library = folder / f'sipi_ami_fixture{SUFFIX}'
    command = [compiler, '-shared', '-O1', str(HERE / 'sipi_ami_fixture.c'), '-o', str(library)]
    if sys.platform != 'win32':
        command[2:2] = ['-fPIC']
        command.append('-lm')
    built = subprocess.run(command, capture_output=True, text=True)
    assert built.returncode == 0, built.stderr  # B1: the fixture compiles
    ibis = loads_ibis((folder / 'sipi_ami_fixture.ibs').read_text(encoding='utf-8'))
    entry = next(e for e in ibis.models['tx'].algorithmic if e.executable.endswith(SUFFIX))
    ami = loads_ami((folder / entry.ami_file).read_text(encoding='utf-8'))
    return folder, entry, ami


GRID = TimeGrid(unit_interval=100e-12, samples_per_ui=8, window_ui=64, pre_ui=4)


def _tail(start, scale, tau):
    n = np.arange(GRID.count)
    return np.where(n >= start, scale*np.exp(-(n - start)/tau), 0.)


def _impulse(values):
    return TimeResponse(GRID, GRID.time, np.asarray(values, dtype=float), 'impulse')


THROUGH = _tail(40, 0.05, 12.)
AGGRESSOR = _tail(100, 0.01, 5.)
TAPS = [(0., 1., 0.), (-0.1, 0.8, -0.1), (0., 0.7, -0.3)]


def _run(model, mode='fir', taps=(0., 1., 0.), *, log=None, timeout=30., aggressors=(AGGRESSOR,)):
    from sipi.ibis_ami_run import run_ami_init
    folder, entry, ami = model
    selections = {('Model_Specific', 'mode'): mode,
                  ('Model_Specific', 'tap_m1'): taps[0], ('Model_Specific', 'tap_0'): taps[1],
                  ('Model_Specific', 'tap_p1'): taps[2]}
    if log is not None:
        selections[('Model_Specific', 'close_log')] = str(log)
    text = ami_parameters_in(ami, selections)
    return run_ami_init(folder, entry, _impulse(THROUGH), text, aggressors=aggressors,
                        allow_native_code=True, timeout=timeout)


def _fir(values, taps):
    s = GRID.samples_per_ui
    return taps[0]*np.roll(values, -s) + taps[1]*values + taps[2]*np.roll(values, s)


def test_fixture_loads_and_runs(model):  # B1
    result = _run(model)
    assert result.close_returned == 1 and result.message == 'sipi fixture fir'
    assert result.parameters_out.startswith('(sipi_fixture (input_area ')


@pytest.mark.parametrize('taps', TAPS)
def test_fir_matches_the_closed_form_and_units(model, taps):  # B2
    result = _run(model, taps=taps)
    for got, given in ((result.impulse.values, THROUGH), (result.aggressors[0], AGGRESSOR)):
        expected = _fir(given, taps)
        assert np.max(np.abs(got - expected)) <= 1e-12*np.max(np.abs(expected))
    area = float(result.parameters_out.split('input_area ')[1].rstrip(')'))
    assert abs(area - THROUGH.sum()) <= 1e-12*abs(THROUGH.sum())
    assert result.impulse.kind == 'impulse' and result.impulse.grid == GRID


@pytest.mark.parametrize('taps', TAPS)
def test_eye_through_the_model_equals_the_builtin_ffe(model, taps):  # B3
    from sipi.ibis_ami_run import ami_pulse
    through_model = statistical_eye(ami_pulse(_run(model, taps=taps).impulse))
    builtin = statistical_eye(tx_ffe(ami_pulse(_impulse(THROUGH)), taps, 1))
    for name in ('height', 'width'):
        a, b = getattr(through_model, name), getattr(builtin, name)
        assert abs(a - b) <= 1e-9*max(abs(a), abs(b)), (name, a, b)


@pytest.mark.parametrize('mode, kind', [('crash', 'crashed'), ('fail', 'failed'), ('big_msg', 'output_too_large'),
                                        ('big_out', 'output_too_large'), ('exit_crash', 'crashed')])
def test_failures_are_contained(model, mode, kind):  # B4
    from sipi.ibis_ami_run import AmiRunError
    with pytest.raises(AmiRunError) as error:
        _run(model, mode)
    assert error.value.kind == kind
    if mode == 'fail':
        assert error.value.model_message == 'fixture failure requested'


def test_a_chatty_model_still_runs(model):  # output is drained, only a bounded tail is kept
    result = _run(model, 'chatter', taps=TAPS[1])
    assert np.allclose(result.impulse.values, _fir(THROUGH, TAPS[1]), rtol=0, atol=1e-15)


def test_output_tail_keeps_only_64_kib():
    from sipi.ibis_ami_run import _Tail
    process = subprocess.Popen([sys.executable, '-c', 'import sys; sys.stdout.write("x" * 3000000 + "END")'],
                               stdout=subprocess.PIPE)
    tail = _Tail(process.stdout)
    process.wait(timeout=60)
    text = tail.text()
    assert len(text) == 64*1024 and text.endswith('END')


def test_hang_times_out_and_leaves_no_process(model):  # B4
    from sipi.ibis_ami_run import AmiRunError
    seen = []
    real = subprocess.Popen

    def spy(*args, **kwargs):
        process = real(*args, **kwargs)
        seen.append(process)
        return process
    start = time.monotonic()
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(subprocess, 'Popen', spy)
        with pytest.raises(AmiRunError) as error:
            _run(model, 'hang', timeout=2.)
    assert error.value.kind == 'timeout'
    assert time.monotonic() - start <= 2. + 10.
    assert len(seen) == 1 and seen[0].poll() is not None


@pytest.mark.parametrize('mode, lines', [('fir', 1), ('fail', 1), ('crash', 0), ('hang', 0)])
def test_close_is_called_once_after_init_returns(model, tmp_path, mode, lines):  # B5
    from sipi.ibis_ami_run import AmiRunError
    log = tmp_path / 'close.log'
    try:
        _run(model, mode, log=log, timeout=2.)
    except AmiRunError:
        pass
    count = len(log.read_text().splitlines()) if log.exists() else 0
    assert count == lines


# --- B7: the web refuses; B8: opt-in and no run on reading ---------------------

def _forbid_processes(patch):
    calls = []
    patch.setattr(subprocess, 'Popen', lambda *a, **k: calls.append(a) or pytest.fail('a process was started'))
    return calls


def test_browser_engine_refuses_before_anything(monkeypatch, tmp_path):  # B7 (a)
    from sipi import ibis_ami_run
    calls = _forbid_processes(monkeypatch)
    monkeypatch.setattr(ibis_ami_run.sys, 'platform', 'emscripten')
    entry = AmiExecutable('Executable', None, 'Linux_gcc_64', 'Linux', 'gcc', 64, 'missing.so', 'm.ami')
    with pytest.raises(ibis_ami_run.AmiNativeCodeUnavailable, match='regular Python installation'):
        ibis_ami_run.run_ami_init(tmp_path / 'nowhere', entry, _impulse(THROUGH), '(m)', allow_native_code=True)
    assert calls == []


@pytest.mark.parametrize('side, pattern', [('tx', 'tx model must be one of builtin'), ('rx', 'rx has missing or unknown fields')])
def test_eye_documents_still_refuse_an_ami_model(side, pattern):  # B7 (b)
    from sipi.eye_document import EyeDocument
    from test_eye_document import document  # the eye document tests' valid example
    data = document().to_dict()
    EyeDocument.from_dict(data)
    data[side]['model'] = 'ibis-ami'
    with pytest.raises(ValueError, match=pattern):
        EyeDocument.from_dict(data)


def test_web_engine_does_not_reference_the_runner():  # B7 (c), aligned with its registered text (L8)
    # Registered: "workbench/desktop/engine.py and the web UI do not import or reference the runner".
    # The files the browser engine loads are read from worker.js's own list, which the static
    # build stages (packaging/browser.py); the desktop-only host (main.py, ami_local.py) may.
    root = Path(__file__).resolve().parents[2] / 'workbench'
    if not root.is_dir():  # tools/check_installed.py copies tests, docs and examples, not workbench/
        pytest.skip('workbench/ is not in the installed-artifact copy; B7 (c) is checked by the source suite')
    import re
    worker = (root / 'ui' / 'worker.js').read_text(encoding='utf-8')
    loaded = re.findall(r"'([a-z_]+\.py)'", re.search(r"for \(const name of \[([^\]]*'engine\.py'[^\]]*)\]\)", worker).group(1))
    staged = re.findall(r"'([a-z_]+\.py)'", re.search(r"for name in \(([^)]*'engine\.py'[^)]*)\):",
                                                     (root / 'packaging' / 'browser.py').read_text(encoding='utf-8')).group(1))
    assert 'engine.py' in loaded and sorted(loaded) == sorted(staged)
    assert 'ami_local.py' not in loaded and 'ami_local' not in (root / 'packaging' / 'browser.py').read_text(encoding='utf-8')
    texts = [(root / 'desktop' / name).read_text(encoding='utf-8') for name in loaded] + [
        p.read_text(encoding='utf-8', errors='replace') for p in (root / 'ui').glob('*.js')]
    assert texts and not [t for t in texts if 'ibis_ami_run' in t or '_ami_child' in t or 'run_ami_init' in t]
    assert 'ami' not in re.findall(r"'([a-z]+)-", (root / 'desktop' / 'engine.py').read_text(encoding='utf-8'))


@pytest.mark.parametrize('how', ['nuitka', 'frozen'])
def test_compiled_programs_refuse_before_anything(monkeypatch, tmp_path, how):  # B7 (packaged program)
    from sipi import ibis_ami_run
    calls = _forbid_processes(monkeypatch)
    if how == 'nuitka':
        monkeypatch.setitem(ibis_ami_run.__dict__, '__compiled__', object())
    else:
        monkeypatch.setattr(ibis_ami_run.sys, 'frozen', True, raising=False)
    entry = AmiExecutable('Executable', None, 'Linux_gcc_64', 'Linux', 'gcc', 64, 'missing.so', 'm.ami')
    with pytest.raises(ibis_ami_run.AmiNativeCodeUnavailable, match='regular Python installation'):
        ibis_ami_run.run_ami_init(tmp_path / 'nowhere', entry, _impulse(THROUGH), '(m)', allow_native_code=True)
    assert calls == []


def test_running_needs_explicit_permission(monkeypatch, tmp_path):  # B8
    from sipi import ibis_ami_run
    calls = _forbid_processes(monkeypatch)
    entry = AmiExecutable('Executable', None, 'Linux_gcc_64', 'Linux', 'gcc', 64, 'missing.so', 'm.ami')
    for allowed in (False, None, 1, 'yes'):
        with pytest.raises(ibis_ami_run.AmiNativeCodeNotAllowed, match='not security'):
            ibis_ami_run.run_ami_init(tmp_path / 'nowhere', entry, _impulse(THROUGH), '(m)',
                                      allow_native_code=allowed)
    assert calls == []


def test_reading_files_never_imports_the_runner():  # B8
    code = ('import sys, sipi, sipi.ibis, sipi.ibis_ami, pathlib; '
            'folder = pathlib.Path(sys.argv[1]); '
            'sipi.ibis.loads_ibis((folder / "sipi_ami_fixture.ibs").read_text(encoding="utf-8")); '
            'sipi.ibis_ami.loads_ami((folder / "sipi_ami_fixture.ami").read_text(encoding="utf-8")); '
            'print(sorted(m for m in sys.modules if "ami_run" in m or "_ami_child" in m))')
    source = str(Path(__import__('sipi').__file__).resolve().parents[1])
    env = {**os.environ, 'PYTHONPATH': os.pathsep.join(filter(None, [source, os.environ.get('PYTHONPATH')]))}
    out = subprocess.run([sys.executable, '-c', code, str(HERE)], env=env, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == '[]'


def test_runner_imports_subprocess_only_inside_the_run():  # B8 (module layout)
    from sipi import ibis_ami_run
    tree = ast.parse(Path(ibis_ami_run.__file__).read_text(encoding='utf-8'))
    top = {alias.name for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))
           for alias in node.names}
    assert 'subprocess' not in top and 'ctypes' not in top


# --- B9: path and platform checks ---------------------------------------------

def _entry(executable, bits=64):
    return AmiExecutable('Executable', None, 'X_cc_64', 'X', 'cc', bits, executable, 'sipi_ami_fixture.ami')


def _refused(model, entry, pattern, folder=None):
    from sipi.ibis_ami_run import run_ami_init
    folder = model[0] if folder is None else folder
    with pytest.MonkeyPatch.context() as patch:
        calls = _forbid_processes(patch)
        with pytest.raises(ValueError, match=pattern):
            run_ami_init(folder, entry, _impulse(THROUGH), '(sipi_fixture)', allow_native_code=True)
    assert calls == []


def test_paths_must_stay_in_the_ibs_folder(model, tmp_path):  # B9
    folder = model[0]
    _refused(model, _entry('missing' + SUFFIX), 'not an existing file')
    (folder / 'sub').mkdir(exist_ok=True)
    _refused(model, _entry('sub'), 'not an existing file')
    outside = tmp_path / ('outside' + SUFFIX)
    shutil.copy(folder / ('sipi_ami_fixture' + SUFFIX), outside)
    try:
        os.symlink(outside, folder / ('link' + SUFFIX))
    except (OSError, NotImplementedError):
        pytest.skip('symbolic links are not available to this user (Windows without the privilege)')
    _refused(model, _entry('link' + SUFFIX), 'resolves outside')


def test_platform_must_match(model):  # B9
    folder = model[0]
    _refused(model, _entry('sipi_ami_fixture' + SUFFIX, bits=32), '32-bit model')
    shutil.copy(HERE / 'sipi_ami_fixture.c', folder / 'source.c')
    _refused(model, _entry('source.c'), 'not a shared library')
    foreign = folder / 'foreign.bin'
    if sys.platform.startswith('linux'):  # a minimal PE header (Windows x86-64)
        head = bytearray(256)
        head[:2] = b'MZ'
        struct.pack_into('<I', head, 0x3c, 0x80)
        head[0x80:0x84] = b'PE\0\0'
        struct.pack_into('<H', head, 0x84, 0x8664)
    else:  # a minimal ELF header (Linux x86-64)
        head = bytearray(64)
        head[:4] = b'\x7fELF'
        head[4], head[5] = 2, 1
        struct.pack_into('<H', head, 18, 62)
    foreign.write_bytes(bytes(head))
    _refused(model, _entry('foreign.bin'), 'this system needs')


def test_input_checks_refuse_before_running(model):
    from sipi.ibis_ami_run import run_ami_init
    folder, entry, ami = model
    with pytest.MonkeyPatch.context() as patch:
        calls = _forbid_processes(patch)
        with pytest.raises(ValueError, match='timeout'):
            run_ami_init(folder, entry, _impulse(THROUGH), '(sipi_fixture)', allow_native_code=True, timeout=0)
        with pytest.raises(ValueError, match='finite'):
            run_ami_init(folder, entry, _impulse(np.full(GRID.count, np.nan)), '(sipi_fixture)',
                         allow_native_code=True)
        with pytest.raises(ValueError, match='aggressor'):
            run_ami_init(folder, entry, _impulse(THROUGH), '(sipi_fixture)', aggressors=[np.zeros(3)],
                         allow_native_code=True)
        with pytest.raises(TypeError, match='impulse'):
            run_ami_init(folder, entry, THROUGH, '(sipi_fixture)', allow_native_code=True)
    assert calls == []
