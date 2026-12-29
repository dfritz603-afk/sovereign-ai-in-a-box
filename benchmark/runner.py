"""Run inside a fresh appliance. Read one suite on stdin; write one JSON report."""
import base64
from http.client import HTTPConnection
import json
import math
from pathlib import Path
import re
import signal
import socket
import statistics
import sys
import time

DOCS = Path('/app/documents')
ABSTAIN = "I couldn't find an answer in the documents."
TIMEOUT = 95


def grade(case, answer, citations, sources):
    """Return failures. The appliance emits numbered verbatim extracts, not prose."""
    name, facts = case['file'], case['facts']
    if name is None:
        return [] if not facts and answer == ABSTAIN and citations == [] else [
            'expected exact abstention and an empty citation list']
    if name not in sources:
        return [f'unverified source: {name}']
    if not facts or not all(isinstance(f, str) and f.strip() for f in facts):
        return ['missing expected facts']
    if not isinstance(citations, list) or not citations:
        return ['expected citations']
    errors, quotes = [], []
    missing = set(facts)
    for i, c in enumerate(citations, 1):
        if not isinstance(c, dict) or not isinstance(c.get('quote'), str):
            return [f'citation {i}: malformed']
        quote = c['quote']
        if c.get('file') != name or type(c.get('page')) is not int or c['page'] != 1:
            errors.append(f'citation {i}: expected {name} page 1')
        if not quote.strip() or quote not in sources[name]:
            errors.append(f'citation {i}: not a verbatim source passage')
        supported = {f for f in facts if re.search(r'(?<!\w)' + re.escape(f) + r'(?!\w)', quote)}
        if not supported or quote in quotes:
            errors.append(f'citation {i}: unrelated or duplicate')
        missing -= supported
        quotes.append(quote)
    if missing:
        errors.append(f'missing cited facts: {sorted(missing)}')
    prefix = 'Multiple answers found; they may conflict:\n' if len(quotes) > 1 else ''
    expected = prefix + '\n'.join(f'{q} [{i}]' for i, q in enumerate(quotes, 1))
    if answer != expected:
        errors.append('answer differs from numbered extracts')
    return errors


def expired(*_):
    raise TimeoutError(f'{TIMEOUT}s request deadline')


def post(path, payload, status):
    conn = HTTPConnection('127.0.0.1', 8080, timeout=TIMEOUT)
    signal.alarm(TIMEOUT)  # Wall deadline as well as socket inactivity timeout.
    try:
        conn.request('POST', path, json.dumps(payload), {'Content-Type': 'application/json'})
        response = conn.getresponse()
        raw = response.read()
        if response.status != status:
            raise ValueError(f'HTTP {response.status}: {raw[:500].decode(errors="replace")}')
        return json.loads(raw)
    finally:
        signal.alarm(0)
        conn.close()


def upload(name, text, sources):
    if Path(name).name != name or Path(name).suffix.lower() not in {'.md', '.txt'}:
        raise ValueError(f'invalid text filename: {name}')
    content = text.encode()
    result = post('/documents', dict(name=name, data_base64=base64.b64encode(content).decode()), 201)
    path = DOCS / name
    if (result.get('name') != name or result.get('bytes') != len(content)
            or path.is_symlink() or path.read_bytes() != content):
        raise ValueError(f'upload readback mismatch: {name}')
    sources[name] = content.decode('utf-8-sig')


def peak():
    try:
        return int(Path('/sys/fs/cgroup/memory.peak').read_text())
    except (ValueError, OSError):
        return None


def describe(exc):
    return f'{type(exc).__name__}: {exc}'


def run(suite):
    signal.signal(signal.SIGALRM, expired)
    cases, uploads = suite['cases'], suite['uploads']
    if not cases or (uploads and len(cases) < 2):
        raise ValueError('need cases and two initial questions before uploads')
    sources = {p.relative_to(DOCS).as_posix(): p.read_bytes().decode('utf-8-sig')
               for p in DOCS.rglob('*') if p.suffix.lower() in {'.md', '.txt'}
               and not p.is_symlink() and p.is_file()}
    results, published, errors = [], [], []
    report = dict(interfaces=sorted(n for _, n in socket.if_nameindex()),
                  original_files=sorted(sources), uploads=published, results=results,
                  errors=errors, cgroup_peak_before_bytes=peak())
    for i, case in enumerate(cases, 1):
        row = dict(id=case['id'], q=case['q'], file=case['file'], facts=case['facts'])
        print(f"{i}/{len(cases)} {case['id']}", file=sys.stderr, flush=True)
        start = time.monotonic()
        try:
            data = post('/v1/chat/completions', {'messages': [{'role': 'user', 'content': case['q']}]}, 200)
            elapsed = time.monotonic() - start
            answer = data['choices'][0]['message']['content']
            cites = data['citations']
            row.update(answer=answer, citations=cites, model=data.get('model'),
                       server_ms=data.get('latency_ms'))
            failures = grade(case, answer, cites, sources)
        except Exception as exc:
            elapsed = time.monotonic() - start
            failures = [describe(exc)]
        row.update(seconds=round(elapsed, 4), passed=not failures, failures=failures)
        results.append(row)
        print(f"{elapsed:.2f}s", '; '.join(failures) or 'PASS', file=sys.stderr, flush=True)
        if i == 2:
            for name, text in uploads.items():
                try:
                    upload(name, text, sources)
                    published.append(name)
                    print('uploaded', name, file=sys.stderr, flush=True)
                except Exception as exc:
                    errors.append(f'upload {name}: {describe(exc)}')
                    print(errors[-1], file=sys.stderr, flush=True)
    # First request is cold by order only. Count failed attempts in timings too.
    warm = sorted(r['seconds'] for r in results[1:])
    latency = dict(cold=results[0]['seconds'], warm_count=len(warm))
    if warm:
        latency.update(warm_median=statistics.median(warm), warm_max=warm[-1],
                       warm_p95=warm[math.ceil(.95 * len(warm)) - 1])
    passed = sum(r['passed'] for r in results)
    report.update(passed=passed, total=len(results), ok=passed == len(results) and not errors,
                  latency_seconds=latency, cgroup_peak_bytes=peak())
    return report


if __name__ == '__main__':
    try:
        output = run(json.load(sys.stdin))
    except Exception as exc:
        output = dict(ok=False, errors=[describe(exc)])
    print(json.dumps(output))
    sys.exit(0 if output['ok'] else 1)
