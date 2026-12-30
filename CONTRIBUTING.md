# Development checks

Run commands from the repository root. Use a short-lived branch and keep changes to the launcher, model behavior and release packaging independently reviewable.

## Fast checks

Python 3.9+ and Ruff are sufficient for lint and launcher development. On macOS or Linux with the standard command-line tools, run:

```sh
ruff check .
python3 -B -m unittest test_qwen
for suite in app appliance demo/tests portable; do
    python3 -B -m unittest discover -s "$suite" || exit 1
done
git diff --check
```

Unit tests simulate some external services. They cannot establish that a model answers or that a guest boots.

## Release playback

Install Playwright and Chromium in a disposable environment. With the release already [pulled](JUDGE.md) and the bridge stopped:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install playwright
python -m playwright install chromium
arch=$(podman info --format '{{.Host.Arch}}')
image=$(python3 -B -c 'import qwen, sys; print(qwen.IMAGE_IDS[sys.argv[1]])' "$arch")
python3 -B benchmark/rehearse.py "$image" --release
```

The rehearsal starts the real launcher twice, asks the sample questions through HTTP and Chromium, checks the highlighted quotes and verifies that the app gives neither a figure nor a citation for the missing budget, then verifies the stopped container identity and isolation. Test only with fictional files. Do not publish local uploads or logs.

## Which build am I testing?

- `qwen.py` runs **published** image bytes. Editing `app/` does not modify that image.
- To exercise changed application code, follow the [local build guide](portable/README.md) and use `--portable` with the new local image ID instead of `--release`.
- The [benchmark](benchmark/README.md) uses fixed cases. Retain failed results and identify the exact build when reporting improvements.
- Only [guest acceptance](appliance/BUILD.md) demonstrates an independent OS boot. A container shares its host kernel.
