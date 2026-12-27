import json
import unittest

from bench import small_agents as study


def row(mode, solved, usd, seconds=100, clean=20):
    return dict(mode=mode, solved=solved, clean=clean, tickets=[0] * 20, usd=usd, seconds=seconds)


class SmallAgents(unittest.TestCase):
    def test_every_way_gets_both_groups_and_no_ticket_twice(self):
        self.assertEqual({(s['group'], s['mode']) for s in study.PLAN['order']}, {(g, m) for g in (1, 2) for m in study.MODES})
        tickets = [t for g in study.PLAN['groups'] for t in g]
        self.assertEqual(len(tickets), len(set(tickets)))
        self.assertEqual(set(tickets), {t['id'] for t in study.PLAN['tasks']})

    def test_a_low_price_does_not_excuse_worse_results(self):
        others = [row('strong', 20, 10), row('same', 20, 14), row('weak', 17, 1)]
        good = study.verdicts([*others, row('small', 19, 7)])
        self.assertEqual(good, dict(cheaper_than_alone=True, better_than_1_8_10=True, small_model_is_enough=False))
        for bad in (row('small', 18, 7), row('small', 20, 7, clean=18), row('small', 20, 8)):
            self.assertFalse(study.verdicts([*others, bad])['cheaper_than_alone'])
        self.assertFalse(study.verdicts([*others, row('small', 20, 7, 111)])['better_than_1_8_10'])
        self.assertTrue(study.verdicts([*others[:2], row('weak', 19, 1), row('small', 20, 7)])['small_model_is_enough'])

    def test_the_price_is_split_by_model(self):
        text = json.dumps(dict(type='result', modelUsage={'b': {'costUSD': 1.23456}, 'a': {'costUSD': 2}}))
        self.assertEqual(study.by_model(text), {'a': 2, 'b': 1.2346})


if __name__ == '__main__':
    unittest.main()
