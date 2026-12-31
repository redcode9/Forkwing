"""Itemized quotes for the reservations desk."""
import extras
import stays


def standard(booking, rate, items, rates):
    return {
        "lodging": stays.lodging(*booking.period, rate),
        "equipment": extras.subtotal(items, rates),
    }


def total(quote):
    return sum(quote.values())


def balance(quote, paid):
    return max(0, total(quote) - paid)


def confirmation(booking, quote):
    length = stays.night_count(*booking.period)
    return [
        f"Guest: {booking.guest}",
        f"Cabin: {booking.cabin}",
        f"Nights: {length}",
        f"Total cents: {total(quote)}",
    ]


def nightly_average(booking, quote):
    return total(quote) / stays.night_count(*booking.period)
