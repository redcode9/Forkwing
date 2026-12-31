"""Completed chores by resident."""
from dataclasses import dataclass
from datetime import date

from chores import Task


@dataclass(frozen=True)
class Entry:
    resident: str
    task: Task
    day: date


def on_day(entries, day):
    return [entry for entry in entries if entry.day == day]


def total(entries, resident):
    return sum(e.task.minutes for e in entries if e.resident == resident)


def latest(entries, room):
    dates = [e.day for e in entries if e.task.room == room]
    return max(dates, default=None)


def completed(entries, resident):
    return [e.task.name for e in entries if e.resident == resident]


def daily_totals(entries):
    totals = {}
    for entry in entries:
        totals[entry.day] = totals.get(entry.day, 0) + entry.task.minutes
    return totals


def active_days(entries, resident):
    return len({e.day for e in entries if e.resident == resident})
