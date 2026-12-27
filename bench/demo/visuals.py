"""Draw the README animations from the results of the replays and the published records.

Run `python3.11 -m bench.demo.visuals` to rewrite the nine files in docs/assets.
Owners, files, tests, pages and responses come from bench.demo.tickets and bench.demo.readme.
The minutes come from docs/shared-check.jsonl, docs/shared-check-2.jsonl, docs/backlog-check-4.jsonl and docs/session-lanes.jsonl.
The prices come from docs/small-first.jsonl.
"""
import csv
import io
import json
import re
from base64 import b64encode
from html import escape

from bench.demo.readme import ROOT, access
from bench.demo.tickets import ONLY_PRICES, TESTS, TICKETS, old_test, replay, same_file, two_red

ASSETS = ROOT / "docs/assets"
CLAIMS = "Agent reports are claims"
REFUSED = "also test what must be refused"
QUOTES = (CLAIMS, REFUSED)

INK, RAISED, STEP, LEAK = "#0d0b22", "#1c1a34", "#2c2948", "#35172a"
TEXT, SECOND, MUTED = "#f4f3ee", "#b9b7cb", "#9c9ab3"
LIME, RED, PAPER, PRINT = "#ccff4f", "#ff9a94", "#f4f0e4", "#1b1830"
MARK = re.search(r'id="mark".* d="([^"]+)"', (ASSETS / "logo.svg").read_text(encoding="utf-8"))[1]
CHECK, CROSS = "M0 7 5 12 15 1", "M1 1 13 13M13 1 1 13"

# An image without animation, or with reduced motion, shows the complete final state.
STYLE = """
text{font:400 21px -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;fill:%s}
.m{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;font-size:20px}
.s{fill:%s}.u{fill:%s}.l{fill:%s}.r{fill:%s}.p{fill:%s}.h{font-size:28px;font-weight:500}.b{font-size:26px;font-weight:600}
path.i{fill:none;stroke:%s;stroke-width:2.5;stroke-linecap:round;stroke-linejoin:round}
path.i.l{stroke:%s}path.i.r{stroke:%s}
@media (prefers-reduced-motion:no-preference){.a{animation-duration:%ss;animation-iteration-count:%s;animation-fill-mode:both;animation-timing-function:cubic-bezier(.22,1,.36,1)}.n{animation-timing-function:linear}}
"""


class Card:
    def __init__(self, title, about, height, seconds, plays=3):
        self.title, self.about, self.height, self.seconds, self.plays = title, about, height, seconds, plays
        self.body, self.frames = [], []

    def key(self, markup, *steps, hidden=False, style="a"):
        """Move markup through (second, css) steps. Without animation it stays where it is drawn."""
        name = f"k{len(self.frames)}"
        self.frames.append(f"@keyframes {name}{{" + "".join(
            f"{100 * second / self.seconds:.4g}%{{{css}}}" for second, css in steps) + "}")
        off = ' opacity="0"' if hidden else ""
        return f'<g class="{style}" style="animation-name:{name}"{off}>{markup}</g>'

    def show(self, markup, start=0, end=None):
        """Show markup from `start` to `end` seconds."""
        steps = [(0, "opacity:0"), (start, "opacity:0"), (start + .35, "opacity:1")] if start else [(0, "opacity:1")]
        if end is None:
            steps.append((self.seconds, "opacity:1"))
        else:
            steps += [(end, "opacity:1"), (end + .2, "opacity:0"), (self.seconds, "opacity:0")]
        return self.key(markup, *steps, hidden=end is not None)

    def add(self, markup, start=None, end=None):
        self.body.append(markup if start is None else self.show(markup, start, end))

    def titles(self, *scenes):
        """One headline per scene. The last one stays."""
        for (start, value, style), after in zip(scenes, [*scenes[1:], None]):
            self.add(text(32, 50, value, f"h {style}".strip()), start, after[0] - .15 if after else None)

    def svg(self):
        style = STYLE % (TEXT, SECOND, MUTED, LIME, RED, PRINT, SECOND, LIME, RED, self.seconds, self.plays)
        return "\n".join([
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 {self.height}" width="640" '
            f'height="{self.height}" role="img" aria-labelledby="t d">',
            f'<title id="t">{escape(self.title)}</title>', f'<desc id="d">{escape(self.about)}</desc>',
            "<style>" + style + "\n".join(self.frames) + "</style>",
            f'<rect x=".5" y=".5" width="639" height="{self.height - 1}" rx="16" fill="{INK}" '
            f'stroke="{TEXT}" stroke-opacity=".12"/>', *self.body, "</svg>", ""])


