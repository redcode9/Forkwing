"""One daily observation per station."""

from dataclasses import dataclass
from datetime import date
from math import isfinite


@dataclass(frozen=True)
class Reading:
    day: str
    celsius: float
    rain: float
    wind: float

    def __post_init__(self):
        if date.fromisoformat(self.day).isoformat() != self.day:
            raise ValueError("Invalid date")
        for value in (self.celsius, self.rain, self.wind):
            if not isfinite(value):
                raise ValueError("Non-finite measurement")
        if self.rain < 0 or self.wind < 0:
            raise ValueError("Negative rainfall or wind speed")


def record(log, reading):
    if any(item.day == reading.day for item in log):
        raise ValueError("Duplicate day")
    log.append(reading)


def chronological(log):
    return sorted(log, key=lambda reading: reading.day)


def latest(log):
    return max(log, key=lambda item: item.day, default=None)


def monthly(log, month):
    """Select a YYYY-MM month for the paper logbook."""
    return chronological(
        item for item in log
        if item.day[:7] == month
    )


def between(log, first, last):
    return chronological(item for item in log if first <= item.day <= last)
