"""Zone-free fares for the village line."""

BOARDING = 100
PER_LEG = 35


def single(legs):
    if legs < 0:
        raise ValueError("Negative distance")
    if not legs:
        return 0
    return BOARDING + legs * PER_LEG


def return_fare(legs):
    return 2 * single(legs)


def group(legs, adults, children):
    if min(adults, children) < 0:
        raise ValueError("Negative passenger count")
    full = single(legs)
    return adults * full + children * (full // 2)


def change(price, tendered):
    if price > tendered:
        raise ValueError("Insufficient payment")
    return tendered - price


def total_sales(tickets):
    return sum(single(legs) for legs in tickets)


def capped_day(rides, cap):
    if cap < 0:
        raise ValueError("Negative cap")
    return min(total_sales(rides), cap)
