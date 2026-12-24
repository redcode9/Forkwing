import unittest

from bench.backlog_tasks import junit


class BacklogTasks(unittest.TestCase):
    def test_names_match_the_test_report(self):
        self.assertEqual(junit('a/b/test_c.py::test_d'), 'a.b.test_c::test_d')
        self.assertEqual(junit('a/test_c.py::Case::test_d[x::y/z.py]'), 'a.test_c.Case::test_d[x::y/z.py]')
