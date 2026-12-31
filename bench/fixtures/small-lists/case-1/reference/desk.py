"""Checkouts and returns within one trading day."""

from dataclasses import dataclass

from fleet import available, register, transfer
from rates import fare, hold


@dataclass(frozen=True)
class Ride:
    tag: str
    kind: str
    rider: str
    start: int
    end: int

    @property
    def minutes(self):
        return self.end - self.start

    @property
    def charge(self):
        return fare(self.kind, self.minutes)


class Desk:
    def __init__(self, bikes):
        self.parked = register(bikes)
        self.out = {}
        self.history = []

    def rack(self, station):
        return available(self.parked.values(), station)

    def checkout(self, tag, rider, start):
        bike = self.parked[tag]
        if not bike.serviced:
            raise ValueError("bike needs attention")
        if not rider.strip() or not 0 <= start < 1440:
            raise ValueError("invalid checkout")
        del self.parked[tag]
        self.out[tag] = (bike, rider, start)
        return hold(bike.kind)

    def checkin(self, tag, station, end):
        bike, rider, start = self.out[tag]
        if not start < end <= 1440:
            raise ValueError("invalid return")
        parked = transfer(bike, station)
        ride = Ride(tag, bike.kind, rider, start, end)
        self.history.append(ride)
        self.parked[tag] = parked
        del self.out[tag]
        return ride

    def outstanding(self):
        return sorted(self.out)

    def income(self):
        return sum(ride.charge for ride in self.history)
