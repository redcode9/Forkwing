import unittest

from bench.second_reader import RIGHT, answer, choose


class Reader(unittest.TestCase):
    def test_every_wrong_result_and_right_ones_of_the_same_tickets_are_chosen(self):
        rows = [dict(set='s', task=f't{n % 25}', mode=f'm{n}', hidden=n not in (3, 4)) for n in range(100)]
        found = choose(rows)
        self.assertEqual(len(found), 2 + RIGHT)
        self.assertEqual({r['mode'] for r in found if not r['hidden']}, {'m3', 'm4'})
        self.assertEqual(sum(r['task'] in ('t3', 't4') for r in found), 8)

    def test_the_last_answer_is_read(self):
        self.assertEqual(answer('{"findings": [1]} then {"findings": []}'), [])
        self.assertEqual(answer('Text {"findings": [{"file": "a"}]}\n'), [{'file': 'a'}])
        self.assertIsNone(answer('no answer'))
