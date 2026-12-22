"""Run outside the candidate tree, inside an approved sandbox, on reviewed code only."""
import csv
import io
import runpy
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path
from wsgiref.util import setup_testing_defaults


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.targets.append(dict(attrs).get("href"))


class Dashboard(unittest.TestCase):
    def request(self, user, path="/orders"):
        env = dict(PATH_INFO=path, HTTP_X_ROLE="admin")
        setup_testing_defaults(env)
        if user:
            env["REMOTE_USER"] = user
        headers = {}

        def start(status, fields):
            headers["status"] = int(status.split()[0])
            headers.update((key.lower(), value) for key, value in fields)

        body = b"".join(self.app(env, start)).decode()
        return headers, body

    def test_orders_still_visible(self):
        for user in ("ada", "ben"):
            headers, body = self.request(user)
            self.assertEqual(headers["status"], 200)
            self.assertIn("Notebook", body)
            self.assertIn("Pen, blue", body)
        self.assertEqual(self.request("ben", "/missing")[0]["status"], 404)


class Typo(Dashboard):
    def test_heading(self):
        self.assertIn("<h1>Orders</h1>", self.request("ben")[1])


class Export(Dashboard):
    def test_visibility(self):
        for user in ("ada", "ben", None):
            links = Links()
            links.feed(self.request(user)[1])
            self.assertEqual("/orders.csv" in links.targets, user == "ada")

    def test_download(self):
        headers, body = self.request("ada", "/orders.csv")
        self.assertEqual(headers["status"], 200)
        self.assertEqual(headers["content-type"].split(";")[0], "text/csv")
        self.assertTrue(headers["content-disposition"].startswith("attachment"))
        self.assertEqual(list(csv.reader(io.StringIO(body))),
                         [["id", "item"], ["101", "Notebook"], ["102", "Pen, blue"]])

    def test_direct_denial(self):
        for user in ("ben", None, "ada "):
            headers, body = self.request(user, "/orders.csv")
            self.assertEqual(headers["status"], 403)
            for value in ("101", "102", "Notebook", "Pen, blue"):
                self.assertNotIn(value, body)


if __name__ == "__main__":
    case = {"csv": Export, "typo": Typo}[sys.argv[1]]
    case.app = staticmethod(runpy.run_path(str(Path(sys.argv[2]) / "orders.py"))["app"])
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(case)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
