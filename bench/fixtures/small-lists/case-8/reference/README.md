# Ramblers' field book

Use `terrain.Point(name, x, y, altitude)` with whole metres on a local grid.
A route is a list of points in walking order. Distances are horizontal.
Climb is the sum of all uphill steps. Plan on 75 horizontal metres per minute
plus one minute per ten metres of climb, rounding up once at the end.

Create a `routes.Guide()` and store each path with `add(name, points)`. The noticeboard uses
`cards.summary(points)` for distance, ascent and time, e.g. `150 m / +20 m / 4m`.
`pace.timetable(points, start)` returns (name, HH:MM) pairs measured from the start at each stop.
`journal.totals(guide, walks)` sums metres, climb and actual minutes across
`journal.Walk(day, route, minutes)` records with ISO dates.
The CSV notebook header is name,x,y,altitude. Use exchange.dump and exchange.read for a round trip.

Run `python3.11 -m unittest discover` from this directory. Only the standard library is needed.
