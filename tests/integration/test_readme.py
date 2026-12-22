"""Keep the claims in the illustrated walkthrough tied to the software."""
import unittest

from bench.demo.readme import access, decisions, retry


class Walkthrough(unittest.TestCase):
    def test_file_ownership(self):
        self.assertEqual(decisions(), dict(separate=[["spawn", "api"], ["spawn", "ui"]],
                                           shared=[["local", "api"]], running=[["wait", None]],
                                           verified=[["local", "ui"]]))

    def test_direct_request(self):
        runs = access()
        before, after = runs["authorization bypass"], runs["csv"]
        self.assertFalse(before["visible"] or after["visible"])
        self.assertEqual(before["regular"], after["admin"])
        self.assertEqual(before["admin"], after["admin"])
        self.assertEqual(after["regular"], ("403 Forbidden", "Denied"))
        self.assertFalse(before["passed"])
        self.assertTrue(after["passed"])

    def test_retry(self):
        runs = retry()
        self.assertEqual(runs["complete"]["usage"]["total"], 21)
        self.assertEqual(runs["complete"]["timeline"][2]["kind"], "timeout")
        self.assertEqual(runs["gap"]["missing"], 1)
        self.assertIsNone(runs["gap"]["usage"])
