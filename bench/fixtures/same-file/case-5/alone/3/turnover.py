"""Daily cleaning schedules."""


def departures(bookings, day):
    return sorted(b.cabin for b in bookings if b.departure == day)


def arrivals(bookings, day):
    return sorted(b.cabin for b in bookings if b.arrival == day)


def priority(bookings, day):
    leaving = set(departures(bookings, day))
    incoming = set(arrivals(bookings, day))
    return sorted(leaving & incoming)


def cleaning_order(bookings, day):
    first = priority(bookings, day)
    others = sorted(set(departures(bookings, day)) - set(first))
    return first + others


def staff_minutes(bookings, day, per_cabin=45):
    return len(departures(bookings, day)) * per_cabin


def departure_board(bookings, day):
    for cabin in cleaning_order(bookings, day):
        yield cabin, cabin in priority(bookings, day)


def crew_size(bookings, day, minutes_per_worker):
    if minutes_per_worker <= 0:
        raise ValueError("Shift must have positive length")
    minutes = staff_minutes(bookings, day)
    return (minutes + minutes_per_worker - 1) // minutes_per_worker
