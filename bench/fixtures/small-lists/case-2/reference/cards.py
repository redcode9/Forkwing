"""Plain text for the prep table and the grocer."""

from recipes import scale
from shopping import cost, groceries, packs


def weight(grams):
    if grams >= 1000 and grams % 1000 == 0:
        return f"{grams // 1000} kg"
    return f"{grams} g"


def prep(recipe, guests):
    lines = [f"{recipe.title} ({guests})"]
    for name, grams in recipe.grams.items():
        amount = scale(grams, recipe.serves, guests)
        lines.append(f"{name}: {weight(amount)}")
    return "\n".join(lines)


def shopping_list(order):
    return "\n".join(
        f"[ ] {name} - {weight(order[name])}" for name in sorted(order)
    )


def checklist(menu, pantry):
    return shopping_list(groceries(menu, pantry))


def invoice(order, sizes, prices):
    counts = packs(order, sizes)
    lines = []
    for name in sorted(counts):
        lines.append(f"{counts[name]} x {name}")
    total = cost(counts, prices)
    lines.append(f"Total {total} cents")
    return "\n".join(lines)


def kitchen_copy(menu):
    return "\n\n".join(prep(recipe, guests) for recipe, guests in menu)
