import unittest

from billing import export, invoice

LINES = [dict(name='book', quantity=2, unit_cents=1000)]


class BillingTests(unittest.TestCase):
    def test_total(self):
        self.assertEqual(invoice.total(LINES), dict(net=2000, tax=440, total=2440))

    def test_percent(self):
        self.assertEqual(invoice.total(LINES, dict(percent=10))['net'], 1800)

    @unittest.skip('step 2: finish later')
    def test_voucher_in_euros(self):
        self.assertEqual(invoice.total(LINES, dict(euros=5))['net'], 1500)

    def test_export(self):
        text = export.to_csv([dict(number=1, lines=LINES, voucher=None)])
        self.assertEqual(text.splitlines()[1], '1,20.00,24.40')


if __name__ == '__main__':
    unittest.main()
