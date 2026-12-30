"""Draw the pictures of the README from the replays and the published records.

Run `python3.11 -m bench.demo.visuals` to write them to docs/assets. The paper, the birds and the clock are in paper.py, the first
picture is in hero.py. Files, tests, pages and errors come from bench.demo.tickets, all numbers from the records in docs.
"""
import json
import re

from bench.demo.hero import hero
from bench.demo.paper import (CREASE, DUST, EDGE, INK, KRAFT, KRAFT_EDGE, LIME, LIME_EDGE, PAPER, PENCIL, RED, Scene, bird, flying, n, sheet, sticker, text)
from bench.demo.readme import ROOT
from bench.demo.tickets import PRICES, SHOW_EUR, old_test, stopped

ASSETS = ROOT / "docs/assets"
NAMES = {"guide": "Forkwing", "named": "Forkwing", "installed": "Forkwing", "without": "Claude Code alone", "superpowers": "Superpowers",
         "mattpocock-skills": "mattpocock/skills"}
# What the skill tells the agent to do in the scene that a picture shows.
QUOTES = {
    "hero.svg": ("In one message start one agent per group", "Put tasks together if they share a file",
                 "Otherwise send them with output to their agents once."),
    "cart.svg": ("It repeats saved commands and tests callers.", "Read the Related lines even on exit 0.",
                 "For UNKNOWN or NOT RUN, read the reason."),
    "receipts.svg": ("For low cost use the host's small model for all workers.", "At low cost the lead repairs all new failures."),
    "look.webp": ("It uses computer and phone size", "Repair the worst in one go, look again"),
    "clumsy.webp": ("Leaves something half done, goes elsewhere and comes back.",),
}
HEART = "M0 7C-10 0-7-7-3-6-1-6 0-4 0-3 0-4 1-6 3-6 7-7 10 0 0 7z"


def records(name):
    return [json.loads(line) for line in (ROOT / "docs/tests" / name).read_text(encoding="utf-8").splitlines()]


def together(runs, modes):
    """Minutes, dollars and favourites of each way over all its sessions."""
    found = {}
    for mode in modes:
        mine = [run for run in runs if run["mode"] == mode]
        votes = [tester["favourite"] for run in mine for tester in run["testers"]]
        found[mode] = dict(seconds=sum(r["seconds"] for r in mine), usd=sum(r["usd"] for r in mine), liked=sum(votes), votes=len(votes))
    return found


def ribbon(y, width, height, best, tail=20):
    """A ribbon with a cut end on the left and a turned edge on the right. Its left edge is at x 36."""
    fill, edge = (LIME, LIME_EDGE) if best else (KRAFT, KRAFT_EDGE)
    return (f'<path d="M36 {y}h{n(width)}v{height}H36l{tail - 6}-{height / 2:g}z" fill="{fill}"/>'
            f'<path d="M{n(36 + width)} {y}l8 8v{height - 16}l-8 8z" fill="{edge}"/>')


