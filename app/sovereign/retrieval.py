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


def _passages(text, required):
    """Yield individual chunks and minimal, paragraph-local supporting windows."""
    pending = []
    for match in re.finditer(r'\S.*?(?=[.!?](?:\s|$)|\n|$)[.!?]?', text):
        start, end = match.span()
        if end - start > 360:
            pending.clear()
            for left in range(start, end, 240):
                right = min(left + 360, end)
                yield left, right, list(_terms(text[left:right])), False
            continue

        words = list(_terms(match.group()))
        yield start, end, words, False
        support = required.intersection(words)
        if not support or support == required:
            pending.clear()
            continue
        if pending and re.search(r'\n\s*\n', text[pending[-1][1]:start]):
            pending.clear()

        # A continuation should lead with a queried subject or attribute,
        # not introduce a new name. Reject a repeated label with a new name
        # even when it occurs after the attribute ("... for Team B").
        topic = words[1:] if words[0] in {'its', 'their'} else words
        subjects = re.findall(r'\b[Ff]or\s+([A-Z]\w*)', match.group())
        if (not topic or topic[0] not in required or
                any(required.isdisjoint(_terms(name)) for name in subjects)):
            pending.clear()
            continue
        if pending:
            prior = pending[0][2]
            if len(prior) > 1 and any(
                    a == prior[0] and b != prior[1] and {b, prior[1]} - required
                    for a, b in zip(topic, topic[1:])):
                pending.clear()
        pending.append((start, end, topic, support))
        covered = set()
        for left, _, _, terms in reversed(pending):
            if end - left > 360 or not terms - covered:
                break
            covered.update(terms)
            if covered == required:
                yield left, end, list(_terms(text[left:end])), True
                break
        while pending and end - pending[0][0] > 360:
            pending.pop(0)


def _subject(question):
    """Recognize an explicit label/name pair, not sentence-initial question words."""
    # Ignore request verbs for subject detection only, not lexical scoring.
    question = re.sub(r'^(?:please\s+)?(?:explain|describe|summari[sz]e|outline|show|'
                      r'list|find|give|compare|review|define|detail|provide)\s+',
                      '', question.lstrip(), flags=re.I)
    for match in re.finditer(r'\b([A-Z]\w*)\s+(?=([A-Z]\w*)\b)', question):
        label = match[1]
        if label.casefold() not in _STOP:
            return label, match[2]
    return None


def _scoped(text, chunks, subject, required, multipart):
    """Extend evidence only while its named subject remains in scope."""
    label, name = subject
    named = re.compile(rf'\b(?i:{re.escape(label)})\s+([A-Z]\w*)\b')
    attributes = required.difference(_terms(f'{label} {name}'))
    # A named sentence opens the evidence window; start=None keeps it inactive.
    start = None
    end = 0
    covered = set()
    heading = False
    for left, right, words in chunks:
        sentence = text[left:right]
        names = named.findall(sentence)
        # An article can introduce another named entity, not just a role
        # referring back to the heading. End scope even on an unmatched line.
        introduced = re.match(r'(?i:the|a|an|this|that|these|those|each|all)\s+([A-Z]\w*)',
                              sentence)
        if names:
            if any(other != name for other in names):
                start = None
                continue
            yield left, right, words, False
        elif (sentence.startswith('#') or (introduced and introduced[1] not in subject) or
              any(other not in subject for other in re.findall(r'\b[Ff]or\s+([A-Z]\w*)', sentence))):
            start = None
            continue

        support = attributes.intersection(words)
        if start is not None and right - start <= 360:
            boundary = re.search(r'\n\s*\n', text[end:left])
            if boundary:
                # A preceding paragraph can identify the document, not supply
                # a missing half of a split answer across a topic break.
                if covered and not heading:
                    start = None
                covered = set()
            # A new proper name needs an explicit link back to the topic
            # (e.g. a recipient signing for the same items).
            if (not names and support and not covered & support
                    and words[0] not in required and sentence[0].isupper()
                    and not re.match(r'(?:The|Its|Their|It|They|A|An|This|These|All|Each|'
                                     r'Enter|Record|Log|Submit|Send|Use|Keep|Store|Report|'
                                     r'Contact|Follow|Check|See|Take|Place|Return)\b', sentence)):
                start = None
            if start is not None and support - covered:
                if (not names or multipart) and (not covered or multipart):
                    yield start, right, list(_terms(text[start:right])), True
                covered.update(support)
            elif not boundary and not support:
                start = None
        else:
            start = None
        if names:
            start = left
            covered = support
            heading = sentence.startswith('#')
        end = right


