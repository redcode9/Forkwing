import json
import tempfile
import unittest
from pathlib import Path

from bench.workflows import ARMS, FROZEN, check, install, inventory, main_request


def request(arm):
    """Rebuild the parts of a captured request that the check reads."""
    frozen = FROZEN[arm]
    listed = ''.join(f'<name>{n}</name>' for n in frozen['skills'])
    slash = ''.join(f'<name>/{n}</name>' for n in frozen['commands'])
    tools = [dict(type='function', function=dict(name=n, description=slash if n == 'skill' else ''))
             for n in frozen['tools']]
    messages = [dict(role='system', content=frozen['system_marker'] + listed),
                dict(role='user', content=[dict(type='text', text=frozen['user_marker'] + 'Fix it.')])]
    return dict(model='m', messages=messages, tools=tools)


class WorkflowTests(unittest.TestCase):
    def test_each_frozen_arm_matches_itself_only(self):
        for arm in ARMS:
            for other in ARMS:
                # Both Forkwing variants look alike here. Their file digests differ.
                same = arm == other or {arm, other} == {'D', 'E'}
                self.assertEqual(check(arm, inventory(request(other))) == [], same, (arm, other))

    def test_extra_plugin_is_rejected(self):
        for arm in ARMS:
            extra = request(arm)
            extra['messages'][0]['content'] += '<name>surprise</name>'
            self.assertIn('skills', check(arm, inventory(extra)))
            extra = request(arm)
            extra['tools'].append(dict(type='function', function=dict(name='surprise')))
            self.assertIn('tools', check(arm, inventory(extra)))

    def test_missing_bootstrap_is_rejected(self):
        silent = request('B')
        silent['messages'][1]['content'] = 'Fix it.'
        self.assertEqual(check('B', inventory(silent)), ['user_marker'])

    def test_missing_review_step_is_rejected(self):
        for arm in 'BCDE':
            self.assertNotIn('review', check(arm, inventory(request(arm))))
            seen = inventory(request(arm))
            kind, name = FROZEN[arm]['review']
            seen[kind] = [n for n in seen[kind] if n != name]
            self.assertIn('review', check(arm, seen))

    def test_quoted_marker_does_not_activate(self):
        # A task that mentions a competitor must not look like that competitor.
        native = request('A')
        native['messages'][1]['content'] = 'Explain ' + FROZEN['B']['user_marker']
        self.assertEqual(check('A', inventory(native)), [])

    def test_title_calls_are_not_the_main_request(self):
        title = dict(model='m', messages=[dict(role='system', content='title')])
        native = request('A')
        self.assertIs(main_request([title, native]), native)
        with self.assertRaises(ValueError):
            main_request([title])

    def test_edited_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as name:
            home = Path(name)
            (home / 'project').mkdir()
            source = home / 'superpowers'
            (source / '.opencode/plugins').mkdir(parents=True)
            (source / '.opencode/plugins/superpowers.js').write_text('changed')
            with self.assertRaises(ValueError):
                install('B', home, {'superpowers': source})

    def test_generic_variant_omits_host_and_model_files(self):
        with tempfile.TemporaryDirectory() as name:
            trees = {}
            for arm in 'DE':
                home = Path(name) / arm
                (home / 'project').mkdir(parents=True)
                self.assertEqual(install(arm, home, {}), {})
                root = home / 'project/.opencode/skills/forkwing'
                trees[arm] = {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()}
            self.assertEqual(trees['E'] - trees['D'],
                             {f'references/hosts/{h}.md' for h in ('claude-code', 'codex', 'opencode')})
            # The helper still needs readable profile files.
            generic = Path(name) / 'D/project/.opencode/skills/forkwing/profiles'
            self.assertEqual(json.loads((generic / 'families.json').read_text()), {})


if __name__ == '__main__':
    unittest.main()
