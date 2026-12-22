"""Draw the README animations from the results of the replay.

Run `python3.11 -m bench.demo.visuals` to rewrite both files in docs/assets.
Every status, order row and file name comes from bench.demo.readme or its fixture.
"""
import csv
import io
import json
from html import escape

from bench.demo.readme import ROOT, access, decisions

ASSETS = ROOT / "docs/assets"
QUOTE = "also test what must be refused"

INK, RAISED, LEAK = "#0d0b22", "#1c1a34", "#35172a"
TEXT, SECOND, MUTED = "#f4f3ee", "#b9b7cb", "#9c9ab3"
LIME, RED = "#ccff4f", "#ff9a94"
MARK = ("M267 508 327 328Q340 291 380 285L586 255 562 293Q549 312 525 315L395 332Q362 337 354 365"
        "Q362 359 376 357L530 337 512 363Q500 380 479 382L390 393Q344 400 334 428Q342 422 354 420"
        "L475 405 457 432Q447 446 430 448L371 455Q341 459 329 483L314 508Q309 516 299 516H273Q265 516 267 508Z")
CHECK, CROSS = "M0 7 5 12 15 1", "M1 1 13 13M13 1 1 13"

# An image without animation, or with reduced motion, shows the complete final state.
STYLE = """
text{font:400 21px -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;fill:%s}
.m{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace}
.s{fill:%s}.u{fill:%s}.l{fill:%s}.r{fill:%s}.h{font-size:24px;font-weight:500}
path.i{fill:none;stroke:%s;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
path.i.l{stroke:%s}path.i.r{stroke:%s}
@media (prefers-reduced-motion:no-preference){.a{animation-duration:%ds;animation-iteration-count:3;animation-fill-mode:both;animation-timing-function:cubic-bezier(.22,1,.36,1)}}
"""


class Card:
    def __init__(self, title, about, height, seconds):
        self.title, self.about, self.height, self.seconds = title, about, height, seconds
        self.body, self.frames = [], []

    def add(self, markup, start=None, end=None):
        """Show markup from `start` to `end` seconds. Without `start` it is always visible."""
        if start is None:
            self.body.append(markup)
            return
        name = f"k{len(self.frames)}"
        at = lambda second: f"{100 * second / self.seconds:.2f}%"
        steps = f"0%,{at(start)}{{opacity:0}}{at(start + .4)}"
        if end is None:
            steps += ",100%{opacity:1}"
        else:
            steps += f",{at(end)}{{opacity:1}}{at(end + .3)},100%{{opacity:0}}"
        self.frames.append(f"@keyframes {name}{{{steps}}}")
        hidden = "" if end is None else ' opacity="0"'
        self.body.append(f'<g class="a" style="animation-name:{name}"{hidden}>{markup}</g>')

    def svg(self):
        style = STYLE % (TEXT, SECOND, MUTED, LIME, RED, SECOND, LIME, RED, self.seconds)
        return "\n".join([
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 {self.height}" width="640" '
            f'height="{self.height}" role="img" aria-labelledby="t d">',
            f'<title id="t">{escape(self.title)}</title>', f'<desc id="d">{escape(self.about)}</desc>',
            "<style>" + style + "\n".join(self.frames) + "</style>",
            f'<rect x=".5" y=".5" width="639" height="{self.height - 1}" rx="16" fill="{INK}" '
            f'stroke="{TEXT}" stroke-opacity=".12"/>', *self.body, "</svg>", ""])


def text(x, y, value, style="", end=False):
    anchor = ' text-anchor="end"' if end else ""
    return f'<text x="{x}" y="{y}" class="{style}"{anchor}>{escape(value)}</text>'


def icon(y, path, style=""):
    return f'<path class="i {style}" d="{path}" transform="translate(32 {y - 14})"/>'


def panel(y, height, fill):
    return f'<rect x="20" y="{y}" width="600" height="{height}" rx="8" fill="{fill}"/>'