def text(x, y, value, style="", anchor=""):
    kind = f' class="{style}"' if style else ""
    place = f' text-anchor="{anchor}"' if anchor else ""
    return f'<text x="{x}" y="{y}"{kind}{place}>{escape(value)}</text>'


def icon(x, y, path, style=""):
    return f'<path class="i {style}" d="{path}" transform="translate({x} {y - 14})"/>'


def box(x, y, width, height, fill, radius=8, extra=""):
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}"{extra}/>'


def mark(x, y, scale):
    """The wing, with its upper left corner at x, y."""
    return f'<path d="{MARK}" fill="{LIME}" transform="translate({x - 266 * scale:.1f} {y - 255 * scale:.1f}) scale({scale})"/>'


def shared():
    """Six tickets fly to five agents, one command tests them and one goes back."""
    run = replay()
    owners, first, last = run["owners"], run["reported"], run["fixed"]
    if first["failed"] != ["export_refused"] or last["failed"]:
        raise SystemExit("The replay changed. Draw it again.")
    tests = re.findall(r"def test_(\w+)", TESTS)
    agents = sorted(set(owners.values()))
    passed = f"all {last['total']} tests pass"
    card = Card("Six tickets, one checked diff",
                "Scripted replay. Six tickets go to five agents. The two tickets for orders.py go to the same agent. "
                "One command repeats nine tests and one fails, because a regular user can download the export. "
                f"The ticket goes back to its agent. Then {passed} and one diff remains.", 484, 18)
    card.titles((0, "Six tickets, one repository", ""), (1.6, "Same file, same agent", ""),
                (4, "Five agents, side by side", ""), (7.6, "One command repeats every test", ""),
                (10, f"{len(first['failed'])} of {first['total']} tests failed", "r"),
                (12.4, "Back to the agent that wrote it", ""), (14.8, f"One diff, {passed}", "l"))
    # Rows in the order of the agents. Every card starts at its place in the ticket list.
    order = sorted(TICKETS, key=lambda ticket: agents.index(owners[ticket["id"]]))
    row = {ticket["id"]: 76 + 48 * i for i, ticket in enumerate(order)}
    middle = 76 + 48 * 3 - 4
    lines = []
    for agent in agents:
        ys = [row[name] + 20 for name, owner in owners.items() if owner == agent]
        y = sum(ys) / len(ys)
        lines.append(f'<path d="M76 {middle}C100 {middle} 90 {y} 110 {y}" fill="none" stroke="{LIME}" stroke-width="2.5" '
                     'stroke-linecap="round" pathLength="1" stroke-dasharray="1"/>')
        card.add(text(118, y + 7, agent), 2.2)
        if len(ys) > 1:
            card.add(box(200, min(ys) - 24, 424, 96, "none", 12, f' stroke="{LIME}" stroke-width="2"'), 2.6)
    card.body.append(card.key("".join(lines), (0, "stroke-dashoffset:1;opacity:0"), (1.7, "stroke-dashoffset:1;opacity:0"),
                              (1.8, "stroke-dashoffset:.9;opacity:1"), (2.7, "stroke-dashoffset:0;opacity:1"),
                              (18, "stroke-dashoffset:0;opacity:1")))
    card.add(mark(24, middle - 20, .15), 1.4)
    for i, ticket in enumerate(TICKETS):
        name, y = ticket["id"], row[ticket["id"]]
        leaking = name == "export"
        done = 5.2 + (i * 5 % 6) * .3
        inner = [box(204, y, 416, 40, RAISED)]
        if leaking:
            inner.append(card.show(box(204, y, 416, 40, LEAK), 10, 14.6))
        spans = [(4.1, done)] + ([(12.5, 14.2)] if leaking else [])
        for start, end in spans:
            bar = card.key(box(212, y + 36, 400, 3, LIME, 1.5), (0, "transform:scaleX(0)"), (start, "transform:scaleX(0)"),
                           (end, "transform:scaleX(1);opacity:1"), (end + .3, "transform:scaleX(1);opacity:0"),
                           (18, "transform:scaleX(1);opacity:0"), hidden=True, style="a n")
            inner.append(bar.replace('style="', 'style="transform-origin:212px 0;', 1))
        inner.append(text(244, y + 27, ticket["title"]) + text(608, y + 27, ticket["file"], "m s", "end"))
        if leaking:
            inner += [card.show(icon(216, y + 27, CHECK), done, 9.8), card.show(icon(216, y + 27, CROSS, "r"), 10, 14.2),
                      card.show(icon(216, y + 27, CHECK, "l"), 14.5)]
        else:
            inner.append(card.show(icon(216, y + 27, CHECK, "l"), done))
        away = f"transform:translate(-92px,{76 + 48 * i - y}px)"
        card.body.append(card.key("".join(inner), (0, away), (1.7 + i * .1, away),
                                  (2.7 + i * .1, "transform:none"), (18, "transform:none")))
    # One cell for each real test.
    card.body.append(box(20, 376, 600, 88, RAISED))
    for i, name in enumerate(tests):
        x = 32 + 64.75 * i
        card.body.append(box(x, 436, 58, 12, STEP, 4))
        lit = 7.9 + .18 * i
        if name in first["failed"]:
            card.add(box(x, 436, 58, 12, RED, 4), lit, 14.4)
            card.add(box(x, 436, 58, 12, LIME, 4), 14.6)
        else:
            card.add(box(x, 436, 58, 12, LIME, 4), lit)
    for value, start, end in (("You hand over the list", 0, 1.4), ("The lead splits it by file", 1.6, 3.8),
                              ("Every agent tests its own ticket", 4, 7.4), (CLAIMS + ", so test again", 7.6, 9.8),
                              ("A regular user can download the export", 10, 12.2),
                              ("Agent 2 closes the open export", 12.4, 14.6), (f"{len(run['files'])} files to review", 14.8, None)):
        card.add(text(32, 411, value, "" if end is None else "s"), start, end)
    card.add(text(608, 411, f"{last['total']} tests", "m u", "end"))
    return card


