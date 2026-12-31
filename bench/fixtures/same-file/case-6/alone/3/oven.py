"""Oven settings for handwritten recipe cards."""


def fahrenheit(celsius):
    return round(celsius * 9 / 5 + 32)


def celsius(fahrenheit):
    return round((fahrenheit - 32) * 5 / 9)


def setting_label(degrees):
    return f"{degrees} C / {fahrenheit(degrees)} F"


def preheat_minutes(target, ambient=20, degrees_per_minute=10):
    if degrees_per_minute <= 0:
        raise ValueError("Invalid heating rate")
    rise = max(0, target - ambient)
    return (rise + degrees_per_minute - 1) // degrees_per_minute


def trays_required(loaves, tray_capacity):
    if tray_capacity <= 0 or loaves < 0:
        raise ValueError("Invalid tray count")
    return (loaves + tray_capacity - 1) // tray_capacity


def oven_loads(loaves, tray_capacity, shelves):
    trays = trays_required(loaves, tray_capacity)
    if shelves < 1:
        raise ValueError("No oven shelves")
    return (trays + shelves - 1) // shelves


def fan_setting(celsius):
    adjusted = celsius - 20
    return 5 * ((adjusted + 2) // 5)
