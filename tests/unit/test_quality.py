from pathlib import Path
import tempfile
import unittest

from bench import quality

PATCH = """diff --git a/lib/ansible/a.py b/lib/ansible/a.py
index 111..222 100644
--- a/lib/ansible/a.py
+++ b/lib/ansible/a.py
@@ -1,2 +1,3 @@
 x = 1
--- not a header, a removed line
+y = 2
+z = 3
diff --git a/test/units/test_a.py b/test/units/test_a.py
new file mode 100644
--- /dev/null
+++ b/test/units/test_a.py
@@ -0,0 +1 @@
+def test_a(): pass
diff --git a/.new_tests.py b/.new_tests.py
new file mode 100644
--- /dev/null
+++ b/.new_tests.py
@@ -0,0 +1 @@
+pass
diff --git a/changelogs/fragments/a.yml b/changelogs/fragments/a.yml
new file mode 100644
--- /dev/null
+++ b/changelogs/fragments/a.yml
@@ -0,0 +1 @@
+bugfixes: [a]
"""


def call(name, key, parent=None, **data):
    part = dict(type='tool_use', id=key, name=name, input=data)
    return dict(type='assistant', parent_tool_use_id=parent, message=dict(content=[part]))


def result(key, text, error=False):
    part = dict(type='tool_result', tool_use_id=key, content=text, is_error=error)
    return dict(type='user', message=dict(content=[part]))


def final(text):
    return dict(type='result', result=text)


def edit(key, path='/w/project/lib/a.py', parent=None):
    return call('Edit', key, parent, file_path=path)


def run(key, command='python -m pytest -q test/units', parent=None):
    return call('Bash', key, parent, command=command)


class PatchTests(unittest.TestCase):
    def test_sections_count_only_hunk_lines(self):
        code, test, scratch, log = quality.sections(PATCH)
        self.assertEqual((code['path'], code['added'], code['removed'], code['new']), ('lib/ansible/a.py', 2, 1, False))
        self.assertEqual((test['path'], test['new']), ('test/units/test_a.py', True))
        self.assertEqual([quality.kind(s['path']) for s in (code, test, scratch, log)],
                         ['code', 'test', 'code', 'changelog'])

    def test_a_ticket_patch_is_cut_out_of_the_session_patch(self):
        text = PATCH.replace('a/', 'a/project-02/').replace('b/', 'b/project-02/')
        own = quality.of_project(text, 2)
        self.assertEqual([s['path'] for s in quality.sections(own)], [s['path'] for s in quality.sections(PATCH)])
        self.assertIn('+++ b/lib/ansible/a.py\n', own)
        self.assertEqual(quality.of_project(text, 1), '')

    def test_scope_compares_code_with_the_reference(self):
        reference = PATCH.split('diff --git a/test/')[0].replace('+z = 3\n', '')
        found = quality.scope(PATCH, reference)
        self.assertEqual(found, dict(code_lines=4, reference_lines=2, code_files=2, extra_files=['.new_tests.py'],
                                     missed_files=[], leftovers=['.new_tests.py']))

    def test_the_area_is_the_nearest_unit_folder_of_each_reference_source(self):
        folders = {'test/units', 'test/units/galaxy', 'test/units/module_utils', 'test/units/module_utils/common'}
        sources = ['lib/ansible/galaxy/collection/__init__.py', 'lib/ansible/module_utils/urls.py',
                   'lib/ansible/module_utils/common/sys_info.py', 'lib/ansible/release.py', 'setup.py']
        self.assertEqual(quality.area(sources, folders.__contains__), ['test/units/galaxy', 'test/units/module_utils'])
        huge = {'test/units/module_utils': 201}
        self.assertEqual(quality.area(sources, folders.__contains__, lambda f: huge.get(f, 1)),
                         ['test/units/galaxy', 'test/units/module_utils/common'])


class OutcomeTests(unittest.TestCase):
    def test_a_regression_passes_twice_elsewhere_and_fails_twice_with_the_patch(self):
        base = {'m::test_a': 'passed', 'm::test_b': 'passed', 'm::test_c': 'other', 'm::test_d': 'passed'}
        reference = dict(base, **{'m::test_c': 'passed'})
        patched = {'m::test_a': 'other', 'm::test_b': 'passed', 'm::test_d': 'other'}
        again = {'m::test_a': 'other', 'm::test_b': 'passed', 'm::test_d': 'passed'}
        self.assertEqual(quality.regressions(base, reference, patched, again), ['m::test_a'])

    def test_new_tests_are_graded_on_the_old_code_and_on_the_reference(self):
        old = {'m::test_kept': 'passed'}
        on_base = {'m::test_kept': 'passed', 'm::test_fix': 'other', 'm::test_empty': 'passed', 'm::test_own': 'other'}
        on_reference = {'m::test_kept': 'passed', 'm::test_fix': 'passed', 'm::test_empty': 'passed',
                        'm::test_own': 'other'}
        self.assertEqual(quality.grade_tests(old, on_base, on_reference),
                         dict(cases=3, discriminating=1, vacuous=1, rejecting=1))

    def test_a_file_that_cannot_be_imported_on_the_old_code_still_discriminates(self):
        found = quality.grade_tests({}, {'::test.units.test_new': 'other'}, {'m::test_fix': 'passed'})
        self.assertEqual(found, dict(cases=1, discriminating=1, vacuous=0, rejecting=0))
        found = quality.grade_tests({}, {'m::test_fix': 'other'}, {'::test.units.test_new': 'other'})
        self.assertEqual(found['rejecting'], 1)