def window(card, x, label, height=248):
    """A small browser with its owner above the frame."""
    card.add(text(x, 98, label) + box(x, 112, 280, height, PAPER, 12)
             + box(x + 12, 124, 256, 36, "#e3ddcc", 8))


def page(x, html):
    """Draw the page exactly as the replay returned it."""
    rows = [text(x + 20, 200, re.search("<h1>(.*?)</h1>", html)[1], "p b")]
    rows += [text(x + 20, 236 + 30 * i, item, "p") for i, item in enumerate(re.findall("<li>(.*?)</li>", html))]
    total = re.search("<p>(.*?)</p>", html)
    return "".join(rows), text(x + 20, 304, total[1], "p b") if total else ""


def samefile():
    """The same two edits, saved from two copies and one after the other."""
    run = same_file()
    two, one = run["two_agents"], run["one_agent"]
    if two[1]["failed"] != ["heading"] or one[1]["failed"]:
        raise SystemExit("The replay changed. Draw it again.")
    card = Card("Two tickets for orders.py",
                "Scripted replay. Two agents each edit their own copy of orders.py. The second save brings the old "
                "heading Ordres back. One agent that does both tickets keeps the heading Orders and the total 792.", 444, 12)
    card.titles((0, "Two tickets want orders.py", ""), (4.6, "The second save undid the first", "r"),
                (8, "One agent keeps both fixes", "l"))
    left, right = 32, 328
    window(card, left, "Two agents")
    window(card, right, "One agent for both")
    for x in (left, right):
        card.add(text(x + 24, 149, "/orders", "m p"))
    for x, states, times in ((left, two, (2.2, 4.6)), (right, one, (5.8, 7.4))):
        frames = [(0, run["before"]["page"]), (times[0], states[0]["page"]), (times[1], states[1]["page"])]
        for (start, html), after in zip(frames, [*frames[1:], None]):
            card.add("".join(page(x, html)), start, after[0] - .1 if after else None)
    wrong = box(left + 12, 172, 256, 40, "#ffcfc6", 6)
    card.body.insert(-6, card.show(wrong, 4.6))
    for x, steps in ((left, (("Agent 1 fixes the heading", 2.2, 4.4), )),
                     (right, (("First the heading", 5.8, 7.2), ))):
        for value, start, end in steps:
            card.add(text(x, 392, value, "s"), start, end)
    card.add(icon(left, 392, CROSS, "r") + text(left + 24, 392, "Heading test fails", "r"), 4.8)
    card.add(text(left, 422, "Agent 2 saved an old copy", "s"), 4.8)
    card.add(icon(right, 392, CHECK, "l") + text(right + 24, 392, f"All {one[1]['total']} tests pass", "l"), 7.8)
    card.add(text(right, 422, "One edit after the other", "s"), 7.8)
    return card


