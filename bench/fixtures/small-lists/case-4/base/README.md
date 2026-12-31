# Common rooms

Reception maintains one `bookings.Day(rooms)` per date with `rooms.Room(name, seats, floor, screen=False)` records.
Call `add(bookings.Meeting(room, title, start, end))` using minute offsets from midnight.
The end minute is free for another booking. `suggest(people, start, end)` returns
the smallest vacant room name, breaking ties alphabetically, or None.

`signs.status(day, name, minute)` returns `Free` or e.g. `Busy until 09:05`.
`signs.free_times(day, name, start, end)` lists all openings in order as HH:MM–HH:MM strings.
Use `reports.building_breaks(day, start, end)` for gaps when every room is free.

Run `python3.11 -m unittest discover` from this directory. Only the standard library is needed.
