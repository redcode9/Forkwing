# Studio hours

A freelance illustrator records work as local times on a single day.
Each `entries.Entry(day, client, start, end, billable=True)` uses an ISO
date and 24-hour HH:MM times. Intervals exclude their end. Overnight work
is entered separately. No timezone or calendar service is involved.

Use `entries.record(log, entry)` with a list to prevent overlaps.
The paper day sheet covers all work. Invoices include only billable work
and use exact minutes, rounded to the nearest cent once per client
(half cents round up). Rates are integer cents per hour. CSV import
and export use a heading and yes/no for the billable column.

## Running the tests

From this directory run `python3.11 -m unittest discover`. Only the Python 3.11 standard library is needed.
