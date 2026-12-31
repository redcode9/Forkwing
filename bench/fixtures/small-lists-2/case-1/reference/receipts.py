"""Plain text for the thermal printer."""

from bench import status
from charges import amount_due, film_cost, money, print_cost


def envelope_lines(roll):
    lines = [
        f"{roll.number} {roll.process} {money(film_cost(roll))}"
    ]
    if roll.prints:
        cost = print_cost(roll.prints)
        lines.append(f"  {roll.prints} prints {money(cost)}")
    return lines


def receipt(job):
    lines = [job.customer]
    for roll in job.rolls:
        lines.extend(envelope_lines(roll))
    lines.append(f"Total {money(amount_due(job))}")
    return "\n".join(lines)


def claim_stub(job):
    return "\n".join([
        job.customer,
        ", ".join(roll.number for roll in job.rolls),
        status(job),
    ])


def estimate(rolls):
    return [
        (roll.number, film_cost(roll), print_cost(roll.prints))
        for roll in rolls
    ]
