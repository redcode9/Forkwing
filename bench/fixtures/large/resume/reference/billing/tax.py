RATE = 22


def tax(net):
    """Return the tax in cents."""
    return (net * RATE + 50) // 100
