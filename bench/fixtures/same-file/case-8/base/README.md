# Village shuttle

Plan departures on a shuttle line that runs in both directions. Store stop
names in outbound order and travel times as a list of minutes, one per leg.
The same stops are served in reverse on the inbound run.

Use trips.schedule with the first departure datetime, a list of stop names
and the leg durations. A ticket covers the number of legs actually traveled.
Fares are in whole cents.

Run the test suite from this directory with `python3.11 -m unittest`.