def refused():
    """One request, two revisions of the same app."""
    runs = access()
    leaking, fixed = runs["authorization bypass"], runs["csv"]
    if leaking["visible"] or not leaking["regular"][0].startswith("200") or not fixed["regular"][0].startswith("403"):
        raise SystemExit("The replay changed. Draw it again.")
    rows = list(csv.reader(io.StringIO(leaking["regular"][1])))[1:]
    lines = leaking["regular"][1].splitlines()
    card = Card("The export works, and it leaks",
                "Scripted replay. The admin sees a download link and gets the file. A regular user sees no link. Then "
                f"the regular user opens the address and gets {leaking['regular'][0]} with {len(rows)} orders. "
                f"After the fix the same request returns {fixed['regular'][0]}.", 444, 13)
    card.titles((0, "“Add a CSV export, admins only”", ""), (4, "Now type the address yourself", ""),
                (6, "Every order, no permission", "r"), (9.4, "Same request, after the fix", "l"))
    left, right = 32, 328
    window(card, left, "Admin")
    window(card, right, "Regular user")
    listing = [text(0, 200, "Orders", "p b")] + [text(0, 236 + 30 * i, item, "p") for i, (_, item) in enumerate(rows)]
    for x in (left, right):
        card.add(f'<g transform="translate({x + 20})">' + "".join(listing) + "</g>",
                 *((None,) if x == left else (0, 5.8)))
    card.add(text(left + 24, 149, "/orders", "m p"))
    card.add(box(left + 20, 292, 124, 40, PRINT, 8) + f'<text x="{left + 82}" y="319" text-anchor="middle">Download</text>')
    card.add(text(right + 24, 149, "/orders", "m p"))
    card.add(text(right + 108, 149, ".csv", "m p"), 4.4)
    card.add(box(right + 12, 172, 256, 176, "#ffcfc6", 6) + text(right + 24, 204, leaking["regular"][0], "p b")
             + "".join(text(right + 24, 240 + 30 * i, line, "m p") for i, line in enumerate(lines)), 6, 9.2)
    card.add(text(right + 20, 204, fixed["regular"][0], "p b") + text(right + 20, 240, fixed["regular"][1], "m p"), 9.4)
    card.add(icon(left, 392, CHECK, "l") + text(left + 24, 392, f"Gets {len(rows)} orders"), 1)
    card.add(icon(right, 392, CHECK) + text(right + 24, 392, "Sees no link"), 1.8, 5.8)
    card.add(icon(right, 392, CROSS, "r") + text(right + 24, 392, f"Gets {len(rows)} orders too", "r"), 6, 9.2)
    card.add(icon(right, 392, CHECK, "l") + text(right + 24, 392, "Refused", "l"), 9.4)
    card.add(text(left, 422, "Looks finished", "s"), 2.4, 3.8)
    card.add(mark(left, 407, .055) + text(left + 28, 422, "The skill: " + REFUSED, "s"), 4)
    return card


