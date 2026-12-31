"""Loopback-only offline workbench. Run directly or as a one-file executable."""

import argparse
import json
import mimetypes
import multiprocessing
from pathlib import Path
import re
import secrets
import socket
import socketserver
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
import webbrowser

if __package__:
    from .engine import worker
else:
    from engine import worker
from sipi._validation import _json_loads  # sipi is already loaded by engine

MAX_BODY = 256 * 1024
# The COM estimate actions carry Touchstone networks in their document: its text may reach
# 8 MiB (engine.py com_controls), and a request repeats it as an escaped JSON string. They are
# posted to their own path, so the body limit follows from the path and Content-Length before
# any byte of the body is read: LARGE_BODY on LARGE_PATH (COM actions only), MAX_BODY elsewhere.
LARGE_BODY = 24 * 1024 * 1024
LARGE_PATH = '/api/com-job'
LARGE_ACTIONS = frozenset(('com-document', 'com-run', 'com-open'))
# The time limit of one calculation (user decision, 2026-12-01): fifteen minutes for width
# searches, parameter studies and yield, live or saved, and five minutes for everything else;
# the browser applies the same rule (ui/browser-transport.js limitSeconds).
LIMIT_SECONDS = 300
LONG_LIMIT_SECONDS = 900
LONG_ACTIONS = frozenset(('design', 'study'))
SAVED_ACTIONS = frozenset(('saved-analyze', 'saved-receipt', 'saved-record'))
# An idle kept-alive connection closes after this many seconds without a request.
IDLE_SECONDS = 30
LONG_SCHEMA = re.compile(r'sipi\.[a-z0-9-]*(?:design|study|yield)/\d+')


def limit_seconds(request):
    action = request.get('action') if isinstance(request, dict) else None
    if action in LONG_ACTIONS:
        return LONG_LIMIT_SECONDS
    if action in SAVED_ACTIONS and isinstance(request.get('text'), str):
        try:
            schema = json.loads(request['text']).get('schema')
        except (ValueError, AttributeError):
            schema = None   # the engine reports invalid text
        if isinstance(schema, str) and LONG_SCHEMA.fullmatch(schema):
            return LONG_LIMIT_SECONDS
    return LIMIT_SECONDS


def limit_message(seconds):
    return f"Calculation exceeded the {'fifteen' if seconds == LONG_LIMIT_SECONDS else 'five'}-minute limit."
STATIC = {'/': 'index.html', '/app.js': 'app.js', '/model.js': 'model.js',
          '/sipi-logo-dark.svg': 'sipi-logo-dark.svg', '/sipi-mark.svg': 'sipi-mark.svg',
          '/pair-preview.html': 'pair-preview.html',
          '/pair-preview.js': 'pair-preview.js',
          '/pair-preview.css': 'pair-preview.css',
          '/pair-preview-page.js': 'pair-preview-page.js',
          '/sipi.html': 'sipi.html', '/shell.js': 'shell.js',
          '/shell.css': 'shell.css', '/jobs.js': 'jobs.js', '/workspace.js': 'workspace.js', '/catalog.js': 'catalog.js', '/section-library.js': 'section-library.js', '/dimension-drawing.js': 'dimension-drawing.js', '/number-control.js': 'number-control.js', '/channel.js': 'channel.js', '/i18n.js': 'i18n.js', '/comparison.js': 'comparison.js', '/eye.js': 'eye.js', '/tdr.js': 'tdr.js', '/cost.js': 'cost.js', '/cost-table.js': 'cost-table.js', '/search-advice.js': 'search-advice.js', '/power.js': 'power.js', '/irdrop.js': 'irdrop.js', '/decap.js': 'decap.js', '/com.js': 'com.js', '/dc.js': 'dc.js', '/materials.js': 'materials.js', '/ibis.js': 'ibis.js', '/ami.js': 'ami.js',
          '/saved.html': 'saved.html', '/saved.js': 'saved.js',
          '/saved-examples.js': 'saved-examples.js',
          '/material-results.js': 'material-results.js',
          '/material-goal-form.js': 'material-goal-form.js',
          '/tables.js': 'tables.js',
          '/saved.css': 'saved.css',
          '/build-info.json': 'build-info.json',
          '/transport.js': 'transport.js', '/styles.css': 'styles.css',
          '/browser-transport.js': 'browser-transport.js',
          '/notices.txt': 'notices.txt'}


