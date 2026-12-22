_opening = {}


def opening(bank, account_id, start, bookings):
    """Return the balance before `start`. Adding up old bookings is slow, so keep the result."""
    key = account_id, start.month
    if key not in _opening:
        _opening[key] = sum(b['cents'] for b in bookings if b['when'] < start)
    return _opening[key]
