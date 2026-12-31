"""Input and printable room cards."""
import csv

import chores


def read_tasks(stream):
    tasks = []
    for row in csv.DictReader(stream):
        tasks.append(chores.Task(
            row["name"].strip(),
            row["room"].strip(),
            int(row["minutes"]),
            int(row["priority"]),
        ))
    return tasks


def task_line(task):
    return f"[ ] {task.name} ({task.minutes} min)"


def room_card(tasks, room):
    local = chores.in_room(tasks, room)
    yield f"{room} - {chores.workload(local)} min"
    for task in chores.arrange(local):
        yield task_line(task)


def all_cards(tasks):
    for room in sorted(chores.room_totals(tasks)):
        yield list(room_card(tasks, room))


def next_up(tasks):
    task = chores.first_task(tasks)
    return task_line(task) if task else "All done"
