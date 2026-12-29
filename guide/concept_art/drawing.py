"""Small SVG primitives for a question and its worked diagram, in one coordinate system."""

from contextlib import contextmanager
from html import escape
from math import atan2, cos, sin
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
W = 360
# Each tone has separate ink, pastel fill, and solid mark colours.
PALETTE = {
    "n": ("#415c58", "#eaf0ee", "#79938d"),
    "b": ("#254f85", "#e1edff", "#497ab5"),
    "g": ("#065e50", "#d7f2e6", "#13826d"),
    "o": ("#8d4119", "#ffead8", "#c0682c"),
    "v": ("#654189", "#eee6f9", "#8660ac"),
}
NIGHT = {
    "n": ("#c5d8d4", "#233836", "#829d97"),
    "b": ("#b7d7ff", "#203b55", "#79acec"),
    "g": ("#96ebc9", "#16443c", "#59c4a6"),
    "o": ("#ffc195", "#503323", "#f3a466"),
    "v": ("#dbc4ff", "#3b2f54", "#bb98e6"),
}


def chart_styles(night=False):
    """Use the same drawing on light GitHub canvases and in both reader themes."""
    palette = NIGHT if night else PALETTE
    selector = ':root[data-theme="dark"] .kd' if night else ".kd"
    rules = [
        f"{selector} .paper{{fill:{'#112625' if night else '#ffffff'}}}",
        f"{selector} .line{{stroke:{'#3c5350' if night else '#d8e4e1'}}}",
    ]
    for key, (ink, fill, solid) in palette.items():
        rules += [
            f"{selector} .t{key}{{fill:{ink}}}",
            f"{selector} .f{key}{{fill:{fill}}}",
            f"{selector} .s{key}{{stroke:{solid}}}",
            f"{selector} .m{key}{{fill:{solid}}}",
        ]
    return "\n".join(rules)


