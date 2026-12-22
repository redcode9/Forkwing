import csv
import io

from .invoice import total


def to_csv(invoices):
    """Each invoice is dict(number, lines, voucher)."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(('invoice', 'net EUR', 'total EUR'))
    for item in invoices:
        found = total(item['lines'], item.get('voucher'))
        writer.writerow((item['number'], *(f'{found[k] // 100}.{found[k] % 100:02}' for k in ('net', 'total'))))
    return out.getvalue()
