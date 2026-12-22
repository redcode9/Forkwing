# Partial refunds

- `api.refund_order(store, user, order_id, amount_cents, key, day)` refunds part of an order and returns the same data as `show_order`.
- Only the roles `support` and `admin` can refund. Others get `PermissionError`.
- An order can have several refunds. Their sum never exceeds the total. Reject an amount that is not a positive integer, is too high or belongs to a cancelled order with `ValueError`. A rejected refund changes nothing.
- Callers retry after network errors. The same `key` with the same order and amount returns the current order and refunds nothing more. The same `key` with another order or amount is a `ValueError`.
- `show_order` also returns `refunded_cents`. The status is `partly refunded` until the full total is refunded, then `refunded`. A refunded order cannot be cancelled, not even after a partial refund. That is a `ValueError`.
- The daily report subtracts a refund from `net_cents` on the day of the refund, not on the day of the order. `orders` and `gross_cents` do not change.
- Partners read the CSV by column position. Keep the existing columns in place and add `refunded_cents` at the end. `read_csv` must still accept old files, with 0 refunded.
- The command is `refund ORDER EUROS KEY DAY`, for example `refund 7 19.99 r-1 2026-03-02`. It prints the order like `show`. Amounts are exact. Reject more than two decimals.
