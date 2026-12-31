"""Route cards for the club noticeboard."""

from pace import duration, estimate, timetable
from terrain import ascent, distance, length, summit


def metres(value):
    return f"{value:.0f} m"


def summary(points):
    parts = [
        metres(length(points)),
        "+" + metres(ascent(points)),
        duration(estimate(points)),
    ]
    return " / ".join(parts)


def high_point(points):
    top = summit(points)
    if top is None:
        return ""
    return f"{top.name} ({metres(top.altitude)})"


def leg(a, b):
    return f"{a.name} to {b.name}: {metres(distance(a, b))}"


def departures(points, start):
    return "\n".join(
        f"{time} {name}" for name, time in timetable(points, start)
    )


def print_card(guide, name, start):
    points = guide.route(name)
    return "\n".join([
        name,
        summary(points),
        high_point(points),
        departures(points, start),
    ])
