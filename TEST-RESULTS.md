# Container acceptance — 29 December 2026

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

## Local artifacts (not in Git)

- Browser recording `Sovereign-AI.mp4`, 61.40 s, H.264 1280×720, shortened waits labeled. SHA-256 `bc39208611bc59422fb6b7c3db94e6afbab20b3063e2fcf85c678f155d956904`.
- Rocky disk candidate `sovereign.qcow2`, SHA-256 `a14508c47ec8aed911215008e08dec300e15b430de16b546e3ceeeef9e0c8cb6`. `qemu-img check` found no errors. Boot, guest query and reboot remain unverified.
- v1.2.0 `sovereign.oci`, SHA-256 `4f1a6c09a66709e1f028784e11a22a18c9864b46f5ad06631c7c7c18b09841c9`. Not the historical `forge.oci` archive.
