# Dockside cycle hire

The rental desk uses this library to close bike hires, reconcile deposits
and check docking capacity. Times are datetimes on the same clock. Prices
are integer cents. A started minute appears as a full minute on receipts.

For a returned bike, call `receipts.close_hire(start, end, rate, deposit)`.
The result separates the total charge from the balance still due.

Run the test suite from this directory with `python3.11 -m unittest`.
