"""Measurements along an ordered sequence of surveyed waypoints."""

from dataclasses import dataclass
from itertools import pairwise
from math import hypot


@dataclass(frozen=True)
class Point:
    name: str
    x: int
    y: int
    altitude: int


def distance(a, b, *, spatial=False):
    rise = b.altitude - a.altitude if spatial else 0
    return hypot(b.x - a.x, b.y - a.y, rise)


def length(points):
    return sum(distance(a, b) for a, b in pairwise(points))


def ascent(points, *, minimum=0):
    if minimum < 0:
        raise ValueError("negative threshold")
    rises = (b.altitude - a.altitude for a, b in pairwise(points))
    return sum(rise for rise in rises if rise >= minimum)


def descent(points):
    return sum(max(0, a.altitude - b.altitude) for a, b in pairwise(points))


def summit(points):
    return max(points, key=lambda point: point.altitude, default=None)


def cumulative(points):
    positions = [0] if points else []
    for a, b in pairwise(points):
        positions.append(positions[-1] + distance(a, b))
    return positions


def endpoints(points):
    if not points:
        return None
    return points[0].name, points[-1].name


def peaks(points):
    return [
        current for left, current, right in zip(points, points[1:], points[2:])
        if left.altitude < current.altitude > right.altitude
    ]
