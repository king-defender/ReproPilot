"""Run python record.py planner.json, click fixture buttons and choose Finish."""
import argparse
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

INSTALL = """
() => {
  const finish = document.createElement('button')
  finish.textContent = 'Finish recording (0)'
  finish.style.cssText = 'position:fixed;bottom:12px;right:12px;z-index:9999'
  document.body.append(finish)
  const clicks = []
  document.addEventListener('click', event => {
    if (!event.isTrusted) return
    const button = event.target.closest('button')
    if (button === finish) {
      window.recordedClicks = clicks.slice()
      finish.disabled = true
      return
    }
    if (!button || !button.id || button.disabled) return
    const selector = '#' + CSS.escape(button.id)
    if (document.querySelectorAll(selector).length !== 1) return
    clicks.push(selector)
    finish.textContent = 'Finish recording (' + clicks.length + ')'
  }, true)
}
"""


def record(browser, case, demo=False):
    page = browser.new_page(viewport={'width': case['width'], 'height': 720},
                            service_workers='block')
    try:
        page.route('**/*', lambda route: route.continue_()
                   if route.request.url.startswith('file:') else route.abort())
        page.goto(Path(case['page']).resolve().as_uri())
        page.evaluate(INSTALL)
        if demo:
            for selector in case['actions']:
                page.locator(selector).click(timeout=3000)
            page.get_by_role('button', name='Finish recording').click(timeout=3000)
        return page.wait_for_function('() => window.recordedClicks',
                                      timeout=5000 if demo else 0).json_value()
    finally:
        page.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('template', choices=['case.json', 'planner.json', 'delivery.json'])
    parser.add_argument('--demo', action='store_true', help='drive clicks with Playwright')
    args = parser.parse_args()
    case = json.loads(Path(args.template).read_text())
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=args.demo, executable_path=os.getenv('CHROME_BIN'))
        actions = record(browser, case, args.demo)
        browser.close()
    if not actions:
        raise SystemExit('No supported clicks. Nothing saved.')
    folder = Path('report')
    folder.mkdir(exist_ok=True)
    output = folder / ('demo.json' if args.demo else 'recorded.json')
    with output.open('x', encoding='utf-8') as file:
        json.dump(dict(case, actions=actions), file, indent=2)
    print(f'Saved {len(actions)} clicks. Run python repro.py {output}')


if __name__ == '__main__':
    main()
