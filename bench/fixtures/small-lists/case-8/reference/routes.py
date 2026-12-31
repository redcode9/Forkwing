"""A local guide's named walks."""

from terrain import endpoints, length
from pace import estimate


class Guide:
    def __init__(self):
        self.walks = {}

    def add(self, name, points):
        if name in self.walks:
            raise ValueError("name already in use")
        path = list(points)
        if len(path) < 2:
            raise ValueError("need two endpoints")
        self.walks[name] = path

    def route(self, name):
        return list(self.walks[name])

    def names(self):
        return sorted(self.walks)

    def remove(self, name):
        return self.walks.pop(name)

    def within(self, minutes):
        return sorted(
            name for name, points in self.walks.items()
            if estimate(points) <= minutes
        )

    def shortest(self):
        return min(self.walks, key=lambda name: length(self.walks[name]), default=None)

    def loops(self):
        result = []
        for name, points in self.walks.items():
            first, last = endpoints(points)
            if first == last:
                result.append(name)
        return sorted(result)

    def through(self, stop):
        return [
            name for name in self.names()
            if any(point.name == stop for point in self.walks[name])
        ]

    def rename(self, old, new):
        if old not in self.walks:
            raise KeyError(old)
        if old == new:
            return
        if new in self.walks:
            raise ValueError("name already in use")
        self.walks[new] = self.walks.pop(old)