def race(title, about, found, end, foot):
    """Every bird pulls a ribbon for as long as the work took. Then come the price and the favourites."""
    rows, longest = len(found), max(way["seconds"] for way in found.values())
    height, pace = 116 * rows + 108, 4 / longest
    card = Scene(title, about, 760, height, 8, 1, ("print",))
    card.defs.append("".join(f'<g id="{name}">{flying(tone, .8, .5, phase=.5, until=6.5)}</g><g id="{name}0">{bird(tone, .8, 50)}</g>'
                             for name, tone in (("a", "lime"), ("b", "kraft"))))
    for i, (mode, way) in enumerate(found.items()):
        y, best, stop = 40 + 116 * i, NAMES[mode] == "Forkwing", .4 + way["seconds"] * pace
        width, kind = 560 * way["seconds"] / longest, "a" if best else "b"
        begin = len(NAMES[mode]) * 12.5 + 42  # the ribbon is this long at the start, enough for the name
        words = ribbon(y, width, 48, best) + text(64, y + 33, NAMES[mode], 25) + text(26 + width, y + 33, f"{way['seconds'] / 60:.0f} min", 25, anchor="end")
        price = sheet(36, y + 58, 84, 36) + text(78, y + 84, f"${way['usd']:.2f}", 23, anchor="middle")
        fill, line = (LIME, LIME_EDGE) if best else (PAPER, EDGE)
        hearts = [f'<g transform="translate({146 + 28 * k} {y + 76})"><circle r="13" fill="{fill}" stroke="{line}"/><path d="{HEART}" fill="{INK}"/></g>'
                  for k in range(way["liked"])]
        card.defs.append(f'<clipPath id="c{i}"><path d="M0 {y - 4}H{n(46 + width)}v60H0z">'
                         + card.track("", [(.4, f"{begin - width:.0f} 0"), (stop, "0 0")], "translate", "0 0 1 1") + "</path></clipPath>")
        fly = [(.4, f"{n(begin + 102)} {y + 20}"), (stop, f"{n(36 + width + 66)} {y + 20}")]
        card.live.append(f'<g clip-path="url(#c{i})">{words}</g>' + card.moved(f'<use href="#{kind}"/>', "translate", fly, "0 0 1 1") + card.show(price, (stop + .1, None))
                         + "".join(card.show(heart, (5 + .08 * k, None)) for k, heart in enumerate(hearts)))
        card.still.append(words + f'<use href="#{kind}0" x="{n(36 + width + 66)}" y="{y + 20}"/>' + price + "".join(hearts))
    y = 116 * rows + 36
    before = sheet(36, y, 696, 52) + text(60, y + 35, foot, 24)
    after = sheet(36, y, 696, 52, LIME if "Forkwing" in end else PAPER, LIME_EDGE if "Forkwing" in end else EDGE) + text(60, y + 35, end, 24)
    card.live.append(card.show(before, (0, 6.4), fade=0) + card.show(after, (6.4, None), fade=0))
    card.still.append(after)
    return card


def said(found):
    return ". ".join(f"{NAMES[mode]}: {way['seconds'] / 60:.0f} minutes, ${way['usd']:.2f}, favourite {way['liked']} of {way['votes']} times" for mode, way in found.items())


def twelve():
    found = together([run for run in records("new-programs.jsonl") if run["round"] == 3], ("guide", "without"))
    best = found["guide"]
    return race("Twelve programs from twelve wishes", f"Two paper birds pull ribbons as long as the work took. {said(found)}.", found,
                f"Testers liked Forkwing’s program best {best['liked']} of {best['votes']} times", "Twelve wishes, same start, same model")


def five():
    found = together(records("five-again.jsonl"), ("named", "mattpocock-skills", "superpowers", "without"))
    if max(found, key=lambda mode: found[mode]["liked"]) != "without" or min(found, key=lambda mode: found[mode]["seconds"]) != "named":
        raise SystemExit("The records changed. Draw it again.")
    return race("Five programs, four ways", f"Four paper birds pull ribbons as long as the work took. {said(found)}.", found,
                f"Testers liked Claude Code alone best {found['without']['liked']} of {found['without']['votes']} times", "Five wishes, same start, same model")


