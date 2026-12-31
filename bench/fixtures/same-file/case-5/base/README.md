# Pine Lake cabins

Manage a small campground with one booking calendar per cabin. Guests
check in after lunch and leave in the morning. Two groups can share a
changeover date. Pass calendar dates and integer cent amounts throughout.

Start with an empty list of reservations and call bookings.reserve for
each confirmed stay. Housekeeping uses the departure lists in turnover.

Run the test suite from this directory with `python3.11 -m unittest`.
