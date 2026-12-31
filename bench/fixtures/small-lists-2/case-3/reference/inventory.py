"""Space and stock across a greenhouse bench."""

from collections import Counter

from labels import code
from sowing import counts


def capacity(trays):
    return sum(tray.rows * tray.columns for tray in trays)


def stock(trays):
    totals = Counter()
    for tray in trays:
        totals.update(counts(tray))
    return dict(totals)


def available(trays):
    return sum(len(tray.blanks()) for tray in trays)


def locate(trays, crop):
    """Tray numbers on the bench start at one."""
    matches = []
    for number, tray in enumerate(trays, 1):
        for row, column, name in tray.occupied():
            if name == crop:
                matches.append((number, row, column))
    return matches


def pick_list(trays):
    return [
        f"{code(crop)} x {total}"
        for crop, total in sorted(stock(trays).items())
    ]


def summary(trays):
    trays = list(trays)
    return {
        "capacity": capacity(trays),
        "free": available(trays),
        "crops": stock(trays),
    }


def shortages(trays, targets):
    supply = stock(trays)
    return {
        crop: target - supply.get(crop, 0)
        for crop, target in targets.items()
        if target > supply.get(crop, 0)
    }