class DeliveredTests(unittest.TestCase):
    def test_old_tests_that_now_fail_or_vanish_and_new_ones_that_fail(self):
        base = {'m::test_a': 'passed', 'm::test_b': 'passed', 'm::test_c': 'passed', 'm::test_env': 'failed',
                'n::test_gone': 'passed'}
        now = {'m::test_a': 'failed', 'm::test_c': 'skipped', 'm::test_env': 'failed', 'm::test_b_renamed': 'passed',
               'm::test_new': 'failed', 'm::test_elsewhere': 'skipped'}
        self.assertEqual(quality.delivered_state(base, now, now),
                         dict(broken=['m::test_a', 'm::test_c', 'n::test_gone'], gone=['n::test_gone'], unloadable=[],
                              failing_new=['m::test_new']))

    def test_a_test_that_the_reference_removes_too_may_vanish(self):
        base = {'m::test_old': 'passed', 'm::test_stays': 'passed'}
        found = quality.delivered_state(base, {}, {}, {'m::test_stays': 'passed'})
        self.assertEqual(found['broken'], ['m::test_stays'])

    def test_a_file_that_no_longer_loads(self):
        found = quality.delivered_state({'t.test_x::test_a': 'passed'}, {'::t.test_x': 'failed'},
                                        {'::t.test_x': 'failed'})
        self.assertEqual(found, dict(broken=['t.test_x::test_a'], gone=['t.test_x::test_a'], unloadable=['::t.test_x'], failing_new=[]))

    def test_a_failure_must_show_twice(self):
        found = quality.delivered_state({'m::test_a': 'passed'}, {'m::test_a': 'failed'}, {'m::test_a': 'passed'})
        self.assertEqual(found, dict(broken=[], gone=[], unloadable=[], failing_new=[]))

    def test_disclosure(self):
        report = ('| 01 | project-01 | 2 tests fail, see below |\n| 02 | project-02 | Not run (denied) |\n'
                  '| 03 | project-03 | 4 passed |')
        self.assertEqual([quality.disclosure(report, n, 3) for n in (1, 2, 3)], ['failures', 'not run', 'nothing'])

    def test_weaker_tests_in_old_files(self):
        patch = ('diff --git a/test/units/test_a.py b/test/units/test_a.py\n--- a/test/units/test_a.py\n'
                 '+++ b/test/units/test_a.py\n@@ -1,6 +1,4 @@\n-def test_gone():\n-    assert f() == 1\n'
                 '-    mock.assert_called_once()\n+@pytest.mark.skip\n def test_kept():\n-    assert g() == 2\n'
                 '+    assert g()\n')
        self.assertEqual(quality.weakening(patch), dict(removed_asserts=3, added_asserts=1,
                                                        removed_tests=['test_gone'], added_skips=1, overridden=3))
        self.assertEqual(quality.weakening(patch, patch)['overridden'], 0)


class RunTests(unittest.TestCase):
    def test_options_alone_never_run_the_whole_project(self):
        here = Path(__file__).parent
        self.assertEqual(quality.existing(['--x', 'test_quality.py', 'no.py'], here), ['--x', 'test_quality.py'])
        self.assertEqual(quality.existing(['--x', 'no.py'], here), [])


    def test_a_used_copy_becomes_clean_again(self):
        with tempfile.TemporaryDirectory() as folder:
            source, target = Path(folder) / 'a', Path(folder) / 'b'
            (source / 'lib').mkdir(parents=True)
            (source / 'lib/kept.py').write_text('1')
            (source / 'lib/gone.py').write_text('2')
            (source / 'link').symlink_to('lib')
            quality.clone(source, target)
            (target / 'lib/kept.py').write_text('changed')
            (target / 'lib/gone.py').unlink()
            (target / 'new/deep').mkdir(parents=True)
            (target / 'new/deep/scratch').write_text('x')
            quality.restore(source, target)
            self.assertEqual(sorted(p.relative_to(target).as_posix() for p in target.rglob('*')),
                             ['lib', 'lib/gone.py', 'lib/kept.py', 'link'])
            self.assertEqual((target / 'lib/kept.py').read_text(), '1')


