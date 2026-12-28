"""Folded paper for the README pictures: birds with real folds, sheets, ribbons, stickers and one clock.

Everything readable is written on paper, so one picture works on a light and on a dark page. A bird is a small
model with three dimensions. We project its folds and let SMIL move the corners, because every browser can do that
in a picture. A picture has two layers: `live` moves, `still` is the final state for people who want no motion.
"""
from base64 import b64encode
from html import escape
from math import cos, pi, radians, sin, sqrt
from pathlib import Path

FONTS = Path(__file__).parent / "fonts"
INK, PENCIL, RED, DUST = "#1b1830", "#6b6478", "#c8321f", "#8b8794"
PAPER, EDGE, CREASE = "#f6edd8", "#d3c29c", "#e4d7b8"
LIME, LIME_EDGE = "#ccff4f", "#93c122"
KRAFT, KRAFT_EDGE = "#cdb58a", "#a88f63"
TONES = dict(cream=((140, 116, 78), (209, 187, 142), (243, 229, 198)), lime=((118, 158, 22), (176, 228, 52), (222, 255, 128)),
             kraft=((132, 107, 66), (190, 164, 116), (222, 201, 160)))
SOFT = ".4 0 .2 1"


def n(value):
    return f"{value:.1f}".removesuffix(".0").replace("-0.", "-.").removeprefix("0") or "0" if abs(value) >= .05 else "0"


def part(value):
    return f"{value:.3f}".rstrip("0").rstrip(".").removeprefix("0") or "0"


# The bird: x is forward, y is towards the reader, z is up.

def facets(flap, spread=1.0):
    """The nine folds of a bird whose wings stand at `flap` degrees. `spread` 0 is a flat packet."""
    a, b = radians(flap), radians(flap * .55 + 8)

    def wing(side):
        def at(x, y, z):
            return x, side * (3 + spread * y), z
        ky, kz = 38 * spread * cos(a), 6 + 38 * spread * sin(a)
        root = [(20, 3 * side, 7), (-20, 3 * side, 5)]
        front, back = at(6, 36 * cos(a), 6 + 36 * spread * sin(a)), at(-22, 36 * cos(a), 5 + 36 * spread * sin(a))
        tip = -26, side * (3 + ky + 38 * spread * cos(b)), kz + 38 * spread * sin(b)
        return [[root[0], front, back, root[1]], [front, tip, back]]

    beak, neck, throat = (66, 0, 12), (44, 0, 17), (40, 0, 6)
    chest, belly, back, rump, tail = (12, 0, -12), (-14, 0, -8), (20, 0, 9), (-18, 0, 7), (-66, 0, 20)
    return [*wing(-1), [neck, beak, throat], [back, neck, throat, chest], [back, chest, belly], [back, belly, rump],
            [rump, tail, belly], *wing(1)]


def project(point, yaw=8, pitch=34):
    x, y, z = point
    turn, tilt = radians(yaw), radians(pitch)
    return x * cos(turn) + y * sin(turn) * .9, -z * cos(tilt) + (y * cos(turn) - x * sin(turn)) * sin(tilt)


def shade(fold, tone, index):
    low, middle, high = TONES[tone]
    if 2 <= index <= 6:  # the body stands upright, so its folds get fixed tones
        light = (.3, .62, .95, .7, .42)[index - 2]
    else:
        u, v = ([fold[k][i] - fold[0][i] for i in range(3)] for k in (1, 2))
        normal = u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]
        size = sqrt(sum(c * c for c in normal)) or 1
        sign = -1 if normal[2] < 0 else 1
        light = .5 + .5 * sign * sum(c * l for c, l in zip(normal, (.25, -.36, .9))) / size
        light = max(0, min(1, (light - .45) / .55))
    one, two, part = (low, middle, light * 2) if light < .5 else (middle, high, light * 2 - 1)
    return "#" + "".join(f"{round(a + (b - a) * part):02x}" for a, b in zip(one, two))


def corners(fold, scale):
    """The corners on the page. Browsers read `1-2` as two numbers, which keeps the file small."""
    size = round if scale < 1.3 else n
    return " ".join(f"{size(scale * x)},{size(scale * y)}" for x, y in map(project, fold)).replace(",-", "-").replace(" -", "-")


