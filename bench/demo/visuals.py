"""Draw the README animations from the results of the replay.

Run `python3.11 -m bench.demo.visuals` to rewrite both files in docs/assets.
Every owner, file, test count and response comes from bench.demo.tickets or bench.demo.readme.
"""
import csv
import io
import re
from html import escape

from bench.demo.readme import ROOT, access
from bench.demo.tickets import TICKETS, replay

ASSETS = ROOT / "docs/assets"
REFUSED = "also test what must be refused"
CLAIMS = "Agent reports are claims"
QUOTES = (REFUSED, CLAIMS)

INK, RAISED, LEAK = "#0d0b22", "#1c1a34", "#35172a"
TEXT, SECOND, MUTED = "#f4f3ee", "#b9b7cb", "#9c9ab3"
LIME, RED = "#ccff4f", "#ff9a94"
MARK = re.search(r'id="mark".* d="([^"]+)"', (ASSETS / "logo.svg").read_text(encoding="utf-8"))[1]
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
        steps = f"0%,{at(start)}{{opacity:0}}{at(start + .4)}" if start else "0%"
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


def mark(middle):
    return f'<path d="{MARK}" fill="{LIME}" transform="translate(13.3 {middle - 27}) scale(.07)"/>'


def dot(y, fill, radius=5):
    return f'<circle cx="40" cy="{y - 7}" r="{radius}" fill="{fill}"/>'


def shared():
    """Six tickets, their owners, the failing test and the single diff that remains."""
    run = replay()
    owners, first, last = run["owners"], run["reported"], run["fixed"]
    if first["failed"] != ["export_refused"] or last["failed"]:
        raise SystemExit("The replay changed. Draw it again.")
    passed = f"{last['total']} of {last['total']} tests pass"
    card = Card("Six tickets, one repository",
                "Illustration of a scripted replay. Four agents take one ticket each. A fifth agent takes the two "
                "tickets that share orders.py. The lead then runs the tests and one fails, because a regular user "
                f"can download the export. After the fix, {passed} and one diff remains.", 472, 17)
    card.add(text(32, 48, "Six tickets, one repository", "h"))
    card.add(f'<path d="M20 72H620" stroke="{TEXT}" stroke-opacity=".12"/>')
    together = [ticket["id"] for ticket in TICKETS if [*owners.values()].count(owners[ticket["id"]]) > 1]
    order = sorted(TICKETS, key=lambda ticket: ticket["id"] in together)
    card.add(panel(244, 88, RAISED))
    for i, ticket in enumerate(order):
        y, name = 112 + 40 * i + 8 * (ticket["id"] in together), ticket["id"]
        card.add(text(64, y, ticket["title"]) + text(332, y, ticket["file"], "m s")
                 + text(608, y, owners[name], "", True))
        card.add(f'<circle cx="40" cy="{y - 7}" r="5" fill="none" stroke="{MUTED}" stroke-width="2"/>', 0, .8 + .15 * i)
        card.add(dot(y, LIME), .8 + .15 * i, 4.4)
        card.add(dot(y, MUTED), 4.4, 8 if name == "export" else 6 + .15 * i)
        if name == "export":
            card.add(icon(y, CROSS, "r"), 8, 11.6)
            card.add(icon(y, CHECK, "l"), 11.8)
        else:
            card.add(icon(y, CHECK), 6.1 + .15 * i)
    card.add(panel(344, 80, RAISED) + text(32, 376, "One agent for each group of tickets")
             + text(32, 408, "Tickets that share a file go to the same agent", "s"), 0, 4.2)
    card.add(panel(344, 80, RAISED) + mark(369) + text(64, 376, CLAIMS) + text(608, 376, "SKILL.md", "m u", True)
             + text(64, 408, "One command repeats the tests of all agents", "s"), 4.4, 7.8)
    card.add(panel(344, 80, LEAK) + text(32, 376, f"{len(first['failed'])} of {first['total']} tests failed", "r")
             + text(32, 408, "A regular user can download the export"), 8, 11.4)
    card.add(panel(344, 80, RAISED) + text(32, 376, "Agent 2 closed the open export")
             + text(32, 408, passed, "l") + text(608, 408, f"1 diff, {len(run['files'])} files", "m s", True), 11.6)
    card.add(text(32, 452, "Illustration of a scripted replay", "u"))
    return card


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
    card.add(panel(176, 56, RAISED) + mark(204)
             + text(64, 211, REFUSED[0].upper() + REFUSED[1:]) + text(608, 211, "SKILL.md", "m u", True))
    card.add(panel(248, 116, RAISED) + text(608, 280, "not tested", "m u", True)
             + text(64, 314, "The link is hidden", "s") + text(64, 346, "The address is not", "s"), 0, 3.6)
    card.add(panel(248, 116, LEAK), 3.8)
    card.add(text(64, 280, "Regular user opens the URL"))
    card.add(icon(280, CROSS, "r") + text(608, 280, outcome(leaking["regular"]), "m r", True)
             + "".join(text(64, 314 + 32 * i, line, "m r") for i, line in enumerate(leaked)), 3.8)
    card.add(text(64, 400, "Same request after the fix"))
    card.add(icon(400, CHECK, "l") + text(608, 400, outcome(fixed["regular"]), "m l", True), 6.8)
    card.add(text(32, 448, "Scripted replay of bench/demo, not agent footage", "u"))
    return card


VISUALS = {"tickets.svg": shared, "refused.svg": refused}

if __name__ == "__main__":
    for name, draw in VISUALS.items():
        (ASSETS / name).write_text(draw().svg(), encoding="utf-8")
        print(name, (ASSETS / name).stat().st_size, "bytes")
