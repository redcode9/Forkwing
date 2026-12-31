"""Recipes use whole grams and a positive serving count."""

from dataclasses import dataclass
from math import ceil


@dataclass(frozen=True)
class Recipe:
    title: str
    serves: int
    grams: dict[str, int]

    def __post_init__(self):
        if not self.title.strip():
            raise ValueError("missing title")
        if self.serves < 1:
            raise ValueError("empty recipe")
        if any(amount <= 0 for amount in self.grams.values()):
            raise ValueError("invalid weight")


def normalize(name):
    return " ".join(name.lower().split())


def scale(grams, serves, guests):
    if serves < 1 or guests < 1:
        raise ValueError("invalid portions")
    return ceil(grams * guests / serves)


def portions(recipe, guests):
    return {
        name: scale(weight, recipe.serves, guests)
        for name, weight in recipe.grams.items()
    }


def resize(recipe, guests):
    return Recipe(recipe.title, guests, portions(recipe, guests))


def index(recipes):
    result = {}
    for recipe in recipes:
        key = normalize(recipe.title)
        if key in result:
            raise ValueError(recipe.title)
        result[key] = recipe
    return result
