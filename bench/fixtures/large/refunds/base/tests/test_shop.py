import io
import unittest

from shop import api, cli, export, report
from shop.models import Order
from shop.store import Store

ANN = dict(name='ann', role='customer')


class ShopTests(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        self.store.add(Order(1, 'ann', 5000, '2026-03-01'))
        self.store.add(Order(2, 'bob', 1999, '2026-03-01'))

    def test_customers_see_their_own_orders(self):
        self.assertEqual(api.show_order(self.store, ANN, 1)['total_cents'], 5000)
        with self.assertRaises(PermissionError):
            api.show_order(self.store, ANN, 2)

    def test_cancelled_orders_bring_no_money(self):
        api.cancel_order(self.store, ANN, 1)
        self.assertEqual(report.daily(self.store, '2026-03-01')['net_cents'], 1999)

    def test_export_round_trip(self):
        self.assertEqual(export.read_csv(export.to_csv(self.store))[1]['customer'], 'bob')

    def test_show(self):
        out = io.StringIO()
        self.assertEqual(cli.main(['show', '1'], self.store, ANN, out), 0)
        self.assertEqual(out.getvalue(), '1: 50.00 paid\n')


if __name__ == '__main__':
    unittest.main()
