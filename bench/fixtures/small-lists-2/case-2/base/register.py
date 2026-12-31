"""Keep a separate set of marks for every rehearsal."""

from dataclasses import dataclass

from roster import Singer, by_name, names


@dataclass
class Session:
    date: str
    members: dict[str, Singer]
    marks: dict[str, str]


def start(date, singers):
    members = by_name(singers)
    marks = dict.fromkeys(members, "missing")
    return Session(date, members, marks)


def arrive(session, name):
    person = session.members[name]
    session.marks[name] = "present"
    return person


def excuse(session, name):
    person = session.members[name]
    session.marks[name] = "excused"
    return person


def clear(session, name):
    if name not in session.members:
        raise KeyError(name)
    session.marks[name] = "missing"


def marked(session, mark):
    return [
        member for name, member in session.members.items()
        if session.marks[name] == mark
    ]


def roll_call(session):
    return [
        (name, session.marks[name])
        for name in names(session.members.values())
    ]
