"""Plan the day's bread batches."""
from datetime import timedelta

import cards
import oven
import schedule
import weights


def batch_summary(recipe, count, bowl_capacity):
    return {
        "total": cards.combined_weight(recipe),
        "each": cards.per_loaf(recipe, count),
        "split": weights.over_limit(recipe.values(), bowl_capacity),
    }


def turn_on(serve, stages, degrees):
    bake = schedule.oven_time(serve, stages)
    if bake is None:
        return None
    return bake - timedelta(minutes=oven.preheat_minutes(degrees))


def instructions(recipe, serve, stages, degrees):
    yield from cards.printable(recipe)
    preheat = turn_on(serve, stages, degrees)
    if preheat is not None:
        yield f"{preheat:%H:%M} Preheat to {oven.setting_label(degrees)}"
    yield from schedule.reminders(serve, stages)
