"""Helpers from the time when amounts were floats in euros."""


def to_euros(cents):
    """Used by the add-on in plugins.json."""
    return cents / 100
