import json
from pathlib import Path
import unittest
from bench.calibrate import calibrate


class Calibration(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path("tests/fixtures/calibration.json").read_text())

    def test_requires_matching_evidence(self):
        self.assertIsNone(calibrate(self.data)["recommendation"])
        self.data.update(synthetic=False, observed_identity=True)
        self.assertEqual(calibrate(self.data)["recommendation"]["style"], "guided")
        self.data["matched_conditions"] = False
        self.assertIsNone(calibrate(self.data)["recommendation"])

    def test_no_holdout_reselection(self):
        self.data.update(synthetic=False, observed_identity=True)
        self.data["tasks"][1]["outcomes"]["guided"] = [False, False]
        result = calibrate(self.data)
        self.assertEqual(result["candidate"], "guided")
        self.assertIsNone(result["recommendation"])

    def test_reject_overlap(self):
        self.data["tasks"][1]["id"] = "a"
        with self.assertRaises(ValueError):
            calibrate(self.data)

    def test_reject_missing_style(self):
        del self.data["tasks"][0]["outcomes"]["minimal"]
        with self.assertRaises(ValueError):
            calibrate(self.data)

    def test_single_task_drives_gain(self):
        self.data.update(synthetic=False, observed_identity=True)
        self.assertIsNone(calibrate(self.data)["holdout_leave_one_out"])
        other = json.loads(json.dumps(self.data["tasks"][1]))
        other["id"] = "c"
        self.data["tasks"].append(other)
        self.assertEqual(calibrate(self.data)["holdout_leave_one_out"], [0.5, 0.5])
        other["outcomes"]["guided"] = [True, False]
        result = calibrate(self.data)
        self.assertEqual(result["gains"]["holdout"], 0.25)
        self.assertEqual(result["holdout_leave_one_out"], [0, 0.5])
        self.assertIsNone(result["recommendation"])
