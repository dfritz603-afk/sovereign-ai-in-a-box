"""Prepare or launch the pinned public Qwen container with Podman."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

from portable.run import preflight

IMAGE = (
    "ghcr.io/dfritz603-afk/sovereign-ai-in-a-box-public"
    "@sha256:1a559d0ca55bba9de2b4e00bf8c1ab50cc763de1c0e51091b4cffa9286dc5a73"
)
IMAGE_IDS = {
    "amd64": "bd3c9a7740e6138ecd93ec0fc710a2b38152fa53c26a89b03653307231b1a3b7",
    "arm64": "6c4c7390e5a7367e1d49c57392995c11ad3df660659b89f6652057e3255b3602",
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
