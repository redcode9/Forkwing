"""Handover between development and the scanner."""

from collections import defaultdict


def outstanding(job):
    return [
        roll for roll in job.rolls
        if roll.number not in job.finished
    ]


def finish(job, number):
    roll = job.find(number)
    job.finished.add(roll.number)
    return not outstanding(job)


def reopen(job, number):
    job.find(number)
    job.finished.discard(number)


def work_order(job):
    batches = defaultdict(list)
    for roll in outstanding(job):
        batches[roll.process].append(roll.number)
    return dict(batches)


def status(job):
    if not job.finished:
        return "waiting"
    if outstanding(job):
        return "in progress"
    return "ready"


def print_queue(job):
    """Only finished scans can be sent to the printer."""
    return [
        (roll.number, roll.prints)
        for roll in job.rolls
        if roll.number in job.finished and roll.prints
    ]
