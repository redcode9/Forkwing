"""Collection display and grouping rules."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Parcel:
    tracking: str
    locker: int | None
    arrived: date

    def __post_init__(self):
        if not self.tracking:
            raise ValueError("Missing tracking number")
        if self.locker is not None and self.locker < 1:
            raise ValueError("Invalid locker")


def details(parcel):
    """Fields sent to the collection screen."""
    return {"tracking": parcel.tracking, "locker": parcel.locker}


def location(parcel):
    number = details(parcel)["locker"]
    return "Front desk" if number is None else f"Locker {number}"


def counter_items(parcels):
    return [p for p in parcels if p.locker is None]


def by_location(parcels):
    groups = {}
    for parcel in parcels:
        groups.setdefault(location(parcel), []).append(parcel.tracking)
    return groups


def oldest_first(parcels):
    return sorted(parcels, key=lambda p: (p.arrived, p.tracking))


def search(parcels, suffix):
    return [p for p in parcels if p.tracking.endswith(suffix)]


def label_line(parcel):
    return f"{parcel.tracking} | {location(parcel)}"


def pickup_notice(parcel):
    if parcel.locker is None:
        return f"{parcel.tracking}: collect at counter"
    fields = details(parcel)
    return f"{fields['tracking']}: open locker {fields['locker']}"
