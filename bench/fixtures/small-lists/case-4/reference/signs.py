"""Text shown at reception and outside individual meeting rooms."""

from hours import clock, span
from rooms import label, suitable


def line(event):
    return f"{span(event.start, event.end)} {event.title}"


def door(day, name):
    lines = [label(day.rooms[name])]
    lines.extend(line(event) for event in day.agenda(name))
    return "\n".join(lines)


def status(day, name, minute):
    event = day.current(name, minute)
    if event is None:
        return "Free"
    return f"Busy until {clock(event.end)}"


def options(rooms, people):
    return [label(room) for room in suitable(rooms, people)]


def lobby(day, minute):
    lines = []
    for name in sorted(day.rooms):
        lines.append(f"{name}: {status(day, name, minute)}")
    return "\n".join(lines)


def free_times(day, name, start, end):
    return [
        span(left, right) for left, right in day.openings(name, start, end)
    ]