def public():
    """The price of twenty public tickets for each way of working. A bird pulls a ribbon as long as the price."""
    ways = {"low-now": "Forkwing, low cost", "superpowers": "Superpowers", "alone": "Claude Code alone", "forkwing": "Forkwing", "mattpocock-skills": "mattpocock/skills"}
    runs = records("public-check.jsonl")
    found = {}
    for mode in ways:
        mine = [run for run in runs if run["mode"] == mode]
        if mode == "low-now":
            mine = [run for run in mine if run["commit"].startswith("b16fa77")]
        if sorted(run["group"] for run in mine) != [1, 2]:
            raise SystemExit(f"Expected both lists once for {mode}.")
        found[mode] = dict(usd=sum(run["usd"] for run in mine), solved=sum(run["solved"] for run in mine), tickets=sum(len(run["tickets"]) for run in mine))
    cheap, alone = found["low-now"], found["alone"]
    if sorted(found, key=lambda mode: found[mode]["usd"]) != list(ways) or cheap["solved"] < 18 or cheap["usd"] > 2.76:
        raise SystemExit("The records changed. Draw it again.")
    about = ". ".join(f"{ways[mode]}: ${way['usd']:.2f}, {way['solved']} of {way['tickets']} solved" for mode, way in found.items())
    rows, longest = len(found), max(way["usd"] for way in found.values())
    height = 104 * rows + 100
    card = Scene("Twenty public tickets, five ways", f"Paper birds pull ribbons as long as the price. {about}.", 760, height, 8, 1, ("print",))
    card.defs.append("".join(f'<g id="{name}">{flying(tone, .5, .5, phase=.5, until=6.5)}</g><g id="{name}0">{bird(tone, .5, 50)}</g>'
                             for name, tone in (("a", "lime"), ("b", "kraft"))))
    for i, (mode, way) in enumerate(found.items()):
        y, ours, width = 28 + 104 * i, "Forkwing" in ways[mode], 384 * way["usd"] / longest
        kind, stop = "a" if ours else "b", .4 + 4 * way["usd"] / longest
        label = sheet(36, y, len(ways[mode]) * 12.5 + 28, 34) + text(50, y + 25, ways[mode], 23)
        band = ribbon(y + 38, width, 44, ours) + text(26 + width, y + 69, f"${way['usd']:.2f}", 25, anchor="end")
        solved = sheet(540, y, 192, 34, LIME if ours else PAPER, LIME_EDGE if ours else EDGE) + text(636, y + 25, f"{way['solved']} of {way['tickets']} solved", 24, anchor="middle")
        card.defs.append(f'<clipPath id="c{i}"><path d="M0 {y + 34}H{n(46 + width)}v54H0z">'
                         + card.track("", [(.4, f"{20 - width:.0f} 0"), (stop, "0 0")], "translate", "0 0 1 1") + "</path></clipPath>")
        x, base = n(36 + width + 44), y + 74
        fly = [(.4, f"100 {base}"), (stop, f"{x} {base}")]
        card.live.append(f'<g clip-path="url(#c{i})">{band}</g>' + card.moved(f'<use href="#{kind}"/>', "translate", fly, "0 0 1 1") + label
                         + card.show(solved, (stop + .2, None)))
        card.still.append(band + f'<use href="#{kind}0" x="{x}" y="{base}"/>' + label + solved)
    y = 104 * rows + 36
    before = sheet(36, y, 696, 52) + text(60, y + 35, "Twenty public tickets. The ribbon is the price", 24)
    summary = f"Forkwing at low cost {cheap['solved']} for ${cheap['usd']:.2f}. Claude Code alone {alone['solved']} for ${alone['usd']:.2f}"
    after = sheet(36, y, 696, 52, LIME, LIME_EDGE) + text(384, y + 34, summary, 22, anchor="middle")
    card.live.append(card.show(before, (0, 5.4), fade=0) + card.show(after, (5.4, None), fade=0))
    card.still.append(after)
    return card


