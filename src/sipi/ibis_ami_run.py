# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Experimental: run an IBIS-AMI model's AMI_Init and AMI_Close in a child process.

**This runs native code from the model's library with your user's rights.**
A separate process keeps a crashing or hanging model from taking SIPI down
with it; it is not a security sandbox. Run only models you trust.

It runs only from a regular Python installation (the command line or your
own scripts), because it starts a second Python interpreter. The browser
engine (Pyodide) cannot load native libraries, and the packaged desktop
program (a compiled Windows executable) has no separate interpreter to
start; both refuse with AmiNativeCodeUnavailable. There is no command-line
subcommand or desktop screen for it yet.

run_ami_init calls AMI_Init on a channel impulse response (and optional
aggressor columns), then AMI_Close, and returns the equalized impulse, the
AMI_parameters_out string and the model's message. Nothing runs unless the
caller passes ``allow_native_code=True``; reading .ibs or .ami files
(sipi.ibis, sipi.ibis_ami) never imports this module.

Units: AMI models take samples of a continuous impulse response h(t) (a unit
impulse is one first sample of 1/sample_interval), while SIPI's impulse
TimeResponse holds per-sample weights that sum to the DC transfer. The runner
passes weights/dt and returns samples*dt, with dt the grid's sample spacing.

AMI_GetWave and AMI_Resolve are not called. The module is not exported from
the top-level sipi package.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import platform
import shutil
import struct
import sys
import tempfile
import threading
import time

import numpy as np

from .eye_engine import TimeResponse, pulse_response
from .ibis_ami import AmiExecutable

__all__ = ['AmiNativeCodeNotAllowed', 'AmiNativeCodeUnavailable', 'AmiRunError', 'AmiInitResult',
           'run_ami_init', 'ami_pulse', 'MAX_TEXT_BYTES', 'MAX_ROWS', 'MAX_AGGRESSORS']

MAX_TEXT_BYTES = 1024 * 1024
MAX_ROWS = 2 ** 24
MAX_AGGRESSORS = 64
_TAIL = 64 * 1024
_WARNING = ('runs native code from the model library with your user rights; the separate process '
            'isolates crashes, not security')


class AmiNativeCodeNotAllowed(PermissionError):
    """run_ami_init was called without allow_native_code=True."""


class AmiNativeCodeUnavailable(RuntimeError):
    """Native AMI libraries cannot run here (the browser engine or a compiled program)."""


class AmiRunError(RuntimeError):
    """The model failed, crashed, timed out or returned unusable output.

    kind is 'crashed', 'timeout', 'cancelled', 'failed', 'output_too_large',
    'bad_output' or 'load_failed'; model_message is the model's msg when one came back;
    stderr_tail holds at most 64 KiB of the child's standard error.
    """

    def __init__(self, kind, text, *, model_message=None, stderr_tail=''):
        super().__init__(f'{kind}: {text}')
        self.kind, self.model_message, self.stderr_tail = kind, model_message, stderr_tail


@dataclass(frozen=True)
class AmiInitResult:
    """What AMI_Init returned.

    impulse is the equalized through-channel impulse as a TimeResponse of
    kind 'impulse' on the input grid (weights, like the input); aggressors
    holds the equalized aggressor columns as read-only arrays of weights.
    parameters_out and message are the model's strings (None when it gave
    none); close_returned is AMI_Close's return value (1 success).
    """
    impulse: TimeResponse
    aggressors: tuple
    parameters_out: str | None
    message: str | None
    close_returned: int


def _machine():
    name = platform.machine().lower()
    if name in ('x86_64', 'amd64'):
        return 'x86-64'
    if name in ('arm64', 'aarch64'):
        return 'arm64'
    return name


