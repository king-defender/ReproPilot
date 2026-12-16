"""Local, click-only comparison for trusted offline HTML fixtures."""
import json, os, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from render_report import publish
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

def comparable(row, expected):
    """Legacy exports only declared target text and viewport width."""
    return bool(row and row['content'] == expected['expected']
                and row['width'] == expected['width']
                and ('selected' not in expected or row.get('selected') == expected['selected'])
                and ('pressed' not in expected or row.get('pressed') == expected['pressed']))


def run(browser, case, steps, repaired=False, direct=False, capture=None):
    page=browser.new_page(viewport={'width':case['width'],'height':720},service_workers='block')
    page.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort())
    try:
        url=Path(case['page']).resolve().as_uri()
        page.goto(url+(case['repair'] if repaired else '')+(case['direct'] if direct else ''))
        for selector in steps:
            page.locator(selector).click(timeout=900)
        el=page.locator(case['target'])
        if case.get('settle'):
            # A fixture signals pending work even when the current frame fits.
            el.wait_for(state='visible', timeout=1500)
            handle = el.element_handle(timeout=500)
            page.wait_for_function('''node => {
                if (!node.isConnected || node.closest('[aria-busy="true"]')) {
                    delete window.__rpSample;
                    return false;
                }
                const box = node.getBoundingClientRect();
                const key = JSON.stringify([box.x, box.y, box.width, box.height,
                    document.documentElement.scrollWidth, node.innerText,
                    [...document.querySelectorAll('[id][aria-selected]')].map(
                        el => [el.id, el.getAttribute('aria-selected')]),
                    [...document.querySelectorAll('[id][aria-pressed]')].map(
                        el => [el.id, el.getAttribute('aria-pressed')])]);
                const now = performance.now();
                if (window.__rpSample?.key !== key)
                    window.__rpSample = {key, since: now};
                return now - window.__rpSample.since >= 100;
            }''', arg=handle, timeout=1500, polling='raf')
        if not el.is_visible():
            return None
        result=el.evaluate("""node=>({
          content:node.innerText, width:innerWidth,
          selected:Array.from(document.querySelectorAll('[id][aria-selected]'),
            el => [el.id, el.getAttribute('aria-selected')]).sort(),
          pressed:Array.from(document.querySelectorAll('[id][aria-pressed]'),
            el => [el.id, el.getAttribute('aria-pressed')]).sort(),
          overflow:Math.max(0,Math.min(document.documentElement.scrollWidth-innerWidth,
            Math.ceil(node.getBoundingClientRect().right-innerWidth)))
        })""")
        if capture:
            page.screenshot(path=capture)
        return result
    except PlaywrightTimeout:
        return None
    finally:
        page.close()

def main():
    case=json.loads(Path(sys.argv[1] if len(sys.argv)>1 else 'case.json').read_text())
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv('CHROME_BIN'))
        steps=case['actions'][:]
        if '--check' in sys.argv:
            result=run(browser,case,steps,'--fixed' in sys.argv)
            if not comparable(result, case):
                sys.exit(2)
            sys.exit(10 if result['overflow'] else 0)
        folder = Path('report')
        folder.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=folder) as temp:
            output = Path(temp)
            result = reduce_case(browser, case, steps, output)
            publish(output, folder)
        print(result)
        browser.close()


def reduce_case(browser, case, steps, output):
    baseline=run(browser,case,[],direct=True,capture=output/'direct.png')
    if not baseline or baseline['overflow'] or baseline['width'] != case['width']:
        sys.exit('Direct control invalid')
    regression = dict(case, expected=baseline['content'], pressed=baseline['pressed'], selected=baseline['selected'])
    def matches(r):
        return comparable(r, regression) and r['overflow'] > 0
    if not matches(run(browser,case,steps)):
        sys.exit('No comparable overflow reproduced')
    attempts=0
    while True:
        for i in range(len(steps)):
            trial=steps[:i]+steps[i+1:]
            attempts+=1
            if matches(run(browser,case,trial)):
                steps=trial
                break
        else:
            break
    failed=run(browser,case,steps,capture=output/'broken.png')
    fixed=run(browser,case,steps,True,capture=output/'fixed.png')
    if not matches(failed) or fixed!=baseline:
        sys.exit('Verification inconclusive')
    result=dict(original=case['actions'],reduced=steps,trials=attempts,direct=baseline,broken=failed,repaired=fixed)
    (output/'result.json').write_text(json.dumps(result,indent=2))
    (output/'regression.json').write_text(json.dumps(dict(regression, actions=steps),indent=2))
    return result

if __name__=='__main__':
    main()
