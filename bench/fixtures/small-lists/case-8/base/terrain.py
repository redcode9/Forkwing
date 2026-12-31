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


def distance(a, b):
    return hypot(b.x - a.x, b.y - a.y)


def length(points):
    return sum(distance(a, b) for a, b in pairwise(points))


def ascent(points):
    return sum(max(0, b.altitude - a.altitude) for a, b in pairwise(points))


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
