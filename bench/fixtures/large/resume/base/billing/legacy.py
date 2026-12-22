"""Helpers from the time when amounts were floats in euros."""


def to_euros(cents):
    return cents / 100


def to_cents(euros):
    return int(round(euros * 100))


def add_vat(euros):
    return euros * 1.22
