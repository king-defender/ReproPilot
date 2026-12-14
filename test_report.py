import unittest
from render_report import render


class ReportTests(unittest.TestCase):
    def setUp(self):
        steps = ['#show']
        base = dict(width=360, overflow=0, content='<script>bad()</script>')
        self.case = dict(page='demo.html', target='#list', width=360,
                         expected=base['content'], actions=steps)
        self.data = dict(original=['#extra'] + steps, reduced=steps,
                         direct=base, repaired=base.copy(), broken=dict(base, overflow=7))

    def test_report(self):
        html = render(self.data, self.case)
        self.assertIn('7 px overflow', html)
        self.assertIn('Click count · 2 to 1', html)
        self.assertNotIn('<script>', html)
        self.assertEqual(html.count('<img '), 3)

    def test_reject_inconsistent_controls(self):
        for key, field, value in [('broken', 'overflow', 0), ('direct', 'overflow', 1),
                                  ('repaired', 'width', 361), ('broken', 'content', 'other'),
                                  ('repaired', 'overflow', 1)]:
            with self.subTest(key=key, field=field):
                row = self.data[key]
                with self.assertRaises(ValueError):
                    render(dict(self.data, **{key: dict(row, **{field: value})}), self.case)

    def test_wrong_replay(self):
        with self.assertRaises(ValueError):
            render(self.data, dict(self.case, actions=[]))
        with self.assertRaises(ValueError):
            render(dict(self.data, original=[]), self.case)

    def test_pressed_mismatch_and_escaping(self):
        self.case['pressed'] = [['<button>', 'true']]
        for key in ('direct', 'broken', 'repaired'):
            self.data[key]['pressed'] = self.case['pressed']
        self.assertIn('&lt;button&gt; = true', render(self.data, self.case))
        self.data['broken']['pressed'] = []
        with self.assertRaises(ValueError):
            render(self.data, self.case)

    def test_same_text_different_toggle(self):
        from repro import comparable
        row = dict(self.data['direct'], pressed=[['teams', 'false']])
        self.assertTrue(comparable(row, self.case))
        self.case['pressed'] = [['teams', 'true']]
        self.assertFalse(comparable(row, self.case))
        self.assertFalse(comparable(None, self.case))
        self.assertTrue(comparable(dict(row, pressed=self.case['pressed']), self.case))
