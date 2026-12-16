import json
from pathlib import Path
import unittest

from import_flow import convert


def example(case):
    url = 'file:///synthetic/' + case['page']
    return {'title': 'Synthetic test only', 'steps': [
        {'type': 'setViewport', 'width': case['width'], 'height': 720,
         'deviceScaleFactor': 1, 'isMobile': False, 'hasTouch': False, 'isLandscape': False},
        {'type': 'navigate', 'url': url,
         'assertedEvents': [{'type': 'navigation', 'url': url, 'title': 'Synthetic'}]},
        *[{'type': 'click', 'target': 'main', 'selectors': [['aria/ignored'], [action]],
           'offsetX': 10, 'offsetY': 10} for action in case['actions']]
    ]}


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.case = json.loads(Path('planner.json').read_text())

    def test_fixture_parity(self):
        for name in ['case.json', 'planner.json', 'delivery.json']:
            case = json.loads(Path(name).read_text())
            self.assertEqual(convert(example(case), case), case)

    def test_import_uses_recorded_order_and_strips_metadata(self):
        flow = example(self.case)
        flow['steps'] = flow['steps'][1:2] + flow['steps'][3:5]
        self.assertEqual(convert(flow, self.case), dict(self.case, actions=['#teams', '#next']))

    def test_rejected_actions(self):
        for change in [dict(type='change'), dict(type='navigate'), dict(type='keyDown'),
                       dict(modifiers=['Shift']), dict(frame=[0]), dict(target='popup'), dict(button='secondary'),
                       dict(assertedEvents=[{}]), dict(selectors=[['#next'], ['#today']]),
                       dict(selectors=[['#unknown']]), dict(selectors=[['#next', '#today']]),
                       dict(selectors=[['aria/Next']]), dict(duration=500)]:
            flow = example(self.case)
            flow['steps'][3].update(change)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'Step 4'):
                convert(flow, self.case)

    def test_entry_guards(self):
        for change in [dict(width=375), dict(height=800), dict(height=None), dict(hasTouch=True), dict(isMobile=True)]:
            flow = example(self.case)
            flow['steps'][0].update(change)
            with self.assertRaises(ValueError):
                convert(flow, self.case)
        for url in ['https://example.org/planner.html', 'file:///shop.html',
                    'file:///planner.html?fixed', 'file:///planner.html#upcoming',
                    'file://host/planner.html']:
            flow = example(self.case)
            flow['steps'][1] = dict(type='navigate', url=url)
            with self.assertRaises(ValueError):
                convert(flow, self.case)

    def test_malformed_and_length(self):
        steps = example(self.case)['steps']
        for data in [None, {}, {'steps': []}, {'steps': [None]}, {'steps': steps[:2]},
                     {'steps': steps[:2] + steps[2:3] * 51}]:
            with self.assertRaises(ValueError):
                convert(data, self.case)
