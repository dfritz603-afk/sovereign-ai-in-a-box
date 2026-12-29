"""Optional local BGE-small-en-v1.5; never fetch assets at runtime."""

import hashlib
import logging
from functools import lru_cache
from pathlib import Path

# BAAI/bge-small-en-v1.5 @ 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a
_TOKENIZER = 'd241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66'


@lru_cache(maxsize=1)
def _load(directory):
    import onnxruntime as ort
    from tokenizers import Tokenizer

    root = Path(directory)
    data = (root / 'tokenizer.json').read_bytes()
    if hashlib.sha256(data).hexdigest() != _TOKENIZER:
        raise ValueError('Unexpected tokenizer')
    tokenizer = Tokenizer.from_str(data.decode())
    tokenizer.enable_truncation(max_length=512)
    tokenizer.enable_padding()
    session = ort.InferenceSession(str(root / 'bge-small-en-v1.5.onnx'),
                                   providers=['CPUExecutionProvider'])
    return tokenizer, session


def _embed(tokenizer, session, texts):
    import numpy as np

    batch = tokenizer.encode_batch(texts)
    inputs = {name: np.asarray([getattr(row, field) for row in batch], dtype=np.int64)
              for name, field in [('input_ids', 'ids'), ('attention_mask', 'attention_mask'),
                                  ('token_type_ids', 'type_ids')]}
    cls = session.run(['last_hidden_state'], inputs)[0][:, 0]
    return cls / np.maximum(np.linalg.norm(cls, axis=1, keepdims=True), 1e-12)


def fallback(directory, question, candidates, limit):
    try:
        model = _load(directory)
        query = _embed(*model, [question])[0]
        # Short keyword searches can score highly on a single shared term.
        threshold = 0.68 if len(question.split()) >= 5 else 0.78
        matches = []
        for start in range(0, len(candidates), 16):
            batch = candidates[start:start + 16]
            scores = _embed(*model, [hit['quote'] for hit in batch]) @ query
            for score, hit in zip(scores, batch):
                if score >= threshold:
                    matches.append((score, hit))
        ranked = sorted(matches, key=lambda pair: pair[0], reverse=True)
        return [hit for _, hit in ranked[:limit]]
    except Exception:
        logging.getLogger(__name__).warning('Local semantic retrieval unavailable')
        return []
