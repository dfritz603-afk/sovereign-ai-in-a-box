"""Offline acceptance. Run from the checkout: python3 appliance/accept.py DISK
or python3 appliance/accept.py --builder NAME (running dedicated Linux builder
with QEMU, GNU timeout and /sovereign.qcow2). Keep the transcript private.
The temporary overlay survives guest reboot, not QEMU exit.
"""
import argparse
import json
import os
from pathlib import Path
import re
import select
import subprocess
import sys
import time
import uuid

if __package__:
    from . import console
else:
    import console

SOURCE = Path(__file__).resolve().parents[1] / 'demo' / 'documents' / console.SOURCE
BANNER = 'SOVEREIGN CONSOLE | Built with Llama | '
MARK = 'Previous PASS boot: '


def boot_id(frame, previous=None):
    lines = frame.splitlines()
    # TTY reset sequences can precede the first printable console line.
    ids = [s.partition(prefix)[2] for s in lines
           for prefix in (BANNER, 'SOVEREIGN CONSOLE | Qwen | ') if prefix in s]
    if len(ids) != 1 or str(uuid.UUID(ids[0])) != ids[0]:
        raise ValueError('missing or ambiguous boot ID')
    if previous:
        markers = [s for s in lines if s.startswith(MARK)]
        if ids[0] == previous or markers != [MARK + previous]:
            raise ValueError('reboot or persisted PASS check failed')
    return ids[0]


def response(frame):
    lines = frame.splitlines()
    interfaces = [s for s in lines if s.startswith('Interfaces:')]
    if interfaces != ["Interfaces: ['lo']"]:
        raise ValueError('expected loopback only')
    payloads = [s for s in lines if s.startswith('{')]
    if len(payloads) != 1:
        return {}
    try:
        data = json.loads(payloads[0])
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def check_model(data, expect_model):
    actual = data.get('model')
    if expect_model is not None and actual != expect_model:
        raise ValueError(f'expected model {expect_model!r}, got {actual!r}')


def healthy(frame, expect_model=None):
    data = response(frame)
    if data.get('status') == 'ok':
        check_model(data, expect_model)
    return (data.get('status') == 'ok' and isinstance(data.get('model'), str)
            and bool(data['model'].strip()))


def validate(frame, boot, expect_model=None):
    data = response(frame)
    check_model(data, expect_model)
    verdicts = [s for s in frame.splitlines() if s.startswith('SOVEREIGN ')]
    if verdicts != ['SOVEREIGN PASS ' + boot]:
        raise ValueError('missing or incorrect PASS')
    try:
        if (isinstance(data['choices'][0]['message']['content'], str)
                and isinstance(data['citations'], list)
                and console.supported(data, SOURCE.read_text(encoding='utf-8'))):
            return
    except (KeyError, TypeError, IndexError, AttributeError):
        pass
    raise ValueError('invalid answer or unsupported citations')


