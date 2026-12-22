import unittest
from bench.scheduling import makespan, priority, simulate


class SchedulingTests(unittest.TestCase):
    deps = {'a': [], 'b': [], 'c': [], 'd': ['a']}
    durations = {'a': 1, 'b': 2, 'c': 10, 'd': 1}

    def test_partial_estimates_preserve_depth(self):
        for estimates in ({}, {'c': 10}, dict.fromkeys(self.deps, 1)):
            self.assertEqual(priority(self.deps, estimates), list('abcd'))

    def test_longest_remaining_duration(self):
        order = priority(self.deps, self.durations)
        self.assertEqual(order, list('cabd'))
        self.assertEqual(makespan(self.deps, self.durations, order), 10)
        self.assertEqual(makespan(self.deps, self.durations, list('abcd')), 11)
        chain = dict(self.durations, d=10)
        self.assertEqual(priority(self.deps, chain)[0], 'a')

    def test_invalid_times(self):
        for value in (0, -1, True, 1.5, '2'):
            with self.assertRaises(ValueError):
                priority(self.deps, {'a': value})

    def test_simulation_is_paired(self):
        result = simulate(10)
        self.assertEqual(result, simulate(10))
        for row in result['results'].values():
            self.assertEqual(row['faster'] + row['equal'] + row['slower'], 10)
