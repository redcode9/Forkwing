"""Small text formats used by the counter printer."""

from rates import breakdown, fare, hold, money


def estimate(kind, minutes):
    price = fare(kind, minutes)
    return f"{kind} / {minutes} min / {money(price)}"


def deposit_note(kind):
    return f"Refundable hold {money(hold(kind))}"


def receipt(ride):
    fees = breakdown(ride.kind, ride.minutes)
    lines = [
        f"Bike {ride.tag}",
        f"Rider {ride.rider}",
        f"Minutes {ride.minutes}",
        f"Unlock {money(fees['unlock'])}",
        f"Time {money(fees['riding'])}",
        f"Total {money(fees['total'])}",
    ]
    return "\n".join(lines)


def till_line(ride):
    return f"{ride.tag} {money(ride.charge)}"


def price_board(kinds, minutes):
    return "\n".join(estimate(kind, minutes) for kind in sorted(kinds))


def print_batch(rides):
    return "\n---\n".join(receipt(ride) for ride in rides)


def group_estimate(kind, minutes, count):
    if count < 1:
        raise ValueError("empty group")
    total = count * fare(kind, minutes)
    return f"{count} x {kind} / {minutes} min / {money(total)}"
