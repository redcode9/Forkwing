"""Itineraries and tickets."""
from datetime import timedelta

import fares
import route


def schedule(first, stops, minutes):
    if len(minutes) + 1 != len(stops):
        raise ValueError("Expected one duration per leg")
    current = first
    times = [(route.stop_at(stops, 0), current)]
    for index, duration in enumerate(minutes, start=1):
        if duration < 0:
            raise ValueError("Negative travel time")
        current += timedelta(minutes=duration)
        times.append((route.stop_at(stops, index), current))
    return times


def return_schedule(first, stops, minutes):
    return schedule(first, stops[::-1], minutes[::-1])


def ticket(stops, origin, target):
    legs = route.leg_count(stops, origin, target)
    return {
        "from": origin,
        "to": target,
        "direction": route.direction(stops, origin, target),
        "price": fares.single(legs),
    }


def end_to_end(stops):
    return ticket(stops, *route.endpoints(stops))
