"""Foreground bridge owner; stop only a container we started."""
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
from http.client import HTTPConnection, HTTPException

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bridge import Bridge, ThreadingHTTPServer

IMAGE = 'cda75525ed5e995e9311d8d771a0a6a39a776ffa0e5f623ed127b804dafd0330'
ADDRESS = ('127.0.0.1', 18082)
ROOT = Path.home() / 'Library/Application Support/Forge-phase12b'


def target(ref='forge-phase12b', exact=False):
    try:
        data = subprocess.check_output(['podman', 'container', 'inspect', ref], timeout=10)
        item, = json.loads(data)
        host = item['HostConfig']
        status = item['State']['Status']
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as exc:
        raise SystemExit('Cannot inspect forge-phase12b; check the Podman engine and container.') from exc
    if (item['Image'] not in (IMAGE, 'sha256:' + IMAGE)
            or item.get('Name') not in ('forge-phase12b', '/forge-phase12b')
            or host.get('NetworkMode') != 'none' or host.get('Privileged') is not False
            or item.get('Mounts') != [] or host.get('Binds') or host.get('Devices')
            or host.get('PortBindings') or host.get('PublishAllPorts')
            or (item.get('NetworkSettings') or {}).get('Ports')
            or status not in ('running', 'exited', 'stopped', 'created', 'configured')
            or not re.fullmatch('[0-9a-f]{64}', item['Id'])):
        raise SystemExit('Expected the pinned, isolated forge-phase12b.')
    if exact or status == 'running':
        ram, swap, quota, period, nano = [host.get(k) or 0 for k in
            ('Memory', 'MemorySwap', 'CpuQuota', 'CpuPeriod', 'NanoCpus')]
        cpu = quota or nano
        if (not 0 < ram <= swap <= 5<<30 or not cpu
                or (quota and not 0 < quota <= 2*period)
                or (nano and not 0 < nano <= 2000000000)
                or (exact and (ram != 5<<30 or (quota and quota != 2*period)
                               or (nano and nano != 2000000000)))):
            raise SystemExit('Cannot verify 5g memory, 5g total memory+swap and 2 CPU limits.')
    return item['Id'], status


def healthy():
    client = HTTPConnection(*ADDRESS, timeout=2)
    try:
        client.request('GET', '/health')
        return client.getresponse().status == 200
    except (OSError, HTTPException):
        return False
    finally:
        client.close()


def podman(action, *args):
    try:
        subprocess.run(['podman', action, *args], timeout=60, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(f'Podman {action} failed: {exc}') from exc


def serve(stop):
    container, status = target()
    if status == 'running':
        return bridge(stop, container)
    podman('update', '--memory', '5g', '--memory-swap', '5g', '--cpus', '2', container)
    if target(container, exact=True) != (container, status):
        raise SystemExit('Container changed during update; refusing to start.')
    podman('start', container)
    try:
        bridge(stop, container)
    finally:
        podman('stop', container)


def bridge(stop, container):
    with ThreadingHTTPServer(ADDRESS, Bridge) as server:
        server.container = container
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for _ in range(30):
                if stop.exists():
                    return
                if healthy():
                    break
                time.sleep(1)
            else:
                raise SystemExit('Bridge health check timed out.')
            print('Keep this window open. Stop.command ends this launcher session.')
            subprocess.run(['open', 'http://127.0.0.1:18082/'], timeout=10, check=True)
            while not stop.exists():
                time.sleep(0.25)
        finally:
            server.shutdown()
            worker.join()


def main(action):
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    stop = ROOT / 'stop'
    with (ROOT / 'lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            if action == 'stop':
                stop.touch()
                print('Stop requested.')
            else:
                print('Launcher already active.')
            return
        if action == 'start':
            stop.unlink(missing_ok=True)
            serve(stop)
        else:
            print('No launcher active.')


if __name__ == '__main__':
    main(sys.argv[1])
