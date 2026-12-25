import unittest
from collections import Counter

from bench.backlog_check import CHECKED, REQUEST
from bench.trap_tickets import MODES, PLAN, chance, name_of


def rows(trap, **bad):
    return [dict(trap=trap, mode=mode, bad=b) for mode, values in bad.items() for b in values]


class TrapTickets(unittest.TestCase):
    def test_results_are_compared_within_a_ticket(self):
        easy = rows('a', named=[0, 0], without=[0, 0])
        self.assertEqual(chance(easy, 'named', 'without'), 1)
        clear = rows('b', named=[0, 0], without=[1, 1])
        self.assertAlmostEqual(chance(easy + clear, 'named', 'without'), 1 / 6)
        self.assertAlmostEqual(chance(clear + rows('c', named=[0, 0], without=[1, 1]), 'named', 'without'), 1 / 36)

    def test_every_way_gets_the_same_sessions(self):
        order = PLAN['order']
        self.assertEqual(len({name_of(s) for s in order}), 108)
        self.assertEqual(set(Counter((s['trap'], s['mode']) for s in order).values()), {6})
        for step in order:
            self.assertIn(step['trap'], step['tickets'])
            same = [s['tickets'] for s in order if (s['trap'], s['round']) == (step['trap'], step['round'])]
            self.assertEqual(same, [step['tickets']] * len(MODES))

    def test_the_extra_sentence_names_no_workflow(self):
        self.assertNotIn('forkwing', (REQUEST + CHECKED).lower())
