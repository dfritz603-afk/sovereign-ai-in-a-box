#!/bin/sh
set -eu
cd "$(dirname "$0")"
name=localhost/sai-qwen:candidate
podman build --network none --pull=never -f Qwen-app.Containerfile -t "$name" .
python3 -B check_image.py "$name"
podman run --rm --network none --pull=never --entrypoint python3.12 "$name" -B -c '
from pathlib import Path
from test_agent._vendored.scout_runtime.sovereign.verification import _hash
import os
assert os.getuid() != 0
assert list(Path("/app/models").glob("*.gguf")) == [Path("/app/models/Qwen3-4B-Instruct-2507-Q4_K_M.gguf")]
assert _hash()[0]
assert Path("/app/licenses/Qwen-LICENSE").is_file()'
