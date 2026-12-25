import tarfile
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from bench import trap_tickets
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

    def test_only_new_copies_of_the_project_are_deleted(self):
        with tempfile.TemporaryDirectory() as name, patch.object(trap_tickets, 'SHARED', [Path(name)]):
            (Path(name) / 'old').write_text('ansible')
            before = trap_tickets.shared()
            (Path(name) / 'other').write_text('something else')
            (Path(name) / 'copy/lib/ansible').mkdir(parents=True)
            (Path(name) / 'copy/lib/ansible/a.py').write_text('')
            with tarfile.open(Path(name) / 'base.tar.gz', 'w:gz') as archive:
                archive.add(Path(name) / 'copy', 'lib/ansible')
            (Path(name) / '-Users-me-work').write_text('ansible')
            trap_tickets.sweep(before)
            self.assertEqual({p.name for p in Path(name).iterdir()}, {'old', 'other', '-Users-me-work'})

    def test_the_extra_sentence_names_no_workflow(self):
        self.assertNotIn('forkwing', (REQUEST + CHECKED).lower())
