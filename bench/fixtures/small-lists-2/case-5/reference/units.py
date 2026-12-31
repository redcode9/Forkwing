"""Conversions and formatting for the station display."""


def fahrenheit(celsius):
    return celsius * 9 / 5 + 32


def inches(mm):
    return mm / 25.4


def mph(kph):
    return kph / 1.609344


def temperature(celsius, scale="C"):
    if scale == "F":
        return f"{fahrenheit(celsius):.1f}°F"
    if scale != "C":
        raise ValueError("Unknown scale")
    return f"{celsius:.1f}°C"


def rainfall(mm):
    return f"{mm:.1f} mm"


def speed(kph):
    return f"{kph:.0f} km/h"


def overseas(reading):
    """Unrounded values for exchange with our partner station."""
    return {
        "day": reading.day,
        "fahrenheit": fahrenheit(reading.celsius),
        "inches": inches(reading.rain),
        "mph": mph(reading.wind),
    }


def from_fahrenheit(value):
    return (value - 32) * 5 / 9
