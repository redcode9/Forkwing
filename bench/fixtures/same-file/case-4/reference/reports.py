"""Reports for the closing shift."""
import lockers
import manifest
import parcels
import retention


def closing_summary(records, today, capacity):
    pending = records.values()
    return {
        "count": len(records),
        "counter": len(parcels.counter_items(pending)),
        "percent_full": lockers.fill_percent(capacity, manifest.occupied(records)),
        "returns": retention.return_codes(pending, today),
    }


def audit_lines(records):
    for parcel in parcels.oldest_first(records.values()):
        yield parcels.label_line(parcel)


def reminder_lines(records, today):
    for code in retention.reminders(records.values(), today):
        yield parcels.label_line(records[code])


def location_totals(records):
    groups = parcels.by_location(records.values())
    return {name: len(codes) for name, codes in groups.items()}
