from datetime import datetime, timedelta, timezone


def month(year, month):
    """Return the start and end of a month."""
    start = datetime(year, month, 1, tzinfo=timezone.utc)
    return start, (start + timedelta(days=32)).replace(day=1)
