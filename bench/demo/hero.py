"""The first picture of the README: a list of wishes becomes birds, the birds become the finished page."""
import re

from bench.demo.paper import (CREASE, DUST, EDGE, INK, LIME, LIME_EDGE, PAPER, PENCIL, RED, Scene, bird, corners, facets, flying,
                              fold_shape, n, shade, sheet, smooth, sticker, text)
from bench.demo.tickets import TESTS, TICKETS, replay

BEAT = .5                                    # one beat of the wings, all flights start and end on it
FOLD, FLY, LAND, OPEN = 1.5, 2.5, 5.0, 6.0   # the notes fold, the birds fly, the birds land, the pieces lie open
AGAIN, OUT, BACK, FIXED = 8.3, 9.0, 10.5, 11.2
END = 14
MORPH, SIZE = .4, .95                      # seconds that a bird needs to open, and its size
LIST, PAGE = (36, 148, 396), (464, 148, 268)  # x, y and width of the list and of the page
ROW = 56
STRIP = 520                                   # y of the strip below


def pieces():
    """The page in five pieces, one for each agent: ticket ids, height and content. The values are those of the replay."""
    x, width = 20, PAGE[2]
    line = f'<path d="M20 44H{width - 20}" stroke="{CREASE}" stroke-width="2"/>'
    return [
        (("heading", "total"), 64, text(x, 43, "Orders", 32) + text(width - 20, 42, "7.92", 24, anchor="end")),
        (("search",), 60, f'<path d="M20 12H{width - 20}V48H20z" fill="#fffaf0" stroke="{EDGE}" stroke-width="2"/>' + text(34, 38, "PEN", 22)
         + text(width - 34, 38, "Pen, blue", 22, PENCIL, anchor="end")),
        (("tax",), 84, line + text(x, 32, "Notebook", 22) + text(width - 20, 32, "5.49", 22, anchor="end")
         + text(x, 70, "Pen, blue", 22) + text(width - 20, 70, "2.43", 22, anchor="end")),
        (("export",), 64, f'<path d="M20 10h132v44H20z" fill="{INK}"/>' + text(86, 40, "Download", 22, PAPER, anchor="middle")
         + text(width - 20, 40, "admins", 22, PENCIL, anchor="end")),
        (("signup",), 64, f'<path d="M20 12h132v40H20z" fill="#fffaf0" stroke="{EDGE}" stroke-width="2"/>' + text(34, 40, "Email", 22, PENCIL)
         + text(width - 20, 40, "required", 22, PENCIL, anchor="end")),
    ]


def morph(card, moments, length, scale, closing=False):
    """Nine folds that open from a flat packet to the first pose of the flight, or close again."""
    poses = [facets(flap, spread) for spread, flap in ((0, 8), (.35, 8), (.75, -5), (1, -22))]
    shapes = []
    for i in range(9):
        values = [corners(pose[i], scale * size) for pose, size in zip(poses, (.55, .7, .85, 1))]
        values = values[::-1] if closing else values
        shapes.append(fold_shape(values[0], shade(poses[-1][i], "cream", i), card.at(moments, length, values)))
    return "".join(shapes)


