import unittest
from datetime import datetime

import service


class ServiceTests(unittest.TestCase):
    def test_no_service(self):
        self.assertIsNone(service.next_departure([], datetime.now()))

    def test_cancel_at_start_only(self):
        first = datetime(2026, 8, 8, 7)
        last = datetime(2026, 8, 8, 8)
        self.assertEqual(service.cancel_window([first, last], first, last), [last])