def forgotten():
    """One changed file, the test that the agent ran and the old test that nobody ran."""
    run = old_test()
    broken, repaired = run["broken"]["output"], run["repaired"]["output"]
    if not re.search(r"^OK .*test_prices$", broken, re.M) or not re.search(r"^NEW FAIL .*test_cart\.py$", broken, re.M) \
            or "nothing new fails" not in repaired:
        raise SystemExit("The replay changed. Draw it again.")
    error = re.search(r"new: (\w+) .* - (\w+):", broken)
    card = Card("The old test that nobody ran",
                "Scripted replay. An agent changes prices.py and its own test passes. The cart uses prices.py too, and its "
                "old test was not run. The check command finds that test, runs it and names the new failure. After the "
                "cart is repaired nothing new fails.", 444, 14)
    card.titles((0, "“Show prices in EUR”", ""), (2, "The agent’s test passes. Done?", ""),
                (4.6, "The cart uses that file too", ""), (7, "It just broke the cart", "r"),
                (10.8, "Repaired before you merge", "l"))
    link = f'fill="none" stroke="{MUTED}" stroke-width="2.5" stroke-linecap="round"'

    def file(x, y, width, name, note):
        return box(x, y, width, 44, RAISED) + text(x + 16, y + 29, name, "m") + text(x, y + 70, note, "s")

    card.add(f'<path d="M184 164C216 164 200 110 384 110" {link}/>')
    card.add(file(32, 142, 152, "prices.py", "Changed"))
    card.add(file(384, 88, 224, "test_prices.py", "The agent ran it"))
    card.add(icon(580, 117, CHECK, "l"), 2.2)
    card.add(f'<path d="M184 164C212 164 200 216 224 216M344 216H384" {link}/>', 4.6)
    card.add(file(224, 194, 120, "cart.py", "Not touched"), 4.8, 10.8)
    card.add(file(224, 194, 120, "cart.py", "Repaired"), 11)
    card.add(file(384, 194, 224, "test_cart.py", "Nobody ran it"), 5.2, 6.9)
    card.add(box(384, 194, 224, 44, LEAK) + text(400, 223, "test_cart.py", "m") + icon(580, 223, CROSS, "r")
             + text(384, 264, "The check ran it", "s"), 7, 10.8)
    card.add(file(384, 194, 224, "test_cart.py", "The check ran it") + icon(580, 223, CHECK, "l"), 11.2)
    card.add(box(20, 292, 600, 132, RAISED))
    card.add(text(36, 326, "$ " + ONLY_PRICES, "m u"), 0, 5.8)
    card.add(text(36, 362, "OK", "m l"), 2.2, 5.8)
    card.add(text(36, 326, "$ check.py", "m u") + text(168, 326, f'"{ONLY_PRICES}"', "m"), 6)
    card.add(text(36, 362, "OK", "m l") + text(168, 362, "test_prices", "m"), 6.6)
    card.add(text(36, 398, "NEW FAIL", "m r") + text(168, 398, "test_cart.py", "m") + text(604, 398, error[2], "m r", "end"),
             7, 10.8)
    card.add(text(36, 398, "OK", "m l") + text(168, 398, "test_cart.py", "m")
             + text(604, 398, "nothing new fails", "m l", "end"), 11.2)
    return card


