from playwright.sync_api import sync_playwright
from pathlib import Path
import os,json
import utils.transport
import utils.session
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
    page=b.new_page()
    page.goto(Path('index.html').resolve().as_uri())
    for fixed in (False,True):
        page.locator('#fix').set_checked(fixed)
        page.click('#run')
        print(page.inner_text('#msg'))
        with page.expect_download() as info:
            page.click('#save')
        data=json.loads(info.value.path().read_text())
        assert data['remeasure']==fixed and len(data['rows'])==161
        for i,r in enumerate(data['rows']):
            assert r==dict(width=i+320,direct=0,switched=0 if fixed else max(0,92-i)),r
    page.set_viewport_size(dict(width=360,height=800))
    assert page.evaluate('document.documentElement.scrollWidth')==360
    print('PASS',b.version)
    b.close()
