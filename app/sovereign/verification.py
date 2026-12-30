"""Live checks for the isolated Linux demo."""
import hashlib
import json
import os
import platform
import socket
import time
from datetime import datetime, timezone
from http.client import HTTPConnection
from pathlib import Path

PINS = {
    'llama-3.2-3b-instruct-q4_k_m.gguf': 'dde5aa3fc5ffc17176b5e8bdc82f587b24b2678c6c66101bf7da77af9f7ccdff',
    'Qwen3-4B-Instruct-2507-Q4_K_M.gguf': '3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597',
}
SOURCE = 'GR-2026-042.md'
QUESTION = 'What is the Project Granite recovery phrase and escalation window?'


def _hash():
    path = Path(os.environ['SCOUT_LLM_MODEL_PATH'])
    if not path.is_file():
        raise FileNotFoundError
    digest = hashlib.sha256()
    deadline = time.monotonic() + 15
    with path.open('rb') as stream:
        while block := stream.read(1024 * 1024):
            if time.monotonic() > deadline:
                raise TimeoutError
            digest.update(block)
    value = digest.hexdigest()
    return value == PINS.get(path.name), value


def _semantic():
    directory = os.environ.get('SCOUT_BGE_DIR')
    if not directory:
        return None, 'SCOUT_BGE_DIR not configured'
    from .semantic import _load
    _load(directory)
    return True, 'BGE loaded'


def _chat(root, port):
    path = root / SOURCE
    if path.is_symlink() or not path.is_file():
        return None, 'Missing regular file: ' + SOURCE
    from .server import ANSWER_SECONDS
    conn = HTTPConnection('127.0.0.1', port, timeout=ANSWER_SECONDS + 5)
    try:
        body = json.dumps({'sample_source': SOURCE, 'messages': [{'role': 'user', 'content': QUESTION}]})
        conn.request('POST', '/v1/chat/completions', body, {'Content-Type': 'application/json'})
        response = conn.getresponse()
        if response.status != 200:
            return False, f'Chat HTTP {response.status}'
        data = json.loads(response.read(65536))
    finally:
        conn.close()
    with path.open('rb') as stream:
        lines = stream.read(65536).decode().splitlines()
    answer = data['choices'][0]['message']['content']
    for i, citation in enumerate(data['citations'], 1):
        quote = citation['quote']
        if (citation['file'] == SOURCE and citation['page'] == 1 and quote in lines
                and 'Copper Falcon 731' in quote and '47 minutes' in quote
                and f'{quote} [{i}]' in answer):
            return True, f'{SOURCE}: {quote}'
    return False, 'No matching Granite answer and source citation'


def verify(root, port):
    checks = []

    def check(name, probe):
        try:
            ok, detail = probe()
            state = {True: 'pass', False: 'fail', None: 'unavailable'}[ok]
        except Exception as exc:
            state = 'unavailable' if isinstance(exc, (OSError, ImportError, AttributeError)) else 'fail'
            detail = type(exc).__name__
        checks.append(dict(name=name, status=state, detail=detail))

    def interfaces():
        names = sorted(name for _, name in socket.if_nameindex())
        return (names == ['lo'] if names else None), ', '.join(names) or 'No interfaces reported'

    system = platform.system()
    check('OS', lambda: (system == 'Linux' if system else None, system or 'Unknown'))
    check('Network interfaces', interfaces)
    check('GGUF SHA-256', _hash if os.getenv('SCOUT_LLM_MODEL_PATH') else
          lambda: (None, 'SCOUT_LLM_MODEL_PATH not configured'))
    check('Semantic readiness', _semantic)
    check('Granite chat and citation', lambda: _chat(root, port))
    return dict(checks=checks, timestamp=datetime.now(timezone.utc).isoformat())
