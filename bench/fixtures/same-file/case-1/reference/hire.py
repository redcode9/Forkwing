"""Time rules for short-term bike rentals."""
from math import ceil

def elapsed(start, end):
    """Count started seconds of a hire."""
    seconds = (end - start).total_seconds()
    if seconds < 0:
        raise ValueError("Hire ends before checkout")
    return ceil(seconds)


def started_minutes(start, end):
    """Convert each hire to the units shown on a receipt."""
    return ceil(elapsed(start, end) / 60)


def paid_minutes(start, end, allowance=0):
    """Apply a member's free minutes before calculating charges."""
    if allowance < 0:
        raise ValueError("Negative allowance")
    return max(0, started_minutes(start, end) - allowance)


def time_charge(start, end, rate, allowance=0):
    if rate < 0:
        raise ValueError("Negative rate")
    return paid_minutes(start, end, allowance) * rate


def is_overdue(start, now, limit):
    """Riders may use the entire last minute of their booking."""
    return started_minutes(start, now) > limit


def total_minutes(hires):
    """Round each rental separately for the shift report."""
    return sum(started_minutes(start, end) for start, end in hires)


def quarter_hours(start, end):
    """Number of started quarter hours on the casual tariff."""
    return ceil(elapsed(start, end) / 900)
