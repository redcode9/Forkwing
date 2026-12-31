"""Price comparisons for a single shopping notebook."""
from dataclasses import dataclass
from datetime import date
from statistics import median


@dataclass(frozen=True)
class Quote:
    item: str
    shop: str
    cents: int
    day: date

    def __post_init__(self):
        if self.cents < 0:
            raise ValueError("Negative shelf price")


def offers(records, item):
    """List matching quotes, newest first, then price and shop."""
    matches = [q for q in records if q.item == item]
    return sorted(matches, key=lambda q: (-q.day.toordinal(), q.cents, q.shop))


def shops(records, item):
    return sorted({q.shop for q in offers(records, item)})


def typical_price(records, item):
    values = [q.cents for q in offers(records, item)]
    return median(values) if values else None


def price_range(records, item):
    values = [q.cents for q in offers(records, item)]
    if not values:
        return None
    return min(values), max(values)


def discount(records, quote):
    usual = typical_price(records, quote.item)
    if usual is None:
        return None
    return max(0, usual - quote.cents)


def at_shop(records, shop):
    return [q for q in records if q.shop == shop]


def basket_cost(records, items):
    """Price the shopping list across all shops."""
    total = 0
    for item in items:
        choices = offers(records, item)
        if not choices:
            return None
        total += min(q.cents for q in choices)
    return total
