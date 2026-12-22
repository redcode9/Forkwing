import unittest
from datetime import datetime, timezone

from statements.bank import Bank
from statements.build import build
from statements.text import render


class StatementTests(unittest.TestCase):
    def test_simple_month(self):
        bank = Bank()
        bank.zones[1] = 'UTC'
        bank.book(1, datetime(2026, 1, 5, 12, tzinfo=timezone.utc), 10000, 'transfer')
        bank.book(1, datetime(2026, 2, 5, 12, tzinfo=timezone.utc), 2550)
        found = build(bank, 1, 2026, 2)
        self.assertEqual((found['opening'], found['closing']), (10000, 12550))
        self.assertEqual(render(found), 'Opening 100.00\n05.02. card 25.50\nClosing 125.50')


if __name__ == '__main__':
    unittest.main()
