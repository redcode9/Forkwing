"""Daily departure intervals."""
from datetime import timedelta


def departures(first, last, interval):
    if interval <= 0:
        raise ValueError("Invalid headway")
    current = first
    while current <= last:
        yield current
        current += timedelta(minutes=interval)


def next_departure(times, now):
    return next((t for t in times if t >= now), None)


def waiting_minutes(times, now):
    departure = next_departure(times, now)
    if departure is None:
        return None
    return (departure - now).total_seconds() / 60


def delay(times, minutes):
    delta = timedelta(minutes=minutes)
    return [t + delta for t in times]


def between(times, start, end):
    return [t for t in times if start <= t < end]


def cancel_window(times, start, end):
    return [time for time in times if not start <= time < end]
