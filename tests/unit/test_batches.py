import json
from pathlib import Path
import unittest

from bench.batches import compatible_batch, run
from core.engine import decide


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.state = json.loads(Path('tests/fixtures/state.json').read_text())
        self.state['states'] = {}
        self.plan = self.state['plan']
        self.plan['nodes'] = [dict(id=k, role='builder', reads=[], writes=paths, needs=[],
                                   output=k, checks=['test'], resources=[], risk='low', estimated_ms=w)
                              for k, paths, w in [('a', ['x', 'y'], 9), ('b', ['x'], 6),
                                                  ('c', ['y'], 6)]]

    def actions(self):
        return [(a['action'], a['task']) for a in decide(self.state)['actions']]

    def test_opt_in_and_isolation(self):
        self.assertEqual(self.actions(), [('local', 'a')])
        self.plan['batch_search'] = True
        self.assertEqual(self.actions(), [('spawn', 'b'), ('spawn', 'c')])
        self.plan['nodes'].reverse()
        self.assertEqual(self.actions(), [('spawn', 'b'), ('spawn', 'c')])
        self.state['runtime']['copies_verified'] = False
        self.assertEqual(self.actions(), [('local', 'a')])

    def test_limits_and_dependencies(self):
        self.plan['batch_search'] = True
        self.state['budget'] = dict(tokens=dict(total=100, remaining=50, next=20))
        self.assertEqual(self.actions(), [('local', 'a')])
        self.state['budget'] = {}
        self.plan['nodes'][1]['needs'] = ['a']
        self.assertEqual(self.actions(), [('local', 'a')])
        self.state['states']['a'] = 'running'
        self.assertEqual(self.actions(), [('wait', None)])

    def test_three_slots_and_bounds(self):
        nodes = {k: dict(resources=[], reads=[], writes=[]) for k in range(33)}
        weights = dict.fromkeys(nodes, 1)
        self.assertEqual(compatible_batch(nodes, range(4), weights, 3, True), [0, 1, 2])
        with self.assertRaises(ValueError):
            compatible_batch(nodes, range(33), weights, 3, True)
        with self.assertRaises(ValueError):
            compatible_batch(nodes, range(4), weights, 4, True)

    def test_seeded_ablation(self):
        data = run()
        self.assertEqual(data['improved'], 147)
        self.assertEqual(data['summed_rank']['search'], 11303)
