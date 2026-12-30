# Application source and historical rebuilds

For the current Qwen release, [run the public image](../JUDGE.md) or [compile locally](../portable/README.md). The following procedure reproduces the earlier Llama baseline. It is not required to run Qwen.

**Revision note:** The export described below is at `c675af6`. The v1.2.1 release changes `retrieval.py`, `index.html`, `verification.py` and `server.py` to fix missed citations and incomplete answers. Compare the baseline with `git diff c675af6 -- app/sovereign`. The public-image baseline check is expected to report those four differences on the candidate, not on the original export.

`sovereign/` is the complete application directory copied with `podman cp` from a stopped container created from the public v1.2.0 image, ID `ff54a8daaee6bbf8a4e3742f5d36d836ade10690b55b6d25f4c9f6e8860e00ab`, at `/app/fresh/test_agent/_vendored/scout_runtime/sovereign`. The package contains `__init__.py`, document handling (`documents.py`), lexical and semantic retrieval (`retrieval.py`, `semantic.py`), the HTTP API and evidence selection (`server.py`), the UI (`index.html`) and runtime checks (`verification.py`). All seven files matched the original by SHA-256.

This builds the **application layer**, not the appliance from scratch. The pinned public Linux/amd64 image supplies Python, the parent runtime and inference provider, native libraries, models, sample documents and notices. No private builder, provider source or model weights were exported here. The resulting image still contains the base layers, including weights; see [model notes](../release/1.2.0/models.md), [inventory](../release/1.2.0/inventory.txt) and `/app/licenses` in the image. The build replaces the entire package at the existing import path and restores user `agent`, retaining the default server command. It does not promise an identical image ID.

## From the repository root

Use Python 3.10+ and Podman with amd64 support. Run the unit tests without any image or model:

```sh
python3 -B -m unittest discover -s app -v
```

Obtain the base before disconnecting (skip the pull if cached). The digest is the manifest pin; the ID below checks its image configuration.

```sh
set -e
base=ghcr.io/dfritz603-afk/sovereign-ai-in-a-box-public@sha256:6a01a6caf7d5b7b805a672da389188e7056ce431e9adec2bc80d5bf5e0c9dda3
podman pull --platform linux/amd64 "$base"
test "$(podman image inspect "$base" --format '{{.Id}}')" = ff54a8daaee6bbf8a4e3742f5d36d836ade10690b55b6d25f4c9f6e8860e00ab
# Only in a separate checkout of c675af6: python3 -B app/check_image.py "$base"
```

Edit `app/sovereign/`, then build and check offline:

```sh
set -e
sh app/build.sh
```

The build script checks license metadata, then imports the server under its real package name, checks its location and compares file names and SHA-256 hashes with the checkout, ignoring local Python caches. The checker overrides the default command, so no model starts. For a local rebuild use `podman run -d --name source-demo --network none --pull=never --cpus 2 --memory 5g --memory-swap 5g localhost/sovereign-source:offline-review` and `python3 demo/bridge.py --name source-demo`. Stop with Ctrl-C and `podman stop source-demo`. The [release launcher](../README.md) intentionally requires the exact published image.

**Edit check performed:** In a disposable copy only, adding `REVIEW_PROBE = 18473` to `server.py` and appending `<!--18473-->` to `index.html` made the baseline check fail on exactly those two files. Rebuilding that copy passed the file check. Importing `test_agent._vendored.scout_runtime.sovereign.server` returned the new constant, and a loopback `GET /` against `make_server` with a stub provider returned HTTP 200 with the new HTML marker. Neither marker is in the review build. This tests source selection, not inference quality.
