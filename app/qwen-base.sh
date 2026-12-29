#!/bin/sh
set -eu
cd "$(dirname "$0")"
model=Qwen3-4B-Instruct-2507-Q4_K_M.gguf
src=${1:-"$HOME/Documents/Sovereign-AI-Deliverables/bakeoff/$model"}
tmp=$(mktemp -d "${TMPDIR:?}/sai-base.XXXXXXXX")
trap 'rm -f "$tmp/$model" "$tmp/Qwen-LICENSE"; rmdir "$tmp"' EXIT
cp "$src" "$tmp/$model"
cp Qwen-LICENSE "$tmp/"
podman build --pull=never --network none --squash-all --unsetlabel org.opencontainers.image.licenses --unsetlabel license -t localhost/sai-qwen:base -f Qwen-Containerfile "$tmp"
