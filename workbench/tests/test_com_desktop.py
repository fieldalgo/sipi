"""The installed app's local server and the COM estimate: request size and equality.

The three COM estimate actions are posted to /api/com-job, which takes a body of up to
24 MiB after the Host, Origin and token checks (their documents carry Touchstone
networks); the limit follows from the path and Content-Length before the body is read.
/api/job keeps the 256 KiB limit and its message, and /api/com-job takes COM actions only.
A COM run through the server gives the `sipi run` receipt of the same file byte for byte
(same platform).
"""
import http.client
import json
from pathlib import Path
import sys
import threading
import time

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from main import Server, MAX_BODY, LARGE_BODY, LARGE_PATH  # noqa: E402
from com_channels import channels, PORTS  # noqa: E402
from sipi import cli  # noqa: E402
from sipi.com_document import ComEstimateDocument, default_parameters  # noqa: E402

UI = Path(__file__).resolve().parents[1] / 'ui'
TOO_LARGE = 'Input exceeds the 256 KiB limit or is empty.'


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


def post(server, body, *, token=True, path='/api/job'):
    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=60)
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + server.token
    conn.request('POST', path, body, headers)
    response = conn.getresponse()
    data = response.read()
    conn.close()
    return response.status, json.loads(data) if data.startswith(b'{') else data


def finish(server):
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=10)
        conn.request('GET', '/api/job', headers={'Authorization': 'Bearer ' + server.token})
        value = json.loads(conn.getresponse().read())
        conn.close()
        if value['status'] != 'running':
            return value
        time.sleep(.1)
    pytest.fail('Calculation did not finish within 120 seconds')


def document_text():
    """The thru and FEXT A of com_channels.py (800 frequencies, 50 MHz apart), a small search: above 256 KiB."""
    files = channels(.3, 800)
    network = lambda name: dict(kind='touchstone', text=files[name], ports=4, port_names=PORTS)
    pairs = dict(tx=PORTS[:2], rx=PORTS[2:])
    parameters = {**default_parameters(), 'samples_per_ui': 8, 'window_ui': 512, 'pre_ui': 16,
                  'ctle_dc_gains_db': [-6., -3., 0.], 'tx_pre_values': [-.1, 0.], 'tx_post_values': [-.2, 0.],
                  'dfe_bmax': [1., 1., 1., 1.]}
    doc = ComEstimateDocument(dict(network=network('thru'), pairs=pairs), parameters=parameters,
                              fext=[dict(name='A', network=network('fext_a'), pairs=pairs)])
    return doc.dumps()


def test_a_com_run_above_256_kib_is_the_cli_receipt(server, tmp_path):
    text = document_text()
    body = json.dumps({'action': 'com-run', 'text': text}).encode('utf-8')
    assert MAX_BODY < len(body) <= LARGE_BODY
    assert post(server, body)[0] == 413, 'not on /api/job'
    status, _ = post(server, body, path=LARGE_PATH)
    assert status == 202
    done = finish(server)
    assert done['status'] == 'complete', done
    source, out = tmp_path / 'com.json', tmp_path / 'r.json'
    source.write_text(text, encoding='utf-8')
    assert cli.main(['run', str(source), '--max-input-bytes', str(8*1024*1024), '--output', str(out)]) == 0
    assert out.read_text(encoding='utf-8') == done['result']['receipt_text']


def test_other_requests_keep_the_256_kib_limit(server):
    for action in ('saved-analyze', 'eye-run', 'decap-run', 'com-run', None):
        body = json.dumps({'action': action, 'text': 'x'*(MAX_BODY+10)}).encode('utf-8')
        assert post(server, body) == (413, {'message': TOO_LARGE}), action
    body = json.dumps({'action': 'eye-run', 'text': 'x'*(MAX_BODY+10)}).encode('utf-8')
    assert post(server, body, path=LARGE_PATH) == (400, {'message': f'Only COM estimate requests use {LARGE_PATH}.'})


def test_com_requests_above_24_mib_and_without_a_token_are_refused(server):
    # Refused from Content-Length alone: no byte of the body is sent.
    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=10)
    conn.putrequest('POST', LARGE_PATH)
    for name, value in (('Content-Type', 'application/json'), ('Authorization', 'Bearer ' + server.token),
                        ('Content-Length', str(LARGE_BODY + 1))):
        conn.putheader(name, value)
    conn.endheaders()
    response = conn.getresponse()
    assert (response.status, json.loads(response.read())) == (413, {'message': 'Input exceeds the 24 MiB limit of a COM estimate or is empty.'})
    conn.close()
    small = json.dumps({'action': 'com-run', 'text': 'x'*(MAX_BODY+10)}).encode('utf-8')
    assert post(server, small, token=False, path=LARGE_PATH)[0] == 403
