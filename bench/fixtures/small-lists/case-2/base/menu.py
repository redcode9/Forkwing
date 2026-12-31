"""A weekly plan keeps recipes in service order."""

from recipes import index, normalize
from shopping import required


DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


class Week:
    def __init__(self, recipes):
        self.book = index(recipes)
        self.days = {day: [] for day in DAYS}

    def schedule(self, day, title, guests):
        if guests < 1:
            raise ValueError("no guests")
        recipe = self.book[normalize(title)]
        self.days[day].append((recipe, guests))

    def clear(self, day):
        self.days[day].clear()

    def services(self):
        for day in DAYS:
            yield from self.days[day]

    def covers(self):
        return sum(guests for _, guests in self.services())

    def ingredients(self):
        return required(self.services())

    def busiest(self):
        counts = {
            day: sum(guests for _, guests in meals)
            for day, meals in self.days.items() if meals
        }
        return max(counts, key=counts.get, default=None)

    def titles(self, day):
        return [recipe.title for recipe, _ in self.days[day]]
