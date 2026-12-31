"""Prepare or launch the pinned public Qwen container with Podman."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

from portable.run import preflight

IMAGE = (
    "ghcr.io/dfritz603-afk/sovereign-ai-in-a-box-public"
    "@sha256:13aafa53a745012a5a89082f5987c7dc75f142303e196a3c88db1e64efb2e8d0"
)
IMAGE_IDS = {
    "amd64": "1aae0baa3257f6cced770630911410eec82ebbbc1d157bae467eab3453a95d7c",
    "arm64": "d73741be8d0a8589b8a1ebcbb42c109a756635ef6fdaedf50f1ee16ba1b49599",
}
LAUNCHER = Path(__file__).resolve().parent / "demo" / "start_candidate.py"


def run(action: str) -> None:
    arch = preflight()
    image_id = IMAGE_IDS[arch]
    if action == "pull":
        subprocess.run(["podman", "pull", IMAGE], check=True)

    # Inspect only local storage. Never resolve a mutable tag at startup.
    try:
        actual = subprocess.check_output(
            ["podman", "image", "inspect", "--format", "{{.Id}} {{.Architecture}}", image_id],
            text=True,
        )
    except subprocess.CalledProcessError as exc:
        raise RuntimeError("Image unavailable. Run python3 qwen.py pull while online.") from exc
    if actual.strip().removeprefix("sha256:") != f"{image_id} {arch}":
        raise RuntimeError("Unexpected image ID or platform. Refusing to start.")
    if action == "pull":
        print("Qwen v1.3.1 is available locally. To launch offline: python3 qwen.py start")
        return

    # Replace this process so Ctrl-C reaches the existing shutdown handler.
    os.execv(sys.executable, [sys.executable, "-B", str(LAUNCHER), image_id])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("pull", "start"))
    try:
        run(parser.parse_args().action)
    except (RuntimeError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"{error}\nCheck Podman and port 18082. See JUDGE.md.")
