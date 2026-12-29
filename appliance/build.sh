#!/bin/sh
# Run on macOS in the directory containing this script, with rootless Podman.
set -eu
cd "$(dirname "$0")"
out="$HOME/Documents/Sovereign-AI-Deliverables"
base="$out/rocky-base.qcow2"
archive="$out/sovereign.oci"
result="$out/sovereign.qcow2"
test -s "$archive"
test ! -e "$result" || { echo 'Move the previous disk first.' >&2; exit 1; }
python3 -B -m unittest test_console
if [ ! -f "$base" ]; then
  curl -fSL --retry 2 -o "$base" https://download.rockylinux.org/pub/rocky/9/images/x86_64/Rocky-9-GenericCloud-Base-9.9-20261112.0.x86_64.qcow2
fi
sha=4f88f4209de50813d8054ab97309e7169a580206a0c4ea04f375d36c4846d50e
printf '%s  %s\n' "$sha" "$base" | shasum -a 256 -c -
b=$(podman run -d --platform linux/amd64 docker.io/library/debian:bookworm-slim sleep 3600)
trap 'podman rm -f "$b" >/dev/null' EXIT
podman exec "$b" sh -ec 'apt-get update; DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends libguestfs-tools linux-image-amd64 policycoreutils gdisk umoci skopeo'
podman cp . "$b:/src"
podman cp "$base" "$b:/base.qcow2"
podman cp "$archive" "$b:/image.tar"
podman exec -i "$b" sh -e <<'BUILD'
cd /
mkdir /oci
tar xf /image.tar -C /oci
manifest=$(skopeo inspect --format '{{.Digest}}' oci:/oci)
config=ff54a8daaee6bbf8a4e3742f5d36d836ade10690b55b6d25f4c9f6e8860e00ab
grep -q "\"config\":{[^}]*\"digest\":\"sha256:$config\"" "/oci/blobs/sha256/${manifest#sha256:}"
printf '%s  /oci/blobs/sha256/%s\n' "$config" "$config" | sha256sum -c -
umoci unpack --image "/oci:$(umoci ls --layout /oci)" /bundle
qemu-img convert -f qcow2 -O raw /base.qcow2 /disk.raw
sh /src/partition.sh
sh /src/customize.sh
BUILD
podman cp "$b:/sovereign.qcow2" "$result.partial"
digest=$(podman exec "$b" sha256sum /sovereign.qcow2)
printf '%s  %s\n' "${digest%% *}" "$result.partial" | shasum -a 256 -c -
mv "$result.partial" "$result"
printf '%s  %s\n' "${digest%% *}" "$result"
