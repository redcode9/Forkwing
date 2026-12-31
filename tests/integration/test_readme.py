"""The pages stay short, their links work and their numbers agree."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = r"https://raw\.githubusercontent\.com/redcode9/Forkwing/[0-9a-f]{40,64}/docs/assets/"
PAGES = {name: (ROOT / name).read_text(encoding="utf-8") for name in
         ("README.md", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md", "docs/install.md", "docs/how-it-works.md", "docs/results.md")}
README, RESULTS = PAGES["README.md"], PAGES["docs/results.md"]


class Pages(unittest.TestCase):
    def test_the_page_is_short_and_about_one_product(self):
        words = re.sub(r"<[^>]+>|\]\([^)]+\)", " ", README).split()
        self.assertLess(len(words), 900)
        self.assertNotRegex(README, r"\b1\.\d+\.\d+\b")  # which release did what belongs in the changelog

    def test_pictures_are_pinned_and_described(self):
        images = re.findall(r'<img src="([^"]+)" width="\d+" alt="([^"]+)">', README)
        self.assertEqual(len(images), README.count("<img "))
        # A full commit id, so that npm and old releases keep showing the same picture.
        self.assertEqual([re.fullmatch(SOURCE + r"([^/]+)", source)[1] for source, _ in images],
                         ["hero.svg", "cart.svg", "wishes.webp", "public.svg"])
        for _, alt in images:
            self.assertGreater(len(alt), 80)
        self.assertRegex(README, rf'<source media="\(prefers-reduced-motion: reduce\)" srcset="{SOURCE}wishes-still\.webp">')

    def test_links_to_files_and_headings_exist(self):
        def anchors(text):
            return {re.sub(r"[^\w\- ]", "", head.lower()).replace(" ", "-") for head in re.findall(r"^#+ (.+)$", text, re.M)}

        for page, text in PAGES.items():
            for target in re.findall(r"\]\((?!https?:)([^)\s]+)\)", text):
                path, _, anchor = target.partition("#")
                file = (ROOT / page).parent / path if path else ROOT / page
                with self.subTest(page=page, target=target):
                    self.assertTrue(file.is_file())
                    if anchor:
                        self.assertIn(anchor, anchors(file.read_text(encoding="utf-8")))

    def test_the_pages_give_the_same_numbers(self):
        rows = {name: (solved, price) for name, solved, price in
                re.findall(r"^\| ([^|]+?) \| (\d+) \| (\$[\d.]+) \|$", RESULTS.replace("**", ""), re.M)}
        self.assertEqual(rows, {"Forkwing, asked to save money": ("20", "$2.08"), "Superpowers": ("20", "$4.94"),
                                "Claude Code alone": ("19", "$5.52"), "Forkwing": ("19", "$6.04"), "mattpocock/skills": ("20", "$9.08")})
        alt = re.search(r'/public\.svg" width="\d+" alt="([^"]+)"', README)[1]
        for solved, price in rows.values():
            self.assertRegex(alt, rf"\{price} with {solved}\b")
        cheap, alone, normal = rows["Forkwing, asked to save money"], rows["Claude Code alone"], rows["Forkwing"]
        self.assertIn("{} for {}".format(*cheap), README)
        self.assertIn("{} for {}".format(*alone), README)
        self.assertIn(f"cost {float(normal[1][1:]) / float(alone[1][1:]) - 1:.0%} more", README)
        for text in ("$1.77 with 19 solved to $5.68 with 20 solved", "17 of 24|17 times out of 24", "20 of 30", "19 of 40"):
            for page in (README, RESULTS):
                self.assertTrue(any(part in page for part in text.split("|")), text)

    def test_the_pictures_show_what_the_skill_says(self):
        skill = " ".join(" ".join((ROOT / "skills/forkwing" / name).read_text(encoding="utf-8") for name in ("SKILL.md", "references/new-program.md")).split())
        for quote in ("Start one per group in one message", "Put tasks together if they share a file",
                      "add and run one test that checks both changes together.", "It repeats saved commands and tests callers.",
                      "Read the Related lines even on exit 0.", "For UNKNOWN or NOT RUN, read the reason.",
                      "Leaves something half done, goes elsewhere and comes back.", "It uses computer and phone size", "Repair the worst in one go, look again",
                      "Use the host's small model, if you can choose it, for every worker unless told otherwise.", "The lead fixes new failures and review findings, then retests together."):
            with self.subTest(quote):
                self.assertIn(quote, skill)

    def test_guides_never_pipe_into_an_interpreter(self):
        # Hermes hides a skill that does, even in a project that the user trusts.
        for guide in (ROOT / "skills/forkwing").rglob("*.md"):
            self.assertNotRegex(guide.read_text(encoding="utf-8"), r"echo [^\n]*\| *(python|bash|sh)\b", guide.name)
