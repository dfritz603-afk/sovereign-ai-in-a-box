# Sovereign AI in a Box

CIQ hackathon · Rocky Linux 9 · Built with Llama 3.2 and BGE Small

Ask a question offline, inspect the exact passage that supports the answer, then ask something the documents cannot answer. The model selects evidence; the service returns verbatim quotes. This is a preloaded Linux container, not a bootable VM.

## Judge on the prepared Mac

With Podman running, double-click `demo/mac/Start.command`. Keep the window open. Follow the [five-minute walkthrough](demo/mac/DEMO.txt). Stop with `demo/mac/Stop.command`. The optional Zephyr example uses uploaded files on the presenter’s Mac only.

## Reproduce on a separate x86-64 machine

This is the judge kit, not the image build source. **Obtain `forge.oci` separately from the presenter** and put it in the checkout root. It includes model weights; use only with appropriate model permissions. Prepare Podman (8 GiB VM recommended), Python 3.10+ and curl before going offline. Use a fresh Podman environment with no conflicting names. From the repository root:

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
