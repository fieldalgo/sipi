"""The drivers' static server: same address line and files as http.server, no reverse lookup."""

import http.client
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import static_server


def test_bind_makes_no_reverse_lookup(monkeypatch, tmp_path):
    def lookup(*_args):
        raise AssertionError('reverse lookup during bind')
    monkeypatch.setattr('socket.getfqdn', lookup)
    server = static_server.Server(('127.0.0.1', 0), static_server.http.server.SimpleHTTPRequestHandler)
    try:
        assert server.server_name == '127.0.0.1' and server.server_port > 0
    finally:
        server.server_close()


@pytest.mark.parametrize('name, data', [('page.html', b'<p>x</p>\r\n'), ('engine.wasm', b'\0asm\1\0\0\0')])
def test_serves_the_directory_and_prints_the_address(tmp_path, name, data):
    (tmp_path / name).write_bytes(data)
    process = subprocess.Popen([sys.executable, '-u', str(HERE / 'static_server.py'), '0', '--bind', '127.0.0.1',
                                '--directory', str(tmp_path)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        line = process.stdout.readline()
        assert line.startswith('Serving HTTP on 127.0.0.1 port ') and '(http://127.0.0.1:' in line
        port = int(line.split(' port ')[1].split()[0])
        conn = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
        conn.request('GET', '/' + name)
        response = conn.getresponse()
        assert response.status == 200 and response.read() == data
        expected = static_server.http.server.SimpleHTTPRequestHandler.extensions_map.get('.wasm') if name.endswith('.wasm') else 'text/html'
        if expected:
            assert response.getheader('Content-Type') == expected
    finally:
        process.terminate()
        process.wait(timeout=10)
