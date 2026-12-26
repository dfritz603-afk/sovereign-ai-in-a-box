#!/bin/sh
set -eu
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:/opt/podman/bin"
cd "$(dirname "$0")"
exec python3 -B launcher.py start
