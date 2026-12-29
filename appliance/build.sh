#!/bin/sh
# Run on macOS in the directory containing this script, with rootless Podman.
set -eu
cd "$(dirname "$0")"
out="$HOME/Documents/Sovereign-AI-Deliverables"
base="$out/rocky-base.qcow2"
archive="$out/sovereign.oci"
model=Qwen3-4B-Instruct-2507-Q4_K_M.gguf
model_sha=3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597
case $#:${1-} in
  0:) name=sovereign.qcow2 ;;
  1:--local-app) name=sovereign-1.2.1.qcow2 ;;
  1:--qwen) name=sovereign-qwen.qcow2 ;;
  *) echo "Usage: $0 [--local-app|--qwen]" >&2; exit 2 ;;
esac
result="$out/$name"
test -s "$archive" || { echo "Missing or empty: $archive" >&2; exit 1; }
for path in "$result" "$result.sha256" "$result.app.sha256"; do
  if [ -e "$path" ] || [ -L "$path" ]; then
    echo "Move previous output first: $path" >&2
    exit 1
  fi
done
if [ "${1-}" = --qwen ]; then
  candidate="$out/bakeoff/$model"
  test -f "$candidate" && test ! -L "$candidate" || { echo "Expected regular file: $candidate" >&2; exit 1; }
  printf '%s  %s\n' "$model_sha" "$candidate" | shasum -a 256 -c -
fi
stage=$(mktemp -d "$out/.$name.XXXXXXXX")
b=
cleanup() {
  if [ -n "$b" ]; then podman rm -f "$b" >/dev/null || echo "Check builder $b" >&2; fi
  rm -rf "$stage"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
files='__init__.py documents.py index.html retrieval.py semantic.py server.py verification.py'
if [ "$#" -eq 1 ]; then
  mkdir "$stage/app"
  for f in $files; do
    src="../app/sovereign/$f"
    test -f "$src" && test ! -L "$src" || { echo "Expected regular file: $src" >&2; exit 1; }
    cp "$src" "$stage/app/$f"
  done
  (cd "$stage/app" && shasum -a 256 $files) > "$stage/app.sha256"
fi
python3 -B -m unittest test_console
sha=4f88f4209de50813d8054ab97309e7169a580206a0c4ea04f375d36c4846d50e
if [ ! -f "$base" ]; then
  curl -fSL --retry 2 -o "$stage/base" https://download.rockylinux.org/pub/rocky/9/images/x86_64/Rocky-9-GenericCloud-Base-9.9-20261112.0.x86_64.qcow2
  printf '%s  %s\n' "$sha" "$stage/base" | shasum -a 256 -c -
  mv "$stage/base" "$base"
else
  printf '%s  %s\n' "$sha" "$base" | shasum -a 256 -c -
fi
b=$(podman run -d --platform linux/amd64 docker.io/library/debian:bookworm-slim sleep 3600)
podman exec "$b" sh -ec 'apt-get update; DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends libguestfs-tools linux-image-amd64 policycoreutils gdisk umoci skopeo'
podman exec "$b" mkdir /src
for f in partition.sh customize.sh console.py sovereign.service sovereign-console.service; do
  podman cp "./$f" "$b:/src/$f"
done
if [ "$#" -eq 1 ]; then
  podman exec "$b" mkdir /review
  for f in $files; do podman cp "$stage/app/$f" "$b:/review/$f"; done
  podman cp "$stage/app.sha256" "$b:/app.sha256"
fi
if [ "${1-}" = --qwen ]; then
  podman cp ./qwen.sh "$b:/src/qwen.sh"
  podman cp ../app/Qwen-LICENSE "$b:/src/Qwen-LICENSE"
  podman cp "$candidate" "$b:/$model"
fi
podman cp "$base" "$b:/base.qcow2"
podman cp "$archive" "$b:/image.tar"
podman exec -i "$b" sh -eu -s -- "$#" "$files" "${1-}" "$model" "$model_sha" <<'BUILD'
cd /
mkdir /oci
tar xf /image.tar -C /oci
manifest=$(skopeo inspect --format '{{.Digest}}' oci:/oci)
config=ff54a8daaee6bbf8a4e3742f5d36d836ade10690b55b6d25f4c9f6e8860e00ab
grep -q "\"config\":{[^}]*\"digest\":\"sha256:$config\"" "/oci/blobs/sha256/${manifest#sha256:}"
printf '%s  /oci/blobs/sha256/%s\n' "$config" "$config" | sha256sum -c -
umoci unpack --image "/oci:$(umoci ls --layout /oci)" /bundle
if [ "$1" = 1 ]; then
  pkg=/bundle/rootfs/app/fresh/test_agent/_vendored/scout_runtime/sovereign
  test -d "$pkg" && test "$(realpath -e "$pkg")" = "$pkg" || exit 1
  # Replace the whole package, including any stale modules or bytecode.
  rm -rf -- "$pkg"
  mkdir -m 0755 "$pkg"
  for f in $2; do install -m 0644 "/review/$f" "$pkg/$f"; done
  (cd "$pkg" && sha256sum -c /app.sha256)
fi
if [ "$3" = --qwen ]; then
  sh /src/qwen.sh /bundle/rootfs "/$4" /src/sovereign.service "$5"
  install -m 0644 /src/Qwen-LICENSE /bundle/rootfs/app/licenses/Qwen-LICENSE
  printf '%s\n' 'Candidate override: Llama GGUF removed; base notices retained for provenance. Active model: Qwen3-4B-Instruct-2507, Apache-2.0, Unsloth Q4_K_M, revision a06e946bb6b655725eafa393f4a9745d460374c9.' >> /bundle/rootfs/app/licenses/inventory.txt
  sed -i 's/Built with Llama/Qwen/' /src/console.py
fi
qemu-img convert -f qcow2 -O raw /base.qcow2 /disk.raw
sh /src/partition.sh
sh /src/customize.sh
BUILD
podman cp "$b:/sovereign.qcow2" "$stage/$name"
digest=$(podman exec "$b" sha256sum /sovereign.qcow2)
printf '%s  %s\n' "${digest%% *}" "$name" > "$stage/disk.sha256"
(cd "$stage" && shasum -a 256 -c disk.sha256)
# No-clobber publication on the same filesystem; disk appears last.
if [ "$#" -eq 1 ]; then ln "$stage/app.sha256" "$result.app.sha256"; fi
ln "$stage/disk.sha256" "$result.sha256"
ln "$stage/$name" "$result"
printf '%s  %s\n' "${digest%% *}" "$result"
