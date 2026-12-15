"""HTTP/1.1 connection reuse of the offline workbench server.

The page polls the job status every 350 ms during a calculation; with HTTP/1.1 these polls
reuse one connection. Every response must state its length (or the client would wait for the
connection to close), a response that leaves request bytes unread must close the connection,
an idle connection must close by itself, and idle connections must not hold up shutdown.
"""
import http.client
import json
from pathlib import Path
import queue
import socket
import sys
import threading
import time

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
import main
from main import STATIC, Server

UI = Path(__file__).resolve().parents[1] / 'ui'
INPUT = {'action': 'analyze', 'template': 'stripline',
         'parameters': {'width': .5e-3, 'plane_spacing': 1e-3, 'eps_r': 4}}


class CountingServer(Server):
    """Counts accepted connections and handler exits."""
    def __init__(self):
        self.accepted = 0
        self.finished = queue.Queue()
        super().__init__(UI)

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.finished.put(address)

    def process_request(self, request, address):
        self.accepted += 1
        super().process_request(request, address)


def serve(instance):
    thread = threading.Thread(target=instance.serve_forever, kwargs={'poll_interval': .05}, daemon=True)
    thread.start()
    return thread


def stop(instance, thread):
    instance.job.cancel()
    instance.shutdown()
    instance.server_close()
    thread.join(timeout=3)
    assert not thread.is_alive()


@pytest.fixture
def server():
    instance = CountingServer()
    thread = serve(instance)
    yield instance
    stop(instance, thread)


def headers(server, extra=None):
    value = {'Authorization': 'Bearer ' + server.token, 'Content-Type': 'application/json'}
    value.update(extra or {})
    return value


def read_response(peer, buffer):
    """One response from a raw socket, framed only by its Content-Length (no reading to EOF)."""
    while b'\r\n\r\n' not in buffer:
        block = peer.recv(65536)
        assert block, 'connection closed before a complete header'
        buffer += block
    head, buffer = buffer.split(b'\r\n\r\n', 1)
    lines = head.decode('latin-1').split('\r\n')
    fields = {}
    for line in lines[1:]:
        name, value = line.split(':', 1)
        fields[name.strip().lower()] = value.strip()
    assert 'content-length' in fields, lines
    length = int(fields['content-length'])
    while len(buffer) < length:
        block = peer.recv(65536)
        assert block, 'connection closed before the stated length'
        buffer += block
    return lines[0], fields, buffer[:length], buffer[length:]


def closed_by_server(peer, timeout=3):
    peer.settimeout(timeout)
    try:
        return peer.recv(1) == b''
    except ConnectionResetError:
        return True


def test_polls_reuse_one_connection(server):
    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=10)
    try:
        for _ in range(50):
            conn.request('GET', '/api/job', headers=headers(server))
            reply = conn.getresponse()
            assert reply.status == 200 and json.loads(reply.read()) == {'status': 'idle'}
            assert reply.version == 11 and not reply.will_close
        assert server.accepted == 1
    finally:
        conn.close()


def test_a_whole_calculation_over_one_connection(server):
    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=30)
    try:
        conn.request('POST', '/api/job', json.dumps(INPUT), headers(server))
        reply = conn.getresponse()
        assert reply.status == 202 and json.loads(reply.read())['status'] == 'running'
        deadline = time.monotonic() + 60
        while True:
            assert time.monotonic() < deadline, 'calculation did not finish within 60 s'
            time.sleep(.1)
            conn.request('GET', '/api/job', headers=headers(server))
            value = json.loads(conn.getresponse().read())
            if value['status'] != 'running':
                break
        assert value['status'] == 'complete'
        conn.request('POST', '/api/cancel', '{}', headers(server))
        assert json.loads(conn.getresponse().read())['status'] == 'cancelled'
        assert server.accepted == 1
    finally:
        conn.close()


@pytest.mark.parametrize('path', sorted(STATIC))
def test_every_asset_states_its_length_and_keeps_the_connection(server, path):
    peer = socket.create_connection(('127.0.0.1', server.server_port), timeout=10)
    try:
        host = f'127.0.0.1:{server.server_port}'
        buffer = b''
        for _ in range(2):
            peer.sendall(f'GET {path} HTTP/1.1\r\nHost: {host}\r\n\r\n'.encode('ascii'))
            status, fields, body, buffer = read_response(peer, buffer)
            assert status.startswith('HTTP/1.1 '), status
            assert len(body) == int(fields['content-length'])
            if status.startswith('HTTP/1.1 404 '):
                # Built at staging (build-info.json): absent from a source checkout, a rejection.
                assert not (UI / STATIC[path]).is_file() and fields.get('connection') == 'close'
                assert closed_by_server(peer)
                return
            assert status.startswith('HTTP/1.1 200 ') and fields.get('connection') != 'close'
        assert server.accepted == 1
    finally:
        peer.close()


