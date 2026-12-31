from dataclasses import dataclass

from postage import charge, headroom


@dataclass(frozen=True)
class Carton:
    code: str
    tare: int
    capacity: int


@dataclass(frozen=True)
class Parcel:
    tracking: str
    recipient: str
    zone: str
    grams: int

    def __post_init__(self):
        if not self.tracking.strip() or not self.recipient.strip():
            raise ValueError("incomplete address")
        if self.grams <= 0:
            raise ValueError("invalid weight")

    @property
    def cost(self):
        return charge(self.grams, self.zone)


def choose(cartons, weight, *, unavailable=()):
    fits = [
        box for box in cartons
        if box.capacity >= weight and box.code not in unavailable
    ]
    return min(fits, key=lambda box: box.capacity, default=None)


def pack(carton, weights):
    contents = sum(weights)
    if contents > carton.capacity:
        raise ValueError(carton.code)
    return contents + carton.tare


def padding(carton, contents):
    spare = carton.capacity - contents
    if spare < 0:
        raise ValueError("over capacity")
    return min(spare, headroom(carton.tare + contents))
