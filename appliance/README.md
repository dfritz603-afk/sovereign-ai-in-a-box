# Offline x86-64 appliance · Rocky Linux 9

For the Qwen candidate, follow [the Qwen build mode](BUILD.md) and use `sovereign-qwen.qcow2` instead of the Llama filenames below. Run from the repo root:

```sh
python3 -B appliance/accept.py "$HOME/Documents/Sovereign-AI-Deliverables/sovereign-qwen.qcow2" --expect-model Qwen3-4B-Instruct-2507-Q4_K_M.gguf --timeout 3100
```

[Two offline boots passed](../evidence/qwen-rc3/guest.json) using QEMU software emulation inside an isolated Linux builder. Allow substantial time: our run took 1,513 seconds. Hardware-accelerated instructions below are alternatives, not measured results.

Local evaluation only. Use the model and runtime only under the applicable terms; do not publish the disk. The disk contains the unpacked v1.2.0 OCI payload, including its licenses, on a writable ext4 partition. The original Rocky Linux 9 GenericCloud kernel and bootloader start systemd. The API runs as UID 10001 under `RootDirectory=/opt/sovereign`, not as a Podman daemon. No image download or package installation occurs at boot. Cloud-init, sshd and the ttyS0 login prompt are disabled. Keep the serial device private: anyone with console access can query the documents, view logs, reboot or power off. No shell login is provided.

> **Experimental:** earlier `sovereign-local-app.qcow2` builds failed with systemd `217/USER`. Do not reuse those disks. The updated builder adds a locked service identity to the Rocky guest, not your host. Use the v1.2.1 container in the [main README](../README.md) for the browser demo.

## Boot an independent working copy

For the corrected candidate use `sovereign-1.2.1.qcow2` instead of `sovereign.qcow2`. See [build modes and checksums](BUILD.md). For automated acceptance on a machine with QEMU, run `python3 appliance/accept.py "$HOME/Documents/Sovereign-AI-Deliverables/sovereign-1.2.1.qcow2"` from the repo. It uses software emulation with 5 GiB RAM, no NIC and a temporary snapshot spanning two boots. Preserve the timestamped serial transcript. The parser unit tests simulate the console and do not count as VM acceptance.

Use an Intel Mac with QEMU installed and enough RAM for an 8 GiB VM. Disconnect before testing. From a terminal:

```sh
cd "$HOME/Documents/Sovereign-AI-Deliverables" &&
test ! -e acceptance.qcow2 && cp sovereign-1.2.1.qcow2 acceptance.qcow2 &&
qemu-system-x86_64 -machine q35 -accel hvf -cpu host -smp 2 -m 8192 \
  -drive file=acceptance.qcow2,format=qcow2,if=virtio \
  -nic none -display none -monitor none -serial stdio
```

On Linux x86-64 with KVM, replace `-accel hvf` with `-accel kvm`. Hardware acceleration and a CPU supporting the model runtime are recommended. Do not add a network card, host file share, port forwarding, cloud metadata or a seed disk. Do not use `-snapshot` for the reboot test.

At `sai>` type `health` (retry during model initialization; `logs` shows recent service messages), then `test`. This calls the guest's loopback HTTP API at `127.0.0.1:8080/v1/chat/completions`. Require only `lo`, an actual JSON response with both facts, citations quoting the bundled Granite procedure, and `SOVEREIGN PASS <boot-id>`. Try `ask What is the Project Basalt recovery phrase and escalation window?` for interactive access. The guest API is not published to a host browser.

Type `reboot`. On the next startup confirm a different boot ID and `Previous PASS boot:` containing the original ID. This verifies a persisted acceptance record, not uploaded-document persistence. Rerun `test`, then `poweroff`. Keep the working copy if its state is needed. Use fictional data only.

## Rebuild

On an online build machine with rootless x86-64 Podman, Python 3, curl and shasum, put the trusted `podman save --format oci-archive` export at `~/Documents/Sovereign-AI-Deliverables/sovereign.oci`. Move any previous output away. Run `sh appliance/build.sh --local-app` from the repository root. The builder checks Rocky's pinned SHA-256 from the [Rocky image index](https://download.rockylinux.org/pub/rocky/9/images/x86_64/CHECKSUM) and the v1.2.0 OCI config digest. Only use trusted local input. The builder uses `podman cp`, no host bind mounts or privileged container. It requires free space for the archive, unpacked payload, sparse raw working disk and final QCOW2. Dependencies are fetched online; build outputs are not byte-reproducible. `qemu-img check` verifies disk structure, not boot or inference.