def receipts():
    """What ten tickets cost, done twice with each way of working. The printed part of a receipt is as long as the price."""
    names = dict(strong=("Opus", "alone"), told=("Opus,", "low cost"), first=("Forkwing,", "low cost"), both=("Forkwing,", "all Haiku"),
                 weak=("Haiku", "alone"))
    runs, found = records("small-first.jsonl"), {}
    for mode in names:
        mine = [run for run in runs if run["mode"] == mode]
        found[mode] = sum(r["usd"] for r in mine), sum(r["solved"] for r in mine), sum(len(r["tickets"]) for r in mine)
    about = ". ".join(f"{' '.join(names[mode])}: ${usd:.2f}, {solved} of {count} solved" for mode, (usd, solved, count) in found.items())
    card = Scene("What the same twenty jobs cost", f"Five till receipts, each as long as its price. {about}.", 760, 520, 6, 1, ("print",))
    top, full = 88, 318
    longest = max(usd for usd, *_ in found.values())
    card.defs.append(f'<clipPath id="slot"><path d="M0 {top}H760V520H0z"/></clipPath>')
    slot = f'<path d="M20 16H740V{top}H20z" fill="{INK}" stroke="{DUST}"/>'
    for i, (mode, (usd, solved, count)) in enumerate(found.items()):
        x, long, best = 34 + 140 * i, full * usd / longest, mode == "first"
        fill, edge = (LIME, LIME_EDGE) if best else (PAPER, EDGE)
        # From the slot to the tips of the teeth the paper is exactly as long as the price. Words hang below, so that they add nothing.
        card.defs.append(f'<path id="paper-{mode}" d="M{x} {top}h132v{long - 10:.2f}{"l-11 10-11-10" * 6}z" fill="{fill}"/>')
        lines = "".join(f'<path d="M{x + 18} {top + 16 + 14 * k}h{(66, 82, 52, 74)[k % 4]}m{(26, 10, 40, 18)[k % 4]} 0h6" stroke="{edge}" stroke-width="3"/>'
                        for k in range(max(0, int((long - 24) / 14))))
        y = top + long
        tag = (f'<path d="M{x + 66} {n(y - 8)}v26" stroke="{DUST}" stroke-width="2"/>' + sheet(x, y + 16, 132, 70, fill, edge)
               + text(x + 66, y + 49, f"${usd:.2f}", 31, anchor="middle") + text(x + 66, y + 75, f"{solved} of {count}", 22, INK if best else PENCIL, anchor="middle"))
        body = f'<use href="#paper-{mode}"/>{lines}{tag}'
        slot += "".join(text(x + 66, 46 + 27 * k, word, 23, LIME if best else PAPER, anchor="middle") for k, word in enumerate(names[mode]))
        start = .8 + .15 * i
        slide = card.moved(body, "translate", [(start, f"0 {-long - 100:.0f}"), (start + .6 + 2.4 * usd / longest, "0 0")], "0 0 .4 1")
        card.live.append(f'<g clip-path="url(#slot)">{slide}</g>')
        card.still.append(body)
    card.live.append(slot)
    card.still.append(slot)
    return card


def tape():
    """The minutes of three checks with real tickets, laid end to end for each way of working."""
    checks = (("40 new", "backlog-check-4.jsonl", 39), ("12 new done twice", "shared-check-2.jsonl", 24), ("13 mostly known", "shared-check.jsonl", 13))
    ways = ("named", "without", "superpowers")
    minutes = {mode: [] for mode in ways}
    for _, file, count in checks:
        for mode in ways:
            mine = [run for run in records(file) if run["mode"].replace("installed", "named") == mode]
            if sum(run["solved"] for run in mine) != count:
                raise SystemExit("The records changed. Draw it again.")
            minutes[mode].append(sum(run["seconds"] for run in mine) / 60)
    about = ". ".join(f"{NAMES[mode]}: " + ", ".join(f"{value:.0f} minutes for {check[0]}" for value, check in zip(found, checks)) for mode, found in minutes.items())
    card = Scene("Real tickets from open-source projects", f"Three folded paper tapes. {about}. In each check all three solved the same number of tickets.",
                 760, 336, 6, 1, ("print",))
    longest = max(map(sum, minutes.values()))
    for i, (mode, found) in enumerate(minutes.items()):
        y, x, best = 20 + 92 * i, 36, mode == "named"
        tones = (LIME, "#b2e536", LIME) if best else (KRAFT, "#bda477", KRAFT)
        whole = text(0, 0, "", 1)[:0]
        for k, value in enumerate(found):
            width = 696 * value / longest
            whole += (f'<path d="M{n(x)} {y + 26}h{n(width)}l{-4 if k % 2 else 4} 24 {4 if k % 2 else -4} 24h{n(-width)}l{(0, 4, -4)[k]} -24z" '
                      f'fill="{tones[k]}"/>' + text(x + 14 if width > 60 else x + width / 2, y + 59, f"{value:.0f}", 25, anchor="" if width > 60 else "middle"))
            x += width
        label = f'<path d="M36 {y - 8}h{len(NAMES[mode]) * 12 + 24}v34h{-len(NAMES[mode]) * 12 - 24}z" fill="{PAPER}"/>' + text(48, y + 17, NAMES[mode], 23)
        stop = .4 + 4 * sum(found) / longest
        card.defs.append(f'<clipPath id="c{i}"><path d="M0 {y - 10}H{n(x + 6)}v90H0z">'
                         + card.track("", [(.4, f"{36 - x:.0f} 0"), (stop, "0 0")], "translate", "0 0 1 1") + "</path></clipPath>")
        card.live.append(f'<g clip-path="url(#c{i})">{whole}</g>{label}')
        card.still.append(whole + label)
    y = 292
    legend = sheet(36, y, 696, 38) + text(48, y + 27, "Minutes: " + ", ".join(name for name, *_ in checks) + " tickets", 23)
    card.live.append(legend)
    card.still.append(legend)
    return card


