import csv
import io

from .models import Order

COLUMNS = ('id', 'customer', 'day', 'total_cents', 'status')


def to_csv(store):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(COLUMNS)
    for o in store.all():
        writer.writerow([o.id, o.customer, o.day, o.total_cents, o.status])
    return out.getvalue()


def read_csv(text):
    """Return one dict per order."""
    rows = list(csv.reader(io.StringIO(text)))[1:]
    return [dict(id=int(r[0]), customer=r[1], day=r[2], total_cents=int(r[3]), status=r[4]) for r in rows]
