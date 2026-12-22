from datetime import datetime


def month(year, month, zone):
    """Return the start and end of a month in a time zone."""
    start = datetime(year, month, 1, tzinfo=zone)
    return start, datetime(year + month // 12, month % 12 + 1, 1, tzinfo=zone)