def cart():
    """Follow a price into the cart, then read the test count on the receipt."""
    run = old_test()
    broken, missed = (run[name]["output"] for name in ("broken", "missed"))
    if not re.search(r"^OK .*test_prices$", broken, re.M) or not re.search(r"^NEW FAIL .*test_cart\.py$", broken, re.M) or not (
            "Result: 1 NOT RUN" in missed and "Ran 0 tests" in missed and run["missed"]["status"] == 1):
        raise SystemExit("The cart replay changed. Draw it again.")
    error = re.search(r"new: test_total .* - (\w+):", broken)[1]
    price = re.search(r"4\.50 EUR", str(SHOW_EUR))[0]
    total = re.search(r"6\.49 EUR", PRICES["test_cart.py"])[0]
    card = Scene("Did the cart pass?",
                 f"The new price {price} passes its test. The cart cannot add text. Forkwing finds a {error} in test_cart.py. "
                 "After a repair the test filter matches nothing. The runner says OK, but Forkwing says NOT RUN.",
                 640, 396, 16, 2, ("print",))
    change, passed, follow, fail, retry, count = 1.6, 3, 5, 7, 10, 12.5

    def slip(x, name, value, color=INK):
        return (sheet(x, 76, 232, 136) + text(x + 20, 118, name, 28, PENCIL)
                + f'<path d="M{x + 20} 134h192" stroke="{CREASE}" stroke-width="2"/>'
                + text(x + 20, 186, value, 36, color))

    def turn(front, back, at):
        def side(body, start, a, b):
            return '<g transform="translate(0 144)">' + card.moved(
                f'<g transform="translate(0 -144)">{body}</g>', "scale", [(start, a), (start + .25, b)]) + "</g>"
        return (card.show(side(front, at - .25, "1 1", "1 0"), (0, at), fade=0)
                + card.show(side(back, at, "1 0", "1 1"), (at, None), fade=0))

    left, right = slip(24, "prices.py", price), slip(384, "cart.py", error, RED)
    thread = f'<path d="M256 144Q320 224 384 144" fill="none" stroke="{RED}" stroke-width="4"/>'
    good, bad = sticker(236, 76, 21), sticker(596, 76, 21, False)
    card.live += [turn(slip(24, "prices.py", "4.5"), left, change), card.show(good, (passed, None)),
                  card.show(turn(slip(384, "cart.py", total), right, fail), (0, retry), fade=0),
                  card.show(bad, (fail + .3, retry)), card.show(thread, (follow, retry)),
                  card.show(turn(slip(384, "test_cart.py", "OK"), slip(384, "test_cart.py", "0 tests", RED), count),
                            (retry, None), fade=0)]
    flight = [(0, "140 66"), (follow - .5, "140 66"), (follow + .6, "320 138"), (fail, "492 66")]
    card.live.append(card.moved(flying("lime", .85, .8, high=44, phase=.5, until=32), "translate", flight))
    card.still += [left, right, thread, good, bad, f'<g transform="translate(492 66)">{bird("lime", .85, 20)}</g>']

    def receipt(first, second, color=INK):
        return (sheet(24, 240, 592, 136) + text(48, 292, first, 30, color)
                + f'<path d="M48 308h544" stroke="{EDGE}" stroke-dasharray="6 8" stroke-width="2"/>'
                + text(48, 354, second, 29))

    for start, end, one, two in [
        (0, passed, "Show prices in euros", "The number becomes text"),
        (passed, follow, "The price test passes", "Who else uses prices.py?"),
        (follow, fail, "The cart adds up prices", "Forkwing runs its old test"),
        (fail, retry, "NEW FAIL   test_cart.py", "The cart cannot add text"),
        (retry, count, "After a fix, try again", "The test runner says OK"),
        (count, None, "Result: 1 NOT RUN", "Cart fixed? Forkwing cannot tell"),
    ]:
        card.live.append(card.show(receipt(one, two, RED if start in (fail, count) else INK), (start, end), fade=0))
    card.still.append(receipt("NEW FAIL   test_cart.py", "0 tests. Result: 1 NOT RUN", RED))
    return card


