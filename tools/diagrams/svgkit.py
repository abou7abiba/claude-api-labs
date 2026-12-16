# Copied from the arch-diagram-svg skill (assets/svgkit.py). Used by build.py in this folder.
#!/usr/bin/env python3
"""svgkit — tiny, dependency-free builder for on-brand architecture SVGs.

Every node/actor/database attaches data-label/data-explain so the diagram is clickable
in the student web app. Output is a single standalone <svg> string (no external refs).

Palette: green=key, navy=structure, teal=support, slate=muted, risk=red.
Fonts degrade via a system stack (no installed font required).

Minimal example:
    from svgkit import Diagram
    d = Diagram(960, 540, title="Component diagram", eyebrow="ORDER FLOW")
    a  = d.actor(70, 250, "Customer", explain="Places and tracks orders.")
    s  = d.node(320, 220, "Ordering Service", "checkout & order state",
                icon="gear", color="green",
                explain="Central to the flow; a bottleneck here slows every order.")
    db = d.database(660, 235, "Orders DB", explain="Stores orders; high write volume.")
    d.arrow(a, s); d.arrow(s, db); d.arrow(db, s, data=True)
    print(d.render())
"""
from html import escape

C = dict(green="#50B04D", navy="#23254E", navy2="#3A3C66", teal="#2F5E78",
         slate="#5B5D7E", cream="#F4ECDC", panel="#EDEEF3", risk="#C0392B",
         caution="#E1A100", white="#FFFFFF")
FONT = 'Lato,\'Segoe UI\',system-ui,Arial,sans-serif'

# minimal two-tone icon paths (256x256 viewbox), drawn white inside a colored chip.
ICONS = {
    "gear":  "M128 80a48 48 0 100 96 48 48 0 000-96zm0 32a16 16 0 110 32 16 16 0 010-32z"
             "M120 24h16l6 26a72 72 0 0122 9l24-14 12 12-14 24a72 72 0 019 22l26 6v16l-26 6a72 72 0 01-9 22l14 24-12 12-24-14a72 72 0 01-22 9l-6 26h-16l-6-26a72 72 0 01-22-9l-24 14-12-12 14-24a72 72 0 01-9-22l-26-6v-16l26-6a72 72 0 019-22l-14-24 12-12 24 14a72 72 0 0122-9z",
    "server":"M56 48h144a12 12 0 0112 12v40a12 12 0 01-12 12H56a12 12 0 01-12-12V60a12 12 0 0112-12zm16 28a10 10 0 100 20 10 10 0 000-20zM56 136h144a12 12 0 0112 12v40a12 12 0 01-12 12H56a12 12 0 01-12-12v-40a12 12 0 0112-12zm16 28a10 10 0 100 20 10 10 0 000-20z",
    "db":    "M128 40c40 0 72 12 72 28v120c0 16-32 28-72 28s-72-12-72-28V68c0-16 32-28 72-28zm0 12c-33 0-56 9-56 16s23 16 56 16 56-9 56-16-23-16-56-16z",
    "user":  "M128 56a36 36 0 100 72 36 36 0 000-72zM64 200a64 64 0 01128 0z",
    "api":   "M92 60l-52 68 52 68 20-14-40-54 40-54zM164 60l-20 14 40 54-40 54 20 14 52-68z",
    "chat":  "M48 56h160v96H120l-40 32v-32H48z",
    "llm":   "M96 40a56 56 0 0164 84c-4 8-4 12-4 20v8H100v-8c0-8 0-12-4-20a56 56 0 010-64zM100 168h56v16h-56zM108 192h40v12h-40z",
    "vector":"M128 40l88 44-88 44-88-44zM40 128l88 44 88-44M40 172l88 44 88-44",
    "shield":"M128 40l72 28v52c0 46-30 74-72 88-42-14-72-42-72-88V68z",
    "globe": "M128 40a88 88 0 100 176 88 88 0 000-176zm0 16c30 0 40 32 40 72s-10 72-40 72-40-32-40-72 10-72 40-72zM52 104h152M52 152h152",
    "chart": "M56 200V96h28v104zm58 0V56h28v144zm58 0v-72h28v72z",
    "doc":   "M72 40h72l40 40v136H72zM144 40v40h40",
    "rocket":"M128 32c40 24 56 64 56 104l-24 24h-64l-24-24c0-40 16-80 56-104zm0 56a16 16 0 100 32 16 16 0 000-32z",
    "cloud": "M84 176a40 40 0 010-80 52 52 0 01100 8 32 32 0 01-8 72z",
    "flag":  "M72 40v176M72 48h96l-16 28 16 28H72",
    "bulb":  "M128 40a56 56 0 0132 102c-8 6-8 10-8 18h-48c0-8 0-12-8-18a56 56 0 0132-102zM104 176h48v14h-48z",
}
_COLORMAP = {"green": C["green"], "navy": C["navy"], "teal": C["teal"],
             "slate": C["slate"], "risk": C["risk"], "caution": C["caution"]}