_RECORD = re.compile(r'\b[a-z]{2,12}(?:-\d+)+\b', re.I)


def _definition_pattern(question):
    request = re.fullmatch(r'(?:please\s+)?(?:what (?:is|are)|define|explain|(?P<does>what does))\s+'
                           r'(?:(?:the|an?)\s+)?(?P<name>.+?)(?(does)\s+(?:mean|stand for))[?.!]*',
                           question.strip(), re.I)
    if not request:
        return None
    # Match on raw text, allowing a single line wrap between name tokens.
    name = r'\s+'.join(map(re.escape, request['name'].split()))
    if not name:
        return None
    return re.compile(
        rf'(?:^[ \t]*|(?<=[.!?])\s+)(?:'
        rf'(?P<heading>(?:#{{1,6}}[ \t]+)?{name}:?[ \t]*\r?\n\s*)'
        rf'|(?:(?:the|an?)\s+)?{name}(?=\s|[:,])\s*'
        # Some PDF fonts map opening parentheses into the private-use area.
        rf'|(?P<alias>[^.!?()\n]{{1,120}}?(?:\n[ \t]*)?[(\ue000-\uf8ff]\s*{name}\s*\))\s*)',
        re.I | re.M)


_DEFINITION = re.compile(
    r'(?P<explicit>(?:is|are) defined as|means|refers to|denotes|stands for) '
    r'|(?:is|are) (?:an? |(?:designed|built|used) (?:to|for) )'
    r'|serves as |[:,] an? ', re.I)


def _definitions(text, pattern):
    """Promote explicit definitions, not every sentence containing the name."""
    for match in pattern.finditer(text):
        left = match.start() + len(match[0]) - len(match[0].lstrip())
        # Keep wrapped sentences intact, but never attach a subsequent paragraph
        # or heading. Only a standalone name can license an implicit subject.
        tail = text[match.end():left + 361]
        body = re.split(r'(?<=[.!?])\s|\n\s*\n|\n[ \t]*#', tail, 1)[0].rstrip()
        right = match.end() + len(body)
        if not body or right - left > 360 or re.search(r'\n\s*\n', match[0].strip()):
            continue
        predicate = ' '.join(body.split())
        if match['heading']:
            if re.match(r'(?i:an?) [a-z]', predicate):
                predicate = 'is ' + predicate
            elif re.match(r'(?:it|this|they) ', predicate, re.I):
                predicate = predicate.split(' ', 1)[1]
            elif re.search(r'\n\s*\n', match['heading']):
                continue
        cue = _DEFINITION.match(predicate)
        if cue and predicate[cue.end():].strip('.!? '):
            detail = predicate[cue.end():]
            # A preposition alone is not a purpose. Keep descriptive noun phrases
            # competitive with purpose clauses, even without a linking word.
            head, link, tail = (re.split(r'\b(for|that|which|used|with|of|to)\b', detail,
                                         maxsplit=1, flags=re.I) + ['', ''])[:3]
            explains = len(head.split()) >= 2 or (bool(link) and len(tail.split()) >= 2)
            yield left, right, (4, bool(match['alias']), bool(cue['explicit']),
                                explains, not match['heading'], left - right)