def local():
    """Illustrate a possible exchange. No model session is replayed here."""
    card = Scene("Fix the cart total", "Illustration. The same agent and local model try the same task. "
                 "On the left the model thinks and stops without an edit. On the right the relay supplies "
                 "a file and a test command. The agent edits cart.py and runs the test.", 640, 380, 10, 1, ("print",))
    page = (sheet(16, 12, 608, 56) + text(36, 50, "Fix the cart total", 32)
            + text(604, 49, "Illustration", 26, PENCIL, anchor="end"))
    for x, label in ((16, "Agent alone"), (328, "With relay")):
        page += (sheet(x, 84, 296, 276) + text(x + 148, 126, label, 30, anchor="middle")
                 + f'<path d="M{x + 20} 144h256" stroke="{EDGE}" stroke-width="2"/>')
    page += (f'<path d="M104 212a60 20 0 1 1 120 0a60 20 0 1 1-120 0M384 212h184" '
             f'fill="none" stroke="{PENCIL}" stroke-width="2" stroke-dasharray="5 8"/>')
    card.live.append(page)
    card.still.append(page)

    def line(x, y, words, color=INK):
        return text(x, y, words, 29, color, anchor="middle")

    loop = ["104 212", "122 198", "164 192", "206 198", "224 212", "206 226", "164 232", "122 226", "104 212"]
    for path in ([(i * .4, point) for i, point in enumerate(loop)] + [(4, "164 212")],
                 [(0, "396 212"), (1.6, "396 212"), (3.2, "476 212"), (5.6, "552 212")]):
        flight = flying("lime", .64, .8, until=path[-1][0], low=-8, high=24, phase=.5)
        card.live.append(card.moved(flight, "translate", path, "0 0 1 1"))
        card.still.append(f'<g transform="translate({path[-1][1]})">{bird("lime", .64, 24)}</g>')
    stopped = line(164, 292, "Stopped") + line(164, 336, "No change", RED)
    edit, ran = line(476, 292, "Edited cart.py"), line(476, 336, "Test ran")
    card.live += [card.show(line(164, 292, "Thinking..."), (0, 4), fade=0), card.show(stopped, (4, None), fade=0),
                  card.show(line(476, 292, "cart.py", PENCIL), (0, 3.2), fade=0), card.show(edit, (3.2, None), fade=0),
                  card.show(line(476, 336, "make test", PENCIL), (0, 5.6), fade=0), card.show(ran, (5.6, None), fade=0)]
    card.still += [stopped, edit, ran]
    return card


