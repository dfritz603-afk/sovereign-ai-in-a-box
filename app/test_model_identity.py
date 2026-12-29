import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from sovereign import verification as v

class Identity(unittest.TestCase):
    def test_not_interchangeable(self):
        qwen = 'Qwen3-4B-Instruct-2507-Q4_K_M.gguf'
        llama = 'llama-3.2-3b-instruct-q4_k_m.gguf'
        self.assertEqual(v.PINS[qwen], '3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597')
        self.assertNotEqual(v.PINS[qwen], v.PINS[llama])
        with tempfile.TemporaryDirectory() as d, patch('sovereign.verification.hashlib.sha256') as h:
            for filename in (qwen, llama, 'unknown.gguf'):
                path = Path(d)/filename
                path.write_bytes(b'test')
                with patch.dict(os.environ, SCOUT_LLM_MODEL_PATH=str(path)):
                    for model, digest in v.PINS.items():
                        h.return_value.hexdigest.return_value = digest
                        self.assertEqual(v._hash()[0], filename == model)