"""Real loopback lifecycle, input contract, engine equality and process cancellation."""

import http.client
import json
from pathlib import Path
import sys
import threading
import time

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import execute
from main import Server
import sipi
# v1 results fixed: the workbench builds v1 template boxes (sipi.templates.box_rule, 2026-11-28).
from sipi._template_registry import _pinned_v1

UI = Path(__file__).resolve().parents[1] / 'ui'
INPUT = {'action': 'analyze', 'template': 'stripline',
         'parameters': {'width': .5e-3, 'plane_spacing': 1e-3, 'eps_r': 4}}


@pytest.fixture
def server():
    server = Server(UI)
    thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': .05}, daemon=True)
    thread.start()
    yield server
    server.job.cancel()
    server.shutdown()
    server.server_close()
    thread.join(timeout=3)


def call(server, method, path, value=None, *, authenticated=True, headers=None):
    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=10)
    data = None if value is None else json.dumps(value)
    hdr = {'Content-Type': 'application/json'}
    if authenticated:
        hdr['Authorization'] = 'Bearer ' + server.token
    hdr.update(headers or {})
    conn.request(method, path, data, hdr)
    response = conn.getresponse()
    body = response.read()
    status = response.status
    conn.close()
    return status, json.loads(body) if body.startswith(b'{') else body


def finish(server):
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        code, value = call(server, 'GET', '/api/job')
        assert code == 200
        if value['status'] != 'running':
            return value
        time.sleep(.1)
    pytest.fail('Calculation did not finish within 60 seconds')


def test_server_starts_without_a_reverse_lookup(monkeypatch):
    # HTTPServer.server_bind names the server with socket.getfqdn, a reverse lookup that took
    # 35 s for 127.0.0.1 on the macOS runner (Browser drivers dispatch 48795813839). The
    # loopback server needs no host name, so it must not wait for one.
    def lookup(*_args):
        raise AssertionError('reverse lookup during server start')
    monkeypatch.setattr('socket.getfqdn', lookup)
    server = Server(UI)
    try:
        assert server.server_name == '127.0.0.1'
        assert server.origin == f'http://127.0.0.1:{server.server_port}'
    finally:
        server.server_close()


def test_interactive_job_reports_the_requested_mesh_and_releases_its_policy(monkeypatch):
    import engine
    from sipi import _mesh_progress

    def evaluate(request, **kwargs):
        settings = _mesh_progress.mesh_options()
        assert settings['max_points'] is None
        with _mesh_progress.mesh_evaluation('refinement', 0.00046):
            settings['on_progress'](21, 300001)
            _mesh_progress.notify('field-solve', 300001)
        raise ValueError('calculation interrupted')

    events = []
    monkeypatch.setattr(engine, 'execute', evaluate)
    with pytest.raises(ValueError, match='interrupted'):
        engine.execute_interactive({'action': 'design'}, events.append)
    assert [(e['stage'], e['iteration']) for e in events] == [('meshing', 21), ('field-solve', None)]
    assert all(e['evaluation'] == 'refinement' and e['parameter'] == .00046
               and e['points'] == 300001 for e in events)
    assert _mesh_progress.mesh_options() == {}


def test_interactive_job_carries_its_point_limit(monkeypatch):
    import engine
    from sipi import _mesh_progress
    seen = []

    def evaluate(request, **kwargs):
        seen.append(_mesh_progress.mesh_options()['max_points'])
        return {}

    monkeypatch.setattr(engine, 'execute', evaluate)
    engine.execute_interactive({'action': 'design'}, lambda event: None)
    engine.execute_interactive({'action': 'analyze'}, lambda event: None, max_points=300000)
    assert seen == [None, 300000]
    assert _mesh_progress.mesh_options() == {}