class Job:
    def __init__(self):
        self.lock = threading.RLock()
        self.process = self.connection = None
        self.started = None
        self.limit = LIMIT_SECONDS
        self.state = {'status': 'idle'}
        self.cancel_event = None  # set on cancel, so an AMI job can end its model process first

    def read(self):
        with self.lock:
            while self.process is not None and self.connection.poll():
                try:
                    message = self.connection.recv()
                    if progress := message.get('progress'):
                        prior_peak = self.state.get('progress', {}).get('peakPoints', 0)
                        progress['peakPoints'] = max(prior_peak, progress['points'])
                    self.state = message
                except EOFError:
                    self.state = {'status': 'error', 'message': 'Calculation process stopped unexpectedly.'}
                if self.state['status'] != 'running':
                    self._stop()
            if self.process is not None:
                if time.monotonic() - self.started > self.limit:
                    self.state = {'status': 'error', 'message': limit_message(self.limit)}
                    self._stop()
                elif not self.process.is_alive() and not self.connection.poll():
                    self.state = {'status': 'error', 'message': 'Calculation process stopped unexpectedly.'}
                    self._stop()
            return dict(self.state)

    def start(self, request, target=None):
        with self.lock:
            if self.read()['status'] == 'running':
                raise RuntimeError('A calculation is already running.')
            context = multiprocessing.get_context('spawn')
            self.connection, child = context.Pipe(duplex=False)
            if target is None:
                self.cancel_event = None
                self.process = context.Process(target=worker, args=(request, child), daemon=True)
            else:
                self.cancel_event = context.Event()
                self.process = context.Process(target=target, args=(request, child, self.cancel_event), daemon=True)
            self.state = {'status': 'running'}
            self.limit = limit_seconds(request)
            self.started = time.monotonic()
            try:
                self.process.start()
            except Exception:
                self.connection.close()
                self.process = self.connection = None
                self.state = {'status': 'error', 'message': 'Could not start the calculation process.'}
                raise
            finally:
                child.close()
            return self.state

    def _stop(self):
        if self.process is not None:
            if self.cancel_event is not None and self.process.is_alive():
                self.cancel_event.set()
                self.process.join(timeout=5)
            self.process.join(timeout=0.1)
            if self.process.is_alive():
                self.process.terminate()
                self.process.join(timeout=2)
            self.process.close()
            self.connection.close()
            self.process = self.connection = None

    def cancel(self):
        with self.lock:
            self._stop()
            self.state = {'status': 'cancelled'}
            return self.state


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, ui, port=0, ami=None):
        super().__init__(('127.0.0.1', port), Handler)
        self.ami = ami  # an AmiLaunch only when started with --allow-native-code; never set later
        self.ui = Path(ui).resolve()
        self.token = secrets.token_urlsafe(32)
        self.origin = f'http://127.0.0.1:{self.server_port}'
        self.job = Job()

    def server_bind(self):
        # HTTPServer.server_bind also names the server with socket.getfqdn, a reverse DNS
        # lookup the loopback server never uses; it can take tens of seconds (35 s for
        # 127.0.0.1 on a macOS CI runner) before the launch URL is printed.
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]

    def service_actions(self):
        self.job.read()  # Enforce the limit even after the browser is closed.


