"""Time log operations shared by the editor and import screen."""

from dataclasses import dataclass, replace
from datetime import date

from clock import span


@dataclass(frozen=True)
class Entry:
    day: str
    client: str
    start: str
    end: str
    billable: bool = True

    def __post_init__(self):
        if date.fromisoformat(self.day).isoformat() != self.day:
            raise ValueError("Expected ISO date")
        if not self.client.strip():
            raise ValueError("Client required")
        span(self.start, self.end)


def overlaps(left, right):
    if left.day != right.day:
        return False
    return left.start < right.end and right.start < left.end


def record(log, entry):
    if any(overlaps(existing, entry) for existing in log):
        raise ValueError("Time already logged")
    log.append(entry)


def ordered(log):
    return sorted(log, key=lambda item: (item.day, item.start))


def on_day(log, day):
    return ordered(item for item in log if item.day == day)


def clients(log):
    return sorted({item.client for item in log})


def total(log):
    return sum(span(item.start, item.end) for item in log)


def split(item, at):
    if not item.start < at < item.end:
        raise ValueError("Outside work block")
    return replace(item, end=at), replace(item, start=at)
