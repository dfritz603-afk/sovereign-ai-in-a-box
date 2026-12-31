# Offline walkthrough · Qwen v1.3.1

[Public image](https://github.com/users/dfritz603-afk/packages/container/sovereign-ai-in-a-box-public/1881034529) · [67-second walkthrough](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/releases/download/v1.3.1/Offline-Qwen-1.3.1.mp4) · [Test results](TEST-RESULTS.md)

## Requirements

Use Git, Python 3.9+, [Podman](https://podman.io/docs/installation) and an available TCP port 18082. Allow 20 GB of free disk for setup. Use a local rootless engine on Linux. AMD64 requires AVX2, FMA and F16C. The ARM64 tests ran on Linux, not on a physical Apple silicon Mac.

**Mac:** Run `podman machine list`. If the machine already exists, start it if stopped. Allocate 8 GiB and at least two CPUs. Create a machine only if none exists:

```sh
podman machine init --cpus 4 --memory 8192 --disk-size 50
podman machine start
```

## Setup and launch

Use the current repository, not the v1.3.0 source archive. The launcher pulls a pinned Podman image. Use fictional documents only: the localhost demo has no login.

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

## Check the bundled documents

| Ask | What to check |
| --- | --- |
| What is the Project Granite recovery phrase and escalation window? | Click `[1]`. The [Granite procedure](demo/documents/GR-2026-042.md) should highlight **Copper Falcon 731** and **47 minutes**. |
| Summarize Project Granite | Check each cited excerpt against the Granite procedure using **Preview original**. |
| What is Project Granite's budget? | Expect “I couldn't find an answer in the documents.” No dollar amount, no citations. |
| What is the Project Basalt recovery phrase and escalation window? | The citation should open the [Basalt procedure](demo/documents/BS-2026-019.md) and highlight **Silver Pine 208** and **12 minutes**. |

Under **Verification**, click **Run verification** to check the container OS, network interfaces, GGUF SHA-256, semantic readiness and a live Granite citation. Review each result (`unavailable` is not a pass), then select **Download JSON** to save the report.

## Try a PDF that isn't in the image

With the network still off, ask `How long does Juniper Gateway keep its audit records?` The two bundled procedures don't say. Now drag [demo/Estuary-operations.pdf](demo/Estuary-operations.pdf) from your checkout into **Document library**. It's a fictional three-page field manual.

1. Repeat the question. The answer should change to **45 days**, with a citation to page 2.
2. Ask `Summarize Juniper Gateway`. Click both citations to check the retention period and the TLS 1.3 requirement.
3. Ask `How many minutes of battery reserve does Juniper Gateway have?` Page 3 gives a number for **Cattail**, not Juniper. Expect no answer and no citation.

Press Ctrl-C and repeat `python3 qwen.py start`. The PDF stays in the same container, not across image changes or container deletion. Remove the PDF and repeat the first question. The answer should disappear too.

## API

In a second terminal, while the launcher is running:

```sh
curl -sS --max-time 95 http://127.0.0.1:18082/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"local","stream":false,"messages":[{"role":"user","content":"What is the Project Granite recovery phrase and escalation window?"}]}'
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

This walkthrough runs a container. The v1.3.1 video shows this container on an Intel Mac with inference waits shortened. [Two older x86-64 Rocky guest boots](evidence/qwen-rc3/guest.json) under QEMU used loopback only, returned cited Granite answers and retained a test marker. They did not test guest upload persistence or the v1.3.1 container.
