import unittest

import logbook


class LogbookTests(unittest.TestCase):
    def test_empty_log(self):
        self.assertEqual(logbook.total([], "Ana"), 0)
