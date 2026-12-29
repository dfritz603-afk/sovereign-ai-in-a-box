"""Build locally while online; launch offline with the existing verified bridge."""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CACHE = Path.home() / '.cache/sai-local'
BASE = {'amd64': '7b2eba7b6bf1c5c93f343c5f03a582e4e32ffd7c19187010c6aa2a848bce295a',
        'arm64': '62af9d85cf346903e6af13c423d0b63689d206193e3597326e6f5a11ffc16977'}
BGE = 'https://huggingface.co/BAAI/bge-small-en-v1.5/resolve/5c38ec7c405ec4b44b94cc5a9bb96e735b38267a/'
Q = 'Qwen3-4B-Instruct-2507-Q4_K_M.gguf'
ASSETS = {
    Q: ('https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/' + Q,
        '3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597'),
    'bge-small-en-v1.5.onnx': (BGE + 'onnx/model.onnx', '828e1496d7fabb79cfa4dcd84fa38625c0d3d21da474a00f08db0f559940cf35'),
    'tokenizer.json': (BGE + 'tokenizer.json', 'd241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66')}


def check_host(arch, memory, cpus):
    if arch not in BASE or (platform.machine() in ('arm64', 'aarch64') and arch != 'arm64'):
        raise RuntimeError('Use a native arm64 or amd64 Podman engine. Do not force emulation.')
    if int(memory) < 7 * 1024**3 or int(cpus) < 2:
        raise RuntimeError('Allocate at least 8192 MiB and 2 CPUs to Podman, restart the machine, then retry.')
    return arch


def preflight():
    if sys.version_info < (3, 9) or not shutil.which('podman'):
        raise RuntimeError('Install Python 3.9+ and Podman first. See portable/README.md.')
    info = subprocess.check_output(['podman', 'info', '--format', '{{.Host.Arch}} {{.Host.MemTotal}} {{.Host.CPUs}}'], text=True, timeout=45)
    arch = check_host(*info.split())
    print('Podman:', arch, '· native Linux CPU build', flush=True)
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(('127.0.0.1', 18082))
    return arch


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''):
            h.update(b)
    return h.hexdigest()


def fetch(path, url, expected):
    print('Checking', path.name, flush=True)
    if path.exists() and digest(path) == expected:
        return
    with tempfile.TemporaryDirectory(dir=path.parent) as d:
        out = Path(d) / 'download'
        subprocess.run(['curl', '-q', '--proto', '=https', '-fL', '--retry', '3', '--max-time', '1800', '-o', str(out), url], check=True)
        if digest(out) != expected:
            raise RuntimeError('Checksum mismatch: ' + path.name + '. Check network or download proxy and retry.')
        out.replace(path)


