#!/bin/sh
# Build a local candidate without inheriting ambiguous aggregate licensing.
set -eu
cd "$(dirname "$0")"
image=localhost/sovereign-source:offline-review
podman build --network none --pull=never --platform linux/amd64 \
  --unsetlabel org.opencontainers.image.licenses --unsetlabel license \
  --label org.opencontainers.image.version=1.2.0-source-review \
  --label 'io.sovereign.notices=/app/licenses/' -t "$image" .
podman image inspect "$image" --format '{{json .Config.Labels}}' | python3 -c '
import json, sys
labels = json.load(sys.stdin)
if any(k in labels for k in ("org.opencontainers.image.licenses", "license")) or labels.get("io.sovereign.notices") != "/app/licenses/":
    raise SystemExit("Unexpected license metadata")'
python3 -B check_image.py "$image"
