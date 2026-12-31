"""Calendar and nightly billing rules."""
from datetime import timedelta


def stay_dates(arrival, departure):
    """List calendar dates, including checkout."""
    length = (departure - arrival).days
    if length < 0:
        raise ValueError("Departure before arrival")
    return [arrival + timedelta(days=i) for i in range(length + 1)]


def night_count(arrival, departure):
    return len(stay_dates(arrival, departure)) - 1


def contains_night(arrival, departure, day):
    return arrival <= day < departure


def overlaps(first, second):
    """Compare two pairs of check-in and checkout dates."""
    start = max(first[0], second[0])
    end = min(first[1], second[1])
    return start < end


def lodging(arrival, departure, rate):
    if rate < 0:
        raise ValueError("Invalid rate")
    return night_count(arrival, departure) * rate


def last_night(arrival, departure):
    if not night_count(arrival, departure):
        return None
    return departure - timedelta(days=1)


def extend(departure, extra):
    if extra < 1:
        raise ValueError("Expected at least one night")
    return departure + timedelta(days=extra)


def peak_charge(arrival, departure, peak_dates, surcharge):
    """Charge once for each peak night the guest occupies the cabin."""
    nights = stay_dates(arrival, departure)[:-1]
    return sum(surcharge for night in nights if night in peak_dates)
