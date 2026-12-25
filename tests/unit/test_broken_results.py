import json
import unittest
from collections import Counter

from bench.backlog_check import CHECKED, REQUEST
from bench.broken_results import NAMES, chance, compare
from bench.workflows import ROOT


def row(mode, **broken):
    return dict(mode=mode, left={ticket: dict(broken=n, gone=0) for ticket, n in broken.items()})


class BrokenResults(unittest.TestCase):
    def test_only_tickets_with_different_outcomes_count(self):
        rows = [row('named', a=0, b=0, c=1), row('without', a=1, b=0, c=2)]
        self.assertEqual(compare(rows, 'named', 'without'), (1, 0, .5))
        with self.assertRaises(SystemExit):
            compare([row('named', a=0), row('without', b=0)], 'named', 'without')

    def test_five_wins_without_a_loss_are_needed(self):
        self.assertGreater(chance(4, 0), .05)
        self.assertLess(chance(5, 0), .05)
        self.assertEqual(chance(0, 0), 1)

    def test_every_workflow_gets_every_group_once(self):
        plan = json.loads((ROOT / 'bench/manifests/broken-results.json').read_text())
        self.assertEqual(sorted(o['bundle'] for o in plan['order']), list(range(11)))
        self.assertTrue(all(sorted(o['modes']) == sorted(NAMES) for o in plan['order']))
        self.assertEqual(set(Counter(t['id'] for b in plan['bundles'] for t in b['tickets']).values()), {1})

    def test_the_extra_sentence_names_no_workflow(self):
        self.assertNotIn('forkwing', (REQUEST + CHECKED).lower())
