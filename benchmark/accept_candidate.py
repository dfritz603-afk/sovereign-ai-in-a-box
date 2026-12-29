"""Grade a packaged model; never inject a model or modify runtime settings."""
import json
import sys
from pathlib import Path
from compare import pod, run, QWEN, DIGEST


def validate_image(image, *, running=False):
    check = '''
from pathlib import Path
import os, hashlib, sys
root = Path('/app/models')
expected = root / sys.argv[1]
files = [p for p in root.rglob('*') if p.suffix.lower() == '.gguf']
if (files != [expected] or not expected.is_file() or expected.is_symlink()
        or str(expected) != os.environ.get('SCOUT_LLM_MODEL_PATH')):
    raise SystemExit('Wrong model inventory or path')
with expected.open('rb') as stream:
    print(hashlib.file_digest(stream, 'sha256').hexdigest())
'''
    prefix = (['exec', image, 'python3.12'] if running else
              ['run', '--rm', '--pull=never', '--network=none', '--entrypoint', 'python3.12', image])
    digest = pod(*prefix, '-B', '-c', check, QWEN)
    if digest != DIGEST:
        raise SystemExit('Unexpected model checksum')

if __name__ == '__main__':
    image = pod('image', 'inspect', sys.argv[1], '--format', '{{.Id}}')
    validate_image(image)
    out = Path(sys.argv[2])
    out.mkdir(exist_ok=False, parents=True)
    ok = True
    for suite in ('cases.json', 'holdout.json'):
        path = out/suite
        run('packaged-qwen', None, path, image=image, suite=suite)
        d = json.loads(path.read_text())
        print(suite, d['passed'], '/', d['total'], d['latency_seconds'], flush=True)
        ok &= (d['ok'] and d['interfaces'] == ['lo'] and d['run_info']['runner_exit'] == 0
               and all(r['model'] == QWEN for r in d['results']))
    sys.exit(0 if ok else 1)
