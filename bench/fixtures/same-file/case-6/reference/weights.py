"""Read and display metric weights."""
from decimal import Decimal, InvalidOperation


def grams(text):
    """Read a nonnegative weight without binary rounding."""
    try:
        value = Decimal(text)
    except InvalidOperation as error:
        raise ValueError("Invalid weight") from error
    if not value.is_finite() or value < 0:
        raise ValueError("Invalid weight")
    return value


def kilograms(text):
    return float(grams(text)) / 1000.0


def as_label(text):
    return f"{grams(text):.1f} g"


def bulk_label(text):
    if grams(text) < 1000:
        return as_label(text)
    return f"{kilograms(text):.2f} kg"


def total_grams(entries):
    """Weight for the kitchen scale display, in floating-point grams."""
    return sum(float(grams(entry)) for entry in entries)


def heaviest(recipe):
    if not recipe:
        return None
    return max(recipe, key=lambda name: grams(recipe[name]))


def over_limit(entries, capacity):
    return total_grams(entries) > capacity


def portions(entries, count):
    if count < 1:
        raise ValueError("No portions")
    return total_grams(entries) / count


def scaled_grams(text, factor):
    if factor <= 0:
        raise ValueError("Invalid batch size")
    return float(grams(text)) * factor
