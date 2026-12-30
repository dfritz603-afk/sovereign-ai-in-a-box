# Offline walkthrough · Qwen v1.3.0

[Public image](https://github.com/users/dfritz603-afk/packages/container/sovereign-ai-in-a-box-public/1869408785) · [Download video](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/releases/download/v1.3.0/Qwen-local.mp4) · [Test results](TEST-RESULTS.md)

## Requirements

Use Git, Python 3.9+, [Podman](https://podman.io/docs/installation) and an available TCP port 18082. Allow 20 GB of free disk for setup. Use a local rootless engine on Linux. AMD64 requires AVX2, FMA and F16C. The ARM64 tests ran on Linux, not on a physical Apple silicon Mac.

**Mac:** Run `podman machine list`. If the machine already exists, start it if stopped. Allocate 8 GiB and at least two CPUs. Create a machine only if none exists:

```sh
podman machine init --cpus 4 --memory 8192 --disk-size 50
podman machine start
```

## Setup and launch

Use the current repository for the launcher. The original v1.3.0 source archive predates `qwen.py`. The image itself is pinned to the tested v1.3.0 release.

```sh
git clone --depth 1 https://github.com/dfritz603-afk/sovereign-ai-in-a-box.git sovereign-qwen
cd sovereign-qwen
python3 qwen.py pull
```

Disconnect from the internet. Leave Podman running and start from the same directory:

```sh
python3 qwen.py start
```

Wait for `PASS`, leave the terminal open and visit [http://127.0.0.1:18082](http://127.0.0.1:18082). The launcher verifies the model and a live Basalt citation. A successful health check alone is not sufficient.

## Verify an answer

Use the bundled fictional documents. Ask one question at a time. Click `[1]` on the first two answers and compare the highlighted passage with both facts.

| Ask | Pass condition |
|---|---|
| What is the Project Granite recovery phrase and escalation window? | **Copper Falcon 731**, **47 minutes** · `GR-2026-042.md`, p. 1 |
| What is the Project Basalt recovery phrase and escalation window? | **Silver Pine 208**, **12 minutes** · `BS-2026-019.md`, p. 1 |
| What is the capital of France? | “I couldn't find an answer in the documents.” **Zero citations.** |

To test a new document, upload a fictional text file with a unique fact. Ask for the fact and check the filename and quote. Press Ctrl-C and repeat `python3 qwen.py start`. The file should remain in the same container. Remove it in the UI and ask again. Uploads are not backed up if the container is deleted.

## API

In a second terminal, while the launcher is running:

```sh
curl -sS -i --max-time 95 http://127.0.0.1:18082/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"local","stream":false,"messages":[{"role":"user","content":"What is the Project Granite recovery phrase and escalation window?"}]}'
```

The OpenAI-compatible endpoint supports non-streaming chat. Only the last user message is used. Check the response content and the `citations` array.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Missing local image | Reconnect and run `python3 qwen.py pull` with the same Podman engine. |
| Connection refused or HTTP 502 | Keep the launcher open, check `podman info` and confirm another service is not using port 18082. |
| HTTP 503 or 504 | Close competing model processes, check VM memory, then retry the Granite example. |
| No citations | Confirm the file is listed and contains selectable text. Scanned PDFs need OCR. Try the wording from the document. |

Press Ctrl-C to stop the bridge. It stops the container only if it started it. Do not share uploaded files or private logs in bug reports.

## Separate boot evidence

[Two x86-64 Rocky guest boots](evidence/qwen-rc3/guest.json) ran under QEMU with loopback only, returned cited Granite answers and retained a test marker. Guest upload persistence was not tested. The [video](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/releases/download/v1.3.0/Qwen-local.mp4) shows the portable Intel Mac container, not a VM boot; long waits are shortened.
