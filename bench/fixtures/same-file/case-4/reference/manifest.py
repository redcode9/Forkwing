"""Incoming and outgoing parcel scans."""
from dataclasses import replace

import lockers
import parcels


def occupied(manifest):
    return {p.locker for p in manifest.values() if p.locker is not None}


def receive(manifest, tracking, today, capacity):
    if tracking in manifest:
        raise ValueError("Duplicate scan")
    number = lockers.allocate(capacity, occupied(manifest))
    parcel = parcels.Parcel(tracking, number, today)
    manifest[tracking] = parcel
    return parcels.location(parcel)


def collect(manifest, tracking):
    return manifest.pop(tracking)


def move_to_counter(manifest, tracking):
    manifest[tracking] = replace(manifest[tracking], locker=None)


def move_waiting(manifest, capacity):
    waiting = parcels.counter_items(manifest.values())
    for parcel in parcels.oldest_first(waiting):
        number = lockers.allocate(capacity, occupied(manifest))
        if number is None:
            break
        manifest[parcel.tracking] = replace(parcel, locker=number)
