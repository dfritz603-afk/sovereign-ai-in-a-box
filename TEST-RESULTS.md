# Verification results

## Public Qwen v1.3.1

[Native Linux ARM64 and AMD64 playback](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/actions/runs/53016337010) used the same index now tagged `v1.3.1` (`sha256:13aafa53a745012a5a89082f5987c7dc75f142303e196a3c88db1e64efb2e8d0`). Each runner pulled anonymously, checked the platform image ID, ran the model without external networking, checked a new upload after restart, and passed 16 original, 10 additional and 12 technical-document cases. Both launches on each runner passed four API and four Chromium checks. These are fixed regression cases, not a general accuracy estimate or a test of macOS on Apple silicon.

[First](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/actions/runs/53012318403) and [second](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/actions/runs/53014325697) candidates each missed one of two facts in the ARM64 summary. The final selector checks additional passages with Qwen when only one is selected. The same two-fact test passed without relaxing the criteria.

The [walkthrough](JUDGE.md) uses a three-page fictional PDF, not a file baked into the image. On an Intel Mac, the local launcher returned no answer before upload, cited page 2 after upload, retained the exact file across restart and refused again after removal. Both summary highlights matched the original extracted text, including whitespace. The [release recipe](app/Release.Containerfile) adds the application to the pinned v1.3.0 runtime; the guest boot results below are from a different build.

## Public Qwen v1.3.0

[Clean-runner validation](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/actions/runs/52634800023) pulled the public tag without registry credentials on Linux ARM64 and AMD64. Each job checked image identity, tested real answers and abstention, verified an upload across restart and ran the browser/API suite twice. This is **container** evidence, not a Mac hardware or guest-boot test.

