"""Planning estimates for a club walk."""

from math import ceil

from terrain import ascent, length


def walking_minutes(metres, climb, *, speed=75):
    if speed <= 0:
        raise ValueError("invalid speed")
    if metres < 0 or climb < 0:
        raise ValueError("negative distance")
    return ceil(metres / speed + climb / 10)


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


def breaks(minutes, interval):
    if minutes < 0 or interval <= 0:
        raise ValueError("invalid schedule")
    return list(range(interval, minutes, interval))
