"""Weekly planning and review."""
from datetime import timedelta

import logbook
import rota


def during_week(entries, monday):
    end = monday + timedelta(days=7)
    return [e for e in entries if monday <= e.day < end]


def review(entries, residents, monday):
    week = during_week(entries, monday)
    return {name: logbook.total(week, name) for name in residents}


def balance(assignments, entries):
    planned = rota.minutes_by_person(assignments)
    return {
        name: minutes - logbook.total(entries, name)
        for name, minutes in planned.items()
    }


def missed_days(entries, monday):
    for offset in range(7):
        day = monday + timedelta(days=offset)
        if not logbook.on_day(entries, day):
            yield day
