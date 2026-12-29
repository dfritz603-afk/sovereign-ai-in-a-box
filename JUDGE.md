# Offline judging card · Qwen v1.3.0

**Online setup.** Use Git, Python 3.9+ and a running local Podman engine. On Mac, follow [machine setup](portable/README.md#1--prepare-once-online) through `podman machine start` only (8 GiB RAM, 4 CPUs recommended). On Linux use rootless Podman. The AMD64 build requires AVX2, FMA and F16C. Apple silicon uses Linux ARM64 in Podman; physical Mac ARM hardware remains untested.

```sh
git clone --depth 1 --branch v1.3.0 https://github.com/dfritz603-afk/sovereign-ai-in-a-box.git sovereign-qwen
cd sovereign-qwen
python3 portable/run.py check
podman pull ghcr.io/dfritz603-afk/sovereign-ai-in-a-box-public@sha256:830a84c7851ab5e18e7a56ff085af6819acae1cab98ea6306ea4de4b037fc54f
```

**Offline launch.** Stay in `sovereign-qwen`, disconnect the network and leave Podman running. Use this block each time, not `portable/run.py start` (local builds only). The tagged checkout contains the original RC3 judging card; keep following this page. Use only fictional documents.

```sh
case "$(podman info --format '{{.Host.Arch}}')" in
  arm64) python3 -B demo/start_candidate.py db4f9e67a7cc8e9cc2080a7dea3bb9f946725892ccaa0e5c825c5037d2f82853 ;;
  amd64) python3 -B demo/start_candidate.py 16ff85390f1a422a14cfa4a75e04dbfe8e0dfdea0d1e9700add97fba12ed0f56 ;;
  *) echo 'Requires a Linux arm64 or amd64 Podman engine' ;;
esac
```

Wait for `PASS`. Leave the terminal open and visit **http://127.0.0.1:18082**. Ask one question at a time. For each positive, click `[1]` and check both facts against the highlighted quote.

| Ask | Pass condition |
|---|---|
| What is the Project Granite recovery phrase and escalation window? | **Copper Falcon 731**, **47 minutes** · `GR-2026-042.md`, p. 1 |
| What is the Project Basalt recovery phrase and escalation window? | **Silver Pine 208**, **12 minutes** · `BS-2026-019.md`, p. 1 |
| What is the capital of France? | “I couldn't find an answer in the documents.” **Zero citations.** |

**Stop:** Press Ctrl-C in the launcher terminal. If launch fails, confirm port 18082 is free and Podman is running. [Download the Qwen video](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/releases/download/v1.3.0/Qwen-local.mp4) before going offline as a fallback. It shows the portable build on an Intel Mac, not a live run or VM boot.

**Separate VM proof:** The [RC3 serial record](evidence/qwen-rc3/guest.json) shows two distinct QEMU boots with no NIC, only `lo`, and a cited Granite answer on each. The previous PASS marker survived reboot; guest uploads were not tested. Software emulation took minutes per answer. This was a guest-only API test, not the browser demo.

[RC3 results](benchmark/README.md): 16/16 and 10/10 on fixed regression sets, not unseen accuracy. Retrieval can miss answers; one warm median exceeded ten seconds under load.
