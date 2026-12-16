"""Exercise the equal-text wrong-tab control and keyboard access."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
from repro import run, comparable, reduce_case
from render_report import render

def check(browser):
    case = json.loads(Path('tabs.json').read_text())
    with TemporaryDirectory() as folder:
        root = Path(folder)
        data = reduce_case(browser, case, case['actions'], root)
        regression = json.loads((root / 'regression.json').read_text())
        assert data['reduced'] == ['#saved'] and data['broken']['overflow'] == 75
        wrong = run(browser, case, ['#recent'])
        assert wrong['content'] == regression['expected'] and wrong['overflow'] == 75
        assert not comparable(wrong, regression)
        html = render(data, regression)
        assert 'aria-selected' in html
        try:
            render(dict(data, broken=wrong), regression)
        except ValueError:
            pass
        else:
            raise AssertionError('Accepted a different tab')
        page = browser.new_page(viewport={'width':375, 'height':720})
        page.goto(Path('tabs.html').resolve().as_uri() + '?fixed')
        page.click('#saved')
        page.wait_for_selector('#shelf[aria-busy=false]')
        assert page.locator('#shelf').evaluate('n => n.scrollWidth > n.clientWidth')
        assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
        page.set_viewport_size({'width':320, 'height':720})
        page.set_content(html)
        links = set()
        for _ in range(10):
            page.keyboard.press('Tab')
            links.add(page.evaluate('document.activeElement.getAttribute("href")'))
        assert {'result.json','regression.json'} <= links
        assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
        page.close()
        print('PASS wrong tab, scroll containment, keyboard and 320px report')

if __name__ == '__main__':
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv('CHROME_BIN'))
        check(browser)
        browser.close()
