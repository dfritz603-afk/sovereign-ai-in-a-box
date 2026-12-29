"""Record the prepared, already running local demo. No desktop capture."""
import json
from pathlib import Path
from time import monotonic
import subprocess as sp
from urllib.request import urlopen
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright, expect

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'Sovereign-AI-Deliverables' / 'Sovereign-AI.mp4'
BASE = 'http://127.0.0.1:18082'
SIZE = dict(width=1280, height=644)
SOURCE = 'GR-2026-042.md'
DOC = (HERE.parent / 'demo/documents' / SOURCE).read_text()
FACTS = ['Copper Falcon 731', '47 minutes']


def record():
    with urlopen(BASE + '/status', timeout=8) as r:
        assert {x['name'] for x in json.load(r)['documents']} == {SOURCE, 'BS-2026-019.md'}
    cues, cuts = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        ctx = browser.new_context(viewport=SIZE, record_video_size=SIZE, record_video_dir=HERE)
        page = ctx.new_page()
        start = monotonic()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        wait = page.wait_for_timeout
        loc = page.locator

        def cue(text):
            cues.append((round(monotonic()-start, 2), text))
            print(*cues[-1], flush=True)

        def focus(selector, block='center'):
            loc(selector).evaluate('(e,b)=>e.scrollIntoView({behavior:"smooth",block:b})', block)
            wait(900)

        def ask(question):
            query = loc('#query')
            query.click()
            query.press_sequentially(question, delay=65)
            wait(1000)
            before = monotonic()-start
            with page.expect_response(BASE + '/v1/chat/completions', timeout=50000) as event:
                loc('form button').click()
            if monotonic()-start-before > 6:
                cuts.append([before+2, monotonic()-start-1])
            assert event.value.ok
            data = event.value.json()
            answer = data['choices'][0]['message']['content']
            expect(loc('#answer')).to_have_text(answer)
            print('Answer:', answer, flush=True)
            focus('main')
            return answer, data['citations']

        try:
            page.goto(BASE)
            expect(loc('#count')).to_have_text('2 files')
            cue('The local document library')
            wait(3300)
            cue('Run the built-in checks')
            focus('#verify')
            wait(700)
            before = monotonic()-start
            with page.expect_response(BASE + '/verify', timeout=60000) as event:
                loc('#verify').click()
            if monotonic()-start-before > 6:
                cuts.append([before+2, monotonic()-start-1])
            checks = event.value.json()['checks']
            assert checks and event.value.ok
            expect(loc('#report')).to_be_visible()
            print([(x['name'], x['status']) for x in checks], flush=True)
            focus('#checks')
            wait(6100)
            focus('.tools', 'start')
            loc('#present').click()
            page.evaluate('window.scrollTo({top:0,behavior:"smooth"})')
            wait(950)
            cue('Ask about Project Granite')
            answer, cites = ask('What is the Project Granite recovery phrase and escalation window?')
            assert all(f in answer and any(f in c['quote'] for c in cites) for f in FACTS)
            assert all(c['file'] == SOURCE and c['quote'] and c['quote'] in DOC for c in cites)
            wait(4700)
            cue('Follow the citation to the passage')
            link = loc('#links button').first
            link.hover()
            wait(750)
            link.click()
            expect(loc('mark')).to_have_text(cites[0]['quote'])
            focus('main')
            expect(loc('mark')).to_be_in_viewport(ratio=0.98)
            wait(6200)
            cue('Compare the original document')
            loc('#sourcePreview').click()
            expect(loc('#original')).to_have_text(DOC)
            wait(5200)
            loc('#closePreview').click()
            wait(800)
            page.keyboard.press('Escape')
            focus('.tools','start')
            loc('#reset').click()
            expect(loc('#query')).to_have_value('')
            loc('#present').click()
            page.evaluate('window.scrollTo({top:0,behavior:"smooth"})')
            wait(850)
            cue('Ask for a detail the files omit')
            answer, cites = ask("What is Project Granite's budget?")
            assert answer.strip() == "I couldn't find an answer in the documents." and cites == []
            expect(loc('#passage')).to_have_text('No citations returned.')
            wait(6300)
            assert not errors, errors
        finally:
            ctx.close()
            browser.close()
        meta = dict(video=Path(page.video.path()).name, cues=cues, cuts=cuts, end=round(monotonic()-start, 2))
        (HERE / 'take.json').write_text(json.dumps(meta, indent=2))


def render():
    take = json.loads((HERE / 'take.json').read_text())
    cues = take['cues']
    trim = cues[0][0] + .35
    cuts = take.get('cuts', [])
    length = take['end'] - trim - .45 - sum(b-a for a,b in cuts)
    keep = '*'.join(f'not(between(t,{a},{b}))' for a,b in cuts) or '1'
    assert 0 < length < 119
    def font(size):
        return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', size)
    args = ['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(HERE / take['video'])]
    filters = ['[0:v]pad=1280:720:0:76:color=0x152c30[v0]']
    for i, (t, label) in enumerate(cues):
        bar = Image.new('RGB',(1280,76),'#152c30')
        d = ImageDraw.Draw(bar)
        d.text((30,35),'Sovereign AI in a Box',font=font(25),fill='white',anchor='lm')
        if cuts:
            d.text((326,36),'LOCAL DEMO   /   WAITS SHORTENED',font=font(14),fill='#b9cdcd',anchor='lm')
        d.text((1248,35),label,font=font(23),fill='white',anchor='rm')
        d.text((1225-d.textlength(label,font=font(23)),35),f'{i+1:02}  /  {len(cues):02}',font=font(17),fill='#efbab1',anchor='rm')
        d.rectangle((0,72,round(1280*(i+1)/len(cues)),75),fill='#efbab1')
        path = HERE / f'bar{i}.png'
        bar.save(path)
        args += ['-i',str(path)]
        filters.append(f"[v{i}][{i+1}:v]overlay=0:0:enable='gte(t,{t})'[v{i+1}]")
    filters.append(f"[v{len(cues)}]trim=start={trim}:end={take['end']-.45},select='{keep}',setpts=N/(25*TB),tpad=stop_mode=clone:stop_duration=3,trim=duration={length},fade=in:d=0.35,fade=out:st={length-.55}:d=0.5[out]")
    OUT.parent.mkdir(exist_ok=True)
    sp.run(args + ['-filter_complex',';'.join(filters),'-map','[out]','-an','-c:v','libx264','-threads','4','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(OUT)],check=True)
    print(OUT, length, flush=True)


if __name__ == '__main__':
    record()
    render()
