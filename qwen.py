"""Prepare or launch the pinned public Qwen container with Podman."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

from portable.run import preflight

IMAGE = (
    "ghcr.io/dfritz603-afk/sovereign-ai-in-a-box-public"
    "@sha256:3aeda28c9585135fdbf39e418287dcb8f581a7904e5ad914b4c42ede5339e0dc"
)
IMAGE_IDS = {
    "amd64": "88ed62700ec5b233c514cde202489f91f3abf0fd21f3adeb0ce0d2f81d8b1a54",
    "arm64": "af0f59d7c6728e30d37327618ac0f332acc2d2a0f4aa163e74fd692fdb306a72",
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
