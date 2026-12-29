# Rebuilding the offline appliance

Use an online macOS builder with rootless Linux/amd64 Podman, Python 3, curl and shasum. Allow room on the host and Podman machine for the trusted v1.2.0 OCI archive, its unpacked filesystem, a 17 GiB sparse raw disk, and QCOW2 copies. The output includes models and licenses: **local evaluation only; do not publish**.

Put the original `podman save --format oci-archive` export at `~/Documents/Sovereign-AI-Deliverables/sovereign.oci` for all three modes. Do not substitute a rebuilt image. The script checks the original OCI config digest and the pinned Rocky base SHA-256. These checks do not authenticate an untrusted archive. Online builder dependencies can change; do not expect byte-identical disks.

From the repository root, choose one:

```sh
sh appliance/build.sh              # historical OCI app → sovereign.qcow2
sh appliance/build.sh --local-app  # checkout app → sovereign-1.2.1.qcow2
sh appliance/build.sh --qwen       # checkout app + Qwen → sovereign-qwen.qcow2
```

The default does not read `app/sovereign`. Both checkout modes snapshot only `__init__.py`, `documents.py`, `index.html`, `retrieval.py`, `semantic.py`, `server.py` and `verification.py` from that directory. Missing files and file symlinks fail; additional files and caches are ignored. Review edits before building: hashes record the selected bytes, not approval of their contents.

The builder copies the partition and customization scripts, console and two services directly into `/src`. Local sources are staged separately in `/review`. After `umoci unpack`, each checkout mode replaces the entire package at `/bundle/rootfs/app/fresh/test_agent/_vendored/scout_runtime/sovereign` and checks all seven SHA-256 hashes before `partition.sh` populates ext4. This preserves the OCI runtime, documents and notices. Only `--qwen` changes the model. `customize.sh` configures `/opt/sovereign` as the service root. Neither the file checks nor `qemu-img check` prove boot or inference; follow the [acceptance instructions](README.md) on an independent copy of the selected disk.

## Qwen candidate

Place `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` under `~/Documents/Sovereign-AI-Deliverables/bakeoff/`. The host and builder check SHA-256 `3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597`. Before disk creation the builder replaces the Llama GGUF in the unpacked root and updates the copied service and console. The archive and host model remain unchanged.

Use `sovereign-qwen.qcow2` instead of `sovereign-1.2.1.qcow2` in both checkout checksum commands below. On a separate disk copy, require the exact ID in health and chat on both boots:

```sh
python3 appliance/accept.py /path/to/sovereign-qwen.qcow2 --expect-model Qwen3-4B-Instruct-2507-Q4_K_M.gguf
```

## Verify and retry

Outputs and sidecars are in the same directory as the archive. From the repository root:

```sh
out="$HOME/Documents/Sovereign-AI-Deliverables"
(cd "$out" && shasum -a 256 -c sovereign-1.2.1.qcow2.sha256)
(cd app/sovereign && shasum -a 256 -c "$out/sovereign-1.2.1.qcow2.app.sha256")
# For historical mode, only the disk checksum applies:
(cd "$out" && shasum -a 256 -c sovereign.qcow2.sha256)
```

Run one builder at a time. Existing outputs or sidecars block a retry; move the selected disk and its sidecars together. The builder verifies downloads and disk copies in a private same-volume staging directory, links checksums first and the disk last, and normally removes the temporary container and staging directory on exit. After a hard interruption, confirm the builder has stopped before removing its leftover container, hidden `.<disk-name>.<random>` directory or orphan sidecars. A legacy `.partial` file is not a finished disk. If cached `rocky-base.qcow2` fails verification, move it aside and retry to download a fresh copy. Keep the trusted `sovereign.oci` in place.
