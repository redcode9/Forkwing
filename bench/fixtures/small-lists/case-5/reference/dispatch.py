"""One outgoing collection, keyed by the raw scanner value."""

from labels import batch, tracking_text


class Collection:
    def __init__(self):
        self.pending = {}
        self.sent = {}

    def add(self, parcel):
        key = parcel.tracking
        if key in self.pending or key in self.sent:
            raise ValueError("already scanned")
        self.pending[key] = parcel

    def remove(self, tracking):
        return self.pending.pop(tracking)

    def labels(self):
        return batch(self.pending.values())

    def send(self, tracking):
        parcel = self.remove(tracking)
        self.sent[tracking] = parcel
        return tracking_text(tracking)

    def release(self, zone):
        keys = [
            key for key, parcel in self.pending.items()
            if parcel.zone == zone
        ]
        return [self.send(key) for key in keys]

    def pending_weight(self):
        return sum(parcel.grams for parcel in self.pending.values())

    def spent(self):
        return sum(parcel.cost for parcel in self.sent.values())

    def outstanding(self):
        return list(self.pending)
