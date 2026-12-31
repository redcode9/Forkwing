"""The first picture of the README: every agent gets a lane, the lanes fill side by side, one shared test finds the mistake."""
import re

from bench.demo.paper import CREASE, DUST, EDGE, INK, KRAFT, LIME, LIME_EDGE, PAPER, PENCIL, RED, Scene, bird, flying, sheet, sticker, text
from bench.demo.tickets import TESTS, TICKETS, replay

SPLIT, START, TEST, FOUND, AGAIN, DONE, END = 1.6, 3.4, 6.4, 8.0, 10.0, 12.0, 17
LIST, LANE = (24, 338), (386, 350)       # x and width of the tickets and of the lanes
TOP, ROW, GAP = 96, 62, 10
SPEED = (2.0, 2.7, 1.6, 2.3, 2.9)        # drawn, not measured
BUSY = "#ffc247"


def hero():
    run = replay()
    owners, first, last = run["owners"], run["reported"], run["fixed"]
    tests = re.findall(r"def test_(\w+)", TESTS)
    if first["failed"] != ["export_refused"] or last["failed"]:
        raise SystemExit("The replay changed. Draw it again.")
    lanes = {}
    for ticket in TICKETS:
        lanes.setdefault(owners[ticket["id"]], []).append(ticket)
    lanes = sorted(lanes.items())
    bottom = TOP + len(TICKETS) * (ROW + GAP)
    card = Scene("Forkwing: many agents, one finished job",
                 f"Scripted replay. Six tickets go to {len(lanes)} agents that work side by side. The two tickets for orders.py go to one agent. "
                 f"Then {first['total']} tests run on all changes together. One fails, because anyone can download the orders. "
                 "The same agent repairs it and all tests pass.", 760, bottom + 76, END, 3, ("hand-list", "print"))
    live, still = card.live, card.still
    card.defs.append(f'<g id="s">{sticker(0, 0, 16)}</g><g id="x">{sticker(0, 0, 16, False)}</g>')

    # One sentence above says what happens now.
    done = "Done. All tests pass."
    says = [("1", "You give it a list of tickets", 0, SPLIT, PAPER, EDGE, INK), ("2", "Every agent gets its own files", SPLIT, START, PAPER, EDGE, INK),
            ("3", "They work at the same time", START, TEST, PAPER, EDGE, INK), ("4", "All changes are tested together", TEST, FOUND, PAPER, EDGE, INK),
            ("!", "Anyone can download the orders", FOUND, AGAIN, RED, RED, "#fff"), ("5", "The same agent repairs it", AGAIN, DONE, PAPER, EDGE, INK),
            ("", done, DONE, None, LIME, LIME_EDGE, INK)]
    for mark, words, start, end, fill, edge, color in says:
        strip = sheet(24, 14, 712, 60, fill, edge) + text(96 if mark else 48, 55, words, 32, color)
        if mark:
            strip += f'<circle cx="62" cy="44" r="19" fill="{"#fff" if mark == "!" else INK}"/>' + text(62, 53, mark, 25, RED if mark == "!" else PAPER, anchor="middle")
        live.append(card.show(strip, (start, end), fade=0))
    still.append(strip)
    # On the lime strip at the end the bird is dark enough to see because it is drawn in paper.
    for layer, body in ((live, flying("cream", .62, .7, high=44, phase=.5, until=END * 3)), (still, bird("cream", .62, 30))):
        layer.append(f'<g transform="translate(676 46)">{body}</g>')

    y = TOP
    for k, (agent, mine) in enumerate(lanes):
        tall = len(mine) * (ROW + GAP) - GAP
        x, wide = LANE
        for i, ticket in enumerate(mine):
            note = sheet(LIST[0], y + i * (ROW + GAP), LIST[1], ROW) + text(LIST[0] + 20, y + i * (ROW + GAP) + 40, ticket["title"], 26, font="h")
            live.append(note)
            still.append(note)
        broken = mine[0]["id"] == "export"
        joint = "".join(f'<path d="M{LIST[0] + LIST[1] + 3} {y + i * (ROW + GAP) + ROW / 2:g}H{x}" stroke="{PENCIL}" stroke-width="3"/>' for i in range(len(mine)))
        base = sheet(x, y, wide, tall, CREASE, EDGE) + joint
        middle = y + tall / 2 + 9
        label = text(x + 20, middle, agent, 27) + text(x + 122, middle, mine[0]["file"], 24)
        clip = f'<clipPath id="l{k}"><path d="M{x} {y}h{wide}v{tall}h{-wide}z"/></clipPath>'
        card.defs.append(clip)

        def fill(color, start, end):
            """The lane fills from the left while its agent works."""
            bar = card.moved(f'<path d="M{x - wide} {y}h{wide}v{tall}h{-wide}z" fill="{color}"/>', "translate", [(start, "0 0"), (end, f"{wide} 0")], "0 0 1 1")
            return f'<g clip-path="url(#l{k})">{bar}</g>'

        stop, lit = START + SPEED[k], TEST + .3 + .2 * k
        good = f'<path d="M{x} {y}h{wide}v{tall}h{-wide}z" fill="{LIME}"/><path d="M{x} {y + tall - 1}h{wide}" stroke="{LIME_EDGE}" stroke-width="2"/>'
        seal = f'<use href="#s" x="{x + wide - 32}" y="{y + tall / 2:g}"/>'
        parts = base + fill(BUSY, START, stop)
        if broken:
            bad = f'<path d="M{x} {y}h{wide}v{tall}h{-wide}z" fill="{RED}"/>'
            white = text(x + 20, middle, agent, 27, "#fff") + text(x + 122, middle, "test fails", 24, "#fff")
            parts += (card.show(good, (DONE, None), fade=0) + label
                      + card.show(bad + white + f'<use href="#x" x="{x + wide - 32}" y="{y + tall / 2:g}"/>', (FOUND, AGAIN), fade=0)
                      + card.show(base + fill(BUSY, AGAIN, DONE - .2) + label, (AGAIN, DONE), fade=0)
                      + card.show(seal, (DONE, None), fade=0))
        else:
            parts += card.show(good, (lit, None), fade=0) + label + card.show(seal, (lit, None), fade=0)
        live.append(f'<path d="M{x} {y}h{wide}v{tall}h{-wide}z" fill="none" stroke="{DUST}" stroke-width="2" stroke-dasharray="6 7"/>')
        live.append(card.show(parts, (SPLIT + .2 * k, None)))
        still.append(base + good + label + seal)
        y += tall + GAP

    # One dot for each real test.
    line = bottom + 6
    live.append(sheet(24, line, 712, 52))
    live.append(card.show(sheet(24, line, 712, 52, LIME, LIME_EDGE), (DONE, None), fade=0))
    still.append(sheet(24, line, 712, 52, LIME, LIME_EDGE))
    count = "{} of {} tests pass"
    full = text(48, line + 35, count.format(last["total"], last["total"]), 26)
    live += [card.show(text(48, line + 35, f"{first['total']} tests wait", 26, PENCIL), (0, TEST), fade=0),
             card.show(text(48, line + 35, "The tests run", 26), (TEST, FOUND), fade=0),
             card.show(text(48, line + 35, count.format(first["total"] - len(first["failed"]), first["total"]), 26, RED), (FOUND, DONE), fade=0),
             card.show(full, (DONE, None), fade=0)]
    still.append(full)
    for i, test in enumerate(tests):
        dot = f'<circle cx="{712 - 34 * (len(tests) - 1 - i)}" cy="{line + 26}" r="11" {{}}/>'
        lit, ok = TEST + .2 + .13 * i, dot.format(f'fill="{INK}"')
        live.append(dot.format(f'fill="none" stroke="{KRAFT}" stroke-width="3"'))
        if test in first["failed"]:
            live += [card.show(dot.format(f'fill="{RED}"'), (lit, DONE), fade=0), card.show(ok, (DONE, None), fade=0)]
        else:
            live.append(card.show(ok, (lit, None), fade=0))
        still.append(ok)
    return card
