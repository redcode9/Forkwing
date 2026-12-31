"""Short messages for the noticeboard and mailing list."""

from climate import mean_temperature, total_rain, wet_days
from observations import chronological, latest
from units import rainfall, speed, temperature


def warnings(reading):
    flags = []
    if reading.celsius < 0:
        flags.append("frost")
    if reading.wind >= 60:
        flags.append("high wind")
    return flags


def notice(reading):
    parts = [
        reading.day,
        temperature(reading.celsius),
        rainfall(reading.rain),
        speed(reading.wind),
    ]
    parts.extend(warnings(reading))
    return " | ".join(parts)


def board(log, limit=7):
    if limit <= 0:
        return []
    recent = chronological(log)[-limit:]
    return [notice(item) for item in reversed(recent)]


def email(log):
    current = latest(log)
    if current is None:
        return ""
    return "\n".join([
        f"Garden weather for {current.day}",
        f"Temperature: {temperature(current.celsius)}",
        f"Rain: {rainfall(current.rain)}",
        f"Wind: {speed(current.wind)}",
        *warnings(current),
    ])


def monthly_note(log):
    log = list(log)
    if not log:
        return ""
    return "\n".join([
        f"Mean: {temperature(mean_temperature(log))}",
        f"Total: {rainfall(total_rain(log))}",
        f"Wet days: {wet_days(log)}",
    ])


def alert_days(log):
    result = []
    for item in chronological(log):
        flags = warnings(item)
        if flags:
            result.append((item.day, flags))
    return result