def fold_shape(points, fill, moves=""):
    return f'<polygon points="{points}" fill="{fill}" stroke="{fill}">{moves}</polygon>'


def bird(tone="cream", scale=1.0, flap=30):
    return "".join(fold_shape(corners(f, scale), shade(f, tone, i)) for i, f in enumerate(facets(flap)))


def flying(tone="cream", scale=1.0, seconds=.5, until=20, low=-22, high=58, steps=6, phase=0):
    """A bird that beats its wings. It stops after `until` seconds."""
    angles = [low + (high - low) * (.5 - .5 * cos(2 * pi * (i / steps + phase))) for i in range(steps)]
    poses = [facets(angle) for angle in [*angles, angles[0]]]
    clock = f'dur="{seconds}s" repeatCount="{int(until / seconds)}"'
    shapes = []
    for i in range(9):
        folds = [pose[i] for pose in poses]
        points, fills = [corners(f, scale) for f in folds], [shade(f, tone, i) for f in folds]
        moves = "" if len(set(points)) == 1 else f'<animate attributeName="points" {clock} values="{";".join(points)}"/>'
        moves += "" if len(set(fills)) == 1 else f'<animate attributeName="fill" {clock} values="{";".join(fills)}"/>'
        shapes.append(fold_shape(points[0], fills[0], moves).replace(f' stroke="{fills[0]}"', "" if moves else f' stroke="{fills[0]}"'))
    return "".join(shapes)


def text(x, y, value, size=24, fill=INK, font="p", anchor=""):
    place = f' text-anchor="{anchor}"' if anchor else ""
    return f'<text x="{n(x)}" y="{n(y)}" class="{font}" font-size="{size}" fill="{fill}"{place}>{escape(value, False)}</text>'


def sheet(x, y, width, height, fill=PAPER, edge=EDGE, shadow=True):
    """A piece of paper with a shadow, which only a light page shows, and a cut lower edge."""
    under = f'<path d="M{n(x + 3)} {n(y + 5)}h{n(width)}v{n(height)}h{n(-width)}z" fill="{INK}" opacity=".13"/>'
    return ((under if shadow else "") +
            f'<path d="M{n(x)} {n(y)}h{n(width)}v{n(height)}h{n(-width)}z" fill="{fill}"/>'
            f'<path d="M{n(x)} {n(y + height - 1)}h{n(width)}" stroke="{edge}" stroke-width="2"/>')


def sticker(x, y, size=15, good=True):
    d = f"M{n(-size * .45)} 0l{n(size * .32)} {n(size * .36)} {n(size * .62)} {n(-size * .74)}" if good else \
        f"M{n(-size * .36)} {n(-size * .36)}l{n(size * .72)} {n(size * .72)}m0 {n(-size * .72)}l{n(-size * .72)} {n(size * .72)}"
    fill, line = (LIME, INK) if good else (RED, "#fff")
    return (f'<g transform="translate({n(x)} {n(y)})"><circle r="{size}" fill="{fill}" stroke="{LIME_EDGE if good else RED}"/>'
            f'<path d="{d}" fill="none" stroke="{line}" stroke-width="{n(size / 5.5)}"/></g>')


