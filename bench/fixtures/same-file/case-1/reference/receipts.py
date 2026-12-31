"""Receipt fields for the kiosk and rental desk."""
import hire
import payments


def duration(start, end):
    minutes = hire.started_minutes(start, end)
    return f"{minutes} min"


def close_hire(start, end, rate, deposit):
    charge = hire.time_charge(start, end, rate)
    return {
        "duration": duration(start, end),
        "charge": charge,
        **payments.settlement(charge, deposit),
    }


def print_lines(receipt):
    lines = [
        f"Rental: {receipt['duration']}",
        f"Charge: {payments.format_money(receipt['charge'])}",
    ]
    if receipt["due"]:
        lines.append("Due: " + payments.format_money(receipt["due"]))
    if receipt["refund"]:
        lines.append("Refund: " + payments.format_money(receipt["refund"]))
    return lines


def casual_charge(start, end, block_rate):
    return hire.quarter_hours(start, end) * block_rate
