#!/bin/sh
set -eu
cd /
root=/bundle/rootfs
test -s "$root/app/documents/GR-2026-042.md"
grep -q '^agent:x:10001:10001:' "$root/etc/passwd"
mkdir -p "$root/dev" "$root/proc" "$root/sys" "$root/run"
test "$(stat -c %s /disk.raw)" = 10737418240
truncate -s 17G /disk.raw
sgdisk -e /disk.raw
sgdisk -n 5:20971520:+6G -t 5:8300 -c 5:sovereign /disk.raw
mkfs.ext4 -F -L sovereign -b 4096 -E offset=10737418240,nodiscard -d "$root" /disk.raw 1572864
sgdisk -v /disk.raw
sgdisk -p /disk.raw
