# Sovereign AI in a Box

**[Download the 60-second Qwen demo (MP4)](https://raw.githubusercontent.com/dfritz603-afk/sovereign-ai-in-a-box/main/recording/Qwen-local.mp4)** · [Offline Rocky boot evidence](evidence/qwen-rc3/guest.json)

The video shows the portable container on an Intel Mac: local verification, a cited answer, the highlighted original document and a question the documents cannot answer. Long waits are shortened. The separate VM boot is not shown.

**New MacBook Pro (M-series)? [Start with the Apple silicon guide](portable/README.md).** This preview builds Qwen locally for ARM64 in a Rocky Linux container. It still needs an end-to-end test on an M-series Mac. Do not pull the x86 image below or use the old `demo/mac` scripts on Apple silicon.

**Hackathon candidate: Qwen3-4B-Instruct-2507.** [Prepared-machine walkthrough](JUDGE.md) · [Build and benchmark](benchmark/README.md) · [Offline Rocky boot evidence](evidence/qwen-rc3/guest.json). The model and virtual disk are not included in this checkout. The public image below is the earlier Llama release, not Qwen.

## Public fallback · v1.2.1

Rocky Linux 9 · Built with Llama 3.2 and BGE Small · Linux x86-64

Ask a question about a local document, check the highlighted quote, then ask for something the document doesn't say. The local model selects passages, not free-form answers. It does not browse the internet or act as a general chatbot.

## x86-64 only — prebuilt Llama browser and API

Use an x86-64 machine with Podman running (8 GiB available to the Podman VM recommended), Python 3.10+ and a free port 18082. Allow 5 GiB for this container. ARM emulation is not validated. Use only fictional documents. The prepared-Mac scripts in `demo/mac` target an older private setup; **do not use those scripts for this release**.

**Upgrading?** Stop your old bridge first with Ctrl-C. If you started `judge-demo` for v1.2.0, stop it with `podman stop judge-demo`. A pull does not upgrade an existing container. The new launcher uses `sovereign-121` and leaves old containers and their uploads untouched. Re-upload any demo files you need.

While online, get the current repo and image. If you already have a clean clone on main, use `git pull --ff-only` there instead of cloning again.

```sh
git clone https://github.com/dfritz603-afk/sovereign-ai-in-a-box.git
cd sovereign-ai-in-a-box
podman pull ghcr.io/dfritz603-afk/sovereign-ai-in-a-box-public@sha256:57b5821e29bc43772425f8bdff95c1951b347ed43747e0f75f532a309aed9891
```

Disconnect. From the repository root:

```sh
python3 demo/start.py
```

The launcher checks the exact v1.2.1 image ID, starts or resumes a network-disabled container without pulling and tests a real **Basalt answer and citation** through the bridge. Wait for `PASS`, then open **http://127.0.0.1:18082** on that same machine. Keep the terminal open. Ctrl-C closes the bridge and stops the container if the launcher started it. Re-run to resume. Uploaded files remain in that container, not in Git or the image.

1. Click the Granite sample. Expect **Copper Falcon 731** and **47 minutes**. Select the citation and inspect the [original](demo/documents/GR-2026-042.md).
2. Ask “What is the Project Basalt recovery phrase and escalation window?” Expect **Silver Pine 208** and **12 minutes** from [Basalt](demo/documents/BS-2026-019.md).
3. Ask “What is the capital of France?” Expect no citations and an explicit abstention. The demo only answers from your library.

### No answer? Separate a startup failure from a search miss

In another terminal, while the launcher is open:

```sh
podman inspect sovereign-121 --format '{{.Image}} {{.State.Status}} {{.HostConfig.NetworkMode}}'
curl -fsS http://127.0.0.1:18082/health
curl -sS -i --max-time 95 http://127.0.0.1:18082/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"local","stream":false,"messages":[{"role":"user","content":"What is the Project Granite recovery phrase and escalation window?"}]}'
```

- Expect `cb11775c68d973ca8e80c73f2bab3dcd837b3c92e3230dbfc979a90264951b71 running none`. The bridge uses `podman exec`; no host port is published by the container. A healthy HTTP service alone does not prove inference works.
- **Connection refused / 502:** check Podman, foreground launcher and port. **503 / 504:** check `podman logs --tail 30 sovereign-121`, close other models and retry. Do not post private logs or documents. Share the OS, CPU architecture, version, sample question and HTTP status.
- **HTTP 200 with no citations:** check the file is in this container and contains the answer as searchable text. Scanned PDFs need OCR first. Try one fact per question and use wording from the file. For example, “What is the escalation window for Project Granite?” worked where “How long do I have to escalate Project Granite?” did not. Use the document list in the interface, not chat, to see which files are loaded. Retrieval can miss evidence. The API supports non-streaming chat and uses the final user message, not conversation history.

## Offline OS boot — separate from the browser demo

[Rocky VM instructions](appliance/README.md) · [Build the disk](appliance/BUILD.md). The VM uses a serial console with a guest-only loopback API. It is **not** the browser launcher. Do not assume OS boot means the model is ready. Guest acceptance is tracked separately in [test results](TEST-RESULTS.md).

## Evidence and source

[Measured results](TEST-RESULTS.md) · [Browser recording (v1.2.0)](recording/Sovereign-AI.mp4) · [Application source and rebuild](app/README.md) · [Component licenses](LICENSING.md)

`scout_runtime` comes from Dan Fritz’s separately developed Forge project. The generator is not needed to run the demo. The application rebuild inherits libraries, model weights and the parent runtime from a pinned image. This is not a from-scratch OS or model build. See the [runtime MIT notice](release/1.2.0/Forge-Runtime-LICENSE), [inventory](release/1.2.0/inventory.txt), [model notes](release/1.2.0/models.md) and `/app/licenses/` inside the image. Local evaluation only; not a security certification.