class Handler(BaseHTTPRequestHandler):
    # HTTP/1.1 keeps a connection open between requests, so the page's status polling (one
    # request every 350 ms during a calculation) reuses one connection instead of opening a
    # new one each time. Every response carries Content-Length (respond, headers_out; the
    # standard send_error sets it and closes). A response that leaves request bytes unread
    # closes the connection. An HTTP/1.0 request is answered as HTTP/1.0 and closed.
    protocol_version = 'HTTP/1.1'
    # Seconds an idle connection may wait for its next request before the handler closes it.
    timeout = IDLE_SECONDS

    def parse_request(self):
        parsed = super().parse_request()
        if parsed and self.request_version == 'HTTP/1.0':
            self.protocol_version = 'HTTP/1.0'
            self.close_connection = True
        return parsed

    def finish(self):
        try:
            super().finish()
        finally:
            # The connection closes after its last response (an HTTP/1.0 request, a
            # rejection, the client closing or the idle limit). Closing with an unread
            # request body can reset TCP before the client receives a rejection. Send EOF
            # first, then discard only bounded bytes/time without parsing input.
            deadline = time.monotonic() + 1.0
            remaining = 4 * MAX_BODY
            try:
                self.connection.shutdown(socket.SHUT_WR)
                while remaining:
                    timeout = deadline - time.monotonic()
                    if timeout <= 0:
                        break
                    self.connection.settimeout(timeout)
                    chunk = self.connection.recv(min(65536, remaining))
                    if not chunk:
                        break
                    remaining -= len(chunk)
            except OSError:
                pass  # A closed, aborted or stalled peer must not block cleanup.

    def log_message(self, *_args):
        pass  # Do not log tokens or user input.

    def respond(self, value, status=200):
        body = json.dumps(value, allow_nan=False).encode('utf-8')
        if status >= 400:
            # A rejection may leave the request body unread, so the connection ends here.
            self.close_connection = True
        self.send_response(status)
        if self.close_connection:
            self.send_header('Connection', 'close')
        self.headers_out('application/json', len(body))
        self.wfile.write(body)

    def headers_out(self, content_type, size):
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(size))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; connect-src 'self'; img-src 'self' data:; style-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()

    def allowed(self, api=False):
        if self.headers.get('Host') != urlsplit(self.server.origin).netloc:
            self.respond({'message': 'Invalid host.'}, 403)
            return False
        origin = self.headers.get('Origin')
        if origin is not None and origin != self.server.origin:
            self.respond({'message': 'Invalid origin.'}, 403)
            return False
        if api and not secrets.compare_digest(
                self.headers.get('Authorization', ''), 'Bearer '+self.server.token):
            self.respond({'message': 'Open the workbench from its launch URL.'}, 403)
            return False
        return True

    def do_GET(self):
        if self.headers.get('Transfer-Encoding') is not None or self.headers.get('Content-Length', '0') != '0':
            self.close_connection = True  # a GET body is never read
        path = urlsplit(self.path).path
        if not self.allowed(api=path.startswith('/api/')):
            return
        if path == '/api/job':
            self.respond(self.server.job.read())
            return
        if path == '/api/ami':
            self.respond(ami_status(self.server.ami))
            return
        if path not in STATIC:
            self.respond({'message': 'Not found.'}, 404)
            return
        target = self.server.ui / STATIC[path]
        if path == '/notices.txt' and not target.is_file():
            body = b'Development checkout. The Windows build collects exact dependency licenses and notices into this page. See workbench/THIRD_PARTY.md for the source inventory.\n'
            self.send_response(200)
            if self.close_connection:
                self.send_header('Connection', 'close')
            self.headers_out('text/plain; charset=utf-8', len(body))
            self.wfile.write(body)
            return
        if not target.is_file():
            self.respond({'message': 'Application asset is missing.'}, 404)
            return
        body = target.read_bytes()
        self.send_response(200)
        if self.close_connection:
            self.send_header('Connection', 'close')
        content_type = 'text/javascript' if target.suffix == '.js' else mimetypes.guess_type(target.name)[0]
        self.headers_out(content_type or 'application/octet-stream', len(body))
        self.wfile.write(body)

    def do_POST(self):
        if not self.allowed(api=True):
            return
        if self.headers.get('Transfer-Encoding') is not None:
            self.respond({'message': 'Transfer encoding is not supported.'}, 400)
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            length = -1
        path = urlsplit(self.path).path
        if path == LARGE_PATH and not 0 < length <= LARGE_BODY:
            self.respond({'message': 'Input exceeds the 24 MiB limit of a COM estimate or is empty.'}, 413)
            return
        if path != LARGE_PATH and not 0 < length <= MAX_BODY:
            self.respond({'message': 'Input exceeds the 256 KiB limit or is empty.'}, 413)
            return
        if self.headers.get_content_type() != 'application/json':
            self.respond({'message': 'JSON input required.'}, 415)
            return
        self.connection.settimeout(5)
        try:
            def reject(value):
                raise ValueError('Nonfinite JSON number: '+value)
            # Bounded nesting and valid Unicode; deep bodies are a 400, not a handler error.
            request = _json_loads(self.rfile.read(length), parse_constant=reject)
            if not isinstance(request, dict):
                raise ValueError('Input must be a JSON object.')
        except (ValueError, TimeoutError) as exc:
            self.respond({'message': str(exc)}, 400)
            return
        finally:
            self.connection.settimeout(self.timeout)  # back to the idle limit between requests
        if path == LARGE_PATH and request.get('action') not in LARGE_ACTIONS:
            self.respond({'message': f'Only COM estimate requests use {LARGE_PATH}.'}, 400)
            return
        if path in ('/api/job', LARGE_PATH):
            try:
                self.respond(self.server.job.start(request), 202)
            except RuntimeError as exc:
                self.respond({'message': str(exc)}, 409)
        elif path in ('/api/ami/prepare', '/api/ami/confirm'):
            self.ami_request(path, request)
        elif path == '/api/cancel':
            self.respond(self.server.job.cancel())
        elif path == '/api/shutdown':
            self.server.job.cancel()
            self.respond({'status': 'closed'})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
        else:
            self.respond({'message': 'Not found.'}, 404)

    def ami_request(self, path, request):
        if self.server.ami is None:
            self.respond({'message': ami_status(None)['reason']}, 403)
            return
        module = _ami_module()
        try:
            if path == '/api/ami/prepare':
                self.respond(self.server.ami.prepare(request))
                return
            job = self.server.ami.confirm(request)
        except module.AmiRefused as exc:
            self.respond({'message': str(exc)}, exc.status)
            return
        try:
            self.respond(self.server.job.start(job, target=module.worker), 202)
        except RuntimeError as exc:
            self.respond({'message': str(exc)}, 409)


