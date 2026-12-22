# Amounts in cents

- Inside the package every amount is an `int` in cents. No floats.
- `invoice.total(lines, voucher=None)` returns `dict(net, tax, total)` in cents. Discounts apply before tax.
- A voucher is `dict(percent=10)` or `dict(euros=5)`. People type `euros` by hand and may write `7.5` or `'7.50'`. A discount never makes the net amount negative. Round a percent discount half up to a cent.
- Tax is 22% of the net amount of the whole invoice, rounded half up once. Never add up rounded taxes per line.
- The export shows euros with two decimals and a point. The amounts come from `invoice.total`.
- Add-ons in `plugins.json` call functions of this package by name. They must keep working.
