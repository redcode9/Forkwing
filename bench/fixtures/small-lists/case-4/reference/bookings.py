from dataclasses import dataclass

from hours import gaps, overlaps
from rooms import directory, suitable


@dataclass(frozen=True)
class Meeting:
    room: str
    title: str
    start: int
    end: int

    def __post_init__(self):
        if not 0 <= self.start < self.end <= 1440:
            raise ValueError("invalid meeting time")


class Day:
    def __init__(self, rooms):
        self.rooms = directory(rooms)
        self.events = {name: [] for name in self.rooms}

    def agenda(self, name):
        return sorted(self.events[name], key=lambda event: event.start)

    def vacant(self, name, start, end):
        return not any(
            overlaps(start, end, event.start, event.end)
            for event in self.events[name]
        )

    def add(self, event):
        if not self.vacant(event.room, event.start, event.end):
            raise ValueError("already booked")
        self.events[event.room].append(event)

    def cancel(self, event):
        self.events[event.room].remove(event)

    def suggest(self, people, start, end):
        for room in suitable(self.rooms.values(), people):
            if self.vacant(room.name, start, end):
                return room.name
        return None

    def openings(self, name, start, end):
        busy = [(event.start, event.end) for event in self.events[name]]
        return gaps(start, end, busy)

    def current(self, name, minute):
        for event in self.events[name]:
            if event.start <= minute < event.end:
                return event
        return None

    def move(self, event, start, end):
        replacement = Meeting(event.room, event.title, start, end)
        events = self.events[event.room]
        index = events.index(event)
        for i, other in enumerate(events):
            if i != index and overlaps(start, end, other.start, other.end):
                raise ValueError("already booked")
        events[index] = replacement
        return replacement