def already():
    """Two red tests. Only the comparison with the last commit tells which one is new."""
    run = two_red()
    verdicts = dict(re.findall(r"^(OLD FAIL|NEW FAIL|OK) .* (test_\w+)$", run["found"]["output"], re.M)[i][::-1] for i in range(3))
    if verdicts != dict(test_tax="OLD FAIL", test_signup="NEW FAIL", test_search="OK") \
            or run["after"] != ["test_tax", "test_signup"] or "nothing new fails" not in run["repaired"]["output"]:
        raise SystemExit("The replay changed. Draw it again.")
    card = Card("Two red tests, one new failure",
                "Scripted replay. After a change test_tax and test_signup fail and test_search passes. The check command runs the "
                "two failing tests on the last commit too. test_tax failed there as well, so it is an OLD FAIL. test_signup "
                "passed there, so it is a NEW FAIL. After signup.py is repaired nothing new fails.", 444, 16)
    card.titles((0, "Two of three tests are red", ""), (2.4, "Did you break them?", ""),
                (4.6, "Ask the last commit", ""), (7.2, "One was red before you came", ""),
                (9.6, "This one is yours", "r"), (12.4, "One fix, and nothing new fails", "l"))
    card.add(text(300, 92, "Last commit", "s", "middle") + text(420, 92, "Now", "s", "middle"))
    for i, name in enumerate(verdicts):
        y = 108 + 60 * i
        card.add(box(20, y, 600, 52, RAISED))
        if name == "test_signup":
            card.add(box(20, y, 600, 52, LEAK), 9.6, 12.4)
        card.add(text(36, y + 33, name, "m"))
        red, green = icon(413, y + 33, CROSS, "r"), icon(413, y + 33, CHECK, "l")
        if name == "test_tax":
            card.add(red)
            card.add(icon(293, y + 33, CROSS, "r"), 5.2)
            card.add(text(604, y + 33, "OLD FAIL", "m s", "end"), 7.2)
        elif name == "test_signup":
            card.add(red, 0, 12.4)
            card.add(green, 12.6)
            card.add(icon(293, y + 33, CHECK, "l"), 5.8)
            card.add(text(604, y + 33, "NEW FAIL", "m r", "end"), 9.6, 12.4)
            card.add(text(604, y + 33, "OK", "m l", "end"), 12.6)
        else:
            card.add(green)
            card.add(text(300, y + 33, "no need", "u", "middle"), 6.2)
            card.add(text(604, y + 33, "OK", "m l", "end"), 6.6)
    card.add(box(20, 304, 600, 120, RAISED))
    card.add(text(36, 344, "$ python3 -m unittest", "m u") + text(36, 390, "FAILED (failures=2)", "m r"), 0, 4.4)
    card.add(text(36, 344, "$ check.py", "m u") + text(168, 344, "with the same three tests", "s"), 4.6)
    card.add(text(36, 390, "Running the red ones on both versions", "s"), 4.9, 9.4)
    card.add(text(36, 390, "Result: 1 NEW FAIL", "m r"), 9.6, 12.4)
    card.add(text(36, 390, "Result: nothing new fails", "m l"), 12.6)
    return card


def session():
    """The recorded times of ten agents, from the third fastest of six sessions, next to the median."""
    runs = [json.loads(line) for line in (ROOT / "docs/session-lanes.jsonl").read_text(encoding="utf-8").splitlines()]
    run = sorted(runs, key=lambda r: r["seconds"])[2]
    lanes, whole = run["agents"], run["seconds"]
    first, last = min(a["start"] for a in lanes), max(a["end"] for a in lanes)
    work = sum(a["end"] - a["start"] for a in lanes)
    clock = lambda s: f"{int(s) // 60}:{int(s) % 60:02}"
    x = lambda s: 124 + 484 * s / whole
    speed = 10 / whole  # the session runs in ten seconds
    card = Card("Ten tickets, one real session",
                f"Recorded times of one session with ten real tickets, about {1 / speed:.0f} times faster. The lead reads the tickets for "
                f"{first:.0f} seconds. Then {len(lanes)} agents work side by side and finish {clock(work)} minutes of work in "
                f"{clock(last - first)}. After that the lead repeats the tests. The whole session takes {clock(whole)}.", 484, 15)
    split, check, end = .4 + first * speed, .4 + last * speed, .4 + whole * speed
    card.titles((0, "The lead reads ten tickets", ""), (split, "Ten agents start, one per ticket", ""),
                (check, "The lead tests everything again", ""),
                (end, f"{clock(work)} of agent work in {clock(last - first)}", "l"))

    def bar(y, start, stop, height, color):
        width = x(stop) - x(start)
        markup = card.key(box(f"{x(start):.1f}", y, f"{width:.1f}", height, color, 4), (0, "transform:scaleX(0)"),
                          (.4 + start * speed, "transform:scaleX(0)"), (.4 + stop * speed, "transform:none"), (15, "transform:none"), style="a n")
        return box(f"{x(start):.1f}", y, f"{width:.1f}", height, STEP, 4) + markup.replace('style="', f'style="transform-origin:{x(start):.1f}px 0;', 1)

    card.add(text(32, 97, "Lead"))
    card.add(bar(80, 0, first, 22, LIME) + bar(80, last, whole, 22, LIME))
    for i, lane in enumerate(lanes):
        y = 120 + 28 * i
        card.add(text(32, y + 17, f"Agent {i + 1}", "s") + bar(y, lane["start"], lane["end"], 20, "#8f8ac4"))
    card.add(text(124, 430, "0:00", "u") + text(608, 430, clock(whole), "u", "end"))
    card.add(text(32, 462, "Real times of a recorded session", "s"))
    return card


