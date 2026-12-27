"""Keep the claims in the illustrated walkthrough tied to the software."""
import json
import re
import subprocess
import sys
import unittest
from xml.etree import ElementTree

from bench.demo.readme import ROOT, access, decisions, retry
from bench.demo.tickets import TICKETS, old_test, replay, same_file, share, two_red
from bench.demo.visuals import ASSETS, QUOTES, VISUALS

FILMS = tuple(f"{case}.webp" for case in ("game", "shop", "cleaner", "restaurant", "money"))  # real sessions, see docs/showcase.md
README = (ROOT / "README.md").read_text(encoding="utf-8")


class Walkthrough(unittest.TestCase):
    def test_file_ownership(self):
        self.assertEqual(decisions(), dict(separate=[["spawn", "api"], ["spawn", "ui"]],
                                           shared=[["local", "api"]], running=[["wait", None]],
                                           verified=[["local", "ui"]]))

    def test_direct_request(self):
        runs = access()
        before, after = runs["authorization bypass"], runs["csv"]
        self.assertFalse(before["visible"] or after["visible"])
        self.assertEqual(before["regular"], after["admin"])
        self.assertEqual(before["admin"], after["admin"])
        self.assertEqual(after["regular"], ("403 Forbidden", "Denied"))
        self.assertFalse(before["passed"])
        self.assertTrue(after["passed"])

    def test_retry(self):
        runs = retry()
        self.assertEqual(runs["complete"]["usage"]["total"], 21)
        self.assertEqual(runs["complete"]["timeline"][2]["kind"], "timeout")
        self.assertEqual(runs["gap"]["missing"], 1)
        self.assertIsNone(runs["gap"]["usage"])

    def test_tickets(self):
        run = replay()
        self.assertEqual(run["reported"], dict(total=9, failed=["export_refused"]))
        self.assertEqual(run["fixed"], dict(total=9, failed=[]))
        self.assertEqual(run["files"], ["export.py", "orders.py", "search.py", "signup.py", "tax.py"])
        files = {}
        for ticket in TICKETS:
            files.setdefault(run["owners"][ticket["id"]], []).append(ticket["file"])
        self.assertEqual(files.pop("Agent 5"), ["orders.py", "orders.py"])
        self.assertEqual([len(names) for names in files.values()], [1, 1, 1, 1])
        self.assertEqual(run["owners"]["export"], "Agent 2")

    def test_same_file(self):
        run = same_file()
        lost, kept = run["two_agents"][1], run["one_agent"][1]
        self.assertEqual((lost["total"], lost["failed"]), (9, ["heading"]))
        self.assertIn("<h1>Ordres</h1>", lost["page"])
        self.assertIn("<h1>Orders</h1>", run["two_agents"][0]["page"])
        self.assertEqual((kept["total"], kept["failed"]), (9, []))
        for state in (lost, kept):
            self.assertIn("<p>792</p>", state["page"])

    def test_old_test(self):
        run = old_test()
        broken, repaired = run["broken"], run["repaired"]
        self.assertEqual((broken["status"], repaired["status"]), (1, 0))
        self.assertRegex(broken["output"], r"(?m)^OK .*test_prices$")
        self.assertRegex(broken["output"], r"(?m)^NEW FAIL \[related\] .*test_cart\.py$")
        self.assertIn("TypeError", broken["output"])
        self.assertIn("ran 1 more test file(s) that use the changed code, nothing new fails", repaired["output"])

    def test_two_red_tests(self):
        run = two_red()
        self.assertEqual((run["before"], run["after"]), (["test_tax", "test_search"], ["test_tax", "test_signup"]))
        self.assertEqual((run["found"]["status"], run["repaired"]["status"]), (1, 0))
        self.assertRegex(run["found"]["output"], r"(?m)^OLD FAIL .*test_tax$")
        self.assertRegex(run["found"]["output"], r"(?m)^NEW FAIL .*test_signup$")
        self.assertIn("Result: 1 NEW FAIL", run["found"]["output"])
        self.assertRegex(run["repaired"]["output"], r"(?m)^OLD FAIL .*test_tax$")
        self.assertIn("Result: nothing new fails", run["repaired"]["output"])

    def test_real_session(self):
        runs = [json.loads(line) for line in (ROOT / "docs/session-lanes.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(runs), 6)
        run = sorted(runs, key=lambda r: r["seconds"])[2]
        start, end = min(a["start"] for a in run["agents"]), max(a["end"] for a in run["agents"])
        work = sum(a["end"] - a["start"] for a in run["agents"])
        self.assertEqual([round(v) for v in (start, end - start, work, run["seconds"] - end)], [40, 142, 807, 128])

    def test_at_most_ten_agents(self):
        owners = share([dict(id=n, file=f"{n}.py") for n in range(12)])
        self.assertEqual(len(set(owners.values())), 10)


class Page(unittest.TestCase):
    def test_animations_match_the_replay(self):
        for name, draw in VISUALS.items():
            with self.subTest(name):
                self.assertEqual((ASSETS / name).read_text(encoding="utf-8"), draw().svg())
                ElementTree.parse(ASSETS / name)

    def test_animation_quotes_the_skill(self):
        skill = (ROOT / "skills/forkwing/SKILL.md").read_text(encoding="utf-8")
        for quote in QUOTES:
            self.assertIn(quote, " ".join(skill.split()))

    def test_images_are_small_and_described(self):
        images = re.findall(r'<img src="([^"]+)" width="\d+" alt="([^"]+)">', README)
        badges = re.findall(r'<img src="https://img.shields.io/[^"]+" alt="[^"]+">', README)
        self.assertEqual(len(images) + len(badges), README.count("<img "))
        self.assertLessEqual({source.rsplit("/", 1)[1] for source, _ in images}, {*VISUALS, *FILMS})
        for source, alt in images:
            # A full commit id, so that npm and old releases keep showing the same picture.
            self.assertRegex(source, r"^https://raw\.githubusercontent\.com/redcode9/Forkwing/[0-9a-f]{40,64}/docs/assets/")
            self.assertGreater(len(alt), 80 if not source.endswith("banner.svg") else 0)
            self.assertLess((ASSETS / source.rsplit("/", 1)[1]).stat().st_size, 2_000_000 if source.endswith(".webp") else 40_000)

    def test_printed_output_is_real(self):
        output = subprocess.check_output([sys.executable, "-m", "bench.demo.review"], cwd=ROOT, text=True)
        self.assertIn(f"```text\n{output}```", (ROOT / "bench/demo/README.md").read_text(encoding="utf-8"))

    def test_the_page_is_short_and_about_one_product(self):
        words = re.sub(r"<[^>]+>|\]\([^)]+\)", " ", README).split()
        self.assertLess(len(words), 900)
        self.assertNotRegex(README, r"\b1\.\d+\.\d+\b")  # which release did what belongs in the changelog and the tests

    def test_links_to_files_and_headings_exist(self):
        def anchors(text):
            heads = re.findall(r"^#+ (.+)$", text, re.M)
            return {re.sub(r"[^\w\- ]", "", head.lower()).replace(" ", "-") for head in heads}

        for target in re.findall(r"\]\((?!https?:)([^)]+)\)", README):
            path, _, anchor = target.partition("#")
            file = ROOT / path if path else ROOT / "README.md"
            with self.subTest(target):
                self.assertTrue(file.is_file())
                if anchor:
                    self.assertIn(anchor, anchors(file.read_text(encoding="utf-8")))
