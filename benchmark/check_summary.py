"""Exercise an offline summary and every citation on a fresh disposable QA instance."""
import argparse

from playwright.sync_api import expect, sync_playwright

from briefs import CASES, client, grade, prepare


def check(origin):
    prepare(client(origin))
    case = next(row for row in CASES if row[0].startswith('Summarize '))
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page(viewport={'width': 390, 'height': 844})
            page.goto(origin)
            page.get_by_role('textbox').fill(case[0])
            with page.expect_response(origin + '/v1/chat/completions', timeout=95000) as pending:
                page.locator('form button').click()
            data = pending.value.json()
            answer = data['choices'][0]['message']['content']
            citations = data['citations']
            failures = grade(case, answer, citations)
            if failures or len(citations) < 2:
                raise AssertionError(failures or 'Expected separate citations for both facts')
            expect(page.get_by_role('status')).to_have_text(answer)
            links = page.locator('#links button')
            expect(links).to_have_count(len(citations))
            for i, ref in enumerate(citations):
                button = links.nth(i)
                button.click()
                expect(button).to_have_attribute('aria-pressed', 'true')
                expect(page.locator('#links [aria-pressed=true]')).to_have_count(1)
                expect(page.locator('#passage mark')).to_have_text(ref['quote'])
            print('PASS: named summary and', len(citations), 'separate source highlights')
        finally:
            browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('origin')
    check(parser.parse_args().origin)
