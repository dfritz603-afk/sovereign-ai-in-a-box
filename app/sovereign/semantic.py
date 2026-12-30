"""Optional local BGE-small-en-v1.5; never fetch assets at runtime."""

import hashlib
import logging
import re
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


def overview_candidates(root, subject):
    """Collect bounded extractive candidates from a single unambiguous source."""
    from .retrieval import _pages, _terms

    paths = [p for p in sorted(root.iterdir()) if not p.is_symlink() and p.is_file()
             and p.suffix.lower() in {'.md', '.txt', '.pdf'}]
    named = [p for p in paths if p.name.casefold() == subject.casefold()]
    if not named and subject.casefold().endswith(('.md', '.pdf', '.txt')):
        return []
    if not set(_terms(subject)):
        return []
    pattern = re.compile(r'(?<!\w)' + r'\s+'.join(map(re.escape, subject.split())) + r'(?!\w)', re.I)
    result = []
    for path in named or paths:
        collected = []
        seen = set()
        for page, text in enumerate(_pages(path), 1):
            # Preserve physical page offsets. Only PDF layout lines can wrap mid-sentence.
            pdf = path.suffix.lower() == '.pdf'
            boundary = r'(?<=[.!?])\s+|\n\s*\n' if pdf else r'(?<=[.!?])\s+|\n+'
            left = 0
            under_heading = False
            for boundary_match in re.finditer(boundary + r'|\Z', text):
                right = boundary_match.start()
                start, left = left, boundary_match.end()
                quote = text[start:right].strip()
                if not quote:
                    continue
                if quote.startswith('#'):
                    under_heading = bool(pattern.search(quote))
                    continue
                if pdf:
                    # Skip running headers above a sentence without rewriting the source.
                    lines = quote.splitlines(keepends=True)
                    while len(lines) > 1 and (lines[0].startswith('©') or
                                               re.search(r'\bPage\s+\d+\s*$', lines[0], re.I)):
                        start += len(lines.pop(0))
                    quote = ''.join(lines).strip()
                direct = bool(pattern.search(quote))
                # A heading alone does not license statements about a different
                # entity. Accept an implicit subject only with a clear back-reference.
                continuation = under_heading and re.match(
                    r'^(?:It|They|Its|Their|This(?=\s+(?:is|was|has|can|will|does)\b))\b', quote)
                if not (named or direct or continuation):
                    under_heading = False
                    continue
                if not 24 <= len(quote) <= 480 or len(quote.split()) < 5:
                    continue
                key = ' '.join(quote.casefold().split())
                if key in seen:
                    continue
                seen.add(key)
                hit = dict(file=path.name, page=page, quote=quote,
                           context=text[max(0, start-180):right+180])
                collected.append((direct, hit))
                if len(collected) == 60:
                    break
            if len(collected) == 60:
                break
        if collected:
            if result:
                return []  # Require the filename rather than mixing similarly named subjects.
            result = [h for _, h in sorted(collected, key=lambda pair: not pair[0])[:7]]
    return result
