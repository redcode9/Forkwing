def opening(start, bookings):
    """Return the balance before `start`."""
    return sum(b["cents"] for b in bookings if b["when"] < start)
