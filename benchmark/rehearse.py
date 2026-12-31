"""Exercise the real launcher twice with headless Chromium. No visible windows."""
from pathlib import Path
import queue
import signal
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]


def rehearse(image, portable=False, *, release=False, check_briefs=False):
    lines = queue.Queue()
    if release:
        target = ['qwen.py', 'start']
    elif portable:
        target = ['portable/run.py', 'start']
    else:
        target = ['demo/start_candidate.py', image]
    cmd = [sys.executable, '-B', *target]
    with subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as proc:
        def drain():
            for line in proc.stdout:
                print(line.rstrip(), flush=True)
                lines.put(line)
            lines.put(None)
        try:
            threading.Thread(target=drain, daemon=True).start()
            deadline = time.monotonic() + 200
            while True:
                line = lines.get(timeout=max(0, deadline-time.monotonic()))
                if line is None:
                    raise RuntimeError('Launcher exited before readiness')
                if line.startswith('PASS:'):
                    break
            subprocess.run([sys.executable, '-B', 'demo/tests/live_acceptance.py', 'http://127.0.0.1:18082'], cwd=ROOT, check=True, timeout=600)
            if check_briefs:
                subprocess.run([sys.executable, '-B', 'benchmark/briefs.py', 'http://127.0.0.1:18082'],
                               cwd=ROOT, check=True, timeout=900)
        finally:
            if proc.poll() is None:
                proc.send_signal(signal.SIGINT)
            proc.wait(timeout=100)
        if proc.returncode:
            raise RuntimeError('Unclean launcher exit')
    state = subprocess.check_output(['podman','inspect','sai-rc-'+image[:16], '--format', '{{.State.Status}} {{.Image}} {{.HostConfig.NetworkMode}}'], text=True).strip()
    if state != 'exited ' + image + ' none':
        raise RuntimeError(state)
    print('Verified stopped', state, flush=True)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', help='Full expected image ID')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--portable', action='store_true')
    mode.add_argument('--release', action='store_true')
    parser.add_argument('--check-briefs', action='store_true',
                        help='Upload fictional fixtures on the final run. Use only with a fresh test library.')
    args = parser.parse_args()
    for launch in range(2):
        rehearse(args.image, portable=args.portable, release=args.release,
                 check_briefs=args.check_briefs and launch == 1)
