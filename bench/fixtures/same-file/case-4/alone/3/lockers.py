"""Numbered locker allocation."""


def numbers(capacity):
    if capacity < 0:
        raise ValueError("Negative capacity")
    return range(1, capacity + 1)


def free(capacity, occupied):
    taken = set(occupied)
    return [n for n in numbers(capacity) if n not in taken]


def allocate(capacity, occupied):
    choices = free(capacity, occupied)
    return choices[0] if choices else None


def fill_percent(capacity, occupied):
    if capacity == 0:
        return 0
    used = capacity - len(free(capacity, occupied))
    return round(100 * used / capacity)


def valid_assignments(capacity, assignments):
    available = numbers(capacity)
    assigned = list(assignments)
    return len(set(assigned)) == len(assigned) and all(
        n in available for n in assigned
    )


def adjacent_pair(capacity, occupied):
    choices = set(free(capacity, occupied))
    for number in numbers(capacity):
        if number in choices and number + 1 in choices:
            return number, number + 1
    return None