def setup(arch, state, *, distribution=False):
    cache = CACHE / 'models'
    cache.mkdir(parents=True, exist_ok=True)
    for name, (url, sha) in ASSETS.items():
        fetch(cache/name, url, sha)
    runtime = 'localhost/sai-dist:runtime' if distribution else 'localhost/sai-native:runtime'
    rocky = 'docker.io/rockylinux/rockylinux@sha256:' + BASE[arch]
    print('Building the CPU runtime. Compilation may be quiet for several minutes.', flush=True)
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        shutil.copy(HERE/'Runtime', root)
        if distribution:
            recipe = root/'Runtime'
            source = recipe.read_text().replace('FROM ${ROCKY}', 'FROM ${ROCKY} AS builder')
            flags = '-DGGML_NATIVE=OFF ' + ('-DGGML_CPU_ARM_ARCH=armv8-a' if arch == 'arm64' else '-DGGML_AVX=ON -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON -DGGML_AVX512=OFF')
            if source.count('-DGGML_NATIVE=ON') != 1:
                raise RuntimeError('Unexpected CPU flags')
            recipe.write_text(source.replace('-DGGML_NATIVE=ON', flags) + """
FROM ${ROCKY}
RUN dnf -y --setopt=install_weak_deps=False install python3.12 libgomp libstdc++ && dnf clean all
COPY --from=builder /usr/local/ /usr/local/
RUN python3.12 -c 'import llama_cpp,onnxruntime,tokenizers,pypdf'
""")
        subprocess.run(['podman', 'build', '--build-arg', 'ROCKY='+rocky, '-t', runtime, '-f', str(root/'Runtime'), d], check=True)
        (root/'models').mkdir()
        for name in ASSETS:
            shutil.copyfile(cache/name, root/'models'/name)
        (root/'checksums').write_text(''.join(f'{sha}  models/{n}\n' for n, (_, sha) in ASSETS.items()))
        for folder in ('licenses', 'sovereign', 'documents'):
            (root/folder).mkdir()
        for p in [ROOT/'app/Qwen-LICENSE', ROOT/'release/1.2.0/Forge-Runtime-LICENSE', ROOT/'release/1.2.0/Tokenizers-LICENSE']:
            shutil.copy(p, root/'licenses')
        for name in ('__init__.py','documents.py','retrieval.py','semantic.py','server.py','verification.py','index.html'):
            shutil.copy(ROOT/'app/sovereign'/name, root/'sovereign')
        for name in ('GR-2026-042.md', 'BS-2026-019.md'):
            shutil.copy(ROOT/'demo/documents'/name, root/'documents')
        for name in ('serve.py', 'Image'):
            shutil.copy(HERE/name, root)
        extra = []
        if distribution:
            for name in ('BGE-LICENSE', 'llama.cpp-LICENSE', 'NOTICE'):
                shutil.copy(ROOT/'release/1.3.0'/name, root/'licenses')
            extra = ['--unsetlabel','license','--unsetlabel','org.opencontainers.image.licenses']
            recipe = root/'Image'
            recipe.write_text(recipe.read_text().replace('USER 10001:10001', """RUN rpm -qa --qf '%{NAME} %{VERSION}-%{RELEASE} %{ARCH} %{SOURCERPM} %{LICENSE}\\n' | sort > licenses/rpm.txt
RUN python3.12 -c 'import importlib.metadata as m; print(*sorted({d.name+"=="+d.version for d in m.distributions()}),sep=chr(10))' > licenses/python.txt
LABEL org.opencontainers.image.title="Sovereign AI in a Box" org.opencontainers.image.version="1.3.0" org.opencontainers.image.authors="Dan Fritz" org.opencontainers.image.source="https://github.com/dfritz603-afk/sovereign-ai-in-a-box" org.opencontainers.image.vendor="Dan Fritz" io.sovereign.notices="/app/licenses/" name="sovereign-ai-in-a-box" version="1.3.0" vendor="Dan Fritz" summary="Qwen local document Q&A on Rocky Linux"
USER 10001:10001"""))
        subprocess.run(['podman','build',*extra,'--pull=never','--network=none','--build-arg','RUNTIME='+runtime,'--iidfile',str(root/'id'),'-f',str(root/'Image'),d], check=True)
        image = (root/'id').read_text().strip().removeprefix('sha256:')
        if not re.fullmatch('[0-9a-f]{64}', image):
            raise RuntimeError('Missing build ID')
        subprocess.run(['podman','run','--rm','--network=none','--pull=never','--entrypoint','sha256sum',image,'-c','checksums'], check=True)
        state.with_suffix('.new').write_text(image+'\n')
        state.with_suffix('.new').replace(state)
        print('Prepared', image, '· Disconnect now, then run python3 portable/run.py start')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['check','setup','start'])
    action = parser.parse_args().action
    arch = preflight()
    state = CACHE / (arch + '.id')
    if action == 'setup':
        setup(arch, state)
    elif action == 'start':
        if not state.exists():
            raise RuntimeError('Run python3 portable/run.py setup online first.')
        image = state.read_text().strip()
        if not re.fullmatch('[0-9a-f]{64}', image):
            raise RuntimeError('Invalid saved image ID. Repeat setup.')
        print('Container: sai-rc-' + image[:16], flush=True)
        os.execv(sys.executable, [sys.executable,'-B',str(ROOT/'demo/start_candidate.py'),image])


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, OSError, subprocess.SubprocessError) as e:
        sys.exit(f'{e}\nCheck Podman, port 18082 and portable/README.md.')
