"""Store recipe cards in two-column CSV files."""
import csv

import weights


def read_card(stream):
    recipe = {}
    for row in csv.DictReader(stream):
        name = row["ingredient"].strip()
        text = row["grams"].strip()
        if not name or name in recipe:
            raise ValueError("Missing or repeated ingredient")
        weights.grams(text)
        recipe[name] = text
    return recipe


def write_card(stream, recipe):
    writer = csv.writer(stream)
    writer.writerow(["ingredient", "grams"])
    writer.writerows(recipe.items())


def printable(recipe):
    for name, text in recipe.items():
        yield f"{name}: {weights.bulk_label(text)}"


def combined_weight(recipe):
    return weights.total_grams(recipe.values())


def per_loaf(recipe, loaves):
    return weights.portions(recipe.values(), loaves)


def resize(recipe, factor):
    return {name: weights.scaled_grams(text, factor) for name, text in recipe.items()}