def _binary_kind(path):
    """(system, machine) of a shared library from its header, or None."""
    with open(path, 'rb') as handle:
        head = handle.read(4096)
    if head[:4] == b'\x7fELF' and len(head) >= 20:
        if head[4] != 2:
            return 'linux', '32-bit'
        machine = struct.unpack_from('<H' if head[5] == 1 else '>H', head, 18)[0]
        return 'linux', {62: 'x86-64', 183: 'arm64'}.get(machine, f'elf-{machine}')
    if head[:2] == b'MZ' and len(head) >= 64:
        offset = struct.unpack_from('<I', head, 0x3c)[0]
        if offset + 6 <= len(head) and head[offset:offset + 4] == b'PE\0\0':
            machine = struct.unpack_from('<H', head, offset + 4)[0]
            return 'win32', {0x8664: 'x86-64', 0xaa64: 'arm64', 0x14c: '32-bit'}.get(machine, f'pe-{machine:#x}')
        return None
    macho = {0x01000007: 'x86-64', 0x0100000c: 'arm64'}
    if head[:4] == b'\xcf\xfa\xed\xfe' and len(head) >= 8:
        cpu = struct.unpack_from('<I', head, 4)[0]
        return 'darwin', macho.get(cpu, f'macho-{cpu:#x}')
    if head[:4] == b'\xca\xfe\xba\xbe' and len(head) >= 8:
        count = struct.unpack_from('>I', head, 4)[0]
        cpus = [struct.unpack_from('>I', head, 8 + 20*i)[0] for i in range(min(count, 16)) if 8 + 20*i + 4 <= len(head)]
        wanted = [k for k, v in macho.items() if v == _machine()]
        return 'darwin', (_machine() if wanted and wanted[0] in cpus else 'universal-without-this-machine')
    return None


def _library(ibs_folder, executable):
    if not isinstance(executable, AmiExecutable):
        raise TypeError('executable must be an AmiExecutable from IbisModel.algorithmic')
    bits = struct.calcsize('P') * 8
    if executable.bits != bits:
        raise ValueError(f'{executable.platform} is a {executable.bits}-bit model; this Python is {bits}-bit')
    folder = Path(ibs_folder)
    if not folder.is_dir():
        raise ValueError(f'{str(folder)!r} is not a folder')
    relative = executable.executable.replace('\\', '/')
    if relative.startswith('/') or '..' in relative.split('/') or ':' in relative.split('/')[0]:
        raise ValueError(f'{executable.executable!r} must be a relative path under the .ibs folder')
    real_folder = os.path.realpath(folder)
    real = os.path.realpath(folder / relative)
    if os.path.commonpath([real_folder, real]) != real_folder:
        raise ValueError(f'{executable.executable!r} resolves outside the .ibs folder')
    if not os.path.isfile(real):
        raise ValueError(f'{executable.executable!r} is not an existing file')
    kind = _binary_kind(real)
    expected = (sys.platform if sys.platform in ('win32', 'darwin') else 'linux', _machine())
    if kind != expected:
        found = 'not a shared library' if kind is None else f'{kind[0]} {kind[1]}'
        raise ValueError(f'{executable.executable!r} is {found}; this system needs {expected[0]} {expected[1]}')
    return real


def _columns(impulse, aggressors):
    if not isinstance(impulse, TimeResponse) or impulse.kind != 'impulse':
        raise TypeError('impulse must be a TimeResponse of kind impulse')
    rows = len(impulse.values)
    if not 2 <= rows <= MAX_ROWS:
        raise ValueError(f'the impulse needs 2 to {MAX_ROWS} samples')
    columns = [np.asarray(impulse.values, dtype=float)]
    aggressors = list(aggressors)
    if len(aggressors) > MAX_AGGRESSORS:
        raise ValueError(f'at most {MAX_AGGRESSORS} aggressor columns')
    for column in aggressors:
        values = column.values if isinstance(column, TimeResponse) else column
        values = np.asarray(values, dtype=float)
        if values.shape != (rows,):
            raise ValueError('each aggressor column needs the impulse length')
        columns.append(values)
    matrix = np.stack(columns)
    if not np.all(np.isfinite(matrix)):
        raise ValueError('impulse samples must be finite')
    return matrix


class _Tail:
    """Drains a pipe in a thread and keeps only its last 64 KiB in memory."""

    def __init__(self, pipe):
        self._pipe, self._data = pipe, bytearray()
        self._thread = threading.Thread(target=self._read, daemon=True)
        self._thread.start()

    def _read(self):
        for chunk in iter(lambda: self._pipe.read(65536), b''):
            self._data += chunk
            if len(self._data) > _TAIL:
                del self._data[:len(self._data) - _TAIL]
        self._pipe.close()

    def text(self):
        self._thread.join(timeout=5)
        return bytes(self._data).decode('utf-8', 'replace')


def _compiled_program():
    """True in a compiled or frozen program, where sys.executable is not a Python.

    Nuitka sets ``__compiled__`` in every module it compiles (the check
    workbench/desktop/engine.py uses for the packaged Windows program);
    PyInstaller and cx_Freeze set ``sys.frozen``.
    """
    return globals().get('__compiled__') is not None or bool(getattr(sys, 'frozen', False))


