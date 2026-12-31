"""Due dates and fines."""
from datetime import timedelta


def due_date(start, days=14):
    if days <= 0:
        raise ValueError("Invalid loan period")
    return start + timedelta(days=days)


def days_late(due, today):
    return max(0, (today - due).days)


def fine(due, today, daily_cents=10, cap=500):
    if min(daily_cents, cap) < 0:
        raise ValueError("Invalid fine policy")
    return min(cap, days_late(due, today) * daily_cents)


def overdue(loans, today):
    return sorted(
        barcode for barcode, due in loans.items()
        if days_late(due, today)
    )


def due_soon(loans, today, window=3):
    last = today + timedelta(days=window)
    return sorted(code for code, due in loans.items() if today <= due <= last)


def renew(due, today, days):
    if due < today:
        return None
    return due_date(due, days)
