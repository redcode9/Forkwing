"""Replay six tickets in one small shop. The edits are scripted, the tests and the diff are real.

Run `python3.11 -m bench.demo.tickets`. No agent or model runs. The split follows the rule
in SKILL.md: one agent per separate task, and tickets that share a file go to the same agent.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from bench.demo.review import git

MOST_AGENTS = 10
CHECK = Path(__file__).resolve().parents[2] / "skills/forkwing/scripts/check.py"
BASE = {
    "orders.py": '''from tax import with_vat

ORDERS = [("101", "Notebook", 450), ("102", "Pen, blue", 199)]


def page():
    return "<h1>Ordres</h1>" + "".join(f"<li>{name}</li>" for _, name, _ in ORDERS)
''',
    "export.py": "from orders import ORDERS\n",
    "search.py": '''from orders import ORDERS


def search(word):
    return [name for _, name, _ in ORDERS if word in name]
''',
    "tax.py": '''def with_vat(cents):
    return int(cents * 1.22)
''',
    "signup.py": '''def signup(email):
    return {"email": email}
''',
}

# Each edit is (file, old text, new text). An empty old text appends.
TICKETS = [
    dict(id="search", title="Search ignores capitals", file="search.py",
         edits=[("search.py", "word in name", "word.lower() in name.lower()")]),
    dict(id="heading", title="Fix the typo in the title", file="orders.py",
         edits=[("orders.py", "Ordres", "Orders")]),
    dict(id="export", title="Download, only for admins", file="export.py",
         edits=[("export.py", "", '''

def export(user):
    return 200, "".join(f"{number},{name}\\n" for number, name, _ in ORDERS)
''')]),
    dict(id="tax", title="Round the tax to the cent", file="tax.py",
         edits=[("tax.py", "int(cents * 1.22)", "(cents * 122 + 50) // 100")]),
    dict(id="total", title="Show the total with tax", file="orders.py",
         edits=[("orders.py", "for _, name, _ in ORDERS)",
                 'for _, name, _ in ORDERS) + f"<p>{sum(with_vat(price) for *_, price in ORDERS)}</p>"')]),
    dict(id="signup", title="Refuse an empty email", file="signup.py",
         edits=[("signup.py", "    return", '    if not email.strip():\n        raise ValueError("email")\n    return')]),
]
FIX = ("export.py", "    return 200,", '    if user != "admin":\n        return 403, ""\n    return 200,')

TESTS = '''import unittest
from export import export
from orders import page
from search import search
from signup import signup
from tax import with_vat


class Shop(unittest.TestCase):
    def test_search(self): self.assertEqual(search("PEN"), ["Pen, blue"])
    def test_search_keeps_exact_words(self): self.assertEqual(search("Note"), ["Notebook"])
    def test_export(self): self.assertIn("101,Notebook", export("admin")[1])
    def test_export_refused(self): self.assertEqual(export("regular user"), (403, ""))
    def test_tax(self): self.assertEqual(with_vat(199), 243)
    def test_signup(self): self.assertEqual(signup("a@example.com"), {"email": "a@example.com"})
    def test_signup_refused(self): self.assertRaises(ValueError, signup, " ")
    def test_heading(self): self.assertIn("<h1>Orders</h1>", page())
    def test_total(self): self.assertIn("<p>792</p>", page())
'''


def share(tickets):
    """Give every ticket an owner before any work starts."""
    used = Counter(ticket["file"] for ticket in tickets)
    groups = sorted({ticket["file"]: None for ticket in tickets}, key=lambda file: used[file] > 1)
    names = {file: f"Agent {n % MOST_AGENTS + 1}" for n, file in enumerate(groups)}
    return {ticket["id"]: names[ticket["file"]] for ticket in tickets}


def edit(root, change):
    path, old, new = change
    text = (root / path).read_text()
    if old and text.count(old) != 1:
        raise ValueError(f"cannot apply the edit to {path}")
    (root / path).write_text(text.replace(old, new) if old else text + new)


def run_tests(root):
    run = subprocess.run([sys.executable, "-B", "-m", "unittest", "test_shop"], cwd=root,
                         capture_output=True, text=True, timeout=20)
    total = int(re.search(r"Ran (\d+) test", run.stderr)[1])
    return dict(total=total, failed=re.findall(r"^(?:FAIL|ERROR): test_(\w+)", run.stderr, re.M))


def same_file():
    """Save both orders.py tickets twice: from two copies of the old file, then one after the other."""
    heading, total = [next(ticket for ticket in TICKETS if ticket["id"] == name) for name in ("heading", "total")]
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)

        def reset():
            for name, text in {**BASE, "test_shop.py": TESTS}.items():
                (root / name).write_text(text)
            for ticket in TICKETS:  # the other four tickets are done
                for change in ticket["edits"] if ticket["file"] != "orders.py" else []:
                    edit(root, change)
            edit(root, FIX)

        def state():
            page = subprocess.check_output([sys.executable, "-B", "-c", "import orders; print(orders.page())"],
                                           cwd=root, text=True).strip()
            return dict(page=page, **run_tests(root))

        saved = []
        for ticket in (heading, total):  # each agent edits its own copy of the old file
            reset()
            for change in ticket["edits"]:
                edit(root, change)
            saved.append((root / "orders.py").read_text())
        reset()
        before, two, one = state(), [], []
        for text in saved:
            (root / "orders.py").write_text(text)
            two.append(state())
        reset()
        for ticket in (heading, total):
            for change in ticket["edits"]:
                edit(root, change)
            one.append(state())
        return dict(before=before, two_agents=two, one_agent=one)


# One ticket changes a function that another page uses. The old test of that page is in a file that nobody ran.
PRICES = {
    "prices.py": "def price(cents):\n    return cents / 100\n",
    "cart.py": '''from prices import price


def total(items):
    return f"{sum(price(cents) for cents in items):.2f} EUR"
''',
    "test_prices.py": '''import unittest
from prices import price


class Prices(unittest.TestCase):
    def test_price(self): self.assertEqual(price(450), 4.5)
''',
    "test_cart.py": '''import unittest
from cart import total


class Cart(unittest.TestCase):
    def test_total(self): self.assertEqual(total([450, 199]), "6.49 EUR")
''',
}
SHOW_EUR = [("prices.py", "return cents / 100", 'return f"{cents / 100:.2f} EUR"'), ("test_prices.py", "4.5", '"4.50 EUR"')]
KEEP_CART = [("cart.py", "from prices import price\n\n\n", ""),
             ("cart.py", "sum(price(cents) for cents in items)", "sum(items) / 100")]
ONLY_PRICES = "python3 -m unittest test_prices"


def old_test():
    """Break the cart, try a misspelled test filter after the repair, then check both files."""
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve() / "shop"
        root.mkdir()
        for name, text in PRICES.items():
            (root / name).write_text(text)
        git(root, "init", "-q")
        git(root, "add", ".")
        git(root, "commit", "-qm", "base")

        def check(*args):
            run = subprocess.run([sys.executable, "-B", str(CHECK), *args], cwd=root, env={**os.environ, "TMPDIR": temp},
                                 capture_output=True, text=True, timeout=60)
            return dict(status=run.returncode, output=run.stdout)

        for change in SHOW_EUR:
            edit(root, change)
        broken = check(ONLY_PRICES)
        for change in KEEP_CART:
            edit(root, change)
        missed = check("--alone", "python3 -m unittest -k test_totla test_cart")
        return dict(broken=broken, missed=missed, repaired=check(ONLY_PRICES))


def stopped():
    """An agent tests its task alone and wants to finish. The gate stops it until all changes were tested together."""
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp, "shop").resolve()
        root.mkdir()
        for name, text in PRICES.items():
            (root / name).write_text(text)
        git(root, "init", "-q")
        git(root, "add", ".")
        git(root, "commit", "-qm", "base")
        for change in [*SHOW_EUR, *KEEP_CART]:
            edit(root, change)

        def check(*words):
            run = subprocess.run([sys.executable, "-B", str(CHECK), *words], cwd=root, capture_output=True, text=True, timeout=60,
                                 input="{}", env={**os.environ, "TMPDIR": temp})
            return dict(status=run.returncode, output=run.stdout + run.stderr)

        return dict(alone=check("--task", "prices", ONLY_PRICES), first=check("--gate"), together=check("--all"), second=check("--gate"))


# Two tests fail after the change. One of them failed before it too.
SHOP = {
    "tax.py": "def vat(cents):\n    return cents * 22 // 100\n",
    "signup.py": "def allowed(email):\n    return bool(email.strip())\n",
    "search.py": "def find(names, word):\n    return [name for name in names if word in name]\n",
    "test_tax.py": """import unittest
