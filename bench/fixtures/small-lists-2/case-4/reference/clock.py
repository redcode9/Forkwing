"""Convert between wall clock text and minutes from midnight."""

import re


def minutes(value):
    if not re.fullmatch(r"[0-9]{2}:[0-9]{2}", value):
        raise ValueError("Expected HH:MM")
    hours, minute = map(int, value.split(":"))
    if hours > 23 or minute > 59:
        raise ValueError("Time out of range")
    return hours * 60 + minute


def display(value):
    if not 0 <= value < 24 * 60:
        raise ValueError("Outside day")
    hour, minute = divmod(value, 60)
    return f"{hour:02d}:{minute:02d}"


def span(start, end, step=1):
    length = minutes(end) - minutes(start)
    if length <= 0:
        raise ValueError("End must follow start")
    if step < 1:
        raise ValueError("Invalid increment")
    return ((length + step - 1) // step) * step


def duration(value):
    """Format elapsed minutes, including totals over 24 hours."""
    if value < 0:
        raise ValueError("Negative duration")
    hours, minute = divmod(value, 60)
    return f"{hours}h {minute:02d}m"


def shift(value, delta):
    return display(minutes(value) + delta)
