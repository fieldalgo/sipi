"""IBIS-AMI on the local screen: launch flag, launch-time model list, per-run confirmation.

Pre-registered criteria L1-L9 and the host part of C5 (sipi-lab
notes/ibis-ami-cli-local-2026-12-31). The only model run here is our own
Apache-2.0 fixture, compiled by tests/sipi/test_ibis_ami_eye.py's build_kit.

The source suite imports the host from workbench/desktop; the installed suite,
which has no workbench/ folder, from the installed sipi._workbench package.
"""
import http.client
import json
from pathlib import Path
import shutil
import sys
import threading
import time

import numpy as np
import pytest

from test_ibis_ami_eye import CTLE, build_kit, document

DESKTOP = Path(__file__).resolve().parents[2] / 'workbench' / 'desktop'
if (DESKTOP / 'main.py').is_file():  # source checkout
    sys.path.insert(0, str(DESKTOP))
    import ami_local  # noqa: E402
    import main  # noqa: E402
    UI = DESKTOP.parent / 'ui'
else:  # installed wheel (tools/check_installed.py copies tests, not workbench/)
    from sipi._workbench import ami_local, main  # noqa: E402
    UI = Path(main.__file__).resolve().parent / 'ui'


def serve(ami=None):
    server = main.Server(UI, 0, ami)
    thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': .05}, daemon=True)
    thread.start()
    return server, thread


def stop(server, thread):
    server.job.cancel()
    server.shutdown()
    server.server_close()
    thread.join(timeout=3)


@pytest.fixture(scope='module')
def kit(tmp_path_factory):
    return build_kit(tmp_path_factory.mktemp('ami_kit'), 'L2, L3 and L6 and the host part of C5')


@pytest.fixture
def plain():
    server, thread = serve()
    yield server
    stop(server, thread)


@pytest.fixture
def launched(kit):
    server, thread = serve(ami_local.AmiLaunch([str(kit)]))
    yield server
    stop(server, thread)


def call(server, method, path, value=None, *, token=True, headers=None):
    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=30)
    hdr = {'Content-Type': 'application/json'}
    if token is True:
        hdr['Authorization'] = 'Bearer ' + server.token
    elif token:
        hdr['Authorization'] = 'Bearer ' + token
    hdr.update(headers or {})
    conn.request(method, path, None if value is None else json.dumps(value), hdr)
    response = conn.getresponse()
    body = response.read()
    conn.close()
    return response.status, json.loads(body) if body.startswith(b'{') else body


def finish(server, seconds=120):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        code, value = call(server, 'GET', '/api/job')
        assert code == 200
        if value['status'] != 'running':
            return value
        time.sleep(.1)
    pytest.fail('the job did not finish')


def model_id(server, name):
    code, status = call(server, 'GET', '/api/ami')
    assert code == 200 and status['enabled']
    return next(m['id'] for m in status['models'] if m['model'] == name)


def body(server, *, model='tx', side='tx', selections=None, doc=None):
    doc = doc or document(ctle=CTLE)
    return {'document': doc.to_dict(), side: {'model': model_id(server, model), 'selections': selections or {}}}


@pytest.fixture
def no_jobs(monkeypatch):
    monkeypatch.setattr(main.Job, 'start', lambda *a, **k: pytest.fail('a job was started'))


# --- L1, L5, L9: off unless this launch says so -------------------------------

def test_off_by_default(plain, no_jobs):  # L1
    code, status = call(plain, 'GET', '/api/ami')
    assert code == 200 and status == {'enabled': False, 'reason': ami_local.ENABLE_HINT}
    for path in ('/api/ami/prepare', '/api/ami/confirm'):
        code, value = call(plain, 'POST', path, {'nonce': 'x'})
        assert code == 403 and value['message'] == ami_local.ENABLE_HINT


def test_ibs_files_without_the_flag_stay_off(kit):  # L1
    args = main.parser().parse_args(['--ami-ibs', str(kit)])
    assert main.ami_launch(args) is None


def test_nothing_later_grants_permission(plain, no_jobs, kit):  # L5
    # A launch URL with extra parts, and a page that sends a complete request, change nothing.
    for path in ('/?allow_native_code=1', '/api/ami?allow_native_code=1', '/api/ami#ami=1'):
        call(plain, 'GET', path)
    code, status = call(plain, 'GET', '/api/ami?allow_native_code=1')
    assert code == 200 and status['enabled'] is False
    code, _ = call(plain, 'POST', '/api/ami/prepare', {'document': document(ctle=CTLE).to_dict(),
                                                        'tx': {'model': 'anything', 'selections': {}}})
    assert code == 403
    assert plain.ami is None


