"""Minutes since local midnight. A booking excludes its end point."""


def parse(text):
    hour, minute = map(int, text.split(":"))
    if hour == 24 and minute == 0:
        return 1440
    if not 0 <= hour < 24 or not 0 <= minute < 60:
        raise ValueError(text)
    return 60 * hour + minute


def clock(minutes):
    if not 0 <= minutes <= 1440:
        raise ValueError(minutes)
    hour, minute = divmod(minutes, 60)
    return f"{hour:02d}:{minute:02d}"


def span(start, end):
    return f"{clock(start)}–{clock(end)}"


def overlaps(start, end, other_start, other_end):
    return start < other_end and other_start < end


def gaps(start, end, busy):
    cursor = start
    free = []
    for left, right in sorted(busy):
        if left >= end:
            break
        if left > cursor:
            free.append((cursor, left))
        cursor = max(cursor, right)
    if cursor < end:
        free.append((cursor, end))
    return free


def duration(intervals):
    return sum(right - left for left, right in intervals)
