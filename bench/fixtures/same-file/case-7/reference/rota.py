"""Take turns choosing from the chore list."""
import chores


def assign(tasks, residents):
    if not residents:
        raise ValueError("No residents")
    result = {name: [] for name in residents}
    for index, task in enumerate(tasks):
        name = residents[index % len(residents)]
        result[name].append(task)
    return result


def minutes_by_person(assignments):
    return {
        name: chores.workload(tasks)
        for name, tasks in assignments.items()
    }


def unassigned(residents, assignments):
    return [name for name in residents if not assignments.get(name)]


def longest_shift(assignments):
    totals = minutes_by_person(assignments)
    return max(totals.values(), default=0)


def next_week(residents):
    return residents[1:] + residents[:1]


def rotate(residents, weeks):
    if not residents:
        return []
    offset = weeks % len(residents)
    return residents[offset:] + residents[:offset]
