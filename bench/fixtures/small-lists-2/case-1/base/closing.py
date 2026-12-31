"""Figures for the shift notebook."""

from collections import Counter

from bench import outstanding, status
from charges import amount_due, print_cost


def process_totals(jobs):
    return Counter(
        roll.process for job in jobs for roll in job.rolls
    )


def pending_count(jobs):
    return sum(len(outstanding(job)) for job in jobs)


def pickup_names(jobs):
    return sorted(
        job.customer for job in jobs
        if status(job) == "ready"
    )


def print_revenue(jobs):
    return sum(
        print_cost(roll.prints)
        for job in jobs
        for roll in job.rolls
    )


def summary(jobs):
    jobs = list(jobs)
    return {
        "customers": len({job.customer for job in jobs}),
        "envelopes": sum(len(job.rolls) for job in jobs),
        "pending": pending_count(jobs),
        "total": sum(amount_due(job) for job in jobs),
        "prints": print_revenue(jobs),
    }
