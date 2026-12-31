# Branch desk

Create `loans.Desk(copies)` with `catalog.Copy(code, title, author, kind="book")` records.
`borrow(code, member, start)` returns a Loan with code, member, kind and due.
All dates are YYYY-MM-DD. Books circulate for 21 days, discs for 7 and magazines for 14.
Calendar days count, including weekends. Fines start the day after the due date at 10, 25 and 5 cents per day respectively.
`checkin(code, today)` returns the fine in cents.

`available(query)` searches titles only, ignoring case, and excludes checked-out copies.
Use desk.holds.request(code, member) to join a first-come, first-served queue.
`notices.checkout_line(title, start, kind)` prints e.g. `Maps due 2026-01-22`.
`audit.debtors(desk, today)` returns outstanding positive fines by member.

Run `python3.11 -m unittest discover` from this directory. Only the standard library is needed.
