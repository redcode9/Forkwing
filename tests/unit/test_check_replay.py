from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from bench import check_replay as replay
from bench.check_replay import compare, report, select


class Replay(unittest.TestCase):
    def test_patch_hash_orders_sessions_and_versions(self):
        jobs = [(dict(patch_hash=h), b'') for h in ('ff', '01', '02')]
        self.assertEqual([(r['patch_hash'], order) for r, _, order in replay.schedule(jobs)],
                         [('01', ('new', 'old')), ('02', ('old', 'new')), ('ff', ('new', 'old'))])

    def test_baseline_changes_only_the_limits(self):
        source = b'MOST = 40\nRELATED = 60\nother = 40\n'
        self.assertEqual(replay.full_old(source), b'MOST = sys.maxsize\nRELATED = sys.maxsize\nother = 40\n')
        with self.assertRaises(ValueError):
            replay.full_old(source.replace(b'60', b'10'))

    def test_only_early_incomplete_is_separate(self):
        good = report(0, 'OK       [1] pytest\nResult: nothing new fails')
        gap = 'INCOMPLETE  1 command\nOK       [1] pytest\nResult: INCOMPLETE: 2 skipped'
        early = report(3, gap)
        self.assertFalse(compare(dict(old=good, new=early, clean=True))['new_alarm'])
        self.assertTrue(early['incomplete'])
        late = report(3, gap, exhausted=True)
        failure = report(1, 'PROBLEMS  1 command\nNEW FAIL [related] pytest\nResult: INCOMPLETE: 1 NEW FAIL')
        problem = report(1, 'PROBLEMS  1 command\nOK [1] pytest\nResult: INCOMPLETE: files outside --allow')
        for result in (late, failure, problem, report(None, '')):
            self.assertTrue(compare(dict(old=early, new=result, clean=True))['new_alarm'])

    def test_shared_deadline_and_load(self):
        with tempfile.TemporaryDirectory() as d, patch.object(replay, 'run') as run, \
                patch.object(replay.os, 'getloadavg', return_value=(2, 3, 4)), \
                patch.object(replay.time, 'monotonic', side_effect=range(100)):
            run.side_effect = [None, None, subprocess.TimeoutExpired('check', 357)]
            result = replay.check(Path(d), 'template', 'new.py', ['test_a.py'], b'patch', ['--full-related'])
            self.assertEqual([call.kwargs['seconds'] for call in run.call_args_list], [359, 358, 357])
            self.assertIn('--full-related', run.call_args.args)
            self.assertNotIn('12', run.call_args.args)
            self.assertEqual(result['load_start'], (2, 3, 4))
            self.assertEqual(result['load_end'], (2, 3, 4))
            self.assertTrue(result['alarm'])
            self.assertTrue(result['incomplete'])

    def test_partial_reports(self):
        for line in ('Related, not run (1): test_x.py', '    unknown whether new (1): test_a',
                     '    failed before for another reason: test_b', '    failed before too, but its error was not read: test_c',
                     '    1 failure(s) without a name in the report'):
            with self.subTest(line=line):
                result = report(1, f'NEW FAIL [related] pytest\n    new: test/units/test_f.py::test_a\n{line}\nResult: 1 NEW FAIL')
                self.assertTrue(result['caught'])
                self.assertTrue(result['incomplete'])

    def test_a_catch_can_still_have_skipped_tests(self):
        result = report(1, 'PROBLEMS  1 command\nNEW FAIL [related] pytest\nResult: INCOMPLETE: 1 NEW FAIL, 1 skipped')
        self.assertTrue(result['caught'])
        self.assertTrue(result['incomplete'])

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
