import unittest
from datetime import date

import history


class HistoryTests(unittest.TestCase):
    def test_empty_notebook(self):
        self.assertEqual(history.by_day([]), {})
