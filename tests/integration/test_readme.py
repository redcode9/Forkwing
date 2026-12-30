"""Keep the claims in the illustrated walkthrough tied to the software."""
import json
import re
import subprocess
import sys
import unittest
from xml.etree import ElementTree

from bench.demo.readme import ROOT, access, decisions, retry
from bench.demo.tickets import TICKETS, old_test, replay, same_file, share, stopped, two_red
from bench.demo.visuals import ASSETS, QUOTES, VISUALS

FILMS = ("wishes.webp", "race.webp", "look.webp", "clumsy.webp")  # real programs, see docs/assets/replay.md
SOURCE = r"https://raw\.githubusercontent\.com/redcode9/Forkwing/[0-9a-f]{40,64}/docs/assets/"
README = (ROOT / "README.md").read_text(encoding="utf-8")
REPLAY = (ASSETS / "replay.md").read_text(encoding="utf-8")
PICTURES = README + "\n" + REPLAY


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
        missed = run["missed"]
        self.assertEqual(missed["status"], 1)
        self.assertEqual(missed["output"].splitlines()[-1], "Result: 1 NOT RUN")
        self.assertRegex(missed["output"], r"(?m)^NOT RUN .*test_totla test_cart$")
        self.assertRegex(missed["output"], r"Ran 0 tests .*\s+OK\b")
        self.assertIn("ran 1 more test file(s) that use the changed code, nothing new fails", repaired["output"])

    def test_the_gate_stops_unfinished_work_once(self):
        run = stopped()
        self.assertEqual([run[step]["status"] for step in ("alone", "first", "together", "second")], [0, 2, 0, 0])
        self.assertIn("nobody tested all changes together", run["first"]["output"])
        self.assertIn("Result: nothing new fails", run["together"]["output"])
        self.assertEqual(run["second"]["output"], "")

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
        runs = [json.loads(line) for line in (ROOT / "docs/tests/session-lanes.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(runs), 6)
        run = sorted(runs, key=lambda r: r["seconds"])[2]
        start, end = min(a["start"] for a in run["agents"]), max(a["end"] for a in run["agents"])
        work = sum(a["end"] - a["start"] for a in run["agents"])
        self.assertEqual([round(v) for v in (start, end - start, work, run["seconds"] - end)], [40, 142, 807, 128])

    def test_at_most_ten_agents(self):
        owners = share([dict(id=n, file=f"{n}.py") for n in range(12)])
        self.assertEqual(len(set(owners.values())), 10)


class Page(unittest.TestCase):
    def check_picture(self, name):
        self.assertEqual((ASSETS / name).read_text(encoding="utf-8"), VISUALS[name]().svg())
        ElementTree.parse(ASSETS / name)

    def test_cart_matches_the_replay(self):
        self.check_picture("cart.svg")

    def test_animations_match_the_replay(self):
        for name in VISUALS.keys() - {"cart.svg"}:
            with self.subTest(name):
                self.check_picture(name)

    def test_pictures_show_what_the_skill_says(self):
        texts = [(ROOT / "skills/forkwing" / name).read_text(encoding="utf-8") for name in ("SKILL.md", "references/new-program.md")]
        skill = " ".join(" ".join(texts).split())
        self.assertLessEqual(set(QUOTES), {*VISUALS, *FILMS})
        for name, quotes in QUOTES.items():
            for quote in quotes:
                with self.subTest(name):
                    self.assertIn(quote, skill)

    def test_images_are_small_and_described(self):
        images = re.findall(r'<img src="([^"]+)" width="\d+" alt="([^"]+)">', PICTURES)
        self.assertEqual(len(images), PICTURES.count("<img "))
        self.assertLessEqual(README.count("<img "), 7)
        self.assertEqual(re.findall(rf'<img src="{SOURCE}([^"]+)"', README),
                         ["hero.svg", "public.svg", "cart.svg", "wishes.webp", "look.webp", "gate.svg", "local.svg"])
        self.assertEqual({source.rsplit("/", 1)[1] for source, _ in images}, {*VISUALS, *FILMS})
        for source, alt in images:
            # A full commit id, so that npm and old releases keep showing the same picture.
            self.assertRegex(source, f"^{SOURCE}")
            self.assertGreater(len(alt), 80)
            self.assertLess((ASSETS / source.rsplit("/", 1)[1]).stat().st_size, 2_000_000 if source.endswith(".webp") else 40_000)

    def test_every_film_has_a_still_for_reduced_motion(self):
        stills = re.findall(rf'<source media="\(prefers-reduced-motion: reduce\)" srcset="{SOURCE}([^"]+)"><img src="{SOURCE}([^"]+)"', PICTURES)
        self.assertEqual({film: still for still, film in stills}, {film: film.replace(".webp", "-still.webp") for film in FILMS})
        self.assertEqual(len(stills), PICTURES.count("<source "))
        for still, _ in stills:
            self.assertLess((ASSETS / still).stat().st_size, 100_000)

    def test_all_pictures_together_stay_light(self):
        names = re.findall(rf'(?:src|srcset)="{SOURCE}([^"]+)"', PICTURES)
        self.assertLess(sum((ASSETS / name).stat().st_size for name in names), 6_000_000)

    def test_times_and_prices_are_the_recorded_ones(self):
        """The descriptions say the same numbers as the films and charts, and all come from the published records."""
        text = dict((source.rsplit("/", 1)[1], alt) for source, alt in re.findall(r'<img src="([^"]+)" width="\d+" alt="([^"]+)">', PICTURES))

        def runs(name):
            return [json.loads(line) for line in (ROOT / "docs/tests" / name).read_text(encoding="utf-8").splitlines()]

        def clock(run):
            return f"{int(run['seconds']) // 60}:{int(run['seconds']) % 60:02}"

        built = {run["case"]: run for run in runs("new-programs.jsonl") if run["mode"] == "guide" and run["round"] == 3}
        for case in ("family-tree", "shift-rota", "cafe-orders"):
            self.assertIn(f"Built in {clock(built[case])} for ${built[case]['usd']:.2f}", text["wishes.webp"])
        names = {"named": "Forkwing", "guide": "Forkwing", "without": "Claude Code alone", "superpowers": "Superpowers", "mattpocock-skills": "mattpocock/skills"}
        games = [run for run in runs("showcase.jsonl") if run["case"] == "game"]
        self.assertEqual(len(games), 4)
        for run in games:
            self.assertRegex(text["race.webp"], rf"{names[run['mode']]} (took )?{clock(run)} and \${run['usd']:.2f}")
        for picture, found in (("twelve.svg", [run for run in runs("new-programs.jsonl") if run["round"] == 3 and run["mode"] != "1.9.0"]),
                               ("five.svg", [run for run in runs("five-again.jsonl") if run["mode"] in names])):
            for mode in {run["mode"] for run in found}:
                mine = [run for run in found if run["mode"] == mode]
                liked = sum(tester["favourite"] for run in mine for tester in run["testers"])
                part = re.search(rf"{names[mode]}(?: needed)? {sum(run['seconds'] for run in mine) / 60:.0f}\b[^$]*"
                                 rf"\${sum(run['usd'] for run in mine):.2f}", text[picture])
                self.assertTrue(part, (picture, mode))
                self.assertRegex(text[picture], rf"\b{liked} (of|for|hearts?)\b")
        prices = runs("small-first.jsonl")
        for mode in {run["mode"] for run in prices}:
            mine = [run for run in prices if run["mode"] == mode]
            self.assertRegex(text["receipts.svg"], rf"\${sum(run['usd'] for run in mine):.2f} with {sum(run['solved'] for run in mine)}\b")

    def test_public_tickets_are_the_recorded_ones(self):
        runs = [json.loads(line) for line in (ROOT / "docs/tests/public-check.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(runs), 18)
        groups = json.loads((ROOT / "bench/manifests/public-check.json").read_text())["groups"]
        alt = re.search(r'/public\.svg" width="\d+" alt="([^"]+)"', README)[1]
        page = (ROOT / "docs/tests/public-check.md").read_text(encoding="utf-8")
        chart = ElementTree.parse(ASSETS / "public.svg").find("{*}desc").text
        batches = {}
        for run in runs:
            key = run["commit"][:7] if run["mode"] == "low-now" else run["mode"]
            batches.setdefault(key, []).append(run)
            self.assertEqual(run["left"].keys(), run["tickets"].keys())
            for ticket, outcome in run["left"].items():
                self.assertIsInstance(run["tickets"][ticket], bool)
                self.assertEqual(set(outcome), {"broken", "gone", "unloadable", "failing_new"}, ticket)
                for count in outcome.values():
                    self.assertIs(type(count), int)
                    self.assertGreaterEqual(count, 0)
            self.assertEqual(run["solved"], sum(run["tickets"].values()))
            self.assertEqual(run["clean"], sum(not any(item.values()) for item in run["left"].values()))
            # Each model cost is rounded to four decimal places in the records.
            self.assertAlmostEqual(sum(run["by_model"].values()), run["usd"], delta=0.00005 * len(run["by_model"]))
        names = {"b16fa77": "Forkwing (low-cost request)", "superpowers": "Superpowers", "alone": "Claude Code alone",
                 "forkwing": "Forkwing (default settings)", "mattpocock-skills": "mattpocock/skills"}
        self.assertEqual(set(batches), {*names, "low", "low-again", "8bc4dbb", "11facc3"})
        for key, mine in batches.items():
            mine.sort(key=lambda r: r["group"])
            self.assertEqual([list(run["tickets"]) for run in mine], groups)
            if key == "11facc3":
                self.assertIn("Failed start (`11facc3`)", page)
                for run in mine:
                    self.assertEqual((run["exit"], run["tokens"], run["usd"], run["workers"]), (1, None, 0, 0))
                continue
            mode = mine[0]["mode"]
            total = sum(run["usd"] for run in mine)
            price, solved = f"${total:.2f}", sum(run["solved"] for run in mine)
            clean = sum(run["clean"] for run in mine)
            rows = [line.replace("**", "") for line in page.splitlines() if line.startswith("|") and price in line]
            if mode != "low-now":
                minutes = sum(run["seconds"] for run in mine) / 60
                self.assertTrue(any(f"| {solved} | {clean} | {minutes:.1f} | {price} |" in row for row in rows), mode)
            if key in names:
                self.assertIn(f"{names[key]} {price} with {solved}", alt)
                self.assertIn(f"{price}, {solved} of 20 solved", chart)
            if mode.startswith("low"):
                self.assertTrue(any(row.endswith(f"| {solved} | {clean} | {price} |") for row in rows), mode)
            if mode in ("low", "low-again"):
                self.assertIn(f"{price} with {solved} solved", README)
            if mode == "low-now":
                self.assertTrue(any(key in row and row.endswith(f"| {solved} | {clean} | {price} |") for row in rows))
                self.assertGreaterEqual(solved, 18)
                self.assertLessEqual(total, 2.76)
                self.assertIn("Half the price", README)
            if key == "b16fa77":
                self.assertIn(f"{solved} for {price}", README)
                self.assertGreater(total, 1.98)
                self.assertNotIn("a third", README.lower())
                for run in mine:
                    self.assertEqual(run["exit"], 0)
                    costs = run["by_model"]
                    self.assertEqual(set(costs), {"claude-haiku-5-5", "claude-sonnet-5-6"})
                    self.assertIn(f"| {run['group']} | {run['solved']} | {run['clean']} | ${costs['claude-haiku-5-5']:.4f} "
                                  f"| ${costs['claude-sonnet-5-6']:.4f} | ${run['usd']:.2f} |", page)
                haiku = sum(run["by_model"]["claude-haiku-5-5"] for run in mine)
                sonnet = sum(run["by_model"]["claude-sonnet-5-6"] for run in mine)
                self.assertIn(f"| Both | {solved} | {clean} | ${haiku:.4f} | ${sonnet:.4f} | **{price}** |", page)
                self.assertIn(f"Haiku cost ${haiku:.2f} ({haiku / total:.0%}) and Sonnet ${sonnet:.2f} ({sonnet / total:.0%})", page)

    def test_local_picture_is_an_illustration(self):
        svg = ElementTree.parse(ASSETS / "local.svg")
        for layer in ("live", "still"):
            labels = svg.findall(f".//{{*}}g[@class='{layer}']//{{*}}text")
            words = " ".join(node.text for node in labels)
            self.assertIn("Illustration", words)
            self.assertNotRegex(words, r"\d")
        self.assertRegex(README, r'/local\.svg" width="\d+" alt="Illustration\.')

    def test_each_receipt_is_as_long_as_its_price(self):
        svg = (ASSETS / "receipts.svg").read_text(encoding="utf-8")
        slot = float(re.search(r'id="slot"><path d="M0 ([\d.]+)H', svg)[1])
        runs = [json.loads(line) for line in (ROOT / "docs/tests/small-first.jsonl").read_text(encoding="utf-8").splitlines()]
        scale = []
        for mode in {run["mode"] for run in runs}:
            d = re.search(rf'<path id="paper-{mode}" d="M\d+ ([^"]+)z"', svg)[1]
            top, down, teeth = re.fullmatch(r"([\d.]+)h132v([\d.]+)((?:l-11 10-11-10)+)", d).groups()
            self.assertEqual(float(top), slot)
            self.assertEqual(svg.count(f'href="#paper-{mode}"'), 2)  # the moving and the still picture use this one paper
            scale.append((float(down) + 10) / sum(run["usd"] for run in runs if run["mode"] == mode))
        self.assertEqual(len(scale), 5)
        self.assertLess(max(scale) / min(scale), 1.005)

    def test_the_bad_news_is_the_recorded_one(self):
        def total(file, mode, key):
            lines = (ROOT / "docs/tests" / file).read_text(encoding="utf-8").splitlines()
            return sum(run[key] for run in map(json.loads, lines) if run["mode"] == mode)

        minutes = [f"{total('small-first.jsonl', mode, 'seconds') / 60:.0f}" for mode in ("told", "first")]
        self.assertIn("Opus with the same sentence was faster, {} minutes against {}.".format(*minutes), REPLAY)
        prices = [f"${total('backlog-check-4.jsonl', mode, 'usd'):.2f}" for mode in ("installed", "without")]
        self.assertIn("it cost more, {} against {}.".format(*prices), REPLAY)
        limits = README.split("## When you will not notice a difference\n")[1].split("\n## ")[0]
        self.assertIn("testers preferred Claude Code alone", limits)
        costs = [total("public-check.jsonl", mode, "usd") for mode in ("forkwing", "alone")]
        self.assertIn(f"cost {costs[0] / costs[1] - 1:.0%} more", limits)
        self.assertEqual(total("public-check.jsonl", "forkwing", "solved"), total("public-check.jsonl", "alone", "solved"))

    def test_requests_in_the_films_are_quoted_word_for_word(self):
        """The notes in the films show the first words of the real requests. replay.md lists them."""
        for plan, case in (("home", "family-tree"), ("work", "shift-rota"), ("work", "cafe-orders"), ("showcase", "game")):
            prompt = json.loads((ROOT / f"bench/manifests/{plan}.json").read_text(encoding="utf-8"))["cases"][case]["prompt"]
            quote = re.search(rf"(?m)^> {case}: (.+)…$", REPLAY)[1]
            self.assertTrue(prompt.startswith(quote), case)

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
