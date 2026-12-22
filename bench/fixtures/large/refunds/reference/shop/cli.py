from . import api, export, report
from .money import cents, euros


def main(argv, store, user, out):
    """Run one command. Return 0, or 2 after a mistake by the caller."""
    try:
        command, *rest = argv
        if command == 'show':
            _show(api.show_order(store, user, int(rest[0])), out)
        elif command == 'cancel':
            _show(api.cancel_order(store, user, int(rest[0])), out)
        elif command == 'refund':
            order, amount, key, day = rest
            _show(api.refund_order(store, user, int(order), cents(amount), key, day), out)
        elif command == 'report':
            found = report.daily(store, rest[0])
            print(f"{found['day']}: {found['orders']} orders, net {euros(found['net_cents'])}", file=out)
        elif command == 'export':
            out.write(export.to_csv(store))
        else:
            raise ValueError('unknown command')
    except (ValueError, IndexError, KeyError, PermissionError) as error:
        print('error:', error, file=out)
        return 2
    return 0


def _show(order, out):
    print(f"{order['id']}: {euros(order['total_cents'])} {order['status']}", file=out)
