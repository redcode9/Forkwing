"""The counter price card, in cents."""

PROCESS = {
    "colour": 650,
    "mono": 800,
    "slide": 1200,
}
SCAN = 400
PRINT = 30


def film_cost(roll):
    return PROCESS[roll.process] + SCAN


def print_cost(count, free=0):
    """Price a batch of prints."""
    if count < 0:
        raise ValueError("Negative quantity")
    if free < 0:
        raise ValueError("Negative allowance")
    return max(0, count - free) * PRINT


def roll_cost(roll):
    return film_cost(roll) + print_cost(roll.prints)


def amount_due(job):
    return sum(roll_cost(roll) for roll in job.rolls)


def price_card():
    """Display development and scanning as a single line."""
    return [
        (process, development + SCAN)
        for process, development in PROCESS.items()
    ]


def money(cents):
    units, change = divmod(abs(cents), 100)
    sign = "-" if cents < 0 else ""
    return f"{sign}${units}.{change:02d}"