def test_sipi_without_a_subcommand_is_gui_without_the_flag(monkeypatch, plain):  # L9
    import types
    from sipi import cli
    seen = []
    fake = types.ModuleType('sipi._workbench.main')
    fake.main = seen.append
    monkeypatch.setitem(sys.modules, 'sipi._workbench', types.ModuleType('sipi._workbench'))
    monkeypatch.setitem(sys.modules, 'sipi._workbench.main', fake)
    assert cli.main([]) == 0 and cli.main(['gui']) == 0
    bare, gui = (main.parser().parse_args(options) for options in seen)
    for args in (bare, gui):
        assert args.allow_native_code is False and args.ami_ibs == [] and main.ami_launch(args) is None
    code, status = call(plain, 'GET', '/api/ami')
    assert status['enabled'] is False
    assert call(plain, 'POST', '/api/ami/prepare', {})[0] == 403


@pytest.mark.parametrize('how', ['nuitka', 'frozen'])
def test_compiled_host_refuses_the_flag(monkeypatch, how, kit):  # C5 (host)
    from sipi import ibis_ami_run
    if how == 'nuitka':
        monkeypatch.setitem(ibis_ami_run.__dict__, '__compiled__', object())
    else:
        monkeypatch.setattr(sys, 'frozen', True, raising=False)
    with pytest.raises(SystemExit, match='regular Python installation'):
        main.ami_launch(main.parser().parse_args(['--allow-native-code', '--ami-ibs', str(kit)]))
    assert 'regular Python installation' in main.ami_status(None)['reason']


# --- L2: the page cannot name a library ---------------------------------------

@pytest.mark.parametrize('extra', ['path', 'ibs', 'executable', 'folder', 'library'])
def test_prepare_takes_no_path(launched, no_jobs, extra):
    request = body(launched)
    request[extra] = '/tmp/evil.so'
    assert call(launched, 'POST', '/api/ami/prepare', request)[0] == 400
    request = body(launched)
    request['tx'][extra] = '/tmp/evil.so'
    assert call(launched, 'POST', '/api/ami/prepare', request)[0] == 400


def test_unknown_model_and_unusable_files(kit, tmp_path, no_jobs):
    outside = tmp_path / 'outside'
    shutil.copytree(kit.parent, outside / 'kit')
    bad = outside / 'kit' / 'escape.ibs'
    bad.write_text(kit.read_text(encoding='utf-8').replace(' lib.', ' ../lib.'), encoding='utf-8')
    server, thread = serve(ami_local.AmiLaunch([str(kit), str(bad)]))
    try:
        code, status = call(server, 'GET', '/api/ami')
        broken = [m for m in status['models'] if m['ibs'] == str(bad.resolve())]
        assert broken and all(m['model'] is None and 'relative path under the .ibs folder' in m['reason'] for m in broken)
        request = body(server)
        request['tx']['model'] = 'not-an-id'
        assert call(server, 'POST', '/api/ami/prepare', request)[0] == 404
        request['tx']['model'] = broken[0]['id']
        assert call(server, 'POST', '/api/ami/prepare', request)[0] == 404
        no_tx = next(m for m in status['models'] if m['model'] == 'rx')
        assert no_tx['sides']['tx']['available'] is False and 'no Tx executable' in no_tx['sides']['tx']['reason']
        request['tx']['model'] = no_tx['id']
        code, value = call(server, 'POST', '/api/ami/prepare', request)
        assert code == 400 and 'no Tx executable' in value['message']
    finally:
        stop(server, thread)


# --- L3: per-run confirmation --------------------------------------------------

def test_prepare_shows_path_hash_and_statement(launched, no_jobs, kit):
    import hashlib
    code, prepared = call(launched, 'POST', '/api/ami/prepare', body(launched, doc=document(ctle=CTLE, aggressors=2)))
    assert code == 200, prepared
    library = (kit.parent / next(p.name for p in kit.parent.iterdir() if p.name.startswith('lib.'))).resolve()
    side = prepared['sides']['tx']
    assert side['library_path'] == str(library) and Path(side['library_path']).is_absolute()
    assert side['sha256'] == hashlib.sha256(library.read_bytes()).hexdigest() and side['size'] == library.stat().st_size
    assert 'not a sandbox' in prepared['statement']
    assert side['parameters_in'].startswith('(sipi_fixture (mode "fir")') and prepared['corner'] == 'typ'
    assert prepared['chain'] == ['channel', 'tx.rise', 'tx AMI_Init', 'rx.ctle']
    assert any('copies of the victim transmitter' in note for note in prepared['notes'])  # shown on the screen too