[Public image](https://github.com/users/dfritz603-afk/packages/container/sovereign-ai-in-a-box-public/1869408785) · [Reproduction steps](JUDGE.md) · [Distribution source](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/tree/849a5a90f09e77a78cc966039281be2d77ec4957/release/1.3.0)

The measurements below are from separate builds on 29 December 2026. They do not predict latency on another machine.

## Portable Rocky build · Mac setup path

The [native Linux ARM64 run](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/actions/runs/52624702898) built from public sources on a clean Ubuntu ARM runner at `26fcd78`. It measured 8.95 s from container creation to a verified answer (excludes setup), verified uploads after restart, then passed two launcher cycles with Granite, Basalt and an unsupported question in both the API and Chromium. Both cycles stopped with container network mode `none`. The [first run](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/actions/runs/52623641107) built the image but failed before inference because the API test imported Playwright; that import now occurs only in the browser test.

On an Intel Mac using Podman, a fresh checkout reusing the locally built portable image also passed both browser/API cycles and the separate upload/restart test (8.994 s to first verified answer). Neither result tests macOS on physical Apple silicon, the standalone VM or all possible questions. Use the [Mac guide](portable/README.md) to check the actual presentation laptop.

## Hackathon candidate · Qwen RC3

Use the [judging card](JUDGE.md) for the prepared machine. The [head-to-head comparison](benchmark/README.md) separated model choice from subsequent retrieval fixes. No Qwen weights or disk are included in the repository.

| Container suite | Correct | First chat | Warm median | Warm max |
|---|---:|---:|---:|---:|
| [Idle, original](evidence/qwen-rc3/idle/cases.json) | 16/16 | 7.35 s | 4.52 s | 8.28 s |
| [Idle, additional](evidence/qwen-rc3/idle/holdout.json) | 10/10 | 11.20 s | 5.09 s | 7.70 s |
| [Concurrent build, original](evidence/qwen-rc3/cases.json) | 16/16 | 10.31 s | 6.51 s | 11.15 s |
| [Concurrent build, additional](evidence/qwen-rc3/holdout.json) | 10/10 | 19.37 s | 14.24 s | 22.29 s |

Each run covers the same 17 answerable and nine unsupported cases across the two suites. First chat excludes boot and health checks. After one initial holdout miss and a retrieval correction, these are fixed regression sets. [Upload, restart and verification](evidence/qwen-rc3/measure.json) ran separately. Do not extrapolate from these fictional examples to arbitrary documents.

**OS boot:** [Qwen serial evidence](evidence/qwen-rc3/guest.json) and [earlier Llama run](evidence/guest-121.json). On Qwen, QEMU software emulation with no NIC reached a verified Granite answer at 802.353 s, rebooted, showed the prior PASS marker and a different boot ID, answered again at 1508.035 s and powered off at 1513.101 s. The disk checksum and model file were verified during preparation. Guest acceptance checked the model name on both boots, not a runtime rehash inside the guest. The VM persisted the marker, not an uploaded document. Use the container for live interaction.

## Public container v1.2.1

[Raw timings and responses](evidence/v1.2.1.json). Fresh container with no network, 2 CPUs / 5 GiB, same host as the baseline. An earlier pre-release under load failed an HTTP request during the Marigold test (curl exit 22; exact status was not retained). The release extends the 15-second per-passage timeout to a shared 70-second selection budget, reports HTTP errors in the UI, and checks a live Basalt citation on launch. This does not establish the cause on any other machine.

| Check | Seconds | Observed |
|---|---:|---|
| Start to first verified answer | 13.542 | Includes service health and Granite |
| Granite | 10.222 | Correct quote |
| Basalt | 7.196 | Correct quote |
| Unsupported | 0.828 | No citation |
| Verification | 11.534 | All five checks passed |
| New upload query | 5.600 | Both sentences cited |
| After restart | 14.587 | Identical file bytes and both facts |

`demo/tests/live_acceptance.py` also passed all six API and Chromium cases on the release image. These times are individual observations, not latency guarantees. No VM timing is included here.

### Additional release checks

A fresh clone with the registry image pulled by digest into the same Podman store passed the six API and browser cases again. A deliberate `SOVEREIGN_ANSWER_SECONDS=1` run produced a model timeout: Chromium displayed HTTP 504, a retry instruction and re-enabled the sample button. The provider checks its deadline between operations; it is not an instantaneous interrupt.

The model missed “How long do I have to escalate Project Granite?” despite retrieval finding the passage. “What is the escalation window for Project Granite?” returned the correct quote. “What documents do you have?” returned one document line rather than a complete inventory; use the library or `/status`. An absent Granite budget correctly produced an uncited abstention. This is an extractive demo, not general question answering.

## Local candidate — passed

[Raw candidate results](evidence/candidate.json). The revised selector asks the local Llama model to decide whether a passage answers every part of the question. Retrieval can join adjacent sentences in a paragraph and prefers complete lexical matches over approximate matches. Distinct approved full matches still surface potential conflicts. This is a heuristic, not general entity resolution.

| Step | Seconds | Outcome |
|---|---:|---|
| Container creation through first verified citation | 11.078 | Includes startup, checks and Granite |
| Creation to health | 3.102 | Loopback only |
| Granite request | 7.508 | Both facts and exact quote |
| Basalt request | 3.056 | Both facts and exact quote |
| Unsupported question | 0.811 | Abstained without citations |
| In-app verification | 7.473 | All five checks passed |
| Marigold upload | 0.183 | Fictional two-sentence document |
| Marigold request | 2.836 | Both facts in a single verbatim passage |
| Container restart to health | 2.833 | Original upload bytes verified separately |
| Marigold after restart | 7.110 | Both facts cited again |

One measured run, same host and limits as below. Two additional consecutive `live_acceptance.py` runs against the candidate passed Granite, Basalt and unsupported queries over both HTTP and Chromium, including highlighted citation checks. This is not a VM boot result. The recording shows the older public image.

Local `sovereign-candidate.oci` SHA-256: `374e68a30e6236d0d51ff630b5bc62e9c5253fc85206552f0ad62e2814618343`.

Superseded Rocky disk `sovereign-local-app.qcow2` SHA-256: `b8a912a16b17be2f47b3e7334e063b2a21ff34e93a38e04176ac2ab52ef652da`. Disk structure, output checksum and all seven staged app file hashes passed. **Failed guest acceptance:** the console booted but the API was unreachable. On the second run `journalctl` identified `217/USER`: the account was present only inside the service filesystem, not the Rocky guest that starts the service.

## Historical baseline (commit c675af6)

**Baseline: failed.** The browser recording shows a successful Granite example and an unsupported budget question, not a clean regression run. A previous recording attempt failed verification. An initial automated run stopped at Basalt; the following complete runs retain all answer failures.

Intel Core i9-9980HK Mac, 32 GiB host, Podman 5.8.0 (8 GiB Linux VM already running). Fresh unprivileged containers, two CPU equivalents and 5 GiB memory each, no mounts, no pull, `--network none`; only `lo` observed. Llama 3.2 3B Instruct Q4_K_M. No claim of host disconnection. Each column is one run; wall seconds include Podman exec and curl, not browser rendering. Health is not model readiness or OS boot. Ingest measures file submission, not indexing; documents are searched at query time.

| Step | [Public v1.2.0](evidence/v1.2.0.json) | [Source rebuild](evidence/rebuild.json) | Result on both |
|---|---:|---:|---|
| Create to health | 2.761 | 2.954 | Ready for requests |
| First query: Granite | 15.652 | 15.926 | Correct facts and verbatim citation |
| Basalt | 12.070 | 10.722 | Incorrect abstention |
| Unsupported question | 0.301 | 0.373 | Correct abstention, no citations |
| Upload fictional Marigold | 0.198 | 0.200 | Accepted |
| Marigold | 11.035 | 11.785 | Phrase cited; missing 36 minutes |
| Restart to health | 2.885 | 2.830 | Same container |
| Marigold after restart | 15.849 | 15.931 | Upload still retrievable; same incomplete answer |

From the repo root with Python 3.10+, Python Playwright and the image already cached:

```sh
python3 -B demo/tests/measure.py ff54a8daaee6
sh app/build.sh
python3 -B demo/tests/measure.py localhost/sovereign-source:offline-review
```

The runner emits JSON and exits nonzero on an answer mismatch. It creates and removes its own container. The raw reports include the exact image IDs. Use the baseline source revision for the second column. Do not infer VM acceptance from these results.

## Artifacts (only the video is in Git)

- Browser recording `Sovereign-AI.mp4`, 61.40 s, H.264 1280×720, shortened waits labeled. SHA-256 `bc39208611bc59422fb6b7c3db94e6afbab20b3063e2fcf85c678f155d956904`.
- Rocky disk candidate `sovereign.qcow2`, SHA-256 `a14508c47ec8aed911215008e08dec300e15b430de16b546e3ceeeef9e0c8cb6`. `qemu-img check` found no errors. Historical disk; superseded. Do not use it for acceptance.
- v1.2.0 `sovereign.oci`, SHA-256 `4f1a6c09a66709e1f028784e11a22a18c9864b46f5ad06631c7c7c18b09841c9`. Not the historical `forge.oci` archive.
