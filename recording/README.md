# Local walkthroughs

[Qwen browser demo (MP4)](Qwen-local.mp4) · 59.72 seconds, 1280 × 720. Recorded from the portable build at `6ff2fcd` on an Intel Mac using the browser workflow below with Qwen identity and verification checks. This is not a VM boot or Apple silicon recording. `Sovereign-AI.mp4` is the earlier v1.2.0 Llama demo.

## Recording workflow

On the prepared Mac, with the demo already available at `http://127.0.0.1:18082` and only the two example Markdown files in the library, run `python3 recording/record.py` from the project root. Requires Python Playwright with Chromium and its video support, Pillow, macOS Arial Bold, and FFmpeg with libx264. The script neither starts nor stops the demo.

The recording is headless Chromium only. It runs the app’s verification, asks about Granite, opens the citation and original, then asks for the undocumented budget. It checks the UI against the live responses and the example document, including the exact abstention and empty citations. No desktop, terminal, microphone, uploads or document removals are involved.

FFmpeg adds chapter headings above the browser, trims the edges and fades in and out. Long waits are shortened and labeled; the app’s reported latency is untouched. It writes `../Sovereign-AI-Deliverables/Sovereign-AI.mp4` relative to the project root, replacing the previous export. The local WebM, chapter timings and graphics are ignored. To re-encode the last successful capture without repeating queries, run `cd recording && python3 -c 'import record; record.render()'`.