class Scene:
    """One picture with one clock. Every track is a list of (second, value)."""

    def __init__(self, title, about, width, height, seconds, plays=2, fonts=("hand", "print")):
        self.title, self.about, self.width, self.height = title, about, width, height
        self.seconds, self.plays, self.fonts = seconds, plays, fonts
        self.defs, self.live, self.still = [], [], []

    def track(self, attribute, keys, kind="", ease=SOFT):
        keys = sorted(keys, key=lambda key: key[0])
        if keys[0][0] > 0:
            keys.insert(0, (0, keys[0][1]))
        if keys[-1][0] < self.seconds:
            keys.append((self.seconds, keys[-1][1]))
        times = ";".join(part(t / self.seconds) for t, _ in keys)
        values = ";".join(str(value) for _, value in keys)
        smooth = f' calcMode="spline" keySplines="{";".join([ease] * (len(keys) - 1))}"' if ease else ""
        head = f'<animateTransform attributeName="transform" type="{kind}"' if kind else f'<animate attributeName="{attribute}"'
        return f'{head} dur="{self.seconds}s" repeatCount="{self.plays}" fill="freeze" keyTimes="{times}" values="{values}"{smooth}/>'

    def steps(self, attribute, marks):
        """Values that change at once."""
        times = ";".join(part(t / self.seconds) for t, _ in marks)
        return (f'<animate attributeName="{attribute}" dur="{self.seconds}s" repeatCount="{self.plays}" fill="freeze" calcMode="discrete" '
                f'keyTimes="{times}" values="{";".join(str(v) for _, v in marks)}"/>')

    def at(self, moments, length, values):
        """A short change of the corners that starts at each of the moments, in every round."""
        begins = ";".join(f"{n(moment + self.seconds * round_)}s" for round_ in range(self.plays) for moment in moments)
        return f'<animate attributeName="points" begin="{begins}" dur="{length}s" fill="freeze" values="{";".join(values)}"/>'

    def seen(self, *spans, fade=.12):
        """An opacity track that is 1 inside the spans. A span that ends with None lasts."""
        if fade < .05:  # no fade, only on and off
            marks = [(0, int(spans[0][0] == 0))] + [mark for a, b in spans for mark in ((a, 1), (b, 0)) if mark[0]]
            return self.steps("opacity", marks)
        keys = []
        for start, end in spans:
            keys += [(0, 1)] if start == 0 else [(max(0, start - fade), 0), (start, 1)]
            keys += [] if end is None else [(end, 1), (end + fade, 0)]
        if keys[0] != (0, 1):
            keys.insert(0, (0, 0))
        return self.track("opacity", keys, ease="")

    def show(self, markup, *spans, fade=.12):
        return f"<g>{self.seen(*spans, fade=fade)}{markup}</g>"

    def moved(self, markup, kind, keys, ease=SOFT):
        return f'<g>{self.track("", keys, kind, ease)}{markup}</g>'

    def svg(self):
        faces = "".join(f'@font-face{{font-family:{name[0]};src:url(data:font/woff2;base64,{b64encode((FONTS / f"{name}.woff2").read_bytes()).decode()})}}'
                        f'.{name[0]}{{font-family:{name[0]},{"cursive" if name[0] == "h" else "sans-serif"}}}' for name in self.fonts)
        return "\n".join([
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}" width="{self.width}" height="{self.height}" '
            'role="img" aria-labelledby="t d">',
            f'<title id="t">{escape(self.title, False)}</title><desc id="d">{escape(self.about, False)}</desc>',
            f"<style>{faces}polygon{{stroke-width:.7}}polygon,path{{stroke-linejoin:round;stroke-linecap:round}}.still{{display:none}}"
            "@media(prefers-reduced-motion:reduce){.live{display:none}.still{display:inline}}</style>",
            f'<defs>{"".join(self.defs)}</defs>', f'<g class="live">{"".join(self.live)}</g>',
            f'<g class="still">{"".join(self.still)}</g>', "</svg>", ""])


def smooth(points, step=.2):
    """Positions along a soft curve through (second, x, y, ...) points, for a track without easing."""
    out = []
    for i in range(len(points) - 1):
        a, b, c, d = points[max(0, i - 1)], points[i], points[i + 1], points[min(len(points) - 1, i + 2)]
        count = max(1, round((c[0] - b[0]) / step))
        for k in range(count):
            u = k / count
            span = c[0] - b[0]
            row = [b[0] + u * span]
            for j in range(1, len(b)):
                enter = (c[j] - a[j]) / (c[0] - a[0]) * span
                leave = (d[j] - b[j]) / (d[0] - b[0]) * span
                row.append((2 * u**3 - 3 * u**2 + 1) * b[j] + (u**3 - 2 * u**2 + u) * enter
                           + (3 * u**2 - 2 * u**3) * c[j] + (u**3 - u**2) * leave)
            out.append(row)
    return [*out, list(points[-1])]
