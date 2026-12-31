"""Collection periods in calendar days."""
from datetime import timedelta


def deadline(arrived, days=7):
    if days < 0:
        raise ValueError("Invalid retention period")
    return arrived + timedelta(days=days)


def days_left(arrived, today, days=7):
    return max(0, (deadline(arrived, days) - today).days)


def expired(arrived, today, days=7):
    return today > deadline(arrived, days)


def return_codes(parcels, today):
    return sorted(
        p.tracking for p in parcels if expired(p.arrived, today)
    )


def reminders(parcels, today):
    for parcel in parcels:
        if expired(parcel.arrived, today):
            continue
        if days_left(parcel.arrived, today) <= 1:
            yield parcel.tracking


def extend_until(arrived, requested):
    latest = deadline(arrived, 14)
    return min(latest, max(deadline(arrived), requested))
