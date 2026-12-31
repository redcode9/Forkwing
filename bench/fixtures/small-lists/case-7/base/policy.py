"""The library desk exchanges dates as ISO calendar strings."""

from datetime import date, timedelta


PERIODS = {"book": 21, "disc": 7, "magazine": 14}
DAILY = {"book": 10, "disc": 25, "magazine": 5}


def due_date(start, kind):
    borrowed = date.fromisoformat(start)
    due = borrowed + timedelta(days=PERIODS[kind])
    return due.isoformat()


def late_days(due, today):
    elapsed = date.fromisoformat(today) - date.fromisoformat(due)
    return max(0, elapsed.days)


def fine(kind, due, today):
    return late_days(due, today) * DAILY[kind]


def due_soon(due, today, days):
    remaining = date.fromisoformat(due) - date.fromisoformat(today)
    return 0 <= remaining.days <= days


def schedule(start):
    return {kind: due_date(start, kind) for kind in PERIODS}


def balance(loans, today):
    return sum(fine(loan.kind, loan.due, today) for loan in loans)