def test_interactive_point_limit_reaches_the_mesher():
    import engine
    from meshine import MeshSizeLimitError
    events = []
    # The same request meshes without a limit and stops at a limit below its point count.
    result = engine.execute_interactive(INPUT, events.append)
    points = max(e['points'] for e in events if e['stage'] == 'field-solve')
    assert result['line']
    with pytest.raises(MeshSizeLimitError):
        engine.execute_interactive(INPUT, lambda event: None, max_points=points // 2)


def test_browser_worker_keeps_the_300000_point_limit():
    # User decision 2026-12-15: interactive jobs in the browser keep meshine's limit;
    # the desktop application runs them without it (execute_interactive's default).
    worker = (UI / 'worker.js').read_text(encoding='utf-8')
    assert worker.count('execute_interactive(') == 1
    assert 'record_provider=_sipi_browser_record, max_points=300000)' in worker


def test_local_assets_and_api_authorization(server):
    assert call(server, 'GET', '/', authenticated=False)[0] == 200
    for path in ('/api/job', '/api/cancel', '/api/shutdown'):
        method = 'GET' if path == '/api/job' else 'POST'
        assert call(server, method, path, {} if method == 'POST' else None, authenticated=False)[0] == 403
    assert call(server, 'GET', '/', headers={'Host': 'evil.example'})[0] == 403
    assert call(server, 'POST', '/api/job', INPUT, headers={'Origin': 'https://evil.example'})[0] == 403
    assert call(server, 'POST', '/api/job', INPUT, headers={'Origin': 'null'})[0] == 403
    assert call(server, 'GET', '/../desktop/main.py')[0] == 404
    assert call(server, 'POST', '/api/job', {'x': 'x' * 270000})[0] == 413


def test_spawned_calculation_matches_native_and_roundtrips(server):
    assert call(server, 'POST', '/api/job', INPUT)[0] == 202
    assert call(server, 'POST', '/api/job', INPUT)[0] == 409
    completed = finish(server)
    assert completed['status'] == 'complete', completed
    result = completed['result']
    expected = sipi.stripline(**INPUT['parameters']).analyze()
    assert result['line']['z0'] == pytest.approx(expected.z0, rel=1e-12)
    assert result['line']['C'] == expected.C.tolist()
    assert set(result['document']['mesh']) == {'edge_size', 'far_size', 'grade', 'min_angle'}
    restored = execute({'action': 'analyze', 'document_text': json.dumps(result['document'])})
    assert restored['line'] == result['line']


def test_invalid_input_has_error_state_and_can_recover(server):
    bad = {**INPUT, 'parameters': {**INPUT['parameters'], 'width': -1}}
    assert call(server, 'POST', '/api/job', bad)[0] == 202
    result = finish(server)
    assert result['status'] == 'error'
    assert result['type'] == 'ValueError'
    assert call(server, 'POST', '/api/job', {**INPUT, 'action': 'document'})[0] == 202
    assert finish(server)['status'] == 'complete'


def test_cancellation_reaps_process_and_allows_another_job(server):
    assert call(server, 'POST', '/api/job', INPUT)[0] == 202
    process = server.job.process
    pid = process.pid
    assert pid is not None
    assert call(server, 'POST', '/api/cancel', {})[1]['status'] == 'cancelled'
    assert server.job.process is None
    with pytest.raises(ValueError, match='closed'):
        process.is_alive()
    assert call(server, 'POST', '/api/job', {**INPUT, 'action': 'document'})[0] == 202
    assert finish(server)['status'] == 'complete'


def post_raw(server, body):
    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=10)
    conn.request('POST', '/api/job', body.encode('utf-8'), {
        'Content-Type': 'application/json', 'Authorization': 'Bearer ' + server.token})
    response = conn.getresponse()
    value = json.loads(response.read())
    conn.close()
    return response.status, value


@pytest.mark.parametrize('body,message', [
    ('{"x":' + '[' * 100000 + ']' * 100000 + '}', 'nesting is too deep'),
    ('{"x":' + '[' * 40 + ']' * 40 + '}', 'directly nested arrays'),
    ('{"x":' + '{"a":' * 70 + '1' + '}' * 70 + '}', 'nests deeper than 64'),
    ('{"x":"\\ud800"}', 'unpaired surrogates'),
], ids=['parser-recursion', 'array-dimensions', 'object-depth', 'unpaired-surrogate'])
def test_request_body_nesting_and_unicode_are_bad_requests(server, body, message):
    status, value = post_raw(server, body)
    assert status == 400 and message in value['message'], value
    assert call(server, 'GET', '/api/job') == (200, {'status': 'idle'})


def test_import_rejects_duplicate_keys_and_nonfinite_values():
    for raw in ('{"schema":1,"schema":2}', '{"schema":NaN}'):
        with pytest.raises(ValueError):
            execute({'action': 'document', 'document_text': raw})


@pytest.mark.parametrize('name,parameters', [
    ('microstrip', {'width': .5e-3, 'substrate_height': 1e-3, 'eps_r': 4}),
    ('coupled_microstrip', {'width': .5e-3, 'gap': .2e-3, 'substrate_height': 1e-3, 'eps_r': 4}),
    ('grounded_coplanar', {'width': .5e-3, 'gap': .2e-3, 'ground_width': 1e-3, 'substrate_height': 1e-3, 'eps_r': 4}),
])
def test_adapter_templates_match_native(name, parameters):
    options = dict(edge_size=5e-6, far_size=.5e-3, grade=.2)
    result = execute({'action': 'analyze', 'template': name, 'parameters': parameters, 'mesh': options})
    native = _pinned_v1(getattr(sipi, name))(**parameters).analyze(**options)
    assert result['line']['C'] == native.C.tolist()
    assert result['line']['L'] == native.L.tolist()


def test_a_running_job_stops_at_its_own_time_limit(monkeypatch):
    """A width search or study gets fifteen minutes, any other calculation five; the
    limit is read from the request when the job starts (main.limit_seconds)."""
    import main

    class Process:
        def __init__(self, *args, **kwargs): self.alive = True
        def start(self): pass
        def is_alive(self): return self.alive
        def join(self, timeout=None): pass
        def terminate(self): self.alive = False
        def close(self): pass

    class Connection:
        def poll(self): return False
        def close(self): pass

    class Context:
        def Pipe(self, duplex): return Connection(), Connection()
        def Process(self, **kwargs): return Process()

    monkeypatch.setattr(main.multiprocessing, 'get_context', lambda method: Context())
    clock = [1000.]
    monkeypatch.setattr(main.time, 'monotonic', lambda: clock[0])
    for request, limit, message in (({'action': 'design'}, 900, 'Calculation exceeded the fifteen-minute limit.'),
                                    (INPUT, 300, 'Calculation exceeded the five-minute limit.')):
        job = main.Job()
        assert job.start(request) == {'status': 'running'}
        assert job.limit == limit
        clock[0] += limit - 1
        assert job.read() == {'status': 'running'}
        clock[0] += 2
        assert job.read() == {'status': 'error', 'message': message}
