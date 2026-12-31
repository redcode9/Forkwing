# Towpath bike hire

Use `desk.Desk` for one day's rentals. Load it with `fleet.Bike(tag, kind, station, serviced=True)` records.
Call `checkout(tag, rider, start)` for the deposit, then `checkin(tag, station, end)` for a completed Ride.
Times are integer minutes since midnight. Returns can go to any station.

The counter charges an unlock fee and rounds riding time up to half hours.
A city bike costs 100 cents to unlock plus 150 per block. Deposits are separate.
`slips.estimate(kind, minutes)` prints e.g. `city / 31 min / $4.00`.
`rack(station)` lists serviced, parked tags alphabetically. `closing.earnings(rides)` sums fares in cents by kind.
`slips.receipt(ride)` ends with a line like `Total $4.00`. `closing.till(desk)` prints one line per return followed by the day's total.

Run `python3.11 -m unittest discover` from this directory. Only the standard library is needed.
