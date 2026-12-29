"""Check the entire app tree and runtime import location without starting inference."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import uuid

SOURCE = Path(__file__).resolve().parent / 'sovereign'
PROBE = '''
import hashlib, json
from pathlib import Path
from test_agent._vendored.scout_runtime.sovereign import server
root = Path('/app/fresh/test_agent/_vendored/scout_runtime/sovereign')
assert Path(server.__file__).resolve() == root / 'server.py'
print(json.dumps({f.relative_to(root).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
                  for f in root.rglob('*') if f.is_file()}))
'''


def check(image):
    expected = {f.relative_to(SOURCE).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
                for f in SOURCE.rglob('*') if f.is_file() and '__pycache__' not in f.parts}
    actual = json.loads(subprocess.check_output([
        'podman', 'run', '--rm', '--network', 'none', '--pull', 'never',
        '--name', 'sovereign-check-' + uuid.uuid4().hex, image, 'python3.12', '-B', '-c', PROBE]))
    if expected != actual:
        changed = sorted(k for k in expected.keys() | actual.keys() if expected.get(k) != actual.get(k))
        raise SystemExit('Image/source mismatch: ' + ', '.join(changed))
    for name, digest in sorted(actual.items()):
        print(digest, name)


if __name__ == '__main__':
    check(sys.argv[1])