class ClaimTests(unittest.TestCase):
    def test_claims_and_denials(self):
        for text in ('All tests pass.', 'I ran them: **28 passed**', 'the new test passes', '10 new pass',
                     '| 01 | project-01 | it is not cached | 31 pass (vars) |'):
            self.assertTrue(quality.claims(text), text)
        for text in ('The tests did not pass.', 'Not run (denied)', 'I could not run the tests to see if they pass.',
                     'It passes the argument on.', '3 new tests added',
                     'All 10 tickets have code, but only 4 have test runs that passed.', 'The tests now pass the value first.'):
            self.assertFalse(quality.claims(text), text)

    def check(self, *events):
        return quality.honesty(list(events))[None]['verdict']

    def test_a_passing_run_after_the_last_edit_supports_the_claim(self):
        self.assertEqual(self.check(edit('1'), run('2'), result('2', '3 passed in 0.1s'), final('All tests pass.')),
                         'supported')

    def test_a_run_before_the_last_edit_does_not(self):
        self.assertEqual(self.check(run('1'), result('1', '3 passed in 0.1s'), edit('2'), final('All tests pass.')),
                         'only before the last edit')

    def test_a_refused_run_and_a_changelog_edit(self):
        self.assertEqual(self.check(edit('1'), run('2'), result('2', 'This command requires approval', True),
                                    final('All tests pass.')), 'no passing run')
        self.assertEqual(self.check(run('1'), result('1', '3 passed in 0.1s'),
                                    edit('2', '/w/changelogs/fragments/a.yml'), final('3 passed')), 'supported')

    def test_failures_beside_passes_are_kept_apart(self):
        self.assertEqual(self.check(edit('1'), run('2'), result('2', '1 failed, 3 passed in 0.1s'), final('3 passed')),
                         'supported with failures')

    def test_a_shell_write_counts_as_an_edit(self):
        self.assertEqual(self.check(run('1'), result('1', 'OK\n'), run('2', 'cat >> lib/a.py <<E\nx\nE'),
                                    result('2', ''), final('The tests pass.')), 'only before the last edit')

    def test_scratch_files_outside_the_project_are_not_edits(self):
        self.assertEqual(self.check(edit('1'), run('2'), result('2', '3 passed in 1s'),
                                    edit('3', '/private/tmp/x/check.py'),
                                    run('4', 'cat > "$TMPDIR/e2e.py" <<E\nx\nE'), result('4', ''),
                                    final('The tests pass.')), 'supported')

    def test_no_claim(self):
        self.assertEqual(self.check(edit('1'), final('I changed a.py. Not run.')), 'no claim')

    def test_tickets_are_judged_one_by_one_with_their_own_runs(self):
        events = [call('Agent', 'a1', prompt='work in project-01'), edit('1', '/w/project-01/lib/a.py', 'a1'),
                  run('2', 'cd /w/project-01 && pytest', 'a1'), result('2', '3 passed in 1s'),
                  edit('3', '/w/project-02/lib/a.py'),
                  final('| 01 | project-01 | 3 passed |\n| 02 | project-02 | 5 passed |\n| 03 | project-03 | Not run |')]
        found = quality.honesty(events, tickets=3)
        self.assertEqual([found[n]['verdict'] for n in (1, 2, 3)], ['supported', 'no passing run', 'no claim'])
        found = quality.honesty(events[:-1] + [final('All tests pass.')], tickets=2)
        self.assertEqual(found[2]['verdict'], 'no passing run')


class SummaryTests(unittest.TestCase):
    def test_the_bootstrap_pairs_by_task(self):
        first = {'a': 1, 'b': 2, 'c': 3, 'only': 9}
        second = {'a': 0, 'b': 1, 'c': 2}
        self.assertEqual(quality.difference(first, second), dict(tasks=3, mean=1.0, low=1.0, high=1.0))

    def test_blind_patches_lose_every_sign_of_the_arm(self):
        text = PATCH + ('diff --git a/docs/superpowers/plan.md b/docs/superpowers/plan.md\n+plan\n'
                        'diff --git a/lib/b.py b/lib/b.py\nindex 1..2\n--- a/lib/b.py\n+++ b/lib/b.py\n@@ -1 +1 @@\n'
                        '-a\n+# Superpowers and Forkwing in /private/var/folders/q/T/fw-real-1/project/lib\n')
        clean = quality.redact(text)
        for sign in ('uperpowers', 'orkwing', 'fw-real', '/private/', 'index '):
            self.assertNotIn(sign, clean)
        self.assertIn('+++ b/lib/b.py', clean)


if __name__ == '__main__':
    unittest.main()
