"""Prepare or launch the pinned public Qwen container with Podman."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

from portable.run import preflight

IMAGE = (
    "ghcr.io/dfritz603-afk/sovereign-ai-in-a-box-public"
    "@sha256:830a84c7851ab5e18e7a56ff085af6819acae1cab98ea6306ea4de4b037fc54f"
)
IMAGE_IDS = {
    "amd64": "16ff85390f1a422a14cfa4a75e04dbfe8e0dfdea0d1e9700add97fba12ed0f56",
    "arm64": "db4f9e67a7cc8e9cc2080a7dea3bb9f946725892ccaa0e5c825c5037d2f82853",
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
        print("Qwen v1.3.0 is available locally. To launch offline: python3 qwen.py start")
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
