"""Confirmed reservations."""
from dataclasses import dataclass
from datetime import date

import stays


@dataclass(frozen=True)
class Booking:
    guest: str
    cabin: str
    arrival: date
    departure: date

    @property
    def period(self):
        return self.arrival, self.departure


def for_cabin(bookings, cabin):
    return [b for b in bookings if b.cabin == cabin]


def available(bookings, cabin, period):
    return not any(
        stays.overlaps(b.period, period) for b in for_cabin(bookings, cabin)
    )


def reserve(bookings, request):
    if not stays.night_count(*request.period):
        raise ValueError("Overnight stay required")
    if not available(bookings, request.cabin, request.period):
        raise ValueError("Cabin already reserved")
    bookings.append(request)


def occupants(bookings, day):
    return {
        b.cabin: b.guest for b in bookings
        if stays.contains_night(*b.period, day)
    }
