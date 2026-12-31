"""On-hand inventory. Refuse an incomplete withdrawal."""

from shopping import combine, missing, required


class Pantry:
    def __init__(self, opening=None):
        self.items = {}
        if opening:
            self.add(opening)

    def add(self, delivery):
        if any(weight < 0 for weight in delivery.values()):
            raise ValueError("negative delivery")
        self.items = combine([self.items, delivery])

    def check(self, menu):
        return missing(required(menu), self.items)

    def cook(self, menu):
        needs = required(menu)
        shortage = missing(needs, self.items)
        if shortage:
            raise ValueError(shortage)
        for name, weight in needs.items():
            self.items[name] -= weight
            if self.items[name] == 0:
                del self.items[name]

    def snapshot(self):
        return dict(self.items)

    def low(self, threshold):
        return sorted(
            name for name, weight in self.items.items()
            if weight < threshold
        )

    def weight(self):
        return sum(self.items.values())
