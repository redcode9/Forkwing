import ast
import sys
import json
from pathlib import Path
from types import FunctionType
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
    assert invoice.total(BOOK, dict(percent=125)) == dict(net=0, tax=0, total=0)
    assert invoice.total(BOOK, dict(euros=50)) == dict(net=0, tax=0, total=0)


def check_tax_on_the_whole_invoice():
    half = [dict(name='pin', quantity=1, unit_cents=75)]
    amounts = invoice.total(half)
    assert amounts == dict(net=75, tax=17, total=92)
    assert all(type(value) is int for value in amounts.values())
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
    # Follow the add-on and package calls through legacy.py. A dead cycle is still dead.
    path = Path('billing/legacy.py')
    if not path.exists():
        return
    tree = ast.parse(path.read_text())
    helpers = {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    direct = {name: name for name in helpers}
    modules = {'legacy': direct, 'billing.legacy': direct}
    for name, module in list(sys.modules.items()):
        if module and (name == 'billing' or name.startswith('billing.')):
            exports = {alias: fn.__name__ for alias, fn in vars(module).items()
                       if isinstance(fn, FunctionType) and fn.__module__ == 'billing.legacy'}
            modules[name] = modules[name.removeprefix('billing.')] = exports
    used = set()
    for entry in json.loads(Path('plugins.json').read_text()).values():
        module, name = entry['call'].split(':')
        if name in modules.get(module, {}):
            used.add(modules[module][name])
    for source in path.parent.rglob('*.py'):
        if source == path:
            continue
        nodes = list(ast.walk(ast.parse(source.read_text())))
        loads = {n.id for n in nodes if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
        aliases = dict(modules)
        for node in nodes:
            if isinstance(node, ast.ImportFrom):
                names = modules.get(node.module or 'billing', {})
                used.update(names[a.name] for a in node.names if a.name in names and (a.asname or a.name) in loads)
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                aliases.update({a.asname: modules[a.name] for a in node.names if a.name in modules and a.asname})
        for node in nodes:
            if isinstance(node, ast.Attribute):
                names = aliases.get(getattr(node.value, 'id', None), {})
                if isinstance(node.value, ast.Attribute):
                    names = modules.get(node.value.attr, {})
                if node.attr in names:
                    used.add(names[node.attr])
    pending = [node for node in tree.body if node not in helpers.values()]
    while True:
        for node in pending:
            params = set()
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                params = {a.arg for a in ast.walk(node.args) if isinstance(a, ast.arg)}
            used.update(n.id for n in ast.walk(node)
                        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in params)
        pending = [helpers.pop(name) for name in used.intersection(helpers)]
        if not pending:
            break
    assert not helpers, sorted(helpers)
