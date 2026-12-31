"""Calculate prep times for a single baker."""
from datetime import timedelta


def total_minutes(stages):
    total = 0
    for name, minutes in stages:
        if minutes < 0:
            raise ValueError(f"Negative time for {name}")
        total += minutes
    return total


def start_at(serve, stages):
    return serve - timedelta(minutes=total_minutes(stages))


def timeline(serve, stages):
    current = start_at(serve, stages)
    for name, minutes in stages:
        yield current, name
        current += timedelta(minutes=minutes)


def oven_time(serve, stages):
    for when, name in timeline(serve, stages):
        if name == "bake":
            return when
    return None


def reminders(serve, stages):
    return [f"{when:%H:%M} {name}" for when, name in timeline(serve, stages)]


def ready_at(start, stages):
    return start + timedelta(minutes=total_minutes(stages))
