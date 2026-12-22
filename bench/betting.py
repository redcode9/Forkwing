"""One-sided bounds for the mean of independent draws in [0, 1].

Capital grows by betting against a candidate mean. Under that mean the capital is
a nonnegative supermartingale, so it exceeds 1/alpha with probability at most alpha.
See Waudby-Smith and Ramdas, https://doi.org/10.1093/jrsssb/qkad009
"""
import math


def lower(values, alpha):
    """Return a lower bound with error at most alpha. Freeze the order beforehand."""
    if (not values or any(type(x) not in (int, float) or not 0 <= x <= 1 for x in values)
            or not 0 < alpha < 1):
        raise ValueError('values in [0, 1] and alpha in (0, 1) required')
    target = math.log(1 / alpha)
    # Each stake uses earlier observations only.
    stakes, total, squares = [], .5, .25
    for i, x in enumerate(values, 1):
        stakes.append(math.sqrt(2 * target / (len(values) * squares / i)))
        total += x
        squares += (x - total / (i + 1)) ** 2

    def rejected(mean):
        capital = 0.
        for x, stake in zip(values, stakes):
            capital += math.log1p(min(stake, .75 / mean) * (x - mean))
            if capital >= target:
                return True
        return False

    low, high = 0., 1.
    for _ in range(30):
        middle = (low + high) / 2
        if rejected(middle):
            low = middle
        else:
            high = middle
    return low


def upper(values, alpha):
    return 1 - lower([1 - x for x in values], alpha)
