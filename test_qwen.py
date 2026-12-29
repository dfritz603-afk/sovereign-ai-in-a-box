"""Release launcher contract: immutable identity and no implicit downloads."""

import subprocess
import unittest
from unittest.mock import patch

import qwen


class LauncherTests(unittest.TestCase):
    def setUp(self):
        self.preflight = self.mock("preflight")
        self.pull = self.mock("subprocess.run")
        self.inspect = self.mock("subprocess.check_output")
        self.launch = self.mock("os.execv")
        self.preflight.return_value = "amd64"

    def mock(self, name):
        target = patch("qwen." + name)
        self.addCleanup(target.stop)
        return target.start()

    def test_pull_uses_digest_and_does_not_start(self):
        self.inspect.return_value = qwen.IMAGE_IDS["amd64"] + " amd64"
        qwen.run("pull")
        self.assertRegex(qwen.IMAGE, r"@sha256:[a-f0-9]{64}$")
        self.pull.assert_called_once_with(["podman", "pull", qwen.IMAGE], check=True)
        self.launch.assert_not_called()

    def test_offline_start_by_platform(self):
        for arch in ("arm64", "amd64"):
            with self.subTest(arch=arch):
                self.preflight.return_value = arch
                image = qwen.IMAGE_IDS[arch]
                self.inspect.return_value = f"sha256:{image} {arch}\n"
                qwen.run("start")
                self.assertEqual(self.launch.call_args.args[1][-1], image)
        self.pull.assert_not_called()

    def test_wrong_image_or_arch_never_starts(self):
        for value in ("0" * 64 + " amd64", qwen.IMAGE_IDS["amd64"] + " arm64"):
            self.inspect.return_value = value
            with self.assertRaises(RuntimeError):
                qwen.run("start")
        self.launch.assert_not_called()

    def test_missing_image_never_triggers_download(self):
        self.inspect.side_effect = subprocess.CalledProcessError(1, "podman")
        with self.assertRaisesRegex(RuntimeError, "qwen.py pull"):
            qwen.run("start")
        self.pull.assert_not_called()
        self.launch.assert_not_called()
