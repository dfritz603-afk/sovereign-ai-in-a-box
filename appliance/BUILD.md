# Rebuilding the offline appliance

Use an online macOS builder with rootless Linux/amd64 Podman, Python 3, curl and shasum. Allow room on the host and Podman machine for the trusted v1.2.0 OCI archive, its unpacked filesystem, a 17 GiB sparse raw disk, and QCOW2 copies. The output includes models and licenses: **local evaluation only; do not publish**.

Put the original `podman save --format oci-archive` export at `~/Documents/Sovereign-AI-Deliverables/sovereign.oci` for **both** modes. Do not substitute a rebuilt image. The script checks the original OCI config digest and the pinned Rocky base SHA-256. These checks do not authenticate an untrusted archive. Online builder dependencies can change; do not expect byte-identical disks.

From the repository root, choose one:

```sh
sh appliance/build.sh              # historical OCI app → sovereign.qcow2
sh appliance/build.sh --local-app  # checkout app → sovereign-local-app.qcow2
```

The default does not read `app/sovereign`. Local mode snapshots only `__init__.py`, `documents.py`, `index.html`, `retrieval.py`, `semantic.py`, `server.py` and `verification.py` from that directory. Missing files and file symlinks fail; additional files and caches are ignored. Review edits before building: hashes record the selected bytes, not approval of their contents.

The builder copies the partition and customization scripts, console and two services directly into `/src`. Local sources are staged separately in `/review`. After `umoci unpack`, local mode replaces the entire package at `/bundle/rootfs/app/fresh/test_agent/_vendored/scout_runtime/sovereign` and checks all seven SHA-256 hashes before `partition.sh` populates ext4. This preserves the OCI runtime, models, documents and notices. `customize.sh` configures `/opt/sovereign` as the service root. Neither the file checks nor `qemu-img check` prove boot or inference; follow the [acceptance instructions](README.md) on an independent copy of the selected disk.

## Verify and retry

Outputs and sidecars are in the same directory as the archive. From the repository root:

```sh
out="$HOME/Documents/Sovereign-AI-Deliverables"
(cd "$out" && shasum -a 256 -c sovereign-local-app.qcow2.sha256)
(cd app/sovereign && shasum -a 256 -c "$out/sovereign-local-app.qcow2.app.sha256")
# For historical mode, only the disk checksum applies:
(cd "$out" && shasum -a 256 -c sovereign.qcow2.sha256)
```

Run one builder at a time. Existing outputs or sidecars block a retry; move the selected disk and its sidecars together. The builder verifies downloads and disk copies in a private same-volume staging directory, links checksums first and the disk last, and normally removes the temporary container and staging directory on exit. After a hard interruption, confirm the builder has stopped before removing its leftover container, hidden `.<disk-name>.<random>` directory or orphan sidecars. A legacy `.partial` file is not a finished disk. If cached `rocky-base.qcow2` fails verification, move it aside and retry to download a fresh copy. Keep the trusted `sovereign.oci` in place.
