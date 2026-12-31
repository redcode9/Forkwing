import unittest
from intake import Roll, open_job
import bench
from bench import finish


class Ticket2(unittest.TestCase):
    def test_next_envelope(self):
        a = Roll("3", "mono")
        b = Roll("2", "mono")
        job = open_job("Jo", [Roll("1", "slide"), a, b])
        self.assertIs(bench.next_roll(job, "mono"), a)
        self.assertIs(bench.next_roll(job, "mono"), a)
        finish(job, "3")
        self.assertIs(bench.next_roll(job, "mono"), b)
        self.assertIsNone(bench.next_roll(job, "colour"))
