"""Allocate seedlings without disturbing existing plants."""

from collections import Counter


def fill(tray, crop, count):
    """Plant in the first available cells. Leave the tray alone on overflow."""
    available = tray.blanks()
    if not 0 <= count <= len(available):
        raise ValueError("Invalid number of cells")
    chosen = available[:count]
    for row, column in chosen:
        tray.plant(row, column, crop)
    return chosen


def harvest(tray, crop):
    positions = [
        (r, c) for r, c, name in tray.occupied()
        if name == crop
    ]
    for row, column in positions:
        tray.lift(row, column)
    return positions


def counts(tray):
    return Counter(crop for _, _, crop in tray.occupied())


def sowing_list(tray):
    totals = counts(tray)
    return list(totals.items())


def seeds_needed(trays, seeds_per_cell):
    totals = Counter()
    for tray in trays:
        for crop, count in sowing_list(tray):
            totals[crop] += count * seeds_per_cell
    return dict(totals)
