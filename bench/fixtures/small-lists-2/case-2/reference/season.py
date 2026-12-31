"""Attendance across rehearsals, in rehearsal order."""

from collections import Counter

from register import marked


def history(sessions, name):
    """Skip dates outside this person's membership."""
    return [
        (session.date, session.marks[name])
        for session in sessions
        if name in session.members
    ]


def tally(sessions, name):
    return Counter(mark for _, mark in history(sessions, name))


def turnout(sessions):
    return [
        (session.date, len(marked(session, "present")))
        for session in sessions
    ]


def busiest(sessions):
    counts = turnout(sessions)
    if not counts:
        return []
    peak = max(total for _, total in counts)
    return [date for date, total in counts if total == peak]


def perfect_attendance(sessions):
    sessions = list(sessions)
    if not sessions:
        return []
    regulars = set(sessions[0].members)
    for session in sessions:
        regulars.intersection_update(
            person.name for person in marked(session, "present")
        )
    return sorted(regulars)


def longest_run(sessions, name):
    best = current = 0
    for _, mark in history(sessions, name):
        current = current + 1 if mark == "present" else 0
        best = max(best, current)
    return best