def _ami_module():
    if __package__:
        from . import ami_local
    else:
        import ami_local
    return ami_local


MISSING_AMI = 'This program does not include IBIS-AMI support; AMI models run only in sipi gui from a regular Python installation.'


def ami_status(ami):
    """GET /api/ami: AMI runs exist only for a host started with --allow-native-code."""
    if ami is not None:
        return ami.status()
    try:
        module = _ami_module()
        return {'enabled': False, 'reason': module.unavailable_reason() or module.ENABLE_HINT}
    except ImportError:  # a build that left the AMI module (or the sipi modules it needs) out
        return {'enabled': False, 'reason': MISSING_AMI}


def parser():
    parser = argparse.ArgumentParser(description='SIPI offline workbench')
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--port', type=int, default=0)
    parser.add_argument('--allow-native-code', action='store_true',
                        help='Let this session run IBIS-AMI models named with --ami-ibs (native code with your '
                             'user rights; not a sandbox). Not stored: needed on every launch.')
    parser.add_argument('--ami-ibs', action='append', default=[], metavar='FILE.ibs',
                        help='An .ibs file whose AMI models the page may offer (repeatable, at most 16).')
    return parser


def ami_launch(args):
    """The session's AmiLaunch: only with --allow-native-code on this launch, never otherwise."""
    if not args.allow_native_code:
        return None
    try:
        module = _ami_module()
        reason = module.unavailable_reason()
    except ImportError:
        raise SystemExit('SIPI offline workbench: --allow-native-code refused: ' + MISSING_AMI) from None
    if reason:
        raise SystemExit('SIPI offline workbench: --allow-native-code refused: ' + reason)
    return module.AmiLaunch(args.ami_ibs)


def main(argv=None):
    args = parser().parse_args(argv)
    ui = Path(__file__).resolve().parent / 'ui'
    if not ui.is_dir():
        ui = Path(__file__).resolve().parent.parent / 'ui'
    ami = ami_launch(args)
    server = Server(ui, args.port, ami)
    url = server.origin+'/#token='+server.token
    print('SIPI offline workbench: '+url, flush=True)
    if ami is not None:
        print('IBIS-AMI runs are on for this session only. ' + ami.statement, flush=True)
        for item in ami.models.values():
            print(f"  {item['ibs']}: " + (item['model'] or 'not read: ' + item.get('reason', '')), flush=True)
    elif args.ami_ibs:
        print('IBIS-AMI runs are off: --ami-ibs needs --allow-native-code.', flush=True)
    print('Use Exit in the workbench or Ctrl+C here to stop.', flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        server.job.cancel()
        server.server_close()


if __name__ == '__main__':
    multiprocessing.freeze_support()
    main()
