import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
QWEN = 'Qwen3-4B-Instruct-2507-Q4_K_M.gguf'
LLAMA = 'llama-3.2-3b-instruct-q4_k_m.gguf'


class Overlay(unittest.TestCase):
    def test_swap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            models = root / 'app/models'
            models.mkdir(parents=True)
            (models / LLAMA).write_bytes(b'old')
            (models / 'embedding').write_bytes(b'keep')
            unit = root / 'sovereign.service'
            original = (HERE / unit.name).read_text()
            unit.write_text(original)
            source = root / QWEN
            source.write_bytes(b'candidate')
            source.chmod(0o600)
            cmd = ['sh', HERE / 'qwen.sh', root, source, unit]
            bad = subprocess.run(cmd + ['0' * 64], capture_output=True)
            self.assertNotEqual(bad.returncode, 0)
            self.assertTrue((models / LLAMA).exists())
            self.assertEqual(unit.read_text(), original)
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            extra = models / 'other.GGUF'
            extra.write_bytes(b'unknown')
            self.assertNotEqual(subprocess.run(cmd + [digest], capture_output=True).returncode, 0)
            self.assertTrue(source.is_file())
            extra.unlink()
            subprocess.run(cmd + [digest], check=True)
            self.assertFalse((models / LLAMA).exists())
            self.assertEqual((models / QWEN).read_bytes(), b'candidate')
            self.assertEqual((models / QWEN).stat().st_mode & 0o777, 0o644)
            self.assertEqual((models / 'embedding').read_bytes(), b'keep')
            self.assertEqual(unit.read_text(), original.replace(LLAMA, QWEN))
