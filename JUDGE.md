# Offline judging card · Qwen RC3

**On a different laptop:** For M-series Macs use the [Apple silicon preview](portable/README.md) for setup and launch, then use the three questions below. For an x86 RC3 rebuild follow [the build steps](benchmark/README.md). The ID below is only for the original presenter machine. The prebuilt Llama fallback and VM instructions are x86-only.

**Local candidate:** Qwen3-4B-Instruct-2507 Q4_K_M. **Public v1.2.1:** Llama 3.2 3B, not Qwen.

On the prepared x86-64 machine, disconnect from the network. Keep Podman running and port 18082 free. Use only the bundled fictional documents.

```sh
cd ~/Documents/sovereign-ai-in-a-box &&
python3 -B demo/start_candidate.py 4050f92c4b1dfd2dfb0e0ec081369ac2d87f6128d297c5dd677341a8ee0ec28c
```

Wait for `PASS`. Leave the terminal open and visit **http://127.0.0.1:18082**. Ask one question at a time. For each positive, click `[1]` and check both facts against the highlighted quote.

| Ask | Pass condition |
|---|---|
| What is the Project Granite recovery phrase and escalation window? | **Copper Falcon 731**, **47 minutes** · `GR-2026-042.md`, p. 1 |
| What is the Project Basalt recovery phrase and escalation window? | **Silver Pine 208**, **12 minutes** · `BS-2026-019.md`, p. 1 |
| What is the capital of France? | “I couldn't find an answer in the documents.” **Zero citations.** |

**Stop:** Press Ctrl-C in the launcher terminal. **Fallback:** If RC3 fails, stop it first. With public v1.2.1 already cached, run `python3 demo/start.py`, wait for `PASS`, then reload the same URL. Label this run **Llama**, not RC3. Otherwise show the [recorded RC3 answers](evidence/qwen-rc3/cases.json) as evidence, not a live run.

**Separate VM proof:** The [RC3 serial record](evidence/qwen-rc3/guest.json) shows two distinct QEMU boots with no NIC, only `lo`, and a cited Granite answer on each. The previous PASS marker survived reboot; guest uploads were not tested. Software emulation took minutes per answer. This was a guest-only API test, not the browser demo.

[RC3 results](benchmark/README.md): 16/16 and 10/10 on fixed regression sets, not unseen accuracy. Retrieval can miss answers; one warm median exceeded ten seconds under load.
