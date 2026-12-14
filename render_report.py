"""Run python render_report.py after a successful python repro.py."""
import json
from html import escape
from pathlib import Path


def render(data, case):
    width = case['width']
    actions = data['reduced']
    if actions != case['actions'] or type(width) is not int or width <= 0:
        raise ValueError('Regression does not match result')
    original = iter(data['original'])
    if not all(step in original for step in actions):
        raise ValueError('Reduced actions must preserve original order')

    cards = []
    for key, label, image in [('direct', 'Direct entry', 'direct'),
                              ('broken', 'After clicks', 'broken'),
                              ('repaired', 'After repair', 'fixed')]:
        row = data[key]
        px = row['overflow']
        if (row.get('pressed') != case.get('pressed') or row['width'] != width or row['content'] != case['expected']
                or type(px) is not int or (px <= 0 if key == 'broken' else px != 0)):
            raise ValueError(f'Inconsistent control or measurement for {key}')
        cards.append(f"""<article class="{key}"><h2>{label}</h2>
          <strong>{px} px overflow</strong>
          <a href="{image}.png"><img src="{image}.png"
          alt="Open full screenshot for {label}"></a></article>""")

    def path(steps):
        return ' → '.join(f'<code>{escape(s)}</code>' for s in steps) or 'No clicks'

    state = 'Legacy export · button state unavailable'
    if 'pressed' in case:
        values = ', '.join(f'{key} = {value}' for key, value in case['pressed'])
        state = 'aria-pressed on controls with IDs · ' + (values or 'none found')
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'self' file:">
<title>ReproPilot | Overflow at {width} px</title>
<style>
body{{margin:auto;padding:4vw;max-width:1080px;background:#f4f6f4;color:#173932;
font:16px/1.55 system-ui;overflow-wrap:anywhere}}
section{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,270px),1fr));gap:16px}}
article,aside{{background:white;padding:16px;border-radius:14px}}
h1,h2{{line-height:1.2;margin:12px 0}}h2{{font-size:18px}}
strong{{font-size:24px;color:#126547}}.broken strong{{color:#ac3419}}
img{{width:100%;margin-top:16px}}a{{color:#12577c}}code{{background:#e5eee9;padding:3px}}
aside,details{{margin:18px 0}}summary{{cursor:pointer}}
</style>
<main>ReproPilot / Offline comparison
<h1>Overflow at {width} CSS pixels</h1>
<p>{escape(case['page'])} · Target <code>{escape(case['target'])}</code></p>
<aside><b>Click count · {len(data["original"])} to {len(actions)}</b>
<p>{path(actions)}</p>
<details><summary>Original clicks and matched text</summary>
<p>{path(data['original'])}</p><p>{escape(state)}</p>{escape(case['expected'])}</details></aside>
<section>{''.join(cards)}</section>
<h2>Replay from the project folder</h2>
<p><code>python repro.py report/regression.json --check</code> expects exit 10.
Append <code>--fixed</code> for exit 0. Exit 2 indicates an invalid comparison.</p>
<p><a href="result.json">Measurements</a> · <a href="regression.json">Replay case</a></p>
<p>Matching uses width, target text and recorded button states when available. The fixture supplies the repair.
These screenshots document one run at one width.</p></main></html>"""


if __name__ == '__main__':
    folder = Path('report')
    for name in ('direct.png', 'broken.png', 'fixed.png'):
        if not (folder / name).is_file():
            raise FileNotFoundError(name)
    html = render(*(json.loads((folder / name).read_text(encoding='utf-8'))
                    for name in ('result.json', 'regression.json')))
    (folder / 'index.html').write_text(html, encoding='utf-8')
    print('Open report/index.html')