def finished():
    """Time of the three checks with several tickets at once."""
    names = dict(named="Forkwing", without="Agent alone", superpowers="Superpowers 7.1.0")
    checks = (("40 new tickets, ten at a time", "backlog-check-4.jsonl", 39),
              ("12 new tickets, each done twice", "shared-check-2.jsonl", 24),
              ("13 tickets from Ansible, most of them known to us", "shared-check.jsonl", 13))
    minutes = []
    for _, file, count in checks:
        runs = [json.loads(line) for line in (ROOT / "docs" / file).read_text(encoding="utf-8").splitlines()]
        mine = {mode: [run for run in runs if run["mode"].replace("installed", "named") == mode] for mode in names}
        if {sum(r["solved"] for r in m) for m in mine.values()} != {count}:
            raise SystemExit("The records changed. Draw it again.")
        minutes.append({mode: sum(r["seconds"] for r in m) / 60 for mode, m in mine.items()})
    said = ". ".join(f"{label}: " + ", ".join(f"{names[mode]} {value:.0f} minutes" for mode, value in found.items())
                     for (label, *_), found in zip(checks, minutes))
    card = Card("Same tickets, same number solved", f"Bar chart. {said}. In each check all three solved the same number of tickets.",
                608, 6, plays=1)
    card.add(text(32, 50, "Same tickets, same number solved", "h"))
    longest = max(value for found in minutes for value in found.values())  # one scale for all bars
    for panel, ((label, *_), found) in enumerate(zip(checks, minutes)):
        top = 92 + 164 * panel
        card.add(text(32, top, label, "s"))
        for i, (mode, value) in enumerate(found.items()):
            y, best = top + 18 + 40 * i, mode == "named"
            width, start = 290 * value / longest, .3 + .5 * panel
            card.add(text(32, y + 20, names[mode], "" if best else "s"))
            # The numbers and the outline of each bar are there from the start.
            card.add(box(236, y + 3, f"{width:.1f}", 20, STEP, 4))
            bar = card.key(box(236, y + 3, f"{width:.1f}", 20, LIME if best else "#6f6b92", 4), (0, "transform:scaleX(0)"),
                           (start, "transform:scaleX(0)"), (start + 3 * value / longest, "transform:none"), (6, "transform:none"),
                           style="a n")
            card.add(bar.replace('style="', 'style="transform-origin:236px 0;', 1))
            card.add(text(f"{248 + width:.1f}", y + 21, f"{value:.0f} min", "l" if best else ""))
    card.add(text(32, 584, "Minutes of all sessions of a check, added up", "s"))
    return card


