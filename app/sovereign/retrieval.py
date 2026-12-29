"""Scan local documents at query time; no persistent index or remote services."""

import os
import re
from pathlib import Path

_STOP = set("""a an the is are was were be been do does did can could should would
what which where when why who how much many long for of to on from in at by with
about and or it this that our my i we you please tell me say says according to
has have had will there any s must before""".split())


def _terms(text):
    for word in re.findall(r"[^\W_]+", text.casefold()):
        if word not in _STOP:
            if len(word) > 4 and not word.endswith(('ss', 'us', 'is')):
                word = word.removesuffix('s')
            yield re.sub(r'^escalat(?:e|ed|ing|ion)$', 'escalate', word)


def _pages(path):
    if path.suffix.lower() == '.pdf':
        try:
            from pypdf import PdfReader

            with path.open('rb') as stream:
                for page in PdfReader(stream).pages:
                    yield page.extract_text() or ''
        except Exception:
            # Missing optional dependency, encrypted or malformed document.
            return
    elif path.suffix.lower() in {'.txt', '.md'}:
        try:
            yield path.read_bytes().decode('utf-8-sig')
        except (OSError, UnicodeError):
            return


def retrieve(root: Path, question: str, limit=3) -> list[dict]:
    """Rank lexical evidence, semantic matches, then query-only headings."""
    query = list(_terms(question))
    if not query or limit <= 0:
        return []
    required = set(query)
    # Cosine similarity alone confuses different populations, amounts and benefits.
    qualifiers = {'paid', 'unpaid', 'contractor', 'sick', 'parental', 'not', 'never'}
    anchors = {term for term in required if term in qualifiers or any(c.isdigit() for c in term)}
    phrase = ' ' + ' '.join(query) + ' '
    hits = []
    directory = os.getenv('SCOUT_BGE_DIR')
    candidates = []
    for path in sorted(root.rglob('*')):
        if path.is_symlink() or not path.is_file():
            continue
        for page, text in enumerate(_pages(path), 1):
            for match in re.finditer(r'\S.*?(?=[.!?](?:\s|$)|\n|$)[.!?]?', text):
                start, end = match.span()
                for left in range(start, end, 240):
                    right = min(left + 360, end)
                    quote = text[left:right].strip()
                    words = list(_terms(quote))
                    hit = dict(file=path.relative_to(root).as_posix(), page=page,
                               quote=quote, context=text[max(0, left-240):right+240],
                               span=(left, right))
                    if not required.issubset(words):
                        if (directory and len(words) >= 3
                                and len(required) >= 2 and anchors.issubset(words)):
                            candidates.append(hit)
                        continue
                    exact = phrase in ' ' + ' '.join(words) + ' '
                    tier = 0 if words == query else 2
                    hits.append(((tier, exact, -len(words)), hit))
    if candidates:
        from .semantic import fallback

        hits.extend(((1,), hit) for hit in fallback(directory, question, candidates, len(candidates)))
    hits.sort(key=lambda item: item[0], reverse=True)
    result = []
    selected = {}
    for _, hit in hits:
        left, right = hit.pop('span')
        page_hits = selected.setdefault((hit['file'], hit['page']), [])
        if any(hit['quote'] == quote or (left < end and start < right)
               for start, end, quote in page_hits):
            continue
        page_hits.append((left, right, hit['quote']))
        result.append(hit)
        if len(result) == limit:
            break
    return result