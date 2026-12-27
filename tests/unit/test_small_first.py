import unittest

from bench import small_first as study


def row(mode, solved, usd, clean=20):
    return dict(mode=mode, solved=solved, clean=clean, tickets=[0] * 20, usd=usd, seconds=100)


class SmallFirst(unittest.TestCase):
    def test_every_way_runs_twice_with_the_same_ten_tickets(self):
        self.assertEqual(sorted((s['group'], s['mode']) for s in study.PLAN['order']), sorted((g, m) for g in (1, 2) for m in study.MODES))
        self.assertEqual(study.PLAN['groups'][0], study.PLAN['groups'][1])
        self.assertEqual(set(study.PLAN['groups'][0]), {t['id'] for t in study.PLAN['tasks']})
        self.assertFalse(set(study.PLAN['groups'][0]) & {t for g in study.small_agents.PLAN['groups'] for t in g})

    def test_the_rival_gets_the_same_request(self):
        self.assertEqual(study.MODES['told'][3], study.MODES['first'][3])
        self.assertIn('{count}', study.CHEAP)

    def test_the_new_text_must_beat_the_agent_and_the_sentence(self):
        def judge(first, told):
            return study.verdicts([row('strong', 20, 10), told, first, row('weak', 17, 1), row('both', 19, 1)])
        self.assertEqual(judge(row('first', 19, 5), row('told', 20, 8)), dict(half_the_price=True, better_than_asking=True,
                                                                              small_model_is_enough=False, all_small_is_enough=True))
        self.assertFalse(judge(row('first', 19, 5.1), row('told', 20, 8))['half_the_price'])
        self.assertFalse(judge(row('first', 20, 3, clean=18), row('told', 20, 8))['half_the_price'])
        self.assertFalse(judge(row('first', 20, 5), row('told', 20, 6))['better_than_asking'])
        self.assertTrue(judge(row('first', 20, 5), row('told', 18, 2))['better_than_asking'])


if __name__ == '__main__':
    unittest.main()
