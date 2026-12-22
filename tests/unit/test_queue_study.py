import unittest
from bench.queue_study import make_jobs, simulate, study


class QueueStudyTest(unittest.TestCase):
    def test_seed_and_common_work(self):
        jobs = make_jobs(19, 12)
        self.assertEqual(jobs, make_jobs(19, 12))
        for policy in ('serial', 'greedy', 'search'):
            result = simulate(jobs, policy)
            self.assertEqual(result['completed'], 12)
            self.assertGreaterEqual(result['makespan'], max(j['duration'] for j in jobs))
            self.assertEqual(result['integration_failures'], sum(j['fails'] for j in jobs))
            self.assertEqual(result['wasted_work'], sum(j['duration'] for j in jobs if j['fails']))

    def test_study_is_reproducible(self):
        self.assertEqual(study(seed=5, runs=3, count=8), study(seed=5, runs=3, count=8))

    def test_shared_bottleneck_serializes_parallel_policies(self):
        jobs = [dict(id=i, duration=5, estimate=5, fails=False,
                     resources=['shared'], reads=[], writes=[]) for i in range(3)]
        for policy in ('serial', 'greedy', 'search'):
            result = simulate(jobs, policy, starvation_after=4)
            self.assertEqual(result['makespan'], 15)
            self.assertEqual(result['p95_wait'], 10)
            self.assertEqual(result['starved'], 2)
