# Offline Qwen v1.3.1

[Watch the 67-second demo](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/releases/download/v1.3.1/Offline-Qwen-1.3.1.mp4). The app refuses a question, answers it from the [fictional PDF](../demo/Estuary-operations.pdf), then refuses it again after the file is removed. The two highlighted passages in the summary are on page 2. The recording shows the Intel Mac container with shortened waits, not a guest boot. [Repeat the walkthrough](../JUDGE.md).

## Earlier Granite demo (v1.3.0)

The last question is deliberate. First, the app shows where the [Granite procedure](../demo/documents/GR-2026-042.md) says **47 minutes**. Then we ask what the project costs. The same file says nothing about a budget, so the app gives no figure and cites no source. [Try both questions yourself](../JUDGE.md#follow-along-with-the-video).

[Qwen browser demo (MP4)](Qwen-local.mp4) · 59.72 seconds, 1280 × 720. Recorded from the portable build at `6ff2fcd` on an Intel Mac using the browser workflow below with Qwen identity and verification checks. This is not a VM boot or Apple silicon recording. `Sovereign-AI.mp4` is the earlier v1.2.0 Llama demo.

## Recording workflow

On the prepared Mac, with the demo already available at `http://127.0.0.1:18082` and only the two example Markdown files in the library, run `python3 recording/record.py` from the project root. Requires Python Playwright with Chromium and its video support, Pillow, macOS Arial Bold, and FFmpeg with libx264. The script neither starts nor stops the demo.

The script records only the Chromium window. It runs verification, checks the Granite answer against the source, then checks that the budget question returns the expected message with no citations. It does not capture your desktop, terminal or microphone.

FFmpeg adds chapter headings above the browser, trims the edges and fades in and out. Long waits are shortened and labeled; the app’s reported latency is untouched. It writes `../Sovereign-AI-Deliverables/Sovereign-AI.mp4` relative to the project root, replacing the previous export. The local WebM, chapter timings and graphics are ignored. To re-encode the last successful capture without repeating queries, run `cd recording && python3 -c 'import record; record.render()'`.
