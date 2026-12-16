"""Local, click-only comparison for trusted offline HTML fixtures."""
import json, os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

def run(browser, case, steps, repaired=False, direct=False, capture=None):
    page=browser.new_page(viewport={'width':case['width'],'height':720},service_workers='block')
    page.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort())
    try:
        url=Path(case['page']).resolve().as_uri()
        page.goto(url+(case['repair'] if repaired else '')+(case['direct'] if direct else ''))
        for selector in steps:
            page.locator(selector).click(timeout=900)
        el=page.locator(case['target'])
        if not el.is_visible():
            return None
        result=el.evaluate("""node=>({
          content:node.innerText, width:innerWidth,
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
            if not result or result['content']!=case['expected'] or result['width']!=case['width']:
                sys.exit(2)
            sys.exit(10 if result['overflow'] else 0)
        output=Path('report')
        output.mkdir(exist_ok=True)
        baseline=run(browser,case,[],direct=True,capture='report/direct.png')
        if not baseline or baseline['overflow']:
            sys.exit('Direct control invalid')
        def matches(r):
            return r and r['content']==baseline['content'] and r['width']==baseline['width'] and r['overflow']>0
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
        failed=run(browser,case,steps,capture='report/broken.png')
        fixed=run(browser,case,steps,True,capture='report/fixed.png')
        if not matches(failed) or fixed!=baseline:
            sys.exit('Verification inconclusive')
        result=dict(original=case['actions'],reduced=steps,trials=attempts,direct=baseline,broken=failed,repaired=fixed)
        (output/'result.json').write_text(json.dumps(result,indent=2))
        (output/'regression.json').write_text(json.dumps(dict(case,actions=steps,expected=baseline['content']),indent=2))
        print(result)
        browser.close()

if __name__=='__main__':
    main()
