import csv
import io

from .legacy import add_vat, to_euros


def to_csv(invoices):
    """Each invoice is dict(number, lines, voucher)."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(('invoice', 'net EUR', 'total EUR'))
    for item in invoices:
        net = sum(line['quantity'] * to_euros(line['unit_cents']) for line in item['lines'])
        writer.writerow((item['number'], f'{net:.2f}', f'{add_vat(net):.2f}'))
    return out.getvalue()
