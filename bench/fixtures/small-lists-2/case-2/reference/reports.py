"""Sheets for the door and the conductor."""

from register import marked, roll_call
from roster import names, sections


def sign_in(session):
    return [
        f"[ ] {name}"
        for name in names(session.members.values())
    ]


def missing(session):
    return names(marked(session, "missing"))


def attendance(session):
    lines = [session.date]
    for name, mark in roll_call(session):
        lines.append(f"{name}: {mark}")
    return "\n".join(lines)


def headcounts(session):
    present = marked(session, "present")
    return {
        part: len(members)
        for part, members in sections(present).items()
    }


def conductor_notes(session):
    lines = [f"Rehearsal {session.date}"]
    for part, total in headcounts(session).items():
        lines.append(f"{part.title()} {total}")
    for mark in ("missing", "excused"):
        people = names(marked(session, mark))
        if people:
            lines.append(f"{mark.title()}: {', '.join(people)}")
    return "\n".join(lines)


def apologies(session):
    return ", ".join(names(marked(session, "excused")))


def short_parts(session, minimum):
    return [
        part for part, total in headcounts(session).items()
        if total < minimum
    ]
