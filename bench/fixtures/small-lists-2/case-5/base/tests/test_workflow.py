import unittest
import archive
import bulletin
import climate
import observations
import units
from observations import Reading

DAY = "2024-02-29"


class WorkflowTests(unittest.TestCase):
    def test_board(self):
        a = Reading(DAY, -1.5, 0, 60)
        self.assertEqual(bulletin.warnings(a), ["frost", "high wind"])
        self.assertIn("-1.5°C", bulletin.board([a])[0])
        self.assertEqual(climate.frosts([a]), [DAY])

    def test_conversions(self):
        self.assertAlmostEqual(units.inches(25.4), 1)
        self.assertAlmostEqual(units.mph(1.609344), 1)
        self.assertAlmostEqual(units.fahrenheit(0), 32)

    def test_save(self):
        item = Reading(DAY, 4.7, 0.3, 10.1)
        text = archive.dump([item])
        saved = archive.load(text)[0]
        self.assertEqual(saved.day, DAY)
        self.assertAlmostEqual(saved.rain, item.rain)
        with self.assertRaises(ValueError):
            archive.merge(text, text)

    def test_summary(self):
        log = [Reading(DAY, 5, 1, 0), Reading("2024-02-27", 6, 0, 10)]
        self.assertAlmostEqual(climate.mean_temperature(log), 5.5)
        self.assertEqual(climate.wet_days(log), 1)
        self.assertIs(observations.latest(log), log[0])

    def test_invalid_rain(self):
        with self.assertRaises(ValueError):
            Reading(DAY, 0, -1, 0)
