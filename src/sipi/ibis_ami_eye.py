# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Experimental: the eye of a saved ``sipi.eye/1`` document with IBIS-AMI models.

Native code runs only from a regular Python installation and only when the
caller passes ``allow_native_code=True`` for that run; nothing in a document,
an .ibs or an .ami file can grant it. The model runs with your user's rights
in a separate process, which isolates crashes and is not a sandbox.

The chain follows the Statistical Simulation Reference Flow of IBIS 8.0
(section 10.2): the analog channel impulse without equalization (network
transfer times the document's ``tx.rise``) goes to the Tx model's AMI_Init,
whose output goes to the Rx model's AMI_Init; the eye uses the last output.
A side given as an AMI model replaces that side's document equalizers, which
must then be null (``tx.ffe`` for Tx; ``rx.ctle`` and ``rx.dfe`` for Rx); a
side without a model keeps the document's equalizers in the same place.

Not exported from top-level ``sipi``; importing this module starts nothing.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import os
from pathlib import Path
import sys

import numpy as np

from .eye_diagram import ctle_spectrum
from .eye_engine import TimeResponse, impulse_response
from .ibis import loads_ibis
from .ibis_ami import AmiExecutable, ami_capabilities, ami_parameters_in, loads_ami
from .ibis_ami_run import (MAX_AGGRESSORS, AmiNativeCodeNotAllowed, AmiNativeCodeUnavailable,
                           _compiled_program, _library, ami_pulse, run_ami_init)

__all__ = ['SCHEMA', 'STATEMENT', 'AGGRESSOR_TX_NOTE', 'AmiSide', 'ami_side', 'parse_selection', 'ami_eye']

SCHEMA = 'sipi.ibis-ami-eye/1'
STATEMENT = ('The AMI model ran as native code with your user rights. A separate process isolates crashes; '
             'it is not a sandbox.')
AGGRESSOR_TX_NOTE = ('Aggressor transmitters are taken to be copies of the victim transmitter: the Tx model '
                     'received the aggressor impulses as extra columns of the victim\'s AMI_Init call. This is '
                     'exact for a Tx model whose AMI_Init does not adapt to its input.')
LIMITS = ('The library hash and the library load are separate steps; a file swapped between them is not caught.',
          'Libraries that the model itself loads are not hashed.',
          'AMI_GetWave is never called; one AMI_Init per side.')
MAX_FILE_BYTES = 16 * 1024 * 1024
_RX_TYPES = {'input', 'input_ecl'}
_OS_NAMES = {'linux': ('linux',), 'win32': ('windows',), 'darwin': ('darwin', 'macos', 'mac', 'osx')}


def _refuse_unavailable():
    if sys.platform == 'emscripten':
        raise AmiNativeCodeUnavailable('AMI models run only from a regular Python installation (the sipi command '
                                       'line or sipi gui); the browser engine cannot load native libraries')
    if _compiled_program():
        raise AmiNativeCodeUnavailable('AMI models run only from a regular Python installation (the sipi command '
                                       'line or sipi gui); this compiled program cannot start a separate '
                                       'Python interpreter')


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def _read_text(path, what):
    with open(path, 'rb') as stream:
        data = stream.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise ValueError(f'{what} exceeds {MAX_FILE_BYTES} bytes')
    try:
        return data, data.decode('utf-8')
    except UnicodeDecodeError:
        return data, data.decode('latin-1')


@dataclass(frozen=True)
class AmiSide:
    """One side's model, chosen and checked without running anything.

    side is 'tx' or 'rx'; ibs_folder the .ibs file's folder; executable the
    AmiExecutable entry for this system; library its resolved absolute path
    and library_sha256 that file's SHA-256 when it was checked; ami the
    parsed .ami; parameters_in the AMI_parameters_in string;
    max_init_aggressors the model's Max_Init_Aggressors (0 when absent);
    getwave_exists its GetWave_Exists.
    """
    side: str
    ibs_path: str
    ibs_sha256: str
    component: str | None
    model: str
    model_type: str
    executable: AmiExecutable
    ibs_folder: str
    library: str
    library_sha256: str
    ami: object = field(repr=False)
    parameters_in: str
    max_init_aggressors: int
    getwave_exists: bool

    def record(self):
        """The result record of this side, before it runs."""
        return dict(ibs_sha256=self.ibs_sha256, component=self.component, model=self.model,
                    model_type=self.model_type, direction=self.side, executable=self.executable.executable,
                    platform=self.executable.platform, library_path=self.library,
                    library_sha256=self.library_sha256, parameters_in=self.parameters_in,
                    getwave_not_used=self.getwave_exists)


def _direction(model_type, entry):
    if entry.direction is not None:
        return entry.direction
    return 'rx' if (model_type or '').lower() in _RX_TYPES else 'tx'


def _max_aggressors(ami):
    for child in ami.reserved.children:
        if child.name == 'Max_Init_Aggressors':
            value = child.default if child.default is not None else child.data[0]
            return int(value)
    return 0


def ami_side(ibs_path, side, model, *, component=None, executable=None, selections=None, settings=(),
             corner='typ'):
    """Choose and check one side's AMI model; nothing is loaded or run.

    Args:
        ibs_path: the .ibs file.
        side: 'tx' or 'rx', the direction the user chose (IBIS 8.0 section
            10.1.2 leaves the direction to the user); it must agree with the
            file: Executable_Tx serves only tx and Executable_Rx only rx; a
            plain Executable serves rx for Model_type Input or Input_ECL
            and tx for the other types that allow it.
        model: the [Model] name.
        component: optional [Component] name; when given, one of its pins
            must use the model.
        executable: the executable file name, needed only when several
            entries suit this system.
        selections: optional mapping from a parameter path tuple to a value,
            as for sipi.ibis_ami.ami_parameters_in.
        settings: ``PATH=VALUE`` texts read by parse_selection, applied after
            selections (the command line's --tx-param/--rx-param).
        corner: 'typ', 'slow' or 'fast'.

    Returns:
        AmiSide with the resolved library path and its SHA-256.

    Raises:
        AmiNativeCodeUnavailable: in the browser engine or a compiled program.
        ValueError: the file, model, direction, platform, path, declared
            capabilities or a parameter is refused; the message names it.
        OSError: a file cannot be read.
    """
    _refuse_unavailable()
    if side not in ('tx', 'rx'):
        raise ValueError("side must be 'tx' or 'rx'")
    ibs_path = Path(ibs_path)
    data, text = _read_text(ibs_path, f'{ibs_path.name}')
    ibis = loads_ibis(text, algorithmic='strict')
    found = ibis.models.get(model) or next((m for name, m in ibis.models.items() if name.lower() == model.lower()),
                                           None)
    if found is None:
        raise ValueError(f'{ibs_path.name} has no [Model] {model!r}')
    if component is not None:
        item = ibis.components.get(component)
        if item is None:
            raise ValueError(f'{ibs_path.name} has no [Component] {component!r}')
        if not any(pin.model.lower() == found.name.lower() for pin in item.pins):
            raise ValueError(f'no pin of [Component] {component!r} uses [Model] {found.name!r}')
    if not found.algorithmic:
        raise ValueError(f'[Model] {found.name!r} has no [Algorithmic Model]')
    directions = {e.executable: _direction(found.model_type, e) for e in found.algorithmic}
    serving = [e for e in found.algorithmic if _direction(found.model_type, e) == side]
    if not serving:
        kinds = sorted({e.kind for e in found.algorithmic})
        raise ValueError(f'[Model] {found.name!r} (Model_type {found.model_type}, {", ".join(kinds)}) has no '
                         f'{side.capitalize()} executable; it serves {", ".join(sorted(set(directions.values())))}')
    names = _OS_NAMES.get(sys.platform if sys.platform in ('win32', 'darwin') else 'linux', ())
    local = [e for e in serving if e.os.lower() in names and e.bits == 64]
    if executable is not None:
        local = [e for e in local if e.executable == executable or Path(e.executable).name == executable]
    if not local:
        listed = ', '.join(f'{e.platform} {e.executable}' for e in serving)
        raise ValueError(f'[Model] {found.name!r} has no 64-bit {side.capitalize()} executable for this system'
                         + (f' named {executable!r}' if executable is not None else '') + f' (listed: {listed})')
    if len(local) > 1:
        raise ValueError(f'[Model] {found.name!r} has several {side.capitalize()} executables for this system '
                         f'({", ".join(e.executable for e in local)}); name one')
    entry = local[0]
    folder = ibs_path.resolve().parent
    library = _library(folder, entry)
    ami_rel = entry.ami_file.replace('\\', '/')
    real_ami = os.path.realpath(folder / ami_rel)
    if os.path.commonpath([str(folder), real_ami]) != str(folder):
        raise ValueError(f'{entry.ami_file!r} resolves outside the .ibs folder')
    _, ami_text = _read_text(real_ami, entry.ami_file)
    ami = loads_ami(ami_text)
    capabilities = ami_capabilities(ami, found.algorithmic)
    if not capabilities.init_returns_impulse:
        raise ValueError(f'[Model] {found.name!r} declares Init_Returns_Impulse False: it needs time-domain '
                         'simulation (AMI_GetWave), which SIPI does not support')
    selections = dict(selections or {})
    for text in settings:
        path, value = parse_selection(ami, text)
        selections[path] = value
    parameters_in = ami_parameters_in(ami, selections, corner=corner)
    return AmiSide(side, str(ibs_path.resolve()), hashlib.sha256(data).hexdigest(), component, found.name,
                   found.model_type, entry, str(folder), library, _sha256(library), ami, parameters_in,
                   _max_aggressors(ami), capabilities.getwave_exists)


def parse_selection(ami, text):
    """Read one ``PATH=VALUE`` setting (PATH such as Model_Specific.tap_0) into (path, value).

    The value is read by the parameter's Type: String as given, Boolean
    True or False, Integer and Float as numbers. Table, Gaussian, Dual-Dirac
    and DjRj parameters cannot be set this way.
    """
    if '=' not in text:
        raise ValueError(f'{text!r}: use PATH=VALUE, for example Model_Specific.tap_0=0.8')
    name, value = text.split('=', 1)
    matches = [p for p in ami.parameters() if '.'.join(p.path) == name.strip()]
    if not matches:
        raise ValueError(f'{name.strip()!r} names no parameter of {ami.root_name}')
    parameter = matches[0]
    if parameter.format in ('Table', 'Gaussian', 'Dual-Dirac', 'DjRj'):
        raise ValueError(f'{name.strip()!r} is a {parameter.format}; set it in the .ami file')
    kind = parameter.types[0]
    value = value.strip()
    if kind == 'String':
        return parameter.path, value
    if kind == 'Boolean':
        if value not in ('True', 'False'):
            raise ValueError(f'{name.strip()!r} takes True or False')
        return parameter.path, value == 'True'
    try:
        return parameter.path, (int(value) if kind == 'Integer' else float(value))
    except ValueError:
        raise ValueError(f'{name.strip()!r} takes a {kind} value, not {value!r}') from None


def _shift(values, spui, taps, main):
    return sum(w*np.roll(values, (i-main)*spui) for i, w in enumerate(taps))


def _check(document, tx, rx):
    """Refusals that need no process; returns the chain of stages in order."""
    data = document.to_dict()
    analysis, link = data['analysis'], data['link']
    if tx is None and rx is None:
        raise ValueError('give a Tx model, an Rx model or both')
    for value, name in ((tx, 'tx'), (rx, 'rx')):
        if value is not None and (not isinstance(value, AmiSide) or value.side != name):
            raise TypeError(f'{name} must be an AmiSide for side {name!r}')
    if 'equalization_search' in analysis:
        raise ValueError('analysis.equalization_search cannot run with AMI models; remove it')
    if 'edge_jitter' in data['tx']:
        raise ValueError('tx.edge_jitter cannot run with AMI models; remove it')
    for i, item in enumerate(link['aggressors']):
        if 'bit_rate_bps' in item:
            raise ValueError(f'link.aggressors[{i}] is free-running (bit_rate_bps); AMI runs take '
                             'synchronous aggressors only')
    count = len(link['aggressors'])
    if count > MAX_AGGRESSORS:
        raise ValueError(f'{count} aggressors exceed {MAX_AGGRESSORS}')
    if tx is not None and data['tx']['ffe'] is not None:
        raise ValueError('tx.ffe must be null with a Tx AMI model, which replaces it')
    if rx is not None:
        for key in ('ctle', 'dfe'):
            if data['rx'][key] is not None:
                raise ValueError(f'rx.{key} must be null with an Rx AMI model, which replaces it')
    for item in (tx, rx):
        if item is not None and count > item.max_init_aggressors:
            raise ValueError(f'the {item.side.capitalize()} model takes {item.max_init_aggressors} aggressor '
                             f'columns (Max_Init_Aggressors); the document has {count}')
    chain = ['channel', 'tx.rise']
    chain.append('tx AMI_Init' if tx is not None else 'tx.ffe' if data['tx']['ffe'] is not None else None)
    if rx is not None:
        chain.append('rx AMI_Init')
    else:
        chain += ['rx.ctle' if data['rx']['ctle'] is not None else None,
                  'rx.dfe' if data['rx']['dfe'] is not None else None]
    return [stage for stage in chain if stage is not None], data


def ami_eye(document, *, tx=None, rx=None, allow_native_code=False, timeout=60.0, max_evaluations=128,
            cancel=None):
    """Run a document's eye with a Tx and/or Rx AMI model's AMI_Init.

    Args:
        document: an EyeDocument (sipi.eye/1, unchanged).
        tx, rx: AmiSide from ami_side, or None; at least one.
        allow_native_code: must be True for this run.
        timeout: seconds per AMI_Init call, 0.1 to 3600.
        max_evaluations: as EyeDocument.analyze.
        cancel: optional Event; when set, a running AMI_Init child is killed
            (sipi.ibis_ami_run.run_ami_init).

    Returns:
        The ``sipi.ibis-ami-eye/1`` result dict: ``eye`` is the same object
        as an eye run's result; ``ami`` holds the chain, each side's record
        and outputs, the statement and the limits.

    Raises:
        AmiNativeCodeUnavailable: browser engine or compiled program.
        AmiNativeCodeNotAllowed: allow_native_code is not True.
        ValueError: the document or a side is refused (nothing has run), or
            a library changed since it was checked.
        sipi.ibis_ami_run.AmiRunError: a model failed, crashed or timed out.
    """
    _refuse_unavailable()
    if allow_native_code is not True:
        raise AmiNativeCodeNotAllowed('pass allow_native_code=True for this run: the model runs native code with '
                                      'your user rights, and the separate process is not a sandbox')
    chain, data = _check(document, tx, rx)
    sides = {}

    def init(side, lanes):
        if _sha256(side.library) != side.library_sha256:
            raise ValueError(f'{side.library} changed after it was checked; nothing was run')
        result = run_ami_init(side.ibs_folder, side.executable, lanes[0], side.parameters_in,
                              aggressors=[lane.values for lane in lanes[1:]], allow_native_code=True,
                              timeout=timeout, cancel=cancel)
        sides[side.side] = dict(side.record(), parameters_out=result.parameters_out, message=result.message,
                                close_returned=result.close_returned)
        grid = lanes[0].grid
        return [result.impulse] + [TimeResponse(grid, grid.time, values, 'impulse') for values in result.aggressors]

    def equalize(grid, lanes):
        ffe, ctle = data['tx']['ffe'], data['rx']['ctle']
        if tx is not None:
            lanes = init(tx, lanes)
        elif ffe is not None:
            lanes = [TimeResponse(grid, grid.time, _shift(lane.values, grid.samples_per_ui, ffe['taps'],
                                                          ffe['main']), 'impulse') for lane in lanes]
        if rx is not None:
            lanes = init(rx, lanes)
        elif ctle is not None:
            response = ctle_spectrum(grid.frequency, dc_gain_db=ctle['dc_gain_db'], fz=ctle['fz_hz'],
                                     fp1=ctle['fp1_hz'], fp2=ctle['fp2_hz'], dc_gain2_db=ctle.get('dc_gain2_db'),
                                     f_lf=ctle.get('f_lf_hz'))
            lanes = [impulse_response(grid, np.fft.rfft(np.roll(np.asarray(lane.values), -grid.pre_samples),
                                                        n=grid.count)*response) for lane in lanes]
        return [ami_pulse(lane) for lane in lanes]

    eye = document.analyze(max_evaluations=max_evaluations, _lanes=equalize)
    aggressor_tx = 'victim-copy' if tx is not None and data['link']['aggressors'] else None
    notes = [AGGRESSOR_TX_NOTE] if aggressor_tx else []
    notes += [f'{s.capitalize()} model declares GetWave_Exists True; AMI_GetWave was not used.'
              for s in ('tx', 'rx') if s in sides and sides[s]['getwave_not_used']]
    return dict(schema=SCHEMA, eye=eye.to_dict(),
                ami=dict(chain=chain, aggressor_tx=aggressor_tx, tx=sides.get('tx'), rx=sides.get('rx'),
                         statement=STATEMENT, notes=notes, limits=list(LIMITS)))
