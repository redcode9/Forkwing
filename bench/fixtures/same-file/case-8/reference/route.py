"""Stop names and sections of a shuttle line."""


def stop_at(stops, index):
    """Return a stop by zero-based stop number."""
    if index < 0:
        raise IndexError(index)
    return stops[index]


def endpoints(stops):
    return stop_at(stops, 0), stop_at(stops, len(stops) - 1)


def stop_number(stops, name):
    return stops.index(name)


def section(stops, origin, target):
    start = stop_number(stops, origin)
    end = stop_number(stops, target)
    if start <= end:
        return stops[start:end + 1]
    return stops[end:start + 1][::-1]


def leg_count(stops, origin, target):
    return len(section(stops, origin, target)) - 1


def direction(stops, origin, target):
    if origin == target:
        raise ValueError("Choose different stops")
    if stop_number(stops, origin) < stop_number(stops, target):
        return "outbound"
    return "inbound"


def interchange(stops, other):
    connected = set(other)
    return [name for name in stops if name in connected]


def numbered(stops):
    return [(i, stop_at(stops, i)) for i in range(len(stops))]


def destination(stops, inbound):
    """Terminus to display on the front of the bus."""
    index = 0 if inbound else len(stops) - 1
    return stop_at(stops, index)