def gate():
    """A bird that wants to leave with work that nobody tested as a whole."""
    run = stopped()
    said = "nobody tested all changes together"
    if [step["status"] for step in run.values()] != [0, 2, 0, 0] or said not in run["first"]["output"]:
        raise SystemExit("The replay changed. Draw it again.")
    card = Scene("Not finished yet", "Replay of the real gate. The lime bird wants to leave with its note Done. A barrier comes down, because each task "
                 f"was tested alone but {said}. The bird turns back, the test of everything passes, the barrier opens and it flies out.",
                 760, 384, 13, 2, ("print",))
    live, still = card.live, card.still
    down, back, tested, up = 2.6, 5.0, 7.6, 9.0
    page = (sheet(36, 86, 300, 190) + text(60, 126, "Tested", 24, PENCIL) + f'<path d="M60 142h252" stroke="{CREASE}" stroke-width="2"/>'
            + text(60, 186, "each task alone", 29) + text(60, 240, "all together", 29))
    good, better = sticker(300, 177, 17), sticker(300, 231, 17)
    for layer in (live, still):
        layer += [page, good]
    live.append(card.show(better, (tested, None)))
    still.append(better)
    stripes = "".join(f'<path d="M{x} -9h20l-10 18h-20z" fill="{RED}"/>' for x in range(-128, -20, 40))
    arm = f'<path d="M0-9H-144v18H0z" fill="{PAPER}"/>{stripes}<path d="M0 9H-144" stroke="{EDGE}" stroke-width="2"/>'
    post = f'<path d="M690 128h26v148h-26z" fill="{KRAFT}"/><path d="M716 128l8 8v140h-8z" fill="{KRAFT_EDGE}"/><circle cx="703" cy="156" r="6" fill="{INK}"/>'
    live.append('<g transform="translate(703 156)">' + card.moved(arm, "rotate", [(0, 78), (down - .3, 78), (down, 0), (up, 0), (up + .5, 78)]) + "</g>" + post)
    still.append(f'<g transform="translate(703 156) rotate(78)">{arm}</g>' + post)
    note = f'<g transform="translate(-34 20) rotate(-5)">{sheet(0, 0, 92, 38, LIME, LIME_EDGE)}{text(14, 28, "Done!", 25)}</g>'
    path = [(0, "-110 150"), (.5, "-110 150"), (down, "470 128"), (down + .35, "446 134"), (back, "446 134"), (back + 1.2, "420 70"), (tested + .4, "420 70"),
            (up + .3, "470 110"), (up + 2, "880 60")]
    live.append(card.moved(flying("lime", .95, .8, high=44, phase=.5, until=26) + note, "translate", path))
    for layer in (live, still):  # room for the wings and the open barrier
        layer[:] = ['<g transform="translate(0 14)">' + "".join(layer) + "</g>"]
    says = [("Every agent says that its part works", 0, down, PAPER), ("Stop: " + said, down, back, PAPER),
            ("So it runs all tests on the finished work", back, tested, PAPER), ("Nothing new fails", tested, up, PAPER), ("Now it may finish", up, None, LIME)]
    for words, start, end, fill in says:
        strip = sheet(36, 312, 696, 60, fill, LIME_EDGE if fill == LIME else EDGE) + text(60, 351, words, 27, RED if start == down else INK)
        live.append(card.show(strip, (start, end), fade=0))
    still.append(strip)
    return card


VISUALS = {"gate.svg": gate, "public.svg": public, "hero.svg": hero, "twelve.svg": twelve, "five.svg": five,
           "receipts.svg": receipts, "tape.svg": tape, "cart.svg": cart, "local.svg": local}

if __name__ == "__main__":
    for name, draw in VISUALS.items():
        (ASSETS / name).write_text(draw().svg(), encoding="utf-8")
        print(name, (ASSETS / name).stat().st_size, "bytes")