def test_confirm_refusals(launched, no_jobs, monkeypatch):
    assert call(launched, 'POST', '/api/ami/confirm', {})[0] == 400
    assert call(launched, 'POST', '/api/ami/confirm', {'nonce': 'made-up'})[0] == 409
    _, prepared = call(launched, 'POST', '/api/ami/prepare', body(launched))
    times = [0.]
    monkeypatch.setattr(ami_local, '_clock', lambda: times[0])
    _, prepared = call(launched, 'POST', '/api/ami/prepare', body(launched))
    times[0] = ami_local.NONCE_SECONDS + 1
    code, value = call(launched, 'POST', '/api/ami/confirm', {'nonce': prepared['nonce']})
    assert code == 409 and 'expired' in value['message']
    code, value = call(launched, 'POST', '/api/ami/confirm', {'nonce': prepared['nonce']})
    assert code == 409 and 'used' in value['message']  # one use, even when expired


def test_a_changed_library_is_refused(kit, tmp_path, no_jobs):
    copy = tmp_path / 'kit'
    shutil.copytree(kit.parent, copy)
    server, thread = serve(ami_local.AmiLaunch([str(copy / kit.name)]))
    try:
        _, prepared = call(server, 'POST', '/api/ami/prepare', body(server))
        library = Path(prepared['sides']['tx']['library_path'])
        library.write_bytes(library.read_bytes() + b'\0')
        code, value = call(server, 'POST', '/api/ami/confirm', {'nonce': prepared['nonce']})
        assert code == 409 and 'changed after it was shown' in value['message']
    finally:
        stop(server, thread)


def test_edited_parameters_are_refused(kit, tmp_path, monkeypatch):  # what runs is what was shown
    copy = tmp_path / 'kit'
    shutil.copytree(kit.parent, copy)
    server, thread = serve(ami_local.AmiLaunch([str(copy / kit.name)]))
    try:
        _, prepared = call(server, 'POST', '/api/ami/prepare', body(server))
        ami = copy / 'base.ami'
        ami.write_text(ami.read_text(encoding='utf-8').replace('(tap_0 (Usage In) (Type Tap) (Range 1 -1 1))',
                                                               '(tap_0 (Usage In) (Type Tap) (Range 0.5 -1 1))'),
                       encoding='utf-8')
        monkeypatch.setattr(main.Job, 'start', lambda *a, **k: pytest.fail('a job was started'))
        code, value = call(server, 'POST', '/api/ami/confirm', {'nonce': prepared['nonce']})
        assert code == 409 and 'parameters passed to AMI_Init changed' in value['message']
    finally:
        stop(server, thread)


def test_the_worker_checks_again(kit, tmp_path, monkeypatch):  # between confirm and the job's start
    import multiprocessing
    import subprocess
    launch = ami_local.AmiLaunch([str(kit)])
    tx_id = next(key for key, item in launch.models.items() if item['model'] == 'tx')
    prepared = launch.prepare({'document': document(ctle=CTLE).to_dict(), 'tx': {'model': tx_id, 'selections': {}}})
    job = launch.confirm({'nonce': prepared['nonce']})
    job['tx'] = dict(job['tx'], parameters_in=job['tx']['parameters_in'].replace('fir', 'adapt'))
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **k: pytest.fail('a process was started'))
    reader, writer = multiprocessing.Pipe(duplex=False)
    ami_local.worker(job, writer)
    reply = reader.recv()
    assert reply['status'] == 'error' and 'parameters passed to AMI_Init changed' in reply['message']
    assert reply['message'].endswith('nothing ran')


