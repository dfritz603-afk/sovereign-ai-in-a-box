#!/usr/bin/env python3
"""Run once against a fresh disposable, loopback-only QA container. Leaves both uploads in place."""
import argparse
import base64
import hashlib
from http.client import HTTPConnection
import json
import re
from textwrap import wrap

BUNDLED = {
    'BS-2026-019.md': '1f199c439d3bbe3d07a22122220d427ea69061d646e40c24258a70279e3cefcd',
    'GR-2026-042.md': '7aa71323c9442c3a63884b8eea3387cce4b32f0f5be755ff23d4937c51f108e8',
}
ABSTAIN = "I couldn't find an answer in the documents."
PDF, MD = 'Estuary-operations.pdf', 'Upland-handover.md'
PAGES = {
    PDF: (
        '''Estuary field network - Operations circular 17
Terminology
TIR stands for Telemetry Intake Register. Each station records the batch number and receiving shift before releasing a sample.
A sealed batch is a collection of readings closed to further edits. Corrections require a linked replacement batch.''',
        '''Estuary field network - Gateway controls
Juniper Gateway
Juniper Gateway retains audit logs for 45 days. Juniper Gateway requires TLS 1.3 for all sensor uploads. Reject older clients rather than negotiating a downgrade.
Maintenance
Operators must record failed handshakes in the shift diary before restarting a listener.''',
        '''Estuary field network - Legacy installations
Cattail Gateway
Cattail Gateway retains audit logs for 12 days. Cattail Gateway uses a battery reserve of 90 minutes during power failures.
Handover
Inspect the battery cabinet after each outage. File a replacement request if the indicator remains amber.''',
    ),
    MD: ('''# Upland network handover
## Kestrel Depot
Kestrel Depot retains audit logs for 28 days. Kestrel Depot dispatches spare radios by mountain courier.

## Shift close
Return unused seals to the dispatch desk and initial the inventory sheet.''',),
}

# Require meaningful clauses, not just a matching number or acronym somewhere on a page.
CASES = [
    ('What does TIR stand for?', PDF, 1, ('TIR stands for Telemetry Intake Register',)),
    ('What is a sealed batch?', PDF, 1, ('sealed batch is a collection of readings closed to further edits',)),
    ('How long does Juniper Gateway keep its audit records?', PDF, 2, ('Juniper Gateway retains audit logs for 45 days',)),
    ('Which protocol version is mandatory for Juniper Gateway sensor uploads?', PDF, 2,
     ('Juniper Gateway requires TLS 1.3 for all sensor uploads',)),
    ('Summarize Juniper Gateway', PDF, 2,
     ('Juniper Gateway retains audit logs for 45 days', 'Juniper Gateway requires TLS 1.3 for all sensor uploads')),
    ('How long does Cattail Gateway retain audit logs?', PDF, 3, ('Cattail Gateway retains audit logs for 12 days',)),
    ('How long does Kestrel Depot retain audit logs?', MD, 1, ('Kestrel Depot retains audit logs for 28 days',)),
    ('How are spare radios sent from Kestrel Depot?', MD, 1, ('Kestrel Depot dispatches spare radios by mountain courier',)),
    ('What is the annual operating budget for Juniper Gateway?', None, None, ()),
    ('How many minutes of battery reserve does Juniper Gateway have?', None, None, ()),
    ('Which TLS version does Kestrel Depot require for sensor uploads?', None, None, ()),
    ('How long does Willow Gateway retain audit logs?', None, None, ()),
]