def retrieve(root: Path, question: str, limit=3, *, source=None) -> list[dict]:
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
    subject = _subject(question)
    definition = _definition_pattern(question)
    records = set(_RECORD.findall(question.casefold()))
    confirmed = False
    multipart = bool(re.search(r'\band\b', question, re.I))
    backups = []
    for path in sorted(root.rglob('*')):
        if source is not None and path.relative_to(root).as_posix() != source:
            continue
        if path.is_symlink() or not path.is_file():
            continue
        for page, text in enumerate(_pages(path), 1):
            chunks = []

            def evidence(left, right):
                quote = text[left:right].strip()
                return dict(file=path.relative_to(root).as_posix(), page=page,
                            quote=quote, context=text[max(0, left-240):right+240],
                            span=(left, right))

            if definition:
                for left, right, rank in _definitions(text, definition):
                    if not records or set(_RECORD.findall(text[left:right].casefold())) == records:
                        hits.append((rank, evidence(left, right)))

            # Join a soft PDF line ending only in the segmentation view. Preserve
            # character offsets so every quote still comes from the original page.
            view = text
            if path.suffix.lower() == '.pdf':
                view = re.sub(r'(?<=[\w,])\n(?=[a-z])', ' ', text)
            for left, right, words, joined in _passages(view, required):
                if records and set(_RECORD.findall(text[left:right].casefold())) != records:
                    continue
                if subject and not joined:
                    chunks.append((left, right, words))
                if not required.issubset(words):
                    if (directory and not confirmed and len(words) >= 3
                            and len(required) >= 2 and anchors.issubset(words)):
                        candidates.append(evidence(left, right))
                    continue
                exact = phrase in ' ' + ' '.join(words) + ' '
                tier = 0 if words == query else (2 if joined else 3)
                hits.append(((tier, exact, -len(words)), evidence(left, right)))
            # A short document number line can precede the body. Never
            # detach it from the citation or span a second record number.
            if len(records) == 1:
                for block in re.finditer(r'(?m)^(?=([^\n]{1,120}\r?\n[ \t]*\r?\n[^\n]{1,240})(?:\n|$))', text):
                    region = block.group(1)
                    header, body = region.split('\n', 1)
                    if (len(region) <= 360 and set(_RECORD.findall(header.casefold())) == records
                            and not _RECORD.search(body) and anchors.issubset(_terms(region))
                            and required.intersection(_terms(body))):
                        hits.append(((1, 0), evidence(*block.span(1))))
            if subject:
                for left, right, words, joined in _scoped(text, chunks, subject, required, multipart):
                    # Capitalization is only a hint. Keep ordinary semantic
                    # candidates until a literal occurrence confirms scope,
                    # even when that occurrence is just a short heading.
                    if not confirmed:
                        confirmed = True
                        candidates.clear()
                    if len(words) < 3 or not anchors.issubset(words):
                        continue
                    hit = evidence(left, right)
                    if directory:
                        candidates.append(hit)
                    if directory or joined or not multipart:
                        overlap = len(required.intersection(words))
                        backups.append((overlap, joined, query[0] in words, hit))
    if any(rank[0] == 4 for rank, _ in hits):
        # Compare definitions with definitions, not incidental uses of the name.
        hits = [(rank, hit) for rank, hit in hits if rank[0] == 4]
        if any(rank[3] for rank, _ in hits):
            hits = [(rank, hit) for rank, hit in hits if any(rank[1:4])]
    elif any(rank[0] >= 2 for rank, _ in hits):
        # Headings and approximate matches can contradict complete evidence.
        hits = [(rank, hit) for rank, hit in hits if rank[0] >= 2]
    else:
        matches = []
        if candidates:
            from .semantic import fallback

            matches = fallback(directory, question, candidates, len(candidates))
        if confirmed:
            # Prefer fuller coverage to a high-scoring single clause. BGE
            # breaks ties before falling back to shorter unscored quotes.
            order = {id(hit): -i for i, hit in enumerate(matches)}
            for overlap, joined, focus, hit in backups:
                rank = (1, overlap, not joined, order.get(id(hit), -len(matches)),
                        focus, -len(hit['quote']))
                hits.append((rank, hit))
        else:
            hits.extend(((1,), hit) for hit in matches)
    # Short incidental mentions can crowd out an answer even with perfect keyword
    # overlap. Let BGE break ties within a lexical tier, never across subjects.
    if directory and definition and len(hits) > limit and all(rank[0] >= 2 for rank, _ in hits):
        from .semantic import fallback

        pool = [hit for _, hit in sorted(hits, key=lambda item: item[0], reverse=True)[:32]]
        ranked = fallback(directory, question, pool, len(pool))
        priority = {id(hit): len(ranked) - i for i, hit in enumerate(ranked)}
        hits = [(rank[:-1] + (priority.get(id(hit), 0), rank[-1]), hit) for rank, hit in hits]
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