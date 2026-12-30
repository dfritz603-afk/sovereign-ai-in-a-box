# Evidence quality · local candidate

This is an experimental application layer over the pinned Qwen v1.3.0 image. `qwen.py` still launches the published release. Do not reuse a container holding personal uploads for these tests.

From the repository root, with the base image cached (`python3 qwen.py pull`), run:

```sh
podman build --pull=never --network=none -f app/Evidence.Containerfile -t localhost/sovereign-evidence:dev app
image=$(podman image inspect localhost/sovereign-evidence:dev --format '{{.Id}}')
python3 -B demo/start_candidate.py "${image#sha256:}" --port 18083
```

After `PASS`, open http://127.0.0.1:18083. Use one model at a time on a memory-constrained machine. Stop with Ctrl-C. Reopening the same local image resumes its own library; earlier uploads are not migrated.

Try `Summarize Project Granite` or `Summarize GR-2026-042.md`. A summary selects up to three passages, not a free-form rewrite. Each reference opens the original excerpt. Name a specific file when more than one document discusses the same subject. Short, explicit subject names work best. The selector reads a bounded set of passages and may omit later details. Scanned pages need OCR first.

## Checks

`python3 -B benchmark/briefs.py http://127.0.0.1:18083` uploads a synthetic three-page technical PDF and a separate Markdown handover to a **fresh** demo library, checks both files byte-for-byte and grades 12 responses. These include a named summary, questions using different wording, similar entities and four missing facts. Unsupported questions must return the exact refusal with no citations. A summary must contain both required facts and match its numbered evidence. The program reports results as JSON and exits nonzero on a mismatch.

On a separate fresh demo library, `python3 -B benchmark/check_summary.py http://127.0.0.1:18083` uses headless Playwright Chromium to check the same summary, click each source and verify the highlighted text. Both tests leave the fictional files in the test container. Do not delete an existing library to make a test pass.

Run the existing suites separately as documented in [the benchmark guide](README.md). These are fixed regression cases, not a general accuracy estimate. The container is not the standalone guest appliance.
