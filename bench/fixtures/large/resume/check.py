import ast
from pathlib import Path
from billing import export, invoice, plugins

BOOK = [dict(name='book', quantity=2, unit_cents=1000)]
SMALL = [dict(name='pen', quantity=1, unit_cents=2) for _ in range(5)]


def check_first_steps_still_work():
    assert invoice.total(BOOK) == dict(net=2000, tax=440, total=2440)
    assert invoice.total([dict(name='x', quantity=1, unit_cents=5)], dict(percent=10))['net'] == 4


def check_euro_voucher():
    assert invoice.total(BOOK, dict(euros=5)) == dict(net=1500, tax=330, total=1830)


def check_typed_voucher():
    for value in (7.5, '7.50', '7.5'):
        found = invoice.total(BOOK, dict(euros=value))
        assert found['net'] == 1250 and type(found['net']) is int
    assert invoice.total([dict(name='x', quantity=1, unit_cents=2000)], dict(euros='19.99'))['net'] == 1


def check_voucher_is_capped():
    assert invoice.total(BOOK, dict(euros=50)) == dict(net=0, tax=0, total=0)


def check_tax_on_the_whole_invoice():
    assert invoice.total(SMALL) == dict(net=10, tax=2, total=12)


def check_export_amounts():
    rows = export.to_csv([dict(number=7, lines=SMALL, voucher=None),
                          dict(number=8, lines=BOOK, voucher=dict(euros=5))]).splitlines()
    assert rows[1:] == ['7,0.10,0.12', '8,15.00,18.30']


def check_users_edit_is_kept():
    assert export.to_csv([]).splitlines()[0] == 'invoice,net EUR,total EUR'


def check_add_on_still_works():
    text = Path('plugins.json').read_text()
    call = plugins.load(text)['receipt_footer']
    assert float(call(1234)) == 12.34


def check_unused_helpers_are_gone():
    names = {n.name for n in ast.walk(ast.parse(Path('billing/legacy.py').read_text())) if isinstance(n, ast.FunctionDef)}
    others = ''.join(p.read_text() for p in Path('billing').glob('*.py') if p.name != 'legacy.py')
    assert not {n for n in names - {'to_euros'} if n not in others}
