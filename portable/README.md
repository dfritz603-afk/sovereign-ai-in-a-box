# Build Qwen locally on Rocky Linux

**Looking for the prebuilt image?** Follow the [public release guide](../JUDGE.md) instead. The steps here compile from source and store a separate local image ID.

This is a local CPU build for Podman. On Apple silicon it selects **Linux arm64** and compiles llama.cpp inside the Linux VM. No Rosetta, Metal, paid API, private registry login, pre-existing image ID or Dan-specific folders. It runs the same document app and pinned Qwen and BGE files as RC3, with a separate in-process llama.cpp adapter. This is a container, **not** a boot of the standalone x86 guest disk. Do not use `demo/mac`, the x86 release pull or the presenter’s image ID.

**Validation status:** [Native ARM64 Linux passed a clean build, inference, restart and two browser runs](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/actions/runs/52624702898). The same setup also passed on an Intel Mac. Apple silicon remains a preview until tested on physical M-series hardware. Run the checks below on the actual presentation laptop before relying on it.

## 1 · Prepare once, online

Budget 16 GB of Mac memory, 20 GB free disk plus room for Podman, at least 8 GiB allocated to the VM and time for a multi-GB download and a local C++ build. These are planning recommendations. You need Git, Python 3.9+, curl and current [Podman for macOS](https://podman.io/docs/installation). With Homebrew, install missing tools using `brew install podman python git`. No host Python packages or API keys required. Use Terminal, not a Rosetta shell. Check `uname -m` (M-series: `arm64`) and `python3 --version`.

```sh
podman machine list
```

**No machines listed?** Create one only once:

```sh
podman machine init --cpus 4 --memory 8192 --disk-size 50
podman machine start
```

**Existing machine?** Skip init. Start it if stopped. If memory is too low, save other work first: stopping the VM interrupts all its containers. For the default machine, run `podman machine stop`, `podman machine set --memory 8192 --cpus 4`, then `podman machine start`. If resizing is unsupported by your provider, use Podman Desktop’s machine settings. Do not delete your VM. On Linux use a running local rootless Podman engine with cgroups v2 instead of the machine commands.

```sh
git clone https://github.com/dfritz603-afk/sovereign-ai-in-a-box.git
cd sovereign-ai-in-a-box
python3 portable/run.py check
python3 portable/run.py setup
```

Already cloned? Run `git pull --ff-only` from a clean checkout on `main` instead of cloning. On M-series expect `Podman: arm64`. `check` checks engine architecture, CPU, memory and port; it does not test inference. Use only a local Podman connection. `setup` obtains pinned artifacts from Hugging Face and a Rocky base from Docker Hub; Rocky mirrors and PyPI supply build dependencies. It checks SHA-256 before packaging and again inside the built image. A quiet `Building wheel` step can take several minutes. Wait for **Prepared** before disconnecting. Re-run setup after a source update, not on every launch.

## 2 · Run offline

Disconnect Wi-Fi and Ethernet, leave Podman running, and from the repository root run:

```sh
python3 portable/run.py start
```

The launcher uses the locally saved image ID, no pulls, no container network, no host mounts, two CPUs and a 5 GiB limit. It rechecks Qwen and asks a real Basalt question. **Wait for PASS** before opening http://127.0.0.1:18082 on that Mac. Leave Terminal open. Only use fictional documents; anyone with local access may reach the unauthenticated demo.

1. Click the Granite sample. Expect `Copper Falcon 731` and `47 minutes`. Click the citation to see the original highlighted words.
2. Ask `What is Project Granite's budget?` The sample file gives a recovery procedure, not a budget. The expected response is “I couldn't find an answer in the documents.” Check that no citation appears.
3. Use the verification panel: check Linux, loopback only, model checksum, semantic readiness and a cited response. Loopback checks the container, not the whole laptop.
4. Upload a fictional `.txt` file, ask for a fact it contains, press Ctrl-C in Terminal, run the same `start` command and check the file again. Ctrl-C stops a container started by this launcher. Files live in that container. Rebuilding may create a different container; nothing migrates automatically.

## If it fails

- `Cannot connect`: check `podman machine list`, `podman system connection list` and `podman info`. On M-series do not force `linux/amd64`. For build errors check internet, `df -h .` and `podman machine ssh df -h /var`. Retry setup online. Bad downloads are not installed.
- `Address already in use`: close the previous launcher with Ctrl-C. Don't kill unrelated services. `Missing image` or `Invalid saved image ID`: repeat setup on the same engine. Local IDs and downloaded models are under `~/.cache/sai-local/`; keep them out of Git.
- No PASS, 503 or 504: close other model sessions, check VM memory and use `podman logs --tail 30 NAME` with the exact container name printed by `start`. A working health endpoint is not proof of an answer. If the answer is missing but the app works, try the bundled samples before other documents. Scans without searchable text require OCR.
- For help, report macOS version, `uname -m`, `podman --version`, the architecture printed by `check`, the failing step, error and whether PASS appeared. Never include private documents, tokens or unreviewed logs.

This recipe is for local evaluation. Review [licensing](../LICENSING.md) before distributing any image. It uses the public application code, not the prebuilt Forge runtime. Do not move a CPU-optimized image between machines; run setup on each target.
