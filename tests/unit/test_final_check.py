import json
import unittest
from collections import Counter

from bench.final_check import MODES, PLAN, chance, complete
from bench.trap_tickets import PLAN as TRAPS, name_of

FULL = '3 command(s), base abc1234; logs: /x\nChanged (1): M a.py\nResult: nothing new fails'
QUICK = '1 command(s), present code only; logs: /x\nResult: nothing fails'


def session(*calls, parent=None):
    lines = []
    for number, (command, result) in enumerate(calls):
        lines += [dict(type='assistant', parent_tool_use_id=parent, message=dict(content=[
                      dict(type='tool_use', id=str(number), name='Bash', input=dict(command=command))])),
                  dict(type='user', parent_tool_use_id=parent, message=dict(content=[
                      dict(type='tool_result', tool_use_id=str(number), content=result)]))]
    return '\n'.join(map(json.dumps, lines))


class FinalCheck(unittest.TestCase):
    def test_only_a_check_that_looks_for_old_tests_is_complete(self):
        for command in ('python3 /s/check.py --all --allow a', 'python3 "/s/check.py" "cd a && pytest --alone" 2>&1 | tail -5'):
            self.assertTrue(complete(session((command, FULL))), command)
        for command in ('python3 /s/check.py --task 1 "pytest"', 'python3 /s/check.py --alone "pytest"', 'cat /s/check.py --all'):
            self.assertFalse(complete(session((command, FULL))), command)
        self.assertFalse(complete(session(('python3 /s/check.py --all', 'refused'))))
        self.assertFalse(complete(session(('python3 /s/check.py --all', 'refused'), ('python3 /s/check.py --task 1 "pytest"', QUICK))))

    def test_the_result_may_come_from_the_background(self):
        self.assertTrue(complete(session(('python3 /s/check.py --all', 'moved to the background'), ('cat /x.output', FULL))))

    def test_a_check_by_another_agent_does_not_count(self):
        self.assertFalse(complete(session(('python3 /s/check.py --all', FULL), parent='lead')))

    def test_chance(self):
        rows = [dict(mode=m, complete=c) for m, c in (('named', True), ('named', True), ('previous', False), ('previous', False))]
        self.assertAlmostEqual(chance(rows, 'named', 'previous'), 1 / 6)
        self.assertEqual(chance(rows, 'previous', 'named'), 1)

    def test_both_versions_get_the_same_new_tickets(self):
        order = PLAN['order']
        self.assertEqual(len({name_of(s) for s in order}), 72)
        self.assertEqual(set(Counter((s['trap'], s['mode']) for s in order).values()), {3})
        self.assertEqual({s['mode'] for s in order}, set(MODES))
        groups = {s['trap']: s['tickets'] for s in order}
        self.assertTrue(all(groups[s['trap']] == s['tickets'] for s in order))
        tickets = [t for g in groups.values() for t in g]
        self.assertEqual((len(tickets), len(set(tickets))), (36, 36))
        self.assertFalse(set(tickets) & {t for s in TRAPS['order'] for t in s['tickets']})
