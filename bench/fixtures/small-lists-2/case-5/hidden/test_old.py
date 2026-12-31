import unittest
from observations import Reading
from bulletin import board, email, monthly_note
from climate import wet_days


class ExistingWorkflow(unittest.TestCase):
    def test_metric_display(self):
        log = [Reading("2025-11-05", 3.5, 0.1, 59), Reading("2025-11-04", 5.5, 0, 60)]
        self.assertIn("3.5°C", board(log)[0])
        self.assertIn("3.5°C", email(log))
        self.assertIn("4.5°C", monthly_note(log))
        self.assertEqual(wet_days(log), 1)
