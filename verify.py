import subprocess, sys, json
def check(args, expected):
    code=subprocess.run([sys.executable,'repro.py',*args]).returncode
    if code!=expected:
        raise RuntimeError((args,code,expected))
check([],0)
data=json.load(open('report/result.json'))
assert data['reduced']==['#offers'] and data['broken']['overflow']==125
for fixed in (False,True):
    check(['report/regression.json','--check']+(['--fixed'] if fixed else []),0 if fixed else 10)
print('PASS: regression failed before repair and passed after repair')

subprocess.run([sys.executable, 'render_report.py'], check=True)
subprocess.run([sys.executable, '-m', 'unittest', 'test_report', 'test_import'], check=True)

# Keep the default shop report intact. Exercise the second case in isolation.
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile

with TemporaryDirectory() as folder:
    root = Path(folder)
    for name in ('import_flow.py', 'planner.json', 'planner.html', 'record.py', 'repro.py', 'render_report.py'):
        copyfile(name, root / name)

    def replay(*args, expected=0):
        result = subprocess.run([sys.executable, 'repro.py', *args], cwd=root)
        if result.returncode != expected:
            raise RuntimeError((args, result.returncode, expected))

    subprocess.run([sys.executable, 'record.py', 'planner.json', '--demo'], cwd=root, check=True)
    assert json.loads((root / 'report/demo.json').read_text()) == json.loads((root / 'planner.json').read_text())
    replay('report/demo.json')
    from test_import import example
    recorded = json.loads((root / 'report/result.json').read_text())
    template = json.loads((root / 'planner.json').read_text())
    (root / 'flow.json').write_text(json.dumps(example(template)))
    command = [sys.executable, 'import_flow.py', 'planner.json', 'flow.json']
    subprocess.run(command, cwd=root, check=True)
    imported = root / 'report/imported.json'
    assert json.loads(imported.read_text()) == template
    duplicate = subprocess.run(command, cwd=root, capture_output=True, text=True)
    assert duplicate.returncode == 2 and 'Move report/imported.json' in duplicate.stderr
    replay('report/imported.json')
    assert json.loads((root / 'report/result.json').read_text()) == recorded
    print('PASS: synthetic Recorder JSON matched automated planner replay')

    def snapshot():
        return {p.name: p.read_bytes() for p in (root / 'report').iterdir() if p.is_file()}

    before = snapshot()
    assert {'manifest.json', 'index.html', 'demo.json'} <= before.keys()
    invalid = json.loads((root / 'planner.json').read_text())
    invalid['actions'] = ['#next']
    (root / 'invalid.json').write_text(json.dumps(invalid))
    rejected = subprocess.run([sys.executable, 'repro.py', 'invalid.json'],
                              cwd=root, capture_output=True, text=True)
    assert rejected.returncode == 1 and 'No comparable overflow' in rejected.stderr
    assert snapshot() == before
    print('PASS: rejected journey preserved previous report and recording')
    result = json.loads((root / 'report/result.json').read_text())
    assert result['reduced'] == ['#teams', '#next']
    assert result['broken']['overflow'] == 84
    assert result['direct'] == result['repaired']
    subprocess.run([sys.executable, 'render_report.py'], cwd=root, check=True)
    regression = 'report/regression.json'
    for _ in range(2):
        replay(regression, '--check', expected=10)
        replay(regression, '--check', '--fixed')

    case = json.loads((root / regression).read_text())
    # Opening Teams alone also overflows, but shows the wrong week.
    case['actions'] = ['#teams']
    (root / 'control.json').write_text(json.dumps(case))
    replay('control.json', '--check', expected=2)
    # Same text and zero overflow must not mask the missing sidebar.
    assert case['pressed'] == [['next', 'true'], ['teams', 'true']]
    case['actions'] = ['#next']
    (root / 'control.json').write_text(json.dumps(case))
    replay('control.json', '--check', expected=2)
    # Explicitly demonstrate the weaker legacy comparison.
    del case['pressed']
    (root / 'legacy.json').write_text(json.dumps(case))
    replay('legacy.json', '--check')
    print('PASS: planner reduction, repeat replay, wrong week and fitting controls')

# Check that the shop evidence remains usable on small screens and desktop.
import os
from playwright.sync_api import sync_playwright

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.getenv('CHROME_BIN'))
    for width in (320, 390, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 800})
        page.goto(Path('report/index.html').resolve().as_uri())
        page.locator('summary').click()
        assert page.locator('details').evaluate('el => el.open')
        assert page.locator('img').count() == 3
        assert page.locator('img').evaluate_all('images => images.every(i => i.naturalWidth > 0)')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
        page.close()
    browser.close()
print('PASS: report images and expanded layout at 320, 390 and 1280 CSS pixels')

with TemporaryDirectory() as folder:
    root = Path(folder)
    for name in ('record.py', 'import_flow.py', 'delivery.html', 'delivery.json', 'repro.py', 'render_report.py'):
        copyfile(name, root / name)
    template = json.loads((root / 'delivery.json').read_text())
    subprocess.run([sys.executable, 'record.py', 'delivery.json', '--demo'], cwd=root, check=True)
    assert json.loads((root / 'report/demo.json').read_text()) == template
    replay('report/demo.json')
    result = json.loads((root / 'report/result.json').read_text())
    (root / 'flow.json').write_text(json.dumps(example(template)))
    subprocess.run([sys.executable, 'import_flow.py', 'delivery.json', 'flow.json'], cwd=root, check=True)
    assert json.loads((root / 'report/imported.json').read_text()) == template
    replay('report/imported.json')
    assert json.loads((root / 'report/result.json').read_text()) == result
    print('PASS: delivery recording and synthetic import produced identical results')
    assert result['reduced'] == ['#express']
    assert result['broken']['overflow'] == 72
    assert result['direct'] == result['repaired']
    assert result['direct']['content'] == 'Tomorrow · $8'
    regression = 'report/regression.json'
    replay(regression, '--check', expected=10)
    replay(regression, '--check', '--fixed')
    case = json.loads((root / regression).read_text())
    case['repair'] = '?unstable'
    (root / 'unstable.json').write_text(json.dumps(case))
    replay('unstable.json', '--check', '--fixed', expected=2)
    print('PASS: delayed delivery quote, repaired replay and unstable fitting control')
    # Same text, pressed state and fitting width. Only the busy flag differs.
    case['repair'] = '?busy'
    (root / 'busy.json').write_text(json.dumps(case))
    replay('busy.json', '--check', '--fixed', expected=2)
    # Check the control independently after the quote text has arrived.
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv('CHROME_BIN'))
        page = browser.new_page(viewport={'width': 360, 'height': 720})
        page.goto((root / 'delivery.html').as_uri() + '?busy')
        page.click('#express')
        page.get_by_text('Tomorrow · $8', exact=True).wait_for(timeout=3000)
        assert page.locator('#quote').get_attribute('aria-busy') == 'true'
        assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
        assert page.locator('#express').get_attribute('aria-pressed') == 'true'
        browser.close()
    print('PASS: fitting but permanently busy quote rejected')

    # Keep shelf artifacts isolated from the user's shop report.
    for name in ('tabs.html', 'tabs.json'):
        copyfile(name, root / name)
    subprocess.run([sys.executable, 'check_tabs.py'], check=True)
    replay('tabs.json')
    replay('report/regression.json', '--check', expected=10)
    replay('report/regression.json', '--check', '--fixed')
    subprocess.run([sys.executable, 'render_report.py'], cwd=root, check=True)
    print('PASS shelf regression exits 10 then 0 and report rebuilds')
