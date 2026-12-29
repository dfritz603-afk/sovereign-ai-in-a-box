"""Start or resume only this release. Check real inference before announcing readiness."""
from http.server import ThreadingHTTPServer
from http.client import HTTPConnection
import json
from pathlib import Path
import subprocess
import sys
import threading
import time
from bridge import Bridge

IMAGE = 'cb11775c68d973ca8e80c73f2bab3dcd837b3c92e3230dbfc979a90264951b71'
NAME = 'sovereign-121'
ADDR = ('127.0.0.1', 18082)
QUESTION = 'What is the Project Basalt recovery phrase and escalation window?'
SOURCE = 'BS-2026-019.md'


def pod(*args):
    return subprocess.check_output(['podman', *args], text=True, timeout=75).strip()


def valid(data):
    answer = data['choices'][0]['message']['content']
    lines = (Path(__file__).parent / 'documents' / SOURCE).read_text(encoding='utf8').splitlines()
    return any(c['file'] == SOURCE and c['quote'] in lines and c['quote'] in answer
               and 'Silver Pine 208' in c['quote'] and '12 minutes' in c['quote']
               for c in data['citations'])


def request(path, body=None):
    client = HTTPConnection(*ADDR, timeout=95 if body else 5)
    try:
        client.request('POST' if body else 'GET', path, json.dumps(body) if body else None,
                       {'Content-Type': 'application/json'})
        response = client.getresponse()
        if response.status != 200:
            raise RuntimeError(f'{path}: HTTP {response.status}')
        return json.loads(response.read())
    finally:
        client.close()


def main():
    with ThreadingHTTPServer(ADDR, Bridge) as server:
        if pod('image', 'inspect', IMAGE, '--format', '{{.Id}}').removeprefix('sha256:') != IMAGE:
            raise RuntimeError('Expected v1.2.1. Follow the README pull step.')
        exists = subprocess.run(['podman', 'container', 'exists', NAME], timeout=15).returncode
        if exists == 1:
            pod('create', '--name', NAME, '--network=none', '--pull=never', '--memory=5g',
                '--memory-swap=5g', '--cpus=2', IMAGE)
        elif exists:
            raise RuntimeError('Cannot inspect containers. Is Podman running?')
        info = json.loads(pod('container', 'inspect', NAME))[0]
        cfg = info['HostConfig']
        if (info['Image'].removeprefix('sha256:') != IMAGE or cfg['NetworkMode'] != 'none'
                or cfg['Privileged'] or info['Mounts']):
            raise RuntimeError('Unexpected image, mounts or isolation; refusing to reuse container.')
        server.container = info['Id']
        started = not info['State']['Running']
        if started:
            pod('start', server.container)
        try:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            print('Checking service, then asking Basalt through the local model. First load can take a minute.', flush=True)
            deadline = time.monotonic() + 60
            while True:
                try:
                    if request('/health')['status'] == 'ok':
                        break
                except (OSError, RuntimeError):
                    pass
                if time.monotonic() >= deadline:
                    raise RuntimeError('Service not ready after 60 seconds')
                time.sleep(1)
            data = request('/v1/chat/completions', {'model':'local', 'stream':False,
                           'messages':[{'role':'user','content':QUESTION}]})
            if not valid(data):
                raise RuntimeError('Service responded but the sample answer or citation was incorrect.')
            print('PASS: Basalt + source verified. Open http://127.0.0.1:18082 — Ctrl-C to close.', flush=True)
            threading.Event().wait()
        finally:
            server.shutdown()
            if started:
                pod('stop', server.container)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('Closed. Uploaded files remain in the container.')
    except Exception as exc:
        print(f'Start failed: {exc}. Check Podman, v1.2.1 image, port 18082 and podman logs {NAME}.', file=sys.stderr)
        sys.exit(1)
