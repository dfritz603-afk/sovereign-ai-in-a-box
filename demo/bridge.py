"""Loopback-only HTTP bridge to an unpublished Podman service."""
import argparse
import json
import re
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Bridge(BaseHTTPRequestHandler):
    timeout = 95

    def do_GET(self):
        if self.path not in ('/', '/health', '/status', '/v1/models'):
            return self.send_error(404)
        self.relay(None)

    def do_POST(self):
        if self.path not in ('/documents', '/v1/chat/completions', '/verify', '/preview', '/remove'):
            return self.send_error(404)
        if self.headers.get_content_type() != 'application/json':
            return self.send_error(415)
        lengths = self.headers.get_all('Content-Length', [])
        if 'Transfer-Encoding' in self.headers or len(lengths) != 1 or not re.fullmatch('[0-9]{1,10}', lengths[0]):
            return self.send_error(400)
        size = int(lengths[0])
        if size > (7 * 1024 * 1024 if self.path == '/documents' else 1048576):
            return self.send_error(413)
        body = self.rfile.read(size)
        try:
            if len(body) != size or not isinstance(json.loads(body.decode()), dict):
                return self.send_error(400)
        except (ValueError, RecursionError):
            return self.send_error(400)
        self.relay(body)

    def relay(self, body):
        cmd = ['podman', 'exec', '-i', self.server.container, 'curl', '-q', '-sS',
               '--noproxy', '*', '--max-time', '85', '-w', '\n%{http_code}']
        if body is not None:
            cmd.extend(['-H', 'Content-Type: application/json', '--data-binary', '@-'])
        cmd.append('http://127.0.0.1:8080' + self.path)
        try:
            result = subprocess.run(cmd, input=body or b'', capture_output=True, check=True, timeout=90)
            data, code = result.stdout.rsplit(b'\n', 1)
            status = int(code)
            if not 200 <= status <= 599:
                raise ValueError
        except subprocess.TimeoutExpired:
            return self.send_error(504)
        except (OSError, subprocess.CalledProcessError, ValueError):
            return self.send_error(502)
        self.send_response(status)
        self.send_header('Content-Type', 'text/html; charset=utf-8' if self.path == '/' else 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', default='forge-sovereign')
    name = parser.parse_args().name
    if not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_.-]*', name):
        parser.error('Invalid container name')
    with ThreadingHTTPServer(('127.0.0.1', 18082), Bridge) as server:
        server.container = name
        server.serve_forever()
