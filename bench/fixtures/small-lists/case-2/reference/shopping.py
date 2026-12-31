"""Combine kitchen requests before checking the cupboard."""

from collections import Counter
from math import ceil

from recipes import normalize, portions


def combine(requests):
    total = Counter()
    for request in requests:
        for name, weight in request.items():
            total[normalize(name)] += weight
    return dict(total)


def required(menu):
    return combine(portions(recipe, guests) for recipe, guests in menu)


def missing(needed, pantry, *, reserve=None):
    reserve = reserve or {}
    result = {}
    for name, grams in needed.items():
        available = max(0, pantry.get(name, 0) - reserve.get(name, 0))
        deficit = grams - available
        if deficit > 0:
            result[name] = deficit
    return result


def groceries(menu, pantry):
    return missing(required(menu), pantry)


def packs(order, sizes):
    counts = {}
    for item, grams in order.items():
        size = sizes[item]
        if size < 1:
            raise ValueError(item)
        counts[item] = ceil(grams / size)
    return counts


def cost(counts, prices):
    return sum(count * prices[name] for name, count in counts.items())


def excess(order, sizes):
    counts = packs(order, sizes)
    return {
        name: sizes[name] * count - order[name]
        for name, count in counts.items()
    }


def split_order(order, cold):
    chilled = {}
    other = {}
    for name, amount in order.items():
        group = chilled if name in cold else other
        group[name] = amount
    return chilled, other
