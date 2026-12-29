# Sovereign AI in a Box

CIQ hackathon · Rocky Linux 9 · Built with Llama 3.2 and BGE Small

Ask a question offline, inspect the exact passage that supports the answer, then ask something the documents cannot answer. The model selects evidence; the service returns verbatim quotes.

[Measured acceptance results](TEST-RESULTS.md) — the local rebuild passed Basalt and multi-sentence Marigold where the older public image failed. To demonstrate the fixes, follow [the source rebuild](app/README.md), then use `localhost/sovereign-source:offline-review` instead of `"$id"` in the `podman run` command below. Do not run two copies at once.

## Pick a demo

- [Rocky Linux VM](appliance/README.md) — boot a local QCOW2 working copy without a network adapter. The serial console calls the guest API; this is a GenericCloud-based candidate, not bootc. Disk integrity checked; boot and guest inference still require acceptance.
- **Browser demo** — use the v1.2.0 container below for the visual walkthrough. Starting Podman is not an OS boot. The bridge stays on host loopback.
- [Application source and rebuild](app/README.md) · [Record the browser walkthrough](recording/README.md) · [Licenses and provenance](LICENSING.md)

`scout_runtime` is the bundled runtime from Dan Fritz’s separately developed Forge project. The application runs without a hosted Forge service. The private generator is not part of this repo. The MIT runtime notice does not cover the entire image.

## Distribution build v1.2.0 (Linux x86-64)

This separate package uses the same application, UI, models and dependencies as v1.1.0. Only notices, documentation, inventory and the version label changed. [Python and RPM inventory](release/1.2.0/inventory.txt) · [Forge runtime license](release/1.2.0/Forge-Runtime-LICENSE) · [Tokenizers license](release/1.2.0/Tokenizers-LICENSE). These licenses apply to the named components, not to the entire image. See `/app/licenses` for the model terms.

Use Podman, Python 3.10+ and curl. Start Podman and run the following from this repository. The public v1.2.0 package needs no login. Download before disconnecting.

```bash
set -e
image=ghcr.io/dfritz603-afk/sovereign-ai-in-a-box-public:v1.2.0
podman pull "$image"
id=ff54a8daaee6bbf8a4e3742f5d36d836ade10690b55b6d25f4c9f6e8860e00ab
test "$(podman image inspect "$image" --format '{{.Id}}')" = "$id"
# Disconnect now. Use a free port 18082 and no other running demo.
podman run -d --name judge-demo --network none --pull=never --memory=5g --memory-swap=5g --cpus=2 "$id"
python3 demo/bridge.py --name judge-demo
```

Open http://127.0.0.1:18082 after startup. Run verification and inspect the highlighted source. Use fictional files only. In another terminal:

```sh
podman inspect judge-demo --format '{{.HostConfig.NetworkMode}}'
curl -fsS http://127.0.0.1:18082/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"local","messages":[{"role":"user","content":"What is the Project Granite recovery phrase and escalation window?"}]}'
```

Expect `none`, then Copper Falcon 731 and 47 minutes. Check the quotes against [Granite](demo/documents/GR-2026-042.md). Ask for its budget: expect no answer and no citations. End the bridge with Ctrl-C, then `podman stop judge-demo`. Uploaded documents remain in that stopped container. To resume use `podman start judge-demo` and restart the bridge. The following sections are alternative setups, not additional steps.

## Judge on the prepared Mac

With Podman running, double-click `demo/mac/Start.command`. Keep the window open. Follow the [five-minute walkthrough](demo/mac/DEMO.txt). Stop with `demo/mac/Stop.command`. The optional Zephyr example uses uploaded files on the presenter’s Mac only.

## Private registry route (v1.1.0, x86-64)

Run verification before presenting and download the JSON report. This tests Linux, loopback interfaces, model checksum, BGE loading and a real cited query; it is not a security certification. Click a citation for the highlighted excerpt, then Preview original. Escape leaves presentation mode. Reset session clears the view only; Remove permanently deletes a selected upload after confirmation.

Use a separate machine with Podman running, Python 3.10+, curl, and GitHub package read access. Before disconnecting, run `podman login ghcr.io` with your GitHub username and a classic personal access token with `read:packages` at the password prompt. Never put it in a command or send it to the presenter.

```bash
set -e
image=ghcr.io/dfritz603-afk/sovereign-ai-in-a-box:v1.1.0
podman pull "$image"
test "$(podman image inspect "$image" --format '{{.Id}}')" = 50da827a5055b9ee36f3e52dcd3439115b5607d774275f89fbf0d55cba57f510
```

Disconnect now. With no other demo running, from the checkout root:

```bash
podman run -d --name judge-demo --network none --pull=never --memory=5g --memory-swap=5g --cpus=2 50da827a5055b9ee36f3e52dcd3439115b5607d774275f89fbf0d55cba57f510
python3 demo/bridge.py --name judge-demo
```

Open http://127.0.0.1:18082 after startup. Use `judge-demo` instead of `forge-phase12b` for inspection and shutdown below. The Mac launcher is only for the presenter’s original build. Model notices are in `/app/licenses`. Private registry access is separate from the [license terms](LICENSING.md).

## Alternative: reproduce from the original offline archive on a separate x86-64 machine

This legacy path predates the application source export. **Obtain `forge.oci` separately from the presenter** and put it in the checkout root. It includes model weights; use only with appropriate model permissions. Prepare Podman (8 GiB VM recommended), Python 3.10+ and curl before going offline. Use a fresh Podman environment with no conflicting names. From the repository root:

```bash
python3 -c 'import hashlib,sys; h=hashlib.sha256(); f=open("forge.oci","rb"); [h.update(b) for b in iter(lambda:f.read(1048576),b"")]; sys.exit(h.hexdigest()!="3438a4b54cd7e3e6415a50424181f073efa27c959f681507d8ac1005e79aa55f")' || exit 1
podman load -i forge.oci
podman run -d --name forge-phase12b --network none --pull=never --memory=5g --memory-swap=5g --cpus=2 -e SCOUT_LLAMA_CPP_N_CTX=4096 cda75525ed5e995e9311d8d771a0a6a39a776ffa0e5f623ed127b804dafd0330
python3 demo/bridge.py --name forge-phase12b
```

Open http://127.0.0.1:18082 after startup. The loopback bridge uses Podman exec; the container has no published ports. In another terminal:

```bash
podman inspect forge-phase12b --format '{{.HostConfig.NetworkMode}}'
curl -fsS http://127.0.0.1:18082/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"local","messages":[{"role":"user","content":"What is the Project Granite recovery phrase and escalation window?"}]}'
```

Expect `none`, then Copper Falcon 731 and 47 minutes from [the Granite procedure](demo/documents/GR-2026-042.md). Ask for the budget: expect no citations. Optional browser checks: install Playwright and Chromium before disconnecting (`python3 -m pip install playwright` and `python3 -m playwright install chromium` in a virtual environment), then run `python3 demo/tests/live_acceptance.py http://127.0.0.1:18082`.

Ctrl-C the bridge and run `podman stop forge-phase12b`. Uploads remain in the stopped container. Use fictional files only. Non-streaming chat only; retrieval may miss evidence. Recommend a limited pilot, not deployment with sensitive data.
