import unittest
import bench
import charges
import closing
import receipts
from intake import Roll, open_job


class WorkflowTests(unittest.TestCase):
    def test_handover(self):
        job = open_job(" Mae ", [Roll("4", "mono", 3), Roll("6", "slide")])
        self.assertEqual(bench.status(job), "waiting")
        self.assertFalse(bench.finish(job, "4"))
        self.assertEqual(bench.print_queue(job), [("4", 3)])
        self.assertTrue(bench.finish(job, "6"))
        self.assertEqual(closing.pickup_names([job]), ["Mae"])
        bench.reopen(job, "4")
        self.assertEqual(bench.work_order(job), {"mono": ["4"]})

    def test_duplicate_envelope(self):
        roll = Roll("9", "colour")
        with self.assertRaises(ValueError):
            open_job("Alan", [roll, roll])

    def test_bill(self):
        job = open_job("Wes", [Roll("5", "colour", 2)])
        self.assertEqual(charges.amount_due(job), 1110)
        self.assertEqual(closing.summary([job])["prints"], 60)
        self.assertIn("Total $11.10", receipts.receipt(job))

    def test_unknown_number(self):
        job = open_job("Vi", [Roll("A", "mono")])
        with self.assertRaises(KeyError):
            bench.finish(job, "B")
        self.assertEqual(bench.status(job), "waiting")

    def test_free_batch(self):
        self.assertEqual(charges.print_cost(5, free=5), 0)

    def test_empty_bench(self):
        job = open_job("Jules", [Roll("7", "slide")])
        bench.finish(job, "7")
        self.assertIsNone(bench.next_roll(job, "slide"))

    def test_paper(self):
        job = open_job("Tess", [Roll("7", "mono", 9)])
        self.assertEqual(bench.sheet_count([job], 8), 2)
