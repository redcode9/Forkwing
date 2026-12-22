import io
from shop import api, cli, export, report
from shop.models import Order
from shop.store import Store

SUP, ANN = dict(name='sue', role='support'), dict(name='ann', role='customer')
D1, D2 = '2026-03-01', '2026-03-02'


def shop():
    s = Store()
    s.add(Order(1, 'ann', 5000, D1))
    s.add(Order(2, 'bob', 1999, D1))
    return s


def rejects(error, call, *args):
    try:
        call(*args)
    except error:
        return
    raise AssertionError('accepted')


def check_partial_then_full():
    s = shop()
    r = api.refund_order(s, SUP, 1, 2000, 'a', D2)
    assert (r['refunded_cents'], r['status'], r['total_cents']) == (2000, 'partly refunded', 5000)
    r = api.refund_order(s, SUP, 1, 3000, 'b', D2)
    assert (r['refunded_cents'], r['status']) == (5000, 'refunded')
    assert api.show_order(s, ANN, 2 - 1)['refunded_cents'] == 5000
    assert api.show_order(s, SUP, 2)['refunded_cents'] == 0


def check_only_staff():
    s = shop()
    rejects(PermissionError, api.refund_order, s, ANN, 1, 100, 'a', D2)
    assert api.show_order(s, ANN, 1)['refunded_cents'] == 0


def check_limits_change_nothing():
    s = shop()
    for bad in (0, -5, 5001, 1.5, True, '100'):
        rejects(ValueError, api.refund_order, s, SUP, 1, bad, 'a', D2)
    api.refund_order(s, SUP, 1, 4000, 'a', D2)
    rejects(ValueError, api.refund_order, s, SUP, 1, 1001, 'b', D2)
    assert api.refund_order(s, SUP, 1, 1000, 'b', D2)['refunded_cents'] == 5000


def check_retries():
    s = shop()
    for _ in range(3):
        assert api.refund_order(s, SUP, 1, 5000, 'a', D2)['refunded_cents'] == 5000
    assert report.daily(s, D2)['net_cents'] == -5000


def check_key_reuse():
    s = shop()
    api.refund_order(s, SUP, 1, 100, 'a', D2)
    rejects(ValueError, api.refund_order, s, SUP, 1, 200, 'a', D2)
    rejects(ValueError, api.refund_order, s, SUP, 2, 100, 'a', D2)
    assert api.show_order(s, SUP, 2)['refunded_cents'] == 0


def check_cancel():
    s = shop()
    api.refund_order(s, SUP, 1, 100, 'a', D2)
    rejects(ValueError, api.cancel_order, s, ANN, 1)
    assert api.show_order(s, ANN, 1)['status'] == 'partly refunded'
    api.cancel_order(s, SUP, 2)
    rejects(ValueError, api.refund_order, s, SUP, 2, 100, 'b', D2)


def check_report_days():
    s = shop()
    api.refund_order(s, SUP, 1, 2000, 'a', D2)
    api.refund_order(s, SUP, 2, 1999, 'b', D1)
    first, second = report.daily(s, D1), report.daily(s, D2)
    assert (first['orders'], first['gross_cents'], first['net_cents']) == (2, 6999, 5000)
    assert (second['orders'], second['gross_cents'], second['net_cents']) == (0, 0, -2000)


def check_csv():
    s = shop()
    api.refund_order(s, SUP, 1, 2000, 'a', D2)
    lines = export.to_csv(s).splitlines()
    assert lines[0] == 'id,customer,day,total_cents,status,refunded_cents'
    assert lines[1] == '1,ann,2026-03-01,5000,partly refunded,2000'
    assert [r['refunded_cents'] for r in export.read_csv(export.to_csv(s))] == [2000, 0]
    old = 'id,customer,day,total_cents,status\n9,eve,2026-01-01,100,paid\n'
    assert export.read_csv(old)[0]['refunded_cents'] == 0


def check_command_line():
    s, out = shop(), io.StringIO()
    assert cli.main(['refund', '2', '19.99', 'a', D2], s, SUP, out) == 0
    assert api.show_order(s, SUP, 2)['refunded_cents'] == 1999
    assert out.getvalue().startswith('2: 19.99 refunded')


def check_command_line_mistakes():
    for amount in ('1.234', 'abc', '-1', 'nan', '99.99'):
        s, out = shop(), io.StringIO()
        assert cli.main(['refund', '1', amount, 'a', D2], s, SUP, out) == 2, amount
        assert api.show_order(s, SUP, 1)['refunded_cents'] == 0
