import unittest

from bench.check_replay import compare, report, select


class Replay(unittest.TestCase):
    def test_controls_match_without_reuse(self):
        rows = [dict(study=study, run=i, ticket=key, clean=clean)
                for i, (study, key, clean) in enumerate([
                    ('final', 'a', False), ('public', 'a', False), ('small', 'a', False),
                    ('public', 'b', True), ('small', 'a', True), ('public', 'a', True)])]
        self.assertEqual([r['run'] for r in select(rows)], [1, 5, 2, 4])
        with self.assertRaises(ValueError):
            list(select(rows[:-1]))

    def test_a_different_catch_cannot_replace_a_lost_one(self):
        def caught(test):
            return report(1, f'NEW FAIL [related] pytest\n    new: test/units/test_f.py::{test} - wrong\nResult: 1 NEW FAIL')
        a, b = caught('test_a'), caught('test_b')
        self.assertEqual(a['files'], ['test/units/test_f.py'])
        self.assertTrue(compare(dict(old=a, new=b, clean=False))['lost'])
        self.assertFalse(any(compare(dict(old=a, new=a, clean=False)).values()))

    def test_alarm_and_incomplete_run(self):
        good = report(0, 'OK       [1] pytest\nResult: nothing new fails')
        unknown = report(1, 'UNKNOWN  [1] pytest\nResult: 1 UNKNOWN')
        self.assertTrue(compare(dict(old=good, new=unknown, clean=True))['new_alarm'])
        self.assertFalse(unknown['caught'])
        for bad in [unknown, report(None, ''), report(0, 'OK       [1] pytest')]:
            self.assertTrue(compare(dict(old=bad, new=good, clean=False))['incomplete'])
