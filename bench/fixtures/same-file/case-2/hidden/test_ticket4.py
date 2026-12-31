import unittest
import holds


class Ticket4Tests(unittest.TestCase):
    def test_request(self):
        self.assertEqual(holds.position(["Mae", "Cal"], "Mae"), 1)
        self.assertIsNone(holds.position(["Mae"], "Cal"))
