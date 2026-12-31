"""Reports for the closing shift."""

from collections import Counter

from fleet import repairs, stock
from rates import fare, money
from slips import till_line


def usage(rides):
    counts = Counter(ride.kind for ride in rides)
    return dict(sorted(counts.items()))


def earnings(rides):
    result = Counter()
    for ride in rides:
        result[ride.kind] += fare(ride.kind, ride.minutes)
    return dict(sorted(result.items()))


def longest(rides):
    return max(rides, key=lambda ride: ride.minutes, default=None)


def manifest(desk):
    parked = desk.parked.values()
    return {
        "racks": stock(parked),
        "workshop": repairs(parked),
        "missing": desk.outstanding(),
    }


def till(desk):
    lines = [till_line(ride) for ride in desk.history]
    lines.append(f"Day total {money(desk.income())}")
    return "\n".join(lines)


def riders(rides):
    totals = Counter()
    for ride in rides:
        totals[ride.rider] += ride.minutes
    return dict(totals)
