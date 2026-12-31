import unittest
from intake import Roll, open_job
from receipts import receipt
from closing import summary
from bench import finish, work_order


class ExistingWorkflow(unittest.TestCase):
    def test_counter_and_scanner(self):
        job = open_job("Ali", [Roll("b", "mono", 6), Roll("a", "mono", 1)])
        self.assertEqual(work_order(job), {"mono": ["b", "a"]})
        finish(job, "a")
        finish(job, "a")
        self.assertEqual(summary([job])["pending"], 1)
        self.assertEqual(summary([job])["total"], 2610)
        self.assertIn("6 prints $1.80", receipt(job))
