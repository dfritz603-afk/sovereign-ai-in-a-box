#!/usr/bin/env python3
"""Run with Python Playwright and Chromium: live_acceptance.py http://127.0.0.1:18082"""
import argparse
from pathlib import Path
from urllib.parse import urlsplit

DOCS = Path(__file__).resolve().parents[1] / 'documents'
CASES = {
    'Granite': ('GR-2026-042.md', 'Copper Falcon 731', '47 minutes'),
    'Basalt': ('BS-2026-019.md', 'Silver Pine 208', '12 minutes'),
    'Budget': None,
    'Unsupported': None,
}
UNANSWERED = {
    'Budget': "What is Project Granite's budget?",
    'Unsupported': 'What is the capital of France?',
}
ENDPOINT = '/v1/chat/completions'


def check(data, case, page=None):
    answer = data['choices'][0]['message']['content'].strip()
    cites = data['citations']
    if page:
        from playwright.sync_api import expect
        status = page.get_by_role('status')
        expect(status).to_be_visible()
        expect(status).to_have_text(answer)
        expect(page.locator('form button')).to_be_enabled()
    if not case:
        if answer != "I couldn't find an answer in the documents." or cites != []:
            raise ValueError(f'Expected uncited abstention: {data}')
        if page:
            expect(page.locator('#passage')).to_have_text('No citations returned.')
        return
    filename, *facts = case
    if not all(f in answer for f in facts) or not cites:
        raise ValueError(f'Expected {facts} and citations; got {answer!r}, {len(cites)} citations')
    source = ' '.join((DOCS / filename).read_text().split())
    for cite in cites:
        quote = ' '.join(cite['quote'].split())
        if cite['file'] != filename or not quote or quote not in source:
            raise ValueError(f'Wrong source or quote: {cite}')
    if not all(any(f in c['quote'] for c in cites) for f in facts):
        raise ValueError(f'Unsupported facts: {cites}')
    if page:
        page.locator('#links').get_by_role('button', name=filename).first.click()
        expect(page.locator('mark')).to_be_visible()
        expect(page.locator('mark')).to_have_text(cites[0]['quote'])


def main():
    from playwright.sync_api import sync_playwright
    parser = argparse.ArgumentParser()
    parser.add_argument('url')
    base = parser.parse_args().url.rstrip('/')
    url = urlsplit(base)
    if url.scheme != 'http' or url.hostname not in ('127.0.0.1', 'localhost', '::1') or url.path or url.query or url.fragment:
        parser.error('Expected loopback HTTP origin')
    failed = False
    with sync_playwright() as pw:
        api = pw.request.new_context(base_url=base, timeout=90000)
        browser = pw.chromium.launch()
        page = browser.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        for mode in ('API', 'UI'):
            for project, case in CASES.items():
                question = (f'What is the Project {project} recovery phrase and escalation window?'
                            if case else UNANSWERED[project])
                try:
                    if mode == 'API':
                        response = api.post(ENDPOINT, max_redirects=0, data={
                            'model': 'local', 'stream': False,
                            'messages': [{'role': 'user', 'content': question}]})
                    else:
                        page.goto(base)
                        page.get_by_role('textbox').fill(question)
                        with page.expect_response(base + ENDPOINT, timeout=90000) as pending:
                            page.locator('form button').click()
                        response = pending.value
                    if response.status != 200:
                        raise ValueError(f'HTTP {response.status}')
                    check(response.json(), case, page if mode == 'UI' else None)
                    print('PASS', mode, project, flush=True)
                except Exception as exc:
                    failed = True
                    print('FAIL', mode, project, exc, flush=True)
        browser.close()
        api.dispose()
        if errors:
            print('Browser errors:', errors)
        return int(failed or bool(errors))


if __name__ == '__main__':
    raise SystemExit(main())
