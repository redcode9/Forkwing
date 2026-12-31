"""The building directory, shared by reception and the booking form."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Room:
    name: str
    seats: int
    floor: int
    screen: bool = False


def directory(rooms):
    result = {}
    for room in rooms:
        if room.seats < 1:
            raise ValueError(room.name)
        if room.name in result:
            raise ValueError("duplicate room")
        result[room.name] = room
    return result


def suitable(rooms, people, *, screen=False):
    matches = [
        room for room in rooms
        if room.seats >= people and (not screen or room.screen)
    ]
    return sorted(matches, key=lambda room: (room.seats, room.name))


def by_floor(rooms):
    floors = {}
    for room in rooms:
        floors.setdefault(room.floor, []).append(room.name)
    return {floor: sorted(names) for floor, names in floors.items()}


def label(room):
    return f"{room.name} ({room.seats} seats)"


def capacity(rooms):
    return sum(room.seats for room in rooms)
