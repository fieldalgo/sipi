"""Serve a directory on loopback as `python -m http.server` does, without its reverse lookup.

    python static_server.py [PORT] --bind ADDRESS --directory DIR

The browser drivers wait for the address line this prints. `http.server`'s server names itself
with socket.getfqdn during bind, a reverse DNS lookup that took 35 s for 127.0.0.1 on the macOS
runner (Browser drivers dispatch 48795813839); this server binds the same way without it. The
request handler, protocol (HTTP/1.0), threading and the printed line are the standard module's.
"""
import argparse
import functools
import http.server
import socketserver


class Server(http.server.ThreadingHTTPServer):
    def server_bind(self):
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('port', nargs='?', type=int, default=8000)
    parser.add_argument('--bind', default='127.0.0.1')
    parser.add_argument('--directory', required=True)
    args = parser.parse_args()
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=args.directory)
    with Server((args.bind, args.port), handler) as server:
        host, port = server.socket.getsockname()[:2]
        print(f'Serving HTTP on {host} port {port} (http://{host}:{port}/) ...', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