def hero():
    run = replay()
    owners, first, last = run["owners"], run["reported"], run["fixed"]
    tests = re.findall(r"def test_(\w+)", TESTS)
    if first["failed"] != ["export_refused"] or last["failed"]:
        raise SystemExit("The replay changed. Draw it again.")
    card = Scene("Forkwing: a list goes in, a finished page comes out",
                 f"Scripted replay. Six wishes on paper fold into {len(set(owners.values()))} birds. Two wishes for one file share a bird. The birds unfold "
                 f"into one page. One of {first['total']} tests fails: anyone can download the orders. That piece flies again. Then all pass.",
                 760, 600, END, 2, ("hand-list", "print-few"))
    lx, ly, lw = LIST
    px, py, pw = PAGE
    still, live = card.still, card.live

    # The name on a ribbon, pulled by the lead bird.
    name = (f'<path d="M36 34l26 34-26 34h60V34z" fill="{LIME_EDGE}"/><path d="M84 24H420l12 14v60l-12 10H84z" fill="{LIME}"/>'
            f'<path d="M84 24l12 10v68l-12 6z" fill="#b2e536"/><path d="M420 24l12 14v60l-12 10z" fill="#b2e536"/>'
            f'{text(116, 88, "Forkwing", 66)}<path d="M432 68Q500 96 576 82" fill="none" stroke="{DUST}" stroke-width="2"/>')
    card.defs.append(f'<g id="n">{name}</g>')
    name = '<use href="#n"/>'
    drift = [(0, "-26 0"), (1.6, "0 0")]
    live.append(card.moved(name + f'<g transform="translate(646 80)">{flying("lime", 1.08, .9, high=40, phase=.5, until=END * 2)}</g>', "translate", drift))
    still.append(name + f'<g transform="translate(646 80)">{bird("lime", 1.08, 20)}</g>')

    # The list. A row fades while its copy is away and gets a sticker when its tests pass.
    order = [t["id"] for t in TICKETS]
    height = ROW * len(order)
    paper = sheet(lx, ly, lw, height) + "".join(f'<path d="M{lx} {ly + ROW * i}h{lw}" stroke="{CREASE}" stroke-width="2"/>' for i in range(1, len(order)))
    live.append(paper)
    still.append(paper)
    card.defs.append(f'<g id="s">{sticker(0, 0)}</g><circle id="o9" cy="{STRIP + 30}" r="9"/>')
    mark = f'<use href="#s" x="{lw - 32}" y="{ROW // 2}"/>'
    for i, ticket in enumerate(TICKETS):
        y = ly + ROW * i
        words = f'<g id="w{i}">{text(24, 37, ticket["title"], 27, font="h")}</g>'
        card.defs.append(words)
        good = 7.0 + .1 * i
        fixed = 11.7 if ticket["id"] == "export" else good
        lone = [t["file"] for t in TICKETS].index(ticket["file"]) == i  # the second wish for a file leaves its row earlier
        live.append(f'<g transform="translate({lx} {y})"><g>{card.steps("opacity", [(0, 1), (FOLD if lone else FOLD - .5, .3), (fixed, 1)])}'
                    f'<use href="#w{i}"/></g>{card.show(mark, (fixed, None))}</g>')
        still.append(f'<g transform="translate({lx} {y})"><use href="#w{i}"/>{mark}</g>')

    # The pieces of the page lie open from OPEN on.
    top = {}
    y = py
    for k, (ids, tall, content) in enumerate(pieces()):
        top[k] = y, tall
        card.defs.append(f'<g id="p{k}">{sheet(0, 0, pw, tall, edge=CREASE, shadow=False)}{content}</g>')
        still.append(f'<use href="#p{k}" x="{px}" y="{y}"/>')
        y += tall

    # What all birds do at the same moments: the paper folds twice, opens as a bird, flies, closes and unfolds.
    def folding(width, tall, start, end, closing=False):
        """A sheet of `width` whose right half turns over its left half. Then the packet gets smaller. Origin: middle of the left half."""
        middle, a = (start + end) / 2, width / 2
        turn = [(start, "1 1"), (middle, "-1 1")] if not closing else [(middle, "-1 1"), (end, "1 1")]
        small = [(middle, "1 1"), (end, ".42 .5")] if not closing else [(start, ".42 .5"), (middle, "1 1")]
        flap = card.moved(f'<path d="M0 0h{a:g}v{tall}h{-a:g}z" fill="{PAPER}"/>', "scale", turn)
        inner = (f'<g transform="translate({-a / 2:g} {-tall / 2:g})"><path d="M0 0h{a:g}v{tall}h{-a:g}z" fill="{EDGE}"/></g>'
                 f'<g transform="translate({a / 2:g} {-tall / 2:g})">{flap}</g>')
        return card.show(card.moved(inner, "scale", small), (start, end), fade=0)

    def body(times, wide, narrow, tall):
        fold, fly, land, done = times
        return (folding(wide, ROW, fold, fly - MORPH) + folding(narrow, tall, land + MORPH, done, True)
                + "".join(card.show(f'<use href="#{part}"/>', span, fade=0)
                          for part, span in (("o", (fly - MORPH, fly)), ("fly", (fly, land)), ("c", (land, land + MORPH)))))

    card.defs.append(f'<g id="fly">{flying("cream", SIZE, BEAT, until=END * 2)}</g>'
                     f'<g id="o">{morph(card, (FLY - MORPH, OUT - MORPH), MORPH, SIZE)}</g>'
                     f'<g id="c">{morph(card, (LAND, BACK), MORPH, SIZE, True)}</g>'
                     f'<g id="k">{body((FOLD, FLY, LAND, OPEN), lw, pw, 64)}</g>'
                     f'<g id="k2">{body((AGAIN, OUT, BACK, FIXED), pw, pw, 64)}</g>')
    ready = []
    circle = [(560, 200), (668, 250), (610, 320), (520, 390), (664, 430)]
    for k, (ids, tall, _) in enumerate(pieces()):
        y, tall = top[k]
        row = order.index(ids[0])
        x0, y0 = lx + lw / 4, ly + ROW * row + ROW / 2
        x1, y1 = px + pw / 4, y + tall / 2
        cx, cy = circle[k]
        swing = 26 + 6 * k
        points = [(0, x0, y0), (FLY - MORPH, x0, y0), (FLY, x0 + 10, y0 - 14), (FLY + .8, (x0 + cx) / 2, (y0 + cy) / 2 - swing), (FLY + 1.4, cx, cy),
                  (FLY + 1.8, cx + 24, cy + swing / 2), (FLY + 2.1, x1 + 60, (cy + y1) / 2 + 8), (LAND, x1 + 6, y1 - 10), (LAND + MORPH, x1, y1), (END, x1, y1)]
        path = [(t, f"{round(a)} {round(b)}") for t, a, b in smooth(points[2:8], .25)]
        path = [(0, f"{n(x0)} {n(y0)}"), (FLY - MORPH, f"{n(x0)} {n(y0)}"), *path, (LAND + MORPH, f"{n(x1)} {n(y1)}")]
        live.append(card.show(card.moved('<use href="#k"/>', "translate", path, ease=""), (FOLD, OPEN), fade=0))
        for other in ids[1:]:  # the second wish for the same file slides under the first
            up = order.index(other)
            slide = [(FOLD - .5, f"{lx} {ly + ROW * up}"), (FOLD, f"{lx} {ly + ROW * row}")]
            note = sheet(0, 0, lw, ROW, edge=CREASE) + f'<use href="#w{up}"/>'
            live.insert(len(live) - 1, card.show(card.moved(note, "translate", slide), (FOLD - .5, FOLD), fade=0))
        ready.append(f'<use href="#p{k}" x="{px}" y="{y}"/>')
        if "export" in ids:
            live.append(card.show(ready.pop(), (OPEN, AGAIN), (FIXED, None), fade=0))
            loop = [(OUT, x1, y1 - 10), (OUT + .3, x1 + 90, y1 - 70), (OUT + .6, x1 + 120, y1 - 190), (OUT + .9, x1 - 10, y1 - 230),
                    (OUT + 1.15, x1 - 60, y1 - 120), (BACK, x1, y1 - 10)]
            path = [(0, f"{n(x1)} {n(y1)}"), (OUT - MORPH, f"{n(x1)} {n(y1)}"), *[(t, f"{round(a)} {round(b)}") for t, a, b in smooth(loop, .15)],
                    (BACK + MORPH, f"{n(x1)} {n(y1)}")]
            turn = [(OUT, "0"), (OUT + .3, "-50"), (OUT + .6, "-120"), (OUT + .9, "-200"), (OUT + 1.15, "-290"), (BACK, "-360")]
            live.append(card.show(card.moved(card.moved('<use href="#k2"/>', "rotate", turn, ease=""), "translate", path, ease=""),
                                  (AGAIN, FIXED), fade=0))
            ring = (f'<path d="M{px + 8} {y + 34}c-6-34 60-40 120-32s60 60-10 62-120 4-108-40" fill="none" stroke="{RED}" stroke-width="4" '
                    f'pathLength="1" stroke-dasharray="1">{card.track("stroke-dashoffset", [(7.7, 1), (8.1, 0)])}</path>')
            live.append(card.show(ring, (7.7, AGAIN)))

    live.insert(-3, card.show("".join(ready), (OPEN, None), fade=0))

    # The strip below: what happens now, and one cell for each real test.
    sy = STRIP
    base = sheet(lx, sy, 696, 60)
    live.append(base)
    still.append(sheet(lx, sy, 696, 60, LIME, LIME_EDGE))
    done = f"{last['total']} of {last['total']} tests pass"
    live.append(card.show(sheet(lx, sy, 696, 60, LIME, LIME_EDGE), (12.1, None)))
    says = [("You write down what you want", 0, FOLD, INK), ("Every job gets its own agent", FOLD, FLY + .8, INK),
            ("They work at the same time", FLY + .8, OPEN, INK), ("Then everything is tested", OPEN, 7.7, INK),
            ("Anyone can download the orders", 7.7, AGAIN + .1, RED), ("Back to the agent that made it", AGAIN + .1, 12.1, INK), (done, 12.1, None, INK)]
    for words, start, end, color in says:
        live.append(card.show(text(lx + 24, sy + 39, words, 27, color), (start, end), fade=0))
    still.append(text(lx + 24, sy + 39, done, 27))
    places = [lx + 696 - 32 - 24 * (len(tests) - 1 - i) for i in range(len(tests))]
    live.append(card.show(f'<g fill="none" stroke="{EDGE}" stroke-width="2">' + "".join(f'<use href="#o9" x="{x}"/>' for x in places) + "</g>", (OPEN, 12)))
    for i, (x, test) in enumerate(zip(places, tests)):
        dot, lit = f'<use href="#o9" x="{x}" fill="{{}}"/>', 6.4 + .12 * i
        if test in first["failed"]:
            live += [card.show(dot.format(RED), (lit, 11.7), fade=0), card.show(dot.format(INK), (11.7, None), fade=0)]
        else:
            live.append(card.show(dot.format(INK), (lit, None), fade=0))
        still.append(dot.format(INK))
    return card