def run_ami_init(ibs_folder, executable, impulse, parameters_in, *, aggressors=(), allow_native_code=False,
                 timeout=60.0, cancel=None):
    """Call a model's AMI_Init and AMI_Close in a child process.

    Args:
        ibs_folder: the folder of the .ibs file; the executable path is
            resolved under it and may not leave it (symbolic links included).
        executable: the AmiExecutable entry to run, from
            sipi.ibis.IbisModel.algorithmic; its bits and the file's format
            and machine must match this Python.
        impulse: TimeResponse of kind 'impulse' (weights); its grid gives
            sample_interval (dt) and symbol_time (unit_interval) [s].
        parameters_in: the AMI_parameters_in string, for example from
            sipi.ibis_ami.ami_parameters_in.
        aggressors: optional crosstalk columns (TimeResponse or arrays of
            weights of the same length), at most 64.
        allow_native_code: must be True; the model's native code runs with
            your user's rights and the child process is no sandbox.
        timeout: seconds, 0.1 to 3600 (default 60); the child is killed
            when it expires.
        cancel: optional object with ``is_set()`` (a threading or
            multiprocessing Event); when it is set the child is killed as
            on timeout and AmiRunError kind 'cancelled' is raised.

    Returns:
        AmiInitResult with the equalized impulse on the same grid.

    Raises:
        AmiNativeCodeUnavailable: in the browser engine (Pyodide) or in a
            compiled program such as the packaged desktop executable.
        AmiNativeCodeNotAllowed: allow_native_code is not True.
        TypeError: impulse is not an impulse TimeResponse, executable is not
            an AmiExecutable or parameters_in is not a str.
        ValueError: a path, platform or input check fails; nothing has run.
        AmiRunError: the model failed (AMI_Init or AMI_Close returned 0),
            crashed, timed out, was cancelled, could not be loaded, or
            returned output over 1 MiB or of the wrong size.

    Limits: the child's standard output and error are drained as it runs
    and only their last 64 KiB are kept; there is no memory limit; on
    Windows a timeout ends the child only, so processes the model itself
    started may keep running (POSIX ends the child's whole session).

    Example: docs/packages/sipi/ibis.md shows a call (not run in the docs
    tests, as it needs a compiled model).
    """
    if sys.platform == 'emscripten':
        raise AmiNativeCodeUnavailable('AMI models run only from a regular Python installation (the command line '
                                       'or your own scripts); the browser engine cannot load native libraries')
    if _compiled_program():
        raise AmiNativeCodeUnavailable('AMI models run only from a regular Python installation (the command line '
                                       'or your own scripts); this compiled program cannot start a separate '
                                       'Python interpreter')
    if allow_native_code is not True:
        raise AmiNativeCodeNotAllowed(f'pass allow_native_code=True to run a model: it {_WARNING}')
    if not isinstance(parameters_in, str):
        raise TypeError('parameters_in must be a str')
    if not parameters_in.isascii():
        raise ValueError('parameters_in must be ASCII')
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 0.1 <= timeout <= 3600:
        raise ValueError('timeout must be between 0.1 and 3600 seconds')
    matrix = _columns(impulse, aggressors)
    library = _library(ibs_folder, executable)
    grid = impulse.grid
    dt, symbol_time = float(grid.dt), float(grid.unit_interval)
    if not (math.isfinite(dt) and dt > 0 and math.isfinite(symbol_time) and symbol_time > 0):
        raise ValueError('the grid needs a positive sample spacing and unit interval')
    rows, columns = matrix.shape[1], matrix.shape[0]
    import subprocess
    work = tempfile.mkdtemp(prefix='sipi-ami-')
    try:
        (matrix / dt).astype('<f8' if sys.byteorder == 'little' else '>f8').tofile(os.path.join(work, 'input.bin'))
        with open(os.path.join(work, 'job.json'), 'w', encoding='utf-8') as handle:
            json.dump(dict(library=library, rows=rows, columns=columns, sample_interval=dt, symbol_time=symbol_time,
                           parameters_in=parameters_in, max_text_bytes=MAX_TEXT_BYTES), handle)
        child = str(Path(__file__).with_name('_ami_child.py'))
        options = dict(stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=work)
        if sys.platform != 'win32':
            options['start_new_session'] = True
        process = subprocess.Popen([sys.executable, '-I', child, work], **options)
        out, err = _Tail(process.stdout), _Tail(process.stderr)
        deadline = time.monotonic() + timeout
        while True:
            try:
                code = process.wait(timeout=max(0., min(.1, deadline - time.monotonic())))
                break
            except subprocess.TimeoutExpired:
                if cancel is not None and cancel.is_set():
                    _kill(process)
                    raise AmiRunError('cancelled', 'the run was cancelled', stderr_tail=err.text()) from None
                if time.monotonic() >= deadline:
                    _kill(process)
                    raise AmiRunError('timeout', f'the model did not finish within {timeout} s',
                                      stderr_tail=err.text()) from None
        out.text()
        return _result(work, code, impulse, rows, columns, dt, err.text())
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _kill(process):
    if sys.platform != 'win32':
        import signal
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
    process.kill()
    process.wait()


