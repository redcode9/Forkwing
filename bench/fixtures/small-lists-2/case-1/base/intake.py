"""Customer and envelope details recorded at the counter."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Roll:
    number: str
    process: str
    prints: int = 0

    def __post_init__(self):
        if not self.number.strip():
            raise ValueError("Missing envelope number")
        if self.process not in {"colour", "mono", "slide"}:
            raise ValueError("Unknown film process")
        if self.prints < 0:
            raise ValueError("Negative print count")


@dataclass
class Job:
    customer: str
    rolls: tuple[Roll, ...]
    finished: set[str]

    def find(self, number):
        for roll in self.rolls:
            if roll.number == number:
                return roll
        raise KeyError(number)


def open_job(customer, rolls):
    """Freeze the order of the envelopes for the paper ticket."""
    name = customer.strip()
    if not name:
        raise ValueError("Customer name required")
    envelopes = tuple(rolls)
    if not envelopes:
        raise ValueError("No rolls")
    numbers = {roll.number for roll in envelopes}
    if len(numbers) != len(envelopes):
        raise ValueError("Repeated envelope")
    return Job(name, envelopes, set())
