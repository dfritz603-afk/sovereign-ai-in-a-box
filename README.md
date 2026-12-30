# Sovereign AI in a Box

Sovereign AI in a Box answers questions using documents on your machine. Click a citation to see the exact words it used. Once you’ve downloaded the container, you can disconnect from the internet.

**[Qwen v1.3.0 container](https://github.com/users/dfritz603-afk/packages/container/sovereign-ai-in-a-box-public/1869408785)** · [60-second demo](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/releases/download/v1.3.0/Qwen-local.mp4) · [Release notes](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/releases/tag/v1.3.0) · [Judge guide](JUDGE.md)

## Run offline

Use Git, Python 3.9+ and a running local [Podman](https://podman.io/docs/installation) engine. On a Mac, [prepare the Podman VM](JUDGE.md#requirements) first. The download includes Qwen3-4B-Instruct-2507 and BGE Small. No compiler, registry account or API key is required.

```sh
git clone --depth 1 https://github.com/dfritz603-afk/sovereign-ai-in-a-box.git sovereign-qwen
cd sovereign-qwen
python3 qwen.py pull
```

Disconnect from the internet. Leave Podman running and start from the same directory:

```sh
python3 qwen.py start
```

Wait for `PASS`, then open [127.0.0.1:18082](http://127.0.0.1:18082). Leave the terminal open while you use the app.

## Try the two questions from the video

1. Select the **Project Granite** example. The answer gives the recovery phrase and a 47-minute escalation window. Click `[1]` to see both in the [original procedure](demo/documents/GR-2026-042.md).
2. Ask **“What is Project Granite's budget?”** The app replies, “I couldn't find an answer in the documents.”

That’s the point of the second question. The procedure tells us when to escalate, but it never gives a budget. A dollar amount or a citation here would be misleading.

Press Ctrl-C to stop. Run `python3 qwen.py start` to resume with the same uploads.

## What runs where

| Component | Role |
| --- | --- |
| [Host launcher](qwen.py) | Picks the verified image for the Podman engine and checks a real cited answer before reporting readiness. |
| [Rocky Linux 9 container](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/tree/849a5a90f09e77a78cc966039281be2d77ec4957/release/1.3.0) | Runs local CPU inference with no external network interface. The host bridge listens on loopback only. |
| [Document service](app/sovereign) | Retrieves passages, asks Qwen to select supporting evidence and returns verbatim quotes through the browser or [chat API](JUDGE.md#api). |

The [public image](https://github.com/users/dfritz603-afk/packages/container/sovereign-ai-in-a-box-public/1869408785) is `ghcr.io/dfritz603-afk/sovereign-ai-in-a-box-public:v1.3.0`. The launcher pins its immutable digest. Pulling the image alone does not start the browser bridge.

**Tested:** Linux ARM64 and AMD64 on [clean runners](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/actions/runs/52634800023). Apple silicon uses Linux ARM64 inside Podman; physical M-series Macs have not been tested. Intel and AMD hosts need AVX2, FMA and F16C.

**Scope:** This is an evaluation build. Use fictional documents. Retrieval can miss relevant text. The [offline Rocky guest](appliance/README.md) is a separate x86-64 boot test, not the container demo. [Two recorded boots](evidence/qwen-rc3/guest.json) are available; the disk is not distributed.

## Development and evidence

- [Build locally](portable/README.md) or [run the tests](CONTRIBUTING.md).
- [Validation results](TEST-RESULTS.md) · [Model comparison](benchmark/README.md) · [Licenses and source RPMs](LICENSING.md)
- [Previous release: Llama v1.2.1](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/blob/v1.2.1/README.md) — x86-64 only. Its launcher and image are not part of the Qwen setup.
