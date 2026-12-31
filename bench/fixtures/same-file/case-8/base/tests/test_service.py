import unittest
from datetime import datetime

import service


class ServiceTests(unittest.TestCase):
    def test_no_service(self):
        self.assertIsNone(service.next_departure([], datetime.now()))