def pdf_bytes():
    pages = PAGES[PDF]
    kids = ' '.join(f'{4 + 2*i} 0 R' for i in range(len(pages)))
    objects = ['<< /Type /Catalog /Pages 2 0 R >>',
               f'<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>',
               '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    for page in pages:
        objects.append('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] '
                       '/Resources << /Font << /F1 3 0 R >> >> '
                       f'/Contents {len(objects)+2} 0 R >>')
        stream = 'BT /F1 11 Tf 50 735 Td 17 TL\n'
        for paragraph in page.splitlines():
            for line in wrap(paragraph, 78, break_on_hyphens=False):
                escaped = re.sub(r'([\\()])', r'\\\1', line)
                stream += f'({escaped}) Tj T*\n'
            stream += 'T*\n'
        stream += 'ET\n'
        objects.append(f'<< /Length {len(stream)} >>\nstream\n{stream}endstream')
    data = bytearray(b'%PDF-1.4\n')
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data.extend(f'{i} 0 obj\n{obj}\nendobj\n'.encode('ascii'))
    start = len(data)
    size = len(objects) + 1
    data.extend(f'xref\n0 {size}\n0000000000 65535 f \n'.encode())
    for offset in offsets:
        data.extend(f'{offset:010d} 00000 n \n'.encode())
    data.extend(f'trailer\n<< /Size {size} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n'.encode())
    return bytes(data)


def norm(text):
    return ' '.join(text.split())


def grade(case, answer, citations):
    _, name, page, facts = case
    if name is None:
        return [] if answer == ABSTAIN and citations == [] else ['expected exact abstention and no citations']
    if not isinstance(citations, list) or not citations:
        return ['missing citations']
    source = norm(PAGES[name][page-1])
    raw_page = PAGES[name][page-1]
    if name == PDF:
        raw_page = '\n'.join(line for paragraph in raw_page.splitlines()
                             for line in wrap(paragraph, 78, break_on_hyphens=False)) + '\n'
    summary = case[0].casefold().startswith('summarize ')
    if summary and len(citations) > 3:
        return ['too many summary passages']
    errors, quotes, missing = [], [], set(facts)
    for i, cite in enumerate(citations, 1):
        if not isinstance(cite, dict) or not isinstance(cite.get('quote'), str):
            return [f'citation {i}: malformed']
        context = cite.get('context')
        if not isinstance(context, str) or cite['quote'] not in context or context not in raw_page:
            errors.append(f'citation {i}: raw quote or context mismatch')
        quote = norm(cite['quote'])
        if cite.get('file') != name or type(cite.get('page')) is not int or cite['page'] != page:
            errors.append(f'citation {i}: wrong file or page')
        if not quote or quote not in source:
            errors.append(f'citation {i}: not verbatim')
        supported = {f for f in facts if re.search(r'(?<!\w)' + re.escape(f) + r'(?!\w)', quote)}
        if not supported or quote in quotes:
            errors.append(f'citation {i}: irrelevant or duplicate')
        if summary and (len(supported) != 1 or not supported.intersection(missing)):
            errors.append(f'citation {i}: expected a separate, new summary fact')
        missing -= supported
        quotes.append(quote)
    if missing:
        errors.append('missing cited facts: ' + '; '.join(sorted(missing)))
    # A summary combines complementary evidence. Only competing answers get a warning.
    if summary and len(set(quotes)) < len(facts):
        errors.append('summary needs separate evidence for each fact')
    prefix = 'Multiple answers found; they may conflict: ' if len(quotes) > 1 and not summary else ''
    expected = prefix + ' '.join(f'{q} [{i}]' for i, q in enumerate(quotes, 1))
    if not isinstance(answer, str) or norm(answer) != expected:
        errors.append('answer differs from numbered evidence')
    return errors


def client(origin):
    match = re.fullmatch(r'http://(127\.0\.0\.1|localhost|\[::1\])(?::([0-9]{1,5}))?/?', origin)
    if not match or not 0 < int(match[2] or 80) <= 65535:
        raise ValueError('expected HTTP loopback origin')
    host = '::1' if match[1] == '[::1]' else '127.0.0.1'

    def request(path, payload=None, status=200):
        conn = HTTPConnection(host, int(match[2] or 80), timeout=95)
        try:
            if payload is None:
                conn.request('GET', path)
            else:
                conn.request('POST', path, json.dumps(payload), {'Content-Type': 'application/json'})
            response = conn.getresponse()
            if response.status != status:
                raise RuntimeError(f'{path}: HTTP {response.status}')
            return json.loads(response.read())
        finally:
            conn.close()
    return request


def prepare(request):
    status = request('/status')
    if (status['network_interfaces'] != ['lo'] or status['removable'] != [] or
            sorted(d['name'] for d in status['documents']) != sorted(BUNDLED)):
        raise RuntimeError('requires fresh isolated QA container with bundled files only')

    def preview(name):
        data = request('/preview', {'name': name})
        if data['name'] != name:
            raise RuntimeError('preview mismatch')
        return base64.b64decode(data['data_base64'], validate=True)

    for name, digest in BUNDLED.items():
        if hashlib.sha256(preview(name)).hexdigest() != digest:
            raise RuntimeError('unexpected bundled content')
    for name, content in ((PDF, pdf_bytes()), (MD, PAGES[MD][0].encode())):
        payload = dict(name=name, data_base64=base64.b64encode(content).decode())
        result = request('/documents', payload, 201)
        if result['name'] != name or result['bytes'] != len(content) or preview(name) != content:
            raise RuntimeError(f'{name}: upload verification failed')


def run(origin):
    request = client(origin)
    prepare(request)
    results = []
    for case in CASES:
        question, name, page, _ = case
        try:
            data = request('/v1/chat/completions', dict(model='local', stream=False,
                           messages=[dict(role='user', content=question)]))
            failures = grade(case, data['choices'][0]['message']['content'], data['citations'])
        except Exception as exc:
            # Never echo untrusted responses, contexts, filenames or exception bodies.
            failures = ['request or response error: ' + type(exc).__name__]
        results.append(dict(question=question, file=name, page=page, passed=not failures, failures=failures))
    passed = sum(row['passed'] for row in results)
    return dict(ok=passed == len(results), passed=passed, total=len(results), results=results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('origin')
    args = parser.parse_args()
    try:
        report = run(args.origin)
    except Exception as exc:
        report = dict(ok=False, error=str(exc) if type(exc) in (RuntimeError, ValueError) else type(exc).__name__)
    print(json.dumps(report, indent=2))
    raise SystemExit(int(not report['ok']))
