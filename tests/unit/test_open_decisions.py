import argparse
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from bench import open_decisions as study


class OpenDecisions(unittest.TestCase):
    def test_every_way_gets_the_same_tickets_and_no_round_repeats_one(self):
        order = study.PLAN['order']
        for mode in study.MODES:
            self.assertEqual(sorted(s['group'] for s in order if s['mode'] == mode), [1, 2, 3])
        for number in range(1, 5):
            used = [t for s in order if s['round'] == number for t in s['tickets']]
            self.assertEqual(len(used), len(set(used)))
        tickets = [d['ticket'] for d in study.PLAN['decisions']]
        self.assertEqual({t: tickets.count(t) for t in tickets}, {t['id']: 2 for t in study.PLAN['incomplete']})

    def test_reading_is_blind_and_counts_every_decision(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            log = []
            for step in study.PLAN['order']:
                run = study.name_of(step)
                (folder / f'{run}.out').write_text(json.dumps(dict(type='result', result='Forkwing is done.')))
                (folder / f'{run}.diff').write_text('')
                log.append(dict(run=run, group=step['group'], mode=step['mode'], complete_solved=True, seconds=1, usd=1, exit=0, leak=False))
            (folder / 'runs.jsonl').write_text('\n'.join(map(json.dumps, log)))
            args = argparse.Namespace(folder=folder, output=folder / 'rows.jsonl')
            study.blind(args)
            files = sorted((folder / 'blind').iterdir())
            self.assertEqual(len(files), 36)
            self.assertFalse([f for f in files if 'orkwing' in f.read_text()])
            keys = json.loads((folder / 'keys.json').read_text())
            labels = [dict(case=k['case'], needless=0, labels={
                d['id']: 'asked' if k['run'].endswith('named') else 'silent'
                for d in study.PLAN['decisions'] if d['ticket'] == k['ticket']}) for k in keys]
            (folder / 'labels.json').write_text(json.dumps(labels))
            with contextlib.redirect_stdout(io.StringIO()) as out:
                study.count(args)
            self.assertIn('New text: asked 12, told 0, silent 0 of 12', out.getvalue())
            self.assertIn('Agent alone: asked 0, told 0, silent 12 of 12', out.getvalue())
            labels[0]['labels'] = {'x': 'asked'}
            (folder / 'labels.json').write_text(json.dumps(labels))
            with self.assertRaises(SystemExit):
                study.count(args)


if __name__ == '__main__':
    unittest.main()
