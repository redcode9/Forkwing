import unittest
from bench.power_screen import screen


class PowerScreenTest(unittest.TestCase):
    def test_reproducible_and_denominators(self):
        report = screen(seed=7, studies=5, clusters=12)
        self.assertEqual(report, screen(seed=7, studies=5, clusters=12))
        for name, result in report['scenarios'].items():
            self.assertEqual(result['studies'], 5)
            self.assertEqual(result['evaluated'] + result['missing_usage'], 5)
            for method in result['methods'].values():
                self.assertLessEqual(method['covered'], result['evaluated'])
                self.assertLessEqual(method['gate_passed'], result['evaluated'])
        self.assertEqual(report['scenarios']['missing_usage']['evaluated'], 0)

    def test_invalid_inputs(self):
        for kwargs in ({'studies': 0}, {'clusters': 1}):
            with self.assertRaises(ValueError):
                screen(**kwargs)