def prices():
    """What ten tickets cost, done twice with each way of working."""
    names = dict(strong="Opus alone", told="Opus alone, asked for low cost", first="Forkwing: Haiku works, Opus checks",
                 both="Forkwing with Haiku only", weak="Haiku alone")
    runs = [json.loads(line) for line in (ROOT / "docs/small-first.jsonl").read_text(encoding="utf-8").splitlines()]
    found = {}
    for mode in names:
        mine = [run for run in runs if run["mode"] == mode]
        found[mode] = sum(r["usd"] for r in mine), sum(r["solved"] for r in mine), sum(len(r["tickets"]) for r in mine)
    said = ". ".join(f"{names[mode]}: ${usd:.2f}, {solved} of {count} solved" for mode, (usd, solved, count) in found.items())
    card = Card("The price of ten tickets, done twice", f"Bar chart. {said}.", 484, 6, plays=1)
    card.add(text(32, 50, "The price of ten tickets, done twice", "h"))
    longest = max(usd for usd, *_ in found.values())
    for i, (mode, (usd, solved, count)) in enumerate(found.items()):
        y, best, width = 94 + 72 * i, mode == "first", 330 * usd / longest
        card.add(text(32, y, names[mode], "" if best else "s"))
        card.add(box(32, y + 13, f"{width:.1f}", 20, STEP, 4))
        bar = card.key(box(32, y + 13, f"{width:.1f}", 20, LIME if best else "#6f6b92", 4), (0, "transform:scaleX(0)"),
                       (.3, "transform:scaleX(0)"), (.3 + 3 * usd / longest, "transform:none"), (6, "transform:none"), style="a n")
        card.add(bar.replace('style="', 'style="transform-origin:32px 0;', 1))
        card.add(text(f"{44 + width:.1f}", y + 31, f"${usd:.2f}, {solved} of {count} solved", "l" if best else ""))
    card.add(text(32, 462, "Opus 5.6 and Haiku 5.5 in Claude Code", "s"))
    return card


BIRDS = ((1530, 120, 240, 194), (1367, 126, 130, 104), (1390, 282, 130, 104), (1205, 76, 130, 104), (1213, 354, 130, 104),
         (1038, 25, 130, 104), (1044, 413, 130, 104))


class Banner:
    """The painted banner cut into the name and seven birds. They glide in, fly on the spot and come to rest."""

    def svg(self):
        picture = b64encode((ASSETS / "banner.webp").read_bytes()).decode()
        birds = []
        for i, (x, y, width, height) in enumerate(BIRDS):
            row = (i + 1) // 2
            birds.append(f'<g class="in" style="animation-delay:{.18 * row:.2f}s"><g class="fly" style="animation-delay:{-.55 * row:.2f}s">'
                         f'<svg x="{x}" y="{y}" width="{width}" height="{height}" viewBox="{x} {y} {width} {height}"><use href="#p"/></svg></g></g>')
        return "\n".join([
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1800 560" width="1800" height="560" role="img" aria-labelledby="t">',
            '<title id="t">Forkwing. Six paper birds fly behind a lime lead bird</title>',
            "<style>.in,.fly{transform-box:fill-box;transform-origin:center}@media (prefers-reduced-motion:no-preference){"
            ".in{animation:in 1.5s cubic-bezier(.16,1,.3,1) both}.fly{animation:fly 3.2s ease-in-out 9 both}}"
            "@keyframes in{0%{transform:translate(-150px,36px);opacity:.25}}"
            "@keyframes fly{0%,100%{transform:none}25%{transform:translate(5px,-9px) rotate(-1.6deg) scaleY(1.05)}"
            "75%{transform:translate(-5px,8px) rotate(1.3deg) scaleY(.94)}}</style>",
            f'<defs><image id="p" width="1800" height="560" href="data:image/webp;base64,{picture}"/></defs>',
            '<rect width="1800" height="560" rx="40" fill="#0d091f"/>',
            '<svg x="80" y="180" width="850" height="200" viewBox="80 180 850 200"><use href="#p"/></svg>', *birds, "</svg>", ""])


VISUALS = {"tickets.svg": shared, "same-file.svg": samefile, "refused.svg": refused, "old-test.svg": forgotten, "already-red.svg": already, "session.svg": session,
           "minutes.svg": finished, "prices.svg": prices, "banner.svg": Banner}

if __name__ == "__main__":
    for name, draw in VISUALS.items():
        (ASSETS / name).write_text(draw().svg(), encoding="utf-8")
        print(name, (ASSETS / name).stat().st_size, "bytes")
