"""Planning estimates for a club walk."""

from math import ceil

from terrain import ascent, length


def walking_minutes(metres, climb):
    if metres < 0 or climb < 0:
        raise ValueError("negative distance")
    return ceil(metres / 75 + climb / 10)


def estimate(points):
    return walking_minutes(length(points), ascent(points))


def duration(minutes):
    hours, rest = divmod(minutes, 60)
    if hours:
        return f"{hours}h {rest:02d}m"
    return f"{rest}m"


def arrival(start, minutes):
    hour, minute = map(int, start.split(":"))
    elapsed = hour * 60 + minute + minutes
    end_hour, end_minute = divmod(elapsed % 1440, 60)
    return f"{end_hour:02d}:{end_minute:02d}"


def timetable(points, start):
    times = []
    for index, point in enumerate(points):
        elapsed = estimate(points[:index + 1])
        times.append((point.name, arrival(start, elapsed)))
    return times


def fits(points, available):
    return estimate(points) <= available
