"""Run sequentially on an idle x86-64 Podman engine. No pulls or network."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import time

ROOT = Path(__file__).resolve().parent
IMAGE = 'cb11775c68d973ca8e80c73f2bab3dcd837b3c92e3230dbfc979a90264951b71'
QWEN = 'Qwen3-4B-Instruct-2507-Q4_K_M.gguf'
DIGEST = '3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597'


def pod(*args, timeout=180):
    return subprocess.check_output(['podman', *args], timeout=timeout, text=True).strip()


def run(name, model, output, *, image=IMAGE, suite="cases.json"):
    packaged = name == "packaged-qwen"
    opts = []
    if name == 'qwen':
        opts = ['--env', 'SCOUT_LLM_MODEL_PATH=/app/models/' + QWEN]
    cid = pod('create', '--pull=never', '--network=none', '--memory=5g', '--memory-swap=5g',
              '--cpus=2', *([] if packaged else ['--env', 'SCOUT_LLAMA_CPP_N_CTX=4096']), *opts, image)
    try:
        if opts:
            pod('cp', str(model), cid + ':/app/models/' + QWEN, timeout=360)
        pod('cp', str(ROOT/'runner.py'), cid + ':/tmp/runner.py')
        config = json.loads(pod('inspect', cid))[0]
        if config['HostConfig']['NetworkMode'] != 'none' or config['Mounts'] or config['HostConfig']['Privileged']:
            raise RuntimeError('Not isolated')
        start = time.monotonic()
        pod('start', cid)
        health = json.loads(pod('exec', cid, 'curl', '--retry-connrefused', '--retry', '60', '--retry-delay', '1',
                                '--max-time', '4', '-fs', 'http://127.0.0.1:8080/health'))
        elapsed = round(time.monotonic()-start, 3)
        expected = QWEN if opts or packaged else 'llama-3.2-3b-instruct-q4_k_m.gguf'
        if health.get('status') != 'ok' or health.get('model') != expected:
            raise RuntimeError(health)
        print(name, health, elapsed, flush=True)
        with (ROOT/suite).open('rb') as cases:
            cmd = subprocess.run(['podman', 'exec', '-i', cid, 'python3.12', '/tmp/runner.py'],
                                 stdin=cases, stdout=subprocess.PIPE, timeout=1900)
        result = json.loads(cmd.stdout)
        result['run_info'] = dict(image=image, model=expected, start_to_health_s=elapsed,
                                  runner_exit=cmd.returncode, cases_sha256=hashlib.sha256((ROOT/suite).read_bytes()).hexdigest())
        with output.open('x') as f:
            json.dump(result, f, indent=2)
            f.write('\n')
        print('saved', output, flush=True)
    except Exception:
        subprocess.run(['podman','logs','--tail','12',cid])
        raise
    finally:
        pod('rm', '-f', cid)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('model', type=Path)
    ap.add_argument('results', type=Path)
    args = ap.parse_args()
    digest = hashlib.sha256()
    with args.model.open('rb') as f:
        for block in iter(lambda: f.read(8388608), b''):
            digest.update(block)
    if digest.hexdigest() != DIGEST:
        raise SystemExit('Unexpected Qwen artifact')
    args.results.mkdir(parents=True, exist_ok=True)
    for name in ('llama', 'qwen'):
        path = args.results / (name + '.json')
        if path.exists():
            raise SystemExit('Use a new results directory')
        run(name, args.model, path)
