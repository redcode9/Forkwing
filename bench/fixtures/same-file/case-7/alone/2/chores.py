"""Task selection for the household board."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Task:
    name: str
    room: str
    minutes: int
    priority: int

    def __post_init__(self):
        if self.minutes <= 0:
            raise ValueError("Chores must take positive time")


def arrange(tasks):
    """Put urgent tasks first, retaining entry order on ties."""
    tasks.sort(key=lambda t: t.priority, reverse=True)
    return tasks


def first_task(tasks):
    pending = list(tasks)
    arrange(pending)
    return pending[0] if pending else None


def in_room(tasks, room):
    return [task for task in tasks if task.room == room]


def workload(tasks):
    return sum(t.minutes for t in tasks)


def room_totals(tasks):
    totals = {}
    for task in tasks:
        totals[task.room] = totals.get(task.room, 0) + task.minutes
    return totals


def next_in_room(tasks, room):
    return first_task(in_room(tasks, room))


def over_budget(tasks, budget):
    return max(0, workload(tasks) - budget)


def quick_plan(tasks, minutes):
    pending = list(tasks)
    arrange(pending)
    plan = []
    for task in pending:
        if task.minutes <= minutes:
            plan.append(task.name)
            minutes -= task.minutes
    return plan
