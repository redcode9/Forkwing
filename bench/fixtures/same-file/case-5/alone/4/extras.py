"""Optional equipment rented for an entire stay."""
from collections import Counter


def subtotal(items, rates):
    return sum(rates[item] for item in items)


def quantities(items):
    return dict(Counter(items))


def shortages(items, available):
    counts = quantities(items)
    missing = {}
    for item, count in counts.items():
        remaining = available.get(item, 0)
        if count > remaining:
            missing[item] = count - remaining
    return missing


def pack_list(items):
    for item, count in sorted(quantities(items).items()):
        yield f"{count} x {item}"


def take(items, available):
    if shortages(items, available):
        raise ValueError("Equipment out of stock")
    for item in items:
        available[item] -= 1


def return_items(items, available):
    for item in items:
        available[item] = available.get(item, 0) + 1
    return len(items)
