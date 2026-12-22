# Monthly statements

`build(bank, account_id, year, month)` returns the statement of one account.

- A month starts and ends at midnight in the time zone of the account. The bank stores UTC times.
- `entries` lists every booking of the month, oldest first. Refunds and fees are bookings too.
- `opening` is the balance at the start of the month, `closing` at its end. `closing` is `opening` plus all entries.
- Amounts are cents. The text version shows euros, with a minus sign in front of negative amounts.
- The bank returns pages of at most 50 bookings.