class Drawing:
    """The top part is a diagram. The bottom line asks what to track and then gives the result."""

    def __init__(self, description, hint, result, height=156):
        self.description = description
        self.hint = hint
        self.result = result
        self.height = height
        self.layers = {"base": [], "before": [], "after": []}
        self.active = "base"

    @contextmanager
    def layer(self, name):
        previous = self.active
        self.active = name
        try:
            yield
        finally:
            self.active = previous

    def put(self, element):
        self.layers[self.active].append(element)

    def text(self, x, y, label, c="n", size=14, *, align="middle", weight=560):
        self.put(
            f'<text x="{x:g}" y="{y:g}" class="t{c}" font-size="{size}" font-weight="{weight}" text-anchor="{align}">{escape(str(label))}</text>'
        )

    def box(self, x, y, w, h, c="n", *, r=5, solid=False, edge=False, dash=False):
        if w <= 0 or h <= 0:
            raise ValueError((x, y, w, h))
        style = ("m" if solid else "f") + c if c else "paper"
        if edge or dash:
            style += " s" + (c or "n")
        extra = ' stroke-dasharray="3 3"' if dash else ""
        self.put(
            f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r}" class="{style}"{extra}/>'
        )

    def node(self, x, y, w, label, c="b", h=30, *, size=14, edge=False, dash=False):
        self.box(x, y, w, h, c, edge=edge, dash=dash)
        self.text(x + w / 2, y + h / 2 + size * 0.34, label, c or "n", size)

    def choice(self, x, y, w, answer, c="g", h=30, *, ask="?", size=14):
        with self.layer("before"):
            self.node(x, y, w, ask, "n", h, size=size, dash=True)
        with self.layer("after"):
            self.node(x, y, w, answer, c, h, size=size, edge=True)

    def path(self, coords, c="n", *, width=1.6, dash=False):
        style = "s" + c if c else "line"
        extra = ' stroke-dasharray="4 3"' if dash else ""
        self.put(
            f'<path d="{coords}" class="{style}" stroke-width="{width}" fill="none" stroke-linejoin="round" stroke-linecap="round"{extra}/>'
        )

    def line(self, x, y, u, v, c="n", *, width=1.5, dash=False):
        self.path(f"M{x:g} {y:g}L{u:g} {v:g}", c, width=width, dash=dash)

    def arrow(self, x, y, u, v, c="n", *, dash=False):
        slope = atan2(v - y, u - x)
        self.line(x, y, u, v, c, dash=dash)
        a, b = 5 * cos(slope), 5 * sin(slope)
        self.path(
            f"M{u - a - b * 0.78:.2f} {v - b + a * 0.78:.2f}L{u:g} {v:g}L{u - a + b * 0.78:.2f} {v - b - a * 0.78:.2f}",
            c,
        )

    def dot(self, x, y, c="g", r=4):
        self.put(f'<circle cx="{x:g}" cy="{y:g}" r="{r}" class="m{c}"/>')

    def cells(self, x, y, step, labels, colors="b", *, h=26, gap=3, size=14):
        for i, label in enumerate(labels):
            c = colors if len(colors) == 1 else colors[i]
            if label is None:
                continue
            if label == "?":
                self.node(x + i * step, y, step - gap, label, "n", h, size=size, dash=True)
            elif label == "":
                self.box(x + i * step, y, step - gap, h, c, r=3)
            else:
                self.node(x + i * step, y, step - gap, label, c, h, size=size)

    def chain(self, y, labels, colors="bvg", *, x=14, w=332, h=31, gap=24, size=14):
        width = (w + gap) / len(labels) - gap
        for i, label in enumerate(labels):
            start = x + i * (width + gap)
            if i:
                self.arrow(start - gap + 4, y + h / 2, start - 4, y + h / 2)
            self.node(start, y, width, label, colors[i], h, size=size)

    def svg(self, info, *, domain=None):
        """The reader supplies a title; give exported pictures their own visible header."""
        standalone = domain is not None
        caption = info["label"]
        front = f"{caption}。{self.description} {self.hint}"
        back = f"{caption}。{self.description} {self.result}"
        height = self.height + (39 if standalone else 0)
        dims = f'viewBox="0 0 {W} {height}"'
        if standalone:
            dims += f' width="{2 * W}" height="{2 * height}"'
        else:
            dims += f' data-answer-label="{escape(back)}"'
        result = [
            (
                f'<svg xmlns="http://www.w3.org/2000/svg" class="kd" {dims} role="img" '
                f'aria-label="{escape(back if standalone else front)}" font-family="Inter, PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif">'
            )
        ]
        if standalone:
            result += [
                f"<title>{escape(caption)}</title>",
                f"<desc>{escape(info['answer'])}</desc>",
                f"<style>{chart_styles()}</style>",
            ]
        result.append(f'<rect width="{W}" height="{height}" rx="10" class="paper"/>')
        if standalone:
            result += [
                f'<text x="14" y="26" class="tg" font-size="17" font-weight="650">{escape(caption)}</text>',
                f'<text x="346" y="25" class="tn" font-size="13" text-anchor="end">{escape(domain)}</text>',
                '<path d="M14 38H346" class="line"/>',
                '<g class="kd-sheet" transform="translate(0 39)">',
            ]
        result.extend(self.layers["base"])
        y = self.height - 34
        result.append(f'<path class="line" stroke-width="1" d="M14 {y}H346"/>')
        for side, text, c in [("before", self.hint, "n"), ("after", self.result, "g")]:
            if standalone and side == "before":
                continue
            result.extend(
                [
                    f'<g class="kd-{side}">',
                    *self.layers[side],
                    f'<text x="180" y="{self.height - 12}" class="t{c}" font-size="14" font-weight="620" text-anchor="middle">{escape(text)}</text>',
                    "</g>",
                ]
            )
        if standalone:
            result.append("</g>")
        result.append("</svg>")
        return "\n".join(result)