def refused():
    """One request, two revisions of the same app."""
    runs = access()
    leaking, fixed = runs["authorization bypass"], runs["csv"]

    def outcome(response):
        status, body = response
        rows = list(csv.reader(io.StringIO(body)))[1:]
        return f"{status[:3]}, {len(rows)} orders" if status.startswith("200") else status

    leaked = leaking["regular"][1].splitlines()[1:]
    card = Card("The export works, and it leaks",
                "Scripted replay. The admin download and the hidden link pass. Then a regular user requests "
                f"the file directly and gets {outcome(leaking['regular'])}. After the fix the same request "
                f"returns {outcome(fixed['regular'])}.", 472, 12)
    card.add(text(32, 48, "“Add a CSV export, admins only”", "h"))
    card.add(f'<path d="M20 72H620" stroke="{TEXT}" stroke-opacity=".12"/>')
    card.add(text(64, 112, "Admin downloads the file"))
    card.add(icon(112, CHECK) + text(608, 112, outcome(leaking["admin"]), "m s", True), .5)
    card.add(text(64, 152, "Regular user sees no link"))
    card.add(icon(152, CHECK) + text(608, 152, "visible" if leaking["visible"] else "hidden", "m s", True), 1.1)
    card.add(panel(176, 56, RAISED) + f'<path d="{MARK}" fill="{LIME}" transform="translate(13.3 177) scale(.07)"/>'
             + text(64, 211, QUOTE[0].upper() + QUOTE[1:]) + text(608, 211, "SKILL.md", "m u", True), 2.2)
    card.add(panel(248, 116, LEAK) + text(64, 280, "Regular user opens the URL"), 3.4)
    card.add(icon(280, CROSS, "r") + text(608, 280, outcome(leaking["regular"]), "m r", True)
             + "".join(text(64, 314 + 32 * i, line, "m r") for i, line in enumerate(leaked)), 4.2)
    card.add(text(64, 400, "Same request after the fix"), 6.6)
    card.add(icon(400, CHECK, "l") + text(608, 400, outcome(fixed["regular"]), "m l", True), 7.3)
    card.add(text(32, 448, "Scripted replay of bench/demo, not agent footage", "u"))
    return card


def ownership():
    """The two plans the helper returns for the same request."""
    plans = decisions()
    nodes = {node["id"]: node for node in json.loads((ROOT / "tests/fixtures/state.json").read_text())["plan"]["nodes"]}
    if plans != dict(separate=[["spawn", "api"], ["spawn", "ui"]], shared=[["local", "api"]],
                     running=[["wait", None]], verified=[["local", "ui"]]):
        raise SystemExit("The plan changed. Draw it again.")
    card = Card("One file, one writer",
                "Scripted replay of the planner. Separate files go to two subagents. When both changes need "
                "orders.py, the lead makes the API change, verifies it and only then starts the UI change.", 400, 11)
    card.add(text(32, 48, "Separate files, two subagents", "h"))
    for y, node, who in ((92, "api", "Subagent 1"), (132, "ui", "Subagent 2")):
        card.add(text(32, y, nodes[node]["writes"][0], "m") + text(300, y, who, "s"))
        card.add(text(608, y, "Editing", "l", True), .8)
    card.add('<path d="M20 168H620" stroke="%s" stroke-opacity=".12"/>' % TEXT)
    card.add(text(32, 216, "Both need orders.py, one at a time", "h"))
    card.add(panel(236, 96, RAISED))
    for y, change in ((272, "API change"), (312, "UI change")):
        card.add(text(32, y, "orders.py", "m") + text(300, y, "Lead, " + change, "s"))
    card.add(text(608, 272, "Editing", "l", True), 2.2, 5.6)
    card.add(text(608, 312, "Waiting", "u", True), 2.2, 6.4)
    card.add(text(608, 272, "Verified", "", True), 6)
    card.add(text(608, 312, "Editing", "l", True), 6.8)
    card.add(text(32, 376, "Scripted replay of the plan, no agent ran", "u"))
    return card


VISUALS = {"refused.svg": refused, "ownership.svg": ownership}

if __name__ == "__main__":
    for name, draw in VISUALS.items():
        (ASSETS / name).write_text(draw().svg(), encoding="utf-8")
        print(name, (ASSETS / name).stat().st_size, "bytes")