def exercise(peer, log, timeout, retry=3, expect_model=None):
    start = time.monotonic()
    deadline = start + timeout

    def remaining():
        left = deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError('acceptance deadline expired')
        return left

    def record(data):
        log.write(data)
        log.flush()

    def event(label):
        line = '[+%.3fs] %s' % (time.monotonic() - start, label)
        record(('\n' + line + '\n').encode())
        print(line, flush=True)

    def send(cmd):
        remaining()
        event('> ' + cmd)
        peer.stdin.write((cmd + '\n').encode())
        peer.stdin.flush()

    def receive(shutdown=False):
        buf = bytearray()
        while True:
            if not select.select([peer.stdout], [], [], remaining())[0]:
                raise TimeoutError('serial timeout')
            chunk = os.read(peer.stdout.fileno(), 65536)
            if not chunk:
                if not shutdown:
                    raise ValueError('unexpected serial EOF')
                if peer.wait(timeout=remaining()) != 0:
                    raise ValueError('unclean QEMU exit')
                return
            record(chunk)
            if not shutdown:
                buf.extend(chunk)
                if len(buf) > 4194304:
                    raise ValueError('serial frame too large')
                if buf.endswith(b'sai> '):
                    return buf[:-5].decode('utf-8', 'replace')

    previous = None
    for cycle in (1, 2):
        boot = boot_id(receive(), previous)
        event('boot %d console %s' % (cycle, boot))
        attempts = 0
        while True:
            send('health')
            if healthy(receive(), expect_model):
                break
            attempts += 1
            if attempts % 5 == 0:
                send('logs')
                receive()
            if attempts >= 60:
                raise TimeoutError('Service never became healthy; see serial logs')
            time.sleep(min(retry, remaining()))
        event('healthy')
        send('test')
        frame = receive()
        try:
            validate(frame, boot, expect_model)
        except ValueError:
            send('logs')
            receive()
            raise
        event('verified ' + boot)
        previous = boot
        send('reboot' if cycle == 1 else 'poweroff')
    receive(shutdown=True)
    event('poweroff complete')


def command(disk, builder, timeout, pidfile):
    path = '/sovereign.qcow2' if builder else str(Path(disk).resolve())
    cmd = ['qemu-system-x86_64', '-machine', 'q35', '-accel', 'tcg', '-cpu', 'max',
           '-smp', '2', '-m', '5120', '-snapshot', '-drive',
           'file=' + path.replace(',', ',,') + ',format=qcow2,if=virtio',
           '-nic', 'none', '-display', 'none', '-monitor', 'none', '-serial', 'stdio']
    if not builder:
        return cmd
    # The remote watchdog survives a lost Podman client connection.
    return (['podman', 'exec', '-i', builder, 'timeout', '-k', '5', str(timeout + 10)]
            + cmd + ['-pidfile', pidfile])


def cleanup(peer, builder, pidfile):
    if builder:
        # Only signal our own QEMU, never stop the builder or kill by name.
        stop = '''p=$(cat "$1") || exit 0
        grep -Fq -- "$1" "/proc/$p/cmdline" && kill -TERM "$p"'''
        try:
            subprocess.run(['podman', 'exec', builder, 'sh', '-c', stop, 'sh', pidfile],
                           timeout=5, check=True)
        except (OSError, subprocess.SubprocessError) as exc:
            print('remote cleanup failed; watchdog remains:', exc, file=sys.stderr)
    if peer.poll() is None:
        peer.terminate()
        try:
            peer.wait(timeout=5)
        except subprocess.TimeoutExpired:
            peer.kill()
            peer.wait(timeout=5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument('disk', nargs='?')
    target.add_argument('--builder')
    parser.add_argument('--expect-model', help='exact model ID required from health and chat on both boots')
    parser.add_argument('--timeout', type=int, default=3600, help='total seconds')
    parser.add_argument('--transcript', default='accept-%s.log' % time.strftime('%Y%m%d-%H%M%S'))
    args = parser.parse_args()
    if args.timeout <= 0 or (args.builder is not None and not re.fullmatch(r'[\w][\w.-]*', args.builder)):
        parser.error('expected positive timeout and valid builder name')
    pidfile = '/tmp/accept-' + uuid.uuid4().hex + '.pid'  # builder only
    cmd = command(args.disk, args.builder, args.timeout, pidfile)
    with open(args.transcript, 'xb', opener=lambda p, flags: os.open(p, flags, 0o600)) as log:
        print('Transcript:', args.transcript, flush=True)
        peer = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT)
        try:
            exercise(peer, log, args.timeout, expect_model=args.expect_model)
        except BaseException as exc:
            try:
                cleanup(peer, args.builder, pidfile)
            finally:
                log.write(('\nFAILED: %s\n' % exc).encode())
            raise
        finally:
            peer.stdin.close()
            peer.stdout.close()


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit('Acceptance failed: ' + str(error))
