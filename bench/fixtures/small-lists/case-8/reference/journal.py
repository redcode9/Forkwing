"""Completed outings. The same route may be walked more than once."""

from dataclasses import dataclass
from datetime import date

from terrain import ascent, length


@dataclass(frozen=True)
class Walk:
    day: str
    route: str
    minutes: int

    def __post_init__(self):
        date.fromisoformat(self.day)
        if self.minutes <= 0:
            raise ValueError("invalid elapsed time")


def totals(guide, walks):
    metres = 0
    climb = 0
    minutes = 0
    for walk in walks:
        points = guide.route(walk.route)
        metres += length(points)
        climb += ascent(points)
        minutes += walk.minutes
    return {"metres": metres, "climb": climb, "minutes": minutes}


def fastest(walks, route):
    matches = [walk for walk in walks if walk.route == route]
    return min(matches, key=lambda walk: walk.minutes, default=None)


def unvisited(guide, walks):
    completed = {walk.route for walk in walks}
    return sorted(set(guide.names()) - completed)


def longest_streak(walks):
    days = sorted({date.fromisoformat(walk.day) for walk in walks})
    best = current = 0
    previous = None
    for day in days:
        if previous is not None and (day - previous).days == 1:
            current += 1
        else:
            current = 1
        best = max(best, current)
        previous = day
    return best