def _icon(name, cx, cy, r=16, chip="green"):
    """Colored chip with a white icon glyph centered at (cx,cy)."""
    chip_c = _COLORMAP.get(chip, C["green"])
    out = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{chip_c}"/>']
    p = ICONS.get(name)
    if p:
        s = (r * 1.7) / 256.0
        tx = cx - 128 * s
        ty = cy - 128 * s
        out.append(f'<g transform="translate({tx:.2f},{ty:.2f}) scale({s:.4f})">'
                   f'<path d="{p}" fill="#FFFFFF"/></g>')
    return "".join(out)


class _Node:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h
    @property
    def cx(self): return self.x + self.w / 2
    @property
    def cy(self): return self.y + self.h / 2
    def port(self, side):
        return {"l": (self.x, self.cy), "r": (self.x + self.w, self.cy),
                "t": (self.cx, self.y), "b": (self.cx, self.y + self.h)}[side]


class Diagram:
    def __init__(self, w=960, h=540, title="", eyebrow="", bg="panel"):
        self.w, self.h = w, h
        self.title, self.eyebrow = title, eyebrow
        self.bg = C.get(bg, "none") if bg else "none"
        self.body = []

    # ---- helpers ----
    def _txt(self, x, y, s, size=13, fill="navy", weight="400", anchor="start", halo=False):
        extra = ' paint-order="stroke" stroke="#fff" stroke-width="3"' if halo else ''
        return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                f'text-anchor="{anchor}" fill="{C.get(fill,fill)}" font-family="{FONT}"{extra}>'
                f'{escape(str(s))}</text>')

    def _g(self, label, explain, inner):
        attrs = ''
        if label: attrs += f' data-label="{escape(label)}"'
        if explain: attrs += f' data-explain="{escape(explain)}"'
        return f'<g{attrs}>{inner}</g>'

    # ---- nodes ----
    def node(self, x, y, title, sub="", w=200, h=84, icon=None, color="navy", explain=""):
        stroke = C.get(color, C["navy"])
        inner = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#FFFFFF" '
                 f'stroke="{stroke}" stroke-width="1.6" filter="url(#sh)"/>')
        tx = x + 20
        if icon:
            inner += _icon(icon, x + 30, y + h / 2 - (6 if sub else 0), 16, color)
            tx = x + 56
        ty = y + h / 2 - (4 if sub else -5)
        inner += self._txt(tx, ty, title, 14, "navy", "700")
        if sub:
            inner += self._txt(tx, ty + 18, sub, 11.5, "slate")
        self.body.append(self._g(title, explain, inner))
        return _Node(x, y, w, h)

    def actor(self, x, y, name, explain=""):
        # x,y = top-left of a ~64x84 actor block
        cx = x + 32
        inner = (f'<circle cx="{cx}" cy="{y+18}" r="16" fill="{C["navy"]}"/>'
                 f'<path d="M{cx-26},{y+78} a26,30 0 0 1 52,0 z" fill="{C["navy"]}"/>')
        inner += self._txt(cx, y + 100, name, 12.5, "navy", "700", "middle")
        self.body.append(self._g(name, explain, inner))
        return _Node(x, y, 64, 84)

    def database(self, x, y, name, w=110, h=80, explain=""):
        rx, ry = w / 2, 12
        cx = x + rx
        inner = (f'<path d="M{x},{y+ry} a{rx},{ry} 0 0 0 {w},0 v{h-2*ry} '
                 f'a{rx},{ry} 0 0 1 -{w},0 z" fill="{C["teal"]}" filter="url(#sh)"/>'
                 f'<ellipse cx="{cx}" cy="{y+ry}" rx="{rx}" ry="{ry}" fill="{C["teal"]}" '
                 f'stroke="#FFFFFF" stroke-opacity="0.4"/>')
        inner += self._txt(cx, y + h / 2 + 6, name, 12.5, "white", "700", "middle")
        self.body.append(self._g(name, explain, inner))
        return _Node(x, y, w, h)

    def band(self, x, y, w, h, name, tint="panel", name_color="navy"):
        inner = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" '
                 f'fill="{C.get(tint,tint)}"/>')
        inner += self._txt(x + 16, y + h / 2 + 5, name, 13, name_color, "700")
        self.body.append(inner)
        return _Node(x, y, w, h)

    def chevron(self, x, y, w, h, label, color="navy", explain=""):
        tip = h / 2
        pts = f"{x},{y} {x+w-tip},{y} {x+w},{y+h/2} {x+w-tip},{y+h} {x},{y+h} {x+tip},{y+h/2}"
        inner = (f'<polygon points="{pts}" fill="{C.get(color,color)}" filter="url(#sh)"/>')
        inner += self._txt(x + w / 2, y + h / 2 + 5, label, 13, "white", "700", "middle")
        self.body.append(self._g(label, explain, inner))
        return _Node(x, y, w, h)

    def badge(self, x, y, n, r=13):
        self.body.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{C["green"]}"/>'
                         + self._txt(x, y + 4, n, 12, "white", "800", "middle"))

    def note(self, x, y, w, h, text, tint="cream", explain="", label=""):
        inner = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{C.get(tint,tint)}"/>')
        # naive wrap
        words, line, lines = str(text).split(), "", []
        for wd in words:
            if len(line) + len(wd) > int(w / 7):
                lines.append(line); line = wd
            else:
                line = (line + " " + wd).strip()
        if line: lines.append(line)
        for k, ln in enumerate(lines[:6]):
            inner += self._txt(x + 12, y + 22 + k * 16, ln, 12, "navy")
        self.body.append(self._g(label, explain, inner))
        return _Node(x, y, w, h)

    # ---- edges ----
    def arrow(self, a, b, data=False, label="", from_side=None, to_side=None):
        fs = from_side or ("r" if b.cx >= a.cx else "l")
        ts = to_side or ("l" if b.cx >= a.cx else "r")
        x1, y1 = a.port(fs); x2, y2 = b.port(ts)
        if data:
            style = (f'stroke="{C["green"]}" stroke-width="1.6" stroke-dasharray="5 4" '
                     f'marker-end="url(#arrowG)"')
        else:
            style = f'stroke="{C["navy"]}" stroke-width="1.6" marker-end="url(#arrow)"'
        self.body.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" {style}/>')
        if label:
            self.body.append(self._txt((x1 + x2) / 2, (y1 + y2) / 2 - 6, label, 11, "slate",
                                       "400", "middle", halo=True))

    def raw(self, svg_fragment):
        self.body.append(svg_fragment)

    # ---- output ----
    def render(self):
        defs = (
            '<defs>'
            '<filter id="sh" x="-20%" y="-20%" width="140%" height="140%">'
            '<feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#23254E" flood-opacity="0.18"/>'
            '</filter>'
            '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            '<path d="M0,0 L10,5 L0,10 z" fill="#23254E"/></marker>'
            '<marker id="arrowG" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            '<path d="M0,0 L10,5 L0,10 z" fill="#50B04D"/></marker>'
            '</defs>')
        head = ""
        if self.bg != "none":
            head += f'<rect x="0" y="0" width="{self.w}" height="{self.h}" rx="16" fill="{self.bg}"/>'
        if self.eyebrow:
            head += self._txt(28, 34, self.eyebrow.upper(), 11, "slate", "700")
        if self.title:
            head += self._txt(28, 58, self.title, 20, "navy", "700")
        return (f'<svg viewBox="0 0 {self.w} {self.h}" xmlns="http://www.w3.org/2000/svg" '
                f'font-family="{FONT}">{defs}{head}{"".join(self.body)}</svg>')


if __name__ == "__main__":
    d = Diagram(960, 540, title="Component diagram — order flow", eyebrow="Order flow")
    a = d.actor(70, 250, "Customer", explain="Places and tracks orders.")
    s = d.node(320, 220, "Ordering Service", "checkout & order state", icon="gear",
               color="green", explain="Central to the flow; a bottleneck here slows every order.")
    db = d.database(700, 235, "Orders DB", explain="Stores orders; high write volume.")
    d.arrow(a, s); d.arrow(s, db); d.arrow(db, s, data=True, label="confirm")
    print(d.render())
