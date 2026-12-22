RATE = 22


def tax(amounts):
    """Return the tax in cents."""
    return sum((a * RATE + 50) // 100 for a in amounts)
