import unittest

from ledger.book import balance, run
from ledger.store import Store

ROWS = [dict(id='a', source='ann', target='bob', cents=500)]


class BookTests(unittest.TestCase):
    def test_rows_are_booked_once(self):
        store = Store()
        run(store, ROWS)
        run(store, ROWS)
        self.assertEqual((balance(store, 'ann'), balance(store, 'bob')), (-500, 500))


if __name__ == '__main__':
    unittest.main()