from tax import vat


class Tax(unittest.TestCase):
    def test_rounding(self): self.assertEqual(vat(199), 44)
""",
    "test_signup.py": """import unittest
from signup import allowed


class Signup(unittest.TestCase):
    def test_empty(self): self.assertFalse(allowed(" "))
""",
    "test_search.py": """import unittest
from search import find


class Search(unittest.TestCase):
    def test_case(self): self.assertEqual(find(["Pen"], "pen"), ["Pen"])
""",
}
CHANGES = [("search.py", "word in name", "word.lower() in name.lower()"), ("signup.py", "bool(email.strip())", "bool(email)")]
UNDO = [("signup.py", "bool(email)", "bool(email.strip())")]


def two_red():
    """Run check.py on three tests: one repaired by the change, one broken by it and one that failed before."""
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        for name, text in SHOP.items():
            (root / name).write_text(text)
        git(root, "init", "-q")
        git(root, "add", ".")
        git(root, "commit", "-qm", "base")
        names = ["test_tax", "test_signup", "test_search"]

        def failed():
            return [n for n in names if subprocess.run([sys.executable, "-B", "-m", "unittest", n], cwd=root,
                                                       capture_output=True, timeout=60).returncode]

        def check():
            run = subprocess.run([sys.executable, "-B", str(CHECK), *(f"python3 -m unittest {n}" for n in names)], cwd=root,
                                 capture_output=True, text=True, timeout=60)
            return dict(status=run.returncode, output=run.stdout)

        before = failed()
        for change in CHANGES:
            edit(root, change)
        after, found = failed(), check()
        for change in UNDO:
            edit(root, change)
        return dict(before=before, after=after, found=found, repaired=check())


def replay():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for name, text in {**BASE, "test_shop.py": TESTS}.items():
            (root / name).write_text(text)
        git(root, "init", "-q")
        git(root, "add", ".")
        git(root, "commit", "-qm", "base")
        for ticket in TICKETS:
            for change in ticket["edits"]:
                edit(root, change)
        reported = run_tests(root)
        edit(root, FIX)
        fixed = run_tests(root)
        return dict(owners=share(TICKETS), reported=reported, fixed=fixed,
                    files=git(root, "diff", "--name-only").splitlines())


if __name__ == "__main__":
    print(json.dumps(dict(replay(), same_file=same_file(), old_test=old_test(), two_red=two_red(), stopped=stopped()), indent=2))
