"""Fixed-width thermal printer helpers."""

from postage import charge


def tracking_text(code, *, separator="-"):
    compact = code.replace(" ", "").upper()
    return separator.join(compact[i:i + 4] for i in range(0, len(compact), 4))


def recipient_line(name):
    return " ".join(name.split()).upper()


def stamp(grams, zone):
    return f"{zone.upper()} {grams}g / {charge(grams, zone)}c"


def address(parcel):
    return "\n".join([
        tracking_text(parcel.tracking),
        recipient_line(parcel.recipient),
        stamp(parcel.grams, parcel.zone),
    ])


def return_stub(parcel):
    return f"{tracking_text(parcel.tracking)} {parcel.cost}c"


def batch(parcels):
    return "\f".join(address(parcel) for parcel in parcels)


def index_cards(parcels):
    return sorted(
        (recipient_line(p.recipient), tracking_text(p.tracking))
        for p in parcels
    )
