"""The rack at opening time, before today's checkouts."""

from dataclasses import dataclass

from rates import TARIFFS


@dataclass(frozen=True)
class Bike:
    tag: str
    kind: str
    station: str
    serviced: bool = True


def register(bikes):
    by_tag = {}
    for bike in bikes:
        if bike.kind not in TARIFFS:
            raise ValueError(bike.kind)
        if bike.tag in by_tag:
            raise ValueError(bike.tag)
        by_tag[bike.tag] = bike
    return by_tag


def available(bikes, station, *, kind=None):
    return sorted(
        bike.tag for bike in bikes
        if bike.station == station and bike.serviced
        and (kind is None or bike.kind == kind)
    )


def stations(bikes):
    return sorted({bike.station for bike in bikes})


def stock(bikes):
    bikes = list(bikes)
    return {name: len(available(bikes, name)) for name in stations(bikes)}


def repairs(bikes):
    return sorted(bike.tag for bike in bikes if not bike.serviced)


def transfer(bike, destination):
    if not destination.strip():
        raise ValueError("missing destination")
    return Bike(bike.tag, bike.kind, destination, bike.serviced)
