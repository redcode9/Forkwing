# Contact Sheet

A small film lab uses this code at intake, at the scanner and at pickup.
Each roll gets a unique envelope number. A job usually contains several rolls
for the same customer. All amounts are integer cents.

Start with `intake.open_job(customer, rolls)` and pass the returned job to
`receipts.receipt` or `bench.work_order`. Use `bench.finish` as rolls come
off the scanner. Finishing a roll twice is harmless. Jobs live in memory.

A scan includes the full roll, even when the customer wants only a few
prints. Each print costs 30 cents. The standard receipt and the till total
charge for every print. The scanner list keeps envelope order within each
film process.

## Running the tests

From this directory run `python3.11 -m unittest discover`. Only the Python 3.11 standard library is needed.