def test_a_build_without_the_ami_module_answers_disabled(monkeypatch):  # e.g. a compiled host that left it out
    def missing():
        raise ImportError('No module named ami_local')
    monkeypatch.setattr(main, '_ami_module', missing)
    assert main.ami_status(None) == {'enabled': False, 'reason': main.MISSING_AMI}
    with pytest.raises(SystemExit, match='does not include IBIS-AMI support'):
        main.ami_launch(main.parser().parse_args(['--allow-native-code']))
    server, thread = serve()
    try:
        assert call(server, 'GET', '/api/ami') == (200, {'enabled': False, 'reason': main.MISSING_AMI})
        assert call(server, 'POST', '/api/ami/prepare', {})[0] == 403
    finally:
        stop(server, thread)


# --- L4: the existing checks hold on the new endpoints --------------------------

@pytest.mark.parametrize('how', ['host', 'origin', 'no-token', 'wrong-token'])
def test_host_origin_and_token(launched, no_jobs, how):
    options = dict(host=dict(headers={'Host': 'evil.example:80'}), origin=dict(headers={'Origin': 'http://evil.example'}),
                   **{'no-token': dict(token=False), 'wrong-token': dict(token='x' * 43)})[how]
    for method, path, value in (('GET', '/api/ami', None), ('POST', '/api/ami/prepare', body(launched)),
                                ('POST', '/api/ami/confirm', {'nonce': 'x'})):
        assert call(launched, method, path, value, **options)[0] == 403


# --- L6: end to end, and cancel -------------------------------------------------

def test_end_to_end_equals_the_command_line(launched, kit):
    from sipi.ibis_ami_eye import ami_eye, ami_side
    doc = document(ctle=CTLE, aggressors=2)
    request = body(launched, doc=doc, selections={'Model_Specific.mode': 'adapt'})
    code, prepared = call(launched, 'POST', '/api/ami/prepare', request)
    assert code == 200, prepared
    code, started = call(launched, 'POST', '/api/ami/confirm', {'nonce': prepared['nonce']})
    assert code == 202 and started == {'status': 'running'}
    done = finish(launched)
    assert done['status'] == 'complete', done
    result = done['result']
    assert result['schema'] == 'sipi.ibis-ami-eye/1'
    assert call(launched, 'POST', '/api/ami/confirm', {'nonce': prepared['nonce']})[0] == 409  # used up
    direct = ami_eye(doc, tx=ami_side(kit, 'tx', 'tx', settings=['Model_Specific.mode=adapt']), allow_native_code=True)
    for key in ('statistical_eye', 'bit_eye'):
        for name in ('height_v', 'width_ui'):
            a, b = result['eye'][key][name], direct['eye'][key][name]
            assert abs(a - b) <= 1e-12*max(abs(a), abs(b))
    a, b = np.array(result['eye']['pulse']['response_v_per_v']), np.array(direct['eye']['pulse']['response_v_per_v'])
    assert np.max(np.abs(a - b)) <= 1e-12*np.max(np.abs(b))
    assert result['ami']['tx']['parameters_out'] == direct['ami']['tx']['parameters_out']


def _alive(pid):
    if sys.platform == 'win32':
        import ctypes
        kernel = ctypes.windll.kernel32
        handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        code = ctypes.c_ulong()
        try:
            return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259  # STILL_ACTIVE
        finally:
            kernel.CloseHandle(handle)
    import os
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    status = Path(f'/proc/{pid}/status')
    if status.exists():  # an unreaped zombie has ended
        return '\nState:\tZ' not in status.read_text()
    import subprocess
    state = subprocess.run(['ps', '-o', 'stat=', '-p', str(pid)], capture_output=True, text=True).stdout.strip()
    return bool(state) and not state.startswith('Z')


def test_cancel_ends_the_model_process(launched, tmp_path):
    pid_file = tmp_path / 'pid.txt'
    request = body(launched, selections={'Model_Specific.mode': 'hang', 'Model_Specific.pid_file': str(pid_file)})
    _, prepared = call(launched, 'POST', '/api/ami/prepare', request)
    assert call(launched, 'POST', '/api/ami/confirm', {'nonce': prepared['nonce']})[0] == 202
    deadline = time.monotonic() + 60
    while not (pid_file.exists() and pid_file.read_text().strip()) and time.monotonic() < deadline:
        time.sleep(.05)
    pid = int(pid_file.read_text())
    assert _alive(pid)
    start = time.monotonic()
    code, value = call(launched, 'POST', '/api/cancel', {})
    assert code == 200 and value['status'] == 'cancelled'
    while _alive(pid) and time.monotonic() - start < 5:
        time.sleep(.05)
    assert not _alive(pid), 'the model process outlived the cancel by 5 s'
