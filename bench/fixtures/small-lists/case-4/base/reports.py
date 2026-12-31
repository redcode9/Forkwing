"""Daily figures for facilities staff."""

from hours import duration, gaps


def booked(day, name):
    return sum(event.end - event.start for event in day.agenda(name))


def unused(day):
    return sorted(name for name in day.rooms if not day.agenda(name))


def busiest(day):
    return max(day.rooms, key=lambda name: booked(day, name), default=None)


def free_minutes(day, start, end):
    return {
        name: duration(day.openings(name, start, end))
        for name in day.rooms
    }


def building_breaks(day, start, end):
    busy = [
        (meeting.start, meeting.end)
        for name in day.rooms
        for meeting in day.agenda(name)
    ]
    return gaps(start, end, busy)


def starts(day):
    counts = {}
    for name in day.rooms:
        for meeting in day.agenda(name):
            hour = meeting.start // 60
            counts[hour] = counts.get(hour, 0) + 1
    return counts