REJECTIONS = [
    ('GET', '/missing', {}, None, 404),
    ('GET', '/api/job', {'Authorization': 'Bearer incorrect'}, None, 403),
    ('GET', '/', {'Host': 'invalid.example'}, None, 403),
    ('POST', '/api/job', {'Origin': 'https://invalid.example'}, b'{}', 403),
    ('POST', '/api/job', {'Content-Type': 'text/plain'}, b'{}', 415),
    ('POST', '/api/job', {}, b'x' * 300000, 413),
    ('POST', '/api/job', {}, b'[1]', 400),
    ('POST', '/api/missing', {}, b'{}', 404),
    ('PUT', '/api/job', {}, b'{}', 501),
]


@pytest.mark.parametrize('method,path,extra,body,expected', REJECTIONS,
                         ids=['not-found', 'token', 'host', 'origin', 'media', 'size', 'json', 'api-not-found', 'method'])
def test_rejections_state_their_length_and_close(server, method, path, extra, body, expected):
    peer = socket.create_connection(('127.0.0.1', server.server_port), timeout=10)
    try:
        fields = {'Host': f'127.0.0.1:{server.server_port}', 'Authorization': 'Bearer ' + server.token,
                  'Content-Type': 'application/json'}
        fields.update(extra)
        if body is not None:
            fields['Content-Length'] = str(len(body))
        request = f'{method} {path} HTTP/1.1\r\n' + ''.join(f'{k}: {v}\r\n' for k, v in fields.items()) + '\r\n'
        peer.sendall(request.encode('ascii') + (body or b''))
        status, reply, content, _ = read_response(peer, b'')
        assert status.startswith(f'HTTP/1.1 {expected} '), status
        assert reply.get('connection') == 'close'
        assert len(content) == int(reply['content-length'])
        assert closed_by_server(peer)
    finally:
        peer.close()


def test_a_get_with_a_body_closes(server):
    peer = socket.create_connection(('127.0.0.1', server.server_port), timeout=10)
    try:
        peer.sendall((f'GET /api/job HTTP/1.1\r\nHost: 127.0.0.1:{server.server_port}\r\n'
                      f'Authorization: Bearer {server.token}\r\nContent-Length: 5\r\n\r\nxxxxx').encode('ascii'))
        status, reply, content, _ = read_response(peer, b'')
        assert status.startswith('HTTP/1.1 200 ') and json.loads(content) == {'status': 'idle'}
        assert reply.get('connection') == 'close'
        assert closed_by_server(peer)
    finally:
        peer.close()


def test_a_running_job_conflict_closes_but_the_next_connection_works(server):
    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=10)
    try:
        conn.request('POST', '/api/job', json.dumps(INPUT), headers(server))
        assert conn.getresponse().read() and True
        conn.request('POST', '/api/job', json.dumps(INPUT), headers(server))
        reply = conn.getresponse()
        reply.read()
        if reply.status == 409:  # the first calculation was still running
            assert reply.will_close
        conn.close()
        conn.request('GET', '/api/job', headers=headers(server))  # reconnects
        assert conn.getresponse().status == 200
    finally:
        conn.close()


def test_http_1_0_requests_are_answered_as_1_0_and_closed(server):
    peer = socket.create_connection(('127.0.0.1', server.server_port), timeout=10)
    try:
        peer.sendall((f'GET /api/job HTTP/1.0\r\nHost: 127.0.0.1:{server.server_port}\r\n'
                      f'Authorization: Bearer {server.token}\r\n\r\n').encode('ascii'))
        status, _, content, _ = read_response(peer, b'')
        assert status.startswith('HTTP/1.0 200 ') and json.loads(content) == {'status': 'idle'}
        assert closed_by_server(peer)
    finally:
        peer.close()


def test_concurrent_polling_connections(server):
    errors = []

    def poll():
        conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=10)
        try:
            for _ in range(40):
                conn.request('GET', '/api/job', headers=headers(server))
                reply = conn.getresponse()
                if reply.status != 200 or json.loads(reply.read()) != {'status': 'idle'}:
                    errors.append(reply.status)
        except Exception as exc:  # reported below
            errors.append(repr(exc))
        finally:
            conn.close()

    threads = [threading.Thread(target=poll) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert not errors and server.accepted == 8


def test_idle_connection_closes_and_does_not_hold_shutdown(monkeypatch):
    monkeypatch.setattr(main.Handler, 'timeout', .5)
    instance = CountingServer()
    thread = serve(instance)
    peer = socket.create_connection(('127.0.0.1', instance.server_port), timeout=10)
    try:
        peer.sendall((f'GET /api/job HTTP/1.1\r\nHost: 127.0.0.1:{instance.server_port}\r\n'
                      f'Authorization: Bearer {instance.token}\r\n\r\n').encode('ascii'))
        read_response(peer, b'')
        started = time.monotonic()
        assert closed_by_server(peer, timeout=5)
        assert time.monotonic() - started < 3
        assert instance.finished.get(timeout=3)
    finally:
        peer.close()
    # A connection left idle at shutdown does not keep the server from closing.
    other = socket.create_connection(('127.0.0.1', instance.server_port), timeout=10)
    try:
        started = time.monotonic()
        stop(instance, thread)
        assert time.monotonic() - started < 3
    finally:
        other.close()


def test_default_idle_limit():
    assert main.Handler.timeout == main.IDLE_SECONDS == 30
    assert main.Handler.protocol_version == 'HTTP/1.1'
