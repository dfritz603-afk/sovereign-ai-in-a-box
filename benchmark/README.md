# Offline hackathon model comparison

**Selection: Qwen3-4B-Instruct-2507 Q4_K_M for RC3.** These measurements and build steps are for x86-64. See [Qwen boot evidence](../evidence/qwen-rc3/guest.json), [earlier Llama boot evidence](../evidence/guest-121.json) or the separate [prebuilt Qwen walkthrough](../JUDGE.md).

| One sequential run | Cited answers | Correct refusals | Total | First chat | Warm median | Warm max | Cgroup peak including cache |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Llama 3.2 3B](../evidence/bakeoff-llama.json) | 5/11 | 4/5 | 9/16 | 7.23s | 3.52s | 6.90s | 4.144 GiB |
| [Qwen3 4B](../evidence/bakeoff-qwen.json) | 7/11 | 5/5 | 12/16 | 6.78s | 4.59s | 8.22s | 2.702 GiB |

Qwen answered the Granite escalation paraphrase and Lantern archive question, and declined to infer the Basalt approver from an unrelated heading. It abstained on four supported questions: Granite recordkeeping, Tamarack, Kestrel delivery and Driftwood rendezvous. Both models missed those cases. This evaluates retrieval and selection together; the misses cannot be attributed to model quality alone. The cache-inclusive peaks are not model RAM requirements.

## Packaged candidate (not the published release)

The first retrieval revision passed the original suite but [missed one of ten additional questions](../evidence/qwen-rc1-holdout.json). The record identifier was on the line above the answer. After adding bounded document-number evidence and regression tests, the same fixed suites passed [16/16](../evidence/qwen-rc3/cases.json) and [10/10](../evidence/qwen-rc3/holdout.json). These are now regression tests, not unseen accuracy estimates. The model comparison above predates those retrieval changes. Under concurrent build load warm medians were 6.51 and 14.24 seconds; the second suite missed the ten-second target. [Verification and upload/restart](../evidence/qwen-rc3/measure.json) passed. The launcher and headless browser passed two start → API → UI → stop cycles. This tests the container, not VM performance.

To reproduce from the repo root, prepare the pinned base image from `app/Qwen-Containerfile` and the model below. Set `TMPDIR` to a writable temporary directory. Disconnect before building. Use dedicated local tags, a free port 18082 and a fresh results directory. The browser rehearsal also requires Python Playwright with Chromium installed.

```sh
sh app/qwen-base.sh /path/to/Qwen3-4B-Instruct-2507-Q4_K_M.gguf &&
sh app/qwen-build.sh &&
image=$(podman image inspect localhost/sai-qwen:candidate --format '{{.Id}}') &&
python3 -B benchmark/accept_candidate.py "$image" ./new-results &&
python3 -B demo/tests/measure.py "$image" > ./new-results/measure.json &&
python3 -B benchmark/rehearse.py "$image"
```

For a manual demonstration on the prepared machine, run `python3 -B demo/start_candidate.py "$image"` in the same shell and wait for `PASS`. This launcher uses a separate container per build and never changes `sovereign-121`.

## Original comparison

Run on an idle x86-64 Podman machine, one fresh container at a time. Keep the judge image unchanged. Both models use the v1.2.1 entrypoint and BGE, 4096 context, a two-CPU quota, 5 GiB memory/swap ceiling, network disabled, no host mounts. The candidate GGUF is copied into a disposable container before startup. Download only the model file; do not install Python code from model repositories.

Candidate: [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507), Apache-2.0, [Unsloth Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9). The comparison checks the published file SHA-256 and the server model name. The release's in-app verification pins Llama; Qwen does not inherit that verification or qualify for release without a separate rebuild, verification and boot test.

```sh
# Pull the pinned v1.2.1 image per the main README before disconnecting.
python3 benchmark/compare.py /path/to/Qwen3-4B-Instruct-2507-Q4_K_M.gguf /path/to/new-results
```

Fixed suite SHA-256: `e05e7db771e28c193fb2b000b8b379977ac53dd79da1309a6a2f4538b1b41b8c`. Two bundled files, five fictional uploads, eleven answerable questions and five negatives. The first two questions precede uploads. Positive answers require all facts, correct file and page, and numbered verbatim quotations. Negatives require exact abstention and zero citations. First means the first chat request, not a cold host cache. Warm latencies include failed questions and abstentions; cgroup memory peak includes file cache.

Prioritize a correct cited demonstration and no false answers over speed. Reject a challenger that fails either bundled walkthrough, Marigold, or any negative. Require a better positive score than the incumbent and a warm median below ten seconds to justify switching. A tie favors the already tested model. This is a small task-specific test, not a general ranking. Inspect raw answers and any setup errors before deciding.