def _read_json(path):
    try:
        with open(path, encoding='utf-8') as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def _result(work, code, impulse, rows, columns, dt, stderr_tail):
    init = _read_json(os.path.join(work, 'init.json'))
    if init is not None and init.get('status') == 'load_failed':
        raise AmiRunError('load_failed', init.get('error', 'the library could not be loaded'),
                          stderr_tail=stderr_tail)
    if init is None:
        raise AmiRunError('crashed', f'the model stopped during AMI_Init (exit status {code})',
                          stderr_tail=stderr_tail)
    message = init.get('message')
    if init.get('too_large'):
        raise AmiRunError('output_too_large', f'{" and ".join(init["too_large"])} longer than {MAX_TEXT_BYTES} '
                          'bytes', model_message=message, stderr_tail=stderr_tail)
    close = _read_json(os.path.join(work, 'close.json'))
    if close is None:
        raise AmiRunError('crashed', f'the model stopped during AMI_Close (exit status {code})',
                          model_message=message, stderr_tail=stderr_tail)
    if init['returned'] != 1:
        raise AmiRunError('failed', f'AMI_Init returned {init["returned"]}', model_message=message,
                          stderr_tail=stderr_tail)
    if close['returned'] != 1:
        raise AmiRunError('failed', f'AMI_Close returned {close["returned"]}', model_message=message,
                          stderr_tail=stderr_tail)
    if code != 0:
        raise AmiRunError('crashed', f'the child exited with status {code} after AMI_Close (for example while '
                          'unloading the library)', model_message=message, stderr_tail=stderr_tail)
    path = os.path.join(work, 'output.bin')
    if os.path.getsize(path) != rows * columns * 8:
        raise AmiRunError('bad_output', 'the returned matrix has the wrong size', model_message=message,
                          stderr_tail=stderr_tail)
    samples = np.fromfile(path, dtype='<f8' if sys.byteorder == 'little' else '>f8').reshape(columns, rows)
    if not np.all(np.isfinite(samples)):
        raise AmiRunError('bad_output', 'the returned impulse is not finite', model_message=message,
                          stderr_tail=stderr_tail)
    weights = samples * dt
    weights.setflags(write=False)
    through = TimeResponse(impulse.grid, impulse.time, weights[0].copy(), 'impulse')
    through.values.setflags(write=False)
    aggressor_columns = []
    for column in weights[1:]:
        column = column.copy()
        column.setflags(write=False)
        aggressor_columns.append(column)
    return AmiInitResult(through, tuple(aggressor_columns), init.get('parameters_out'), message, close['returned'])


def ami_pulse(impulse):
    """Pulse response of an impulse TimeResponse, for the eye functions.

    The impulse weights' spectrum is multiplied by the one-UI rectangle as in
    sipi.eye_engine.pulse_response, so an impulse from run_ami_init gives the
    same pulse as pulse_response applied to the equalized spectrum.

    Args:
        impulse: TimeResponse of kind 'impulse'.

    Returns:
        TimeResponse of kind 'pulse' on the same grid.

    Raises:
        TypeError: impulse is not an impulse TimeResponse.
    """
    if not isinstance(impulse, TimeResponse) or impulse.kind != 'impulse':
        raise TypeError('impulse must be a TimeResponse of kind impulse')
    grid = impulse.grid
    spectrum = np.fft.rfft(np.roll(np.asarray(impulse.values, dtype=float), -grid.pre_samples), n=grid.count)
    return pulse_response(grid, spectrum)
