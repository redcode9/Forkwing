"""Station inventory snapshots."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Station:
    name: str
    capacity: int
    bikes: int
    blocked: int = 0

    def __post_init__(self):
        if min(self.capacity, self.bikes, self.blocked) < 0:
            raise ValueError("Invalid dock count")
        if self.bikes + self.blocked > self.capacity:
            raise ValueError("Station over capacity")


def free_docks(station):
    return station.capacity - station.bikes - station.blocked


def accepting_returns(stations):
    return [s.name for s in stations if free_docks(s)]


def bikes_available(stations):
    return sum(s.bikes for s in stations)


def empty_stations(stations):
    return sorted(s.name for s in stations if s.bikes == 0)


def return_options(stations, group_size):
    if group_size < 1:
        raise ValueError("Empty group")
    return sorted(s.name for s in stations if free_docks(s) >= group_size)
