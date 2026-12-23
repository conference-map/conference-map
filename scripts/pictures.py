#!/usr/bin/env python3
"""Draw the vector pictures of the READMEs, in Chinese and in English, into docs/.

    pip install "fonttools[woff]" uharfbuzz
    python scripts/build_pages.py       (writes site/data/trails.json, the cities of every conference)
    python scripts/pictures.py

    docs/hero.<lang>.svg            the globe, with the cities of three conferences joined one after another
    docs/skies/<slug>.<lang>.svg    one small map for each discipline: the cities of its next meetings
    docs/data.<lang>.svg            how the data gets from the official websites to the site

Everything on them is real: the outlines and stars of the site (site/assets/geo), its fonts, turned into
outlines because GitHub shows a picture without loading fonts, and its data. Only needed again when the
design changes, a discipline is added, or the small maps have become out of date.
"""
from __future__ import annotations

import calendar
import datetime as dt
import html
import io
import json
import math
import os

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE, OUT = os.path.join(ROOT, "site"), os.path.join(ROOT, "docs")
NIGHT, SKY, INK, MUTE, FAINT = "#0c1433", "#1b2a66", "#f4efe2", "#aab6e0", "#8492c6"   # as in style.css
GOLD, PALE, LINE, NODE = "#ffe3a1", "#cddaff", "#dfe6ff", "#c3cdf2"
COAST, BORDER, GRID, MILKY = "#5f79cb", "#22306b", "#33468d", "#8fa6ea"               # as in sky.js


def load(*path):
    with open(os.path.join(SITE, *path), encoding="utf-8") as fh:
        return json.load(fh)


def n(v: float, places: int = 1) -> str:
    s = f"{v:.{places}f}".rstrip("0").rstrip(".") if places else f"{v:.0f}"
    return "0" if s in ("-0", "") else s


# ---------- lettering ----------
class Face:
    """A font of the site at one weight, for outlines."""

    def __init__(self, name: str, weight: int | None = None):
        font = TTFont(os.path.join(SITE, "assets", "fonts", name))
        font.flavor = None
        raw = io.BytesIO()
        font.save(raw)
        self.has = set(font.getBestCmap())
        self.font = hb.Font(hb.Face(raw.getvalue()))
        if weight and "fvar" in font:
            self.font.set_variations({"wght": weight})
        self.glyphs: dict = {}

    def glyph(self, gid: int) -> list:
        if gid not in self.glyphs:
            out: list = []
            f = hb.DrawFuncs()
            f.set_move_to_func(lambda x, y, c: c.append(("M", x, y)))
            f.set_line_to_func(lambda x, y, c: c.append(("L", x, y)))
            f.set_quadratic_to_func(lambda a, b, x, y, c: c.append(("Q", a, b, x, y)))
            f.set_cubic_to_func(lambda a, b, d, e, x, y, c: c.append(("C", a, b, d, e, x, y)))
            f.set_close_path_func(lambda c: c.append(("Z",)))
            self.font.draw_glyph(gid, f, out)
            self.glyphs[gid] = out
        return self.glyphs[gid]


SONG = [Face(f"song-{k}.woff2") for k in ("ui", "names", "more-1", "more-2", "more-3", "more-4")]
SERIF = [Face("serif.woff2", 500), Face("serif-ext.woff2", 500), *SONG]
ITALIC = [Face("serif-italic.woff2", 400), *SERIF]
SANS = [Face("sans.woff2", 400), Face("sans-ext.woff2", 400), *SONG]


class Ink:
    """The letters of one picture. Each glyph is drawn once, in the units of its font, and used again and again."""

    def __init__(self):
        self.ids: dict = {}
        self.defs: list = []

    def use(self, face: Face, gid: int) -> str:
        key = (id(face), gid)
        if key not in self.ids:
            d = "".join(c[0] + " ".join(n(v, 0) for v in c[1:]) for c in face.glyph(gid)).replace(" -", "-")
            self.ids[key] = f"g{len(self.ids)}" if d else ""
            if d:
                self.defs.append(f'<path id="{self.ids[key]}" d="{d}"/>')
        return self.ids[key]

    def text(self, s: str, faces: list, size: float, x: float, y: float, fill: str = INK, anchor: str = "start", track: float = 0, halo: float = 0) -> str:
        """`track`: extra space between the letters, in ems. `halo`: width of a dark edge around them."""
        placed, width = shape(s, faces, track)
        k = size / 1000
        left = x - {"start": 0, "middle": width * k / 2, "end": width * k}[anchor]
        edge = f' stroke="{NIGHT}" stroke-opacity=".85" stroke-width="{n(2 * halo / k, 0)}" stroke-linejoin="round" paint-order="stroke"' if halo else ""
        uses = "".join(f'<use href="#{name}"' + (f' x="{n(px, 0)}"' if n(px, 0) != "0" else "") + "/>" for face, gid, px in placed if (name := self.use(face, gid)))
        return f'<g fill="{fill}"{edge} transform="translate({n(left)} {n(y)}) scale({n(k, 4)} -{n(k, 4)})">{uses}</g>'


def shape(s: str, faces: list, track: float = 0) -> tuple[list, float]:
    """[(face, glyph, x)] and the width of the whole, in thousandths of an em."""
    runs: list = []
    for ch in s:
        face = next((f for f in faces if ord(ch) in f.has), None)
        if not face:
            raise SystemExit(f"error: no font of the site has {ch!r}")
        if runs and runs[-1][0] is face:
            runs[-1][1] += ch
        else:
            runs.append([face, ch])
    pen, placed = 0.0, []
    for face, part in runs:
        buf = hb.Buffer()
        buf.add_str(part)
        buf.guess_segment_properties()
        hb.shape(face.font, buf, {"kern": True, "liga": not track, "lnum": True})
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            placed.append((face, info.codepoint, pen + pos.x_offset))
            pen += pos.x_advance + track * 1000
    return placed, pen - track * 1000


def wide(s: str, faces: list, size: float, track: float = 0) -> float:
    return shape(s, faces, track)[1] * size / 1000


# ---------- the earth and the sky ----------
def simplify(pts: list, tol: float) -> list:
    """Douglas-Peucker."""
    keep, stack = {0, len(pts) - 1}, [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = pts[a], pts[b]
        dx, dy = x2 - x1, y2 - y1
        q, far, at = dx * dx + dy * dy, tol * tol, None
        for i in range(a + 1, b):
            x, y = pts[i]
            t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / q)) if q else 0
            d = (x - x1 - t * dx) ** 2 + (y - y1 - t * dy) ** 2
            if d > far:
                far, at = d, i
        if at is not None:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return [pts[i] for i in sorted(keep)]


class World:
    """world.json: rings of land and lines of coast in degrees, with detail below `tol` degrees dropped."""

    def __init__(self, tol: float, smallest: float = 0):
        w = load("assets", "geo", "world.json")
        arcs = []
        for a in w["arcs"]:
            x = y = 0
            pts = []
            for dx, dy in zip(a[::2], a[1::2]):
                x, y = x + dx, y + dy
                pts.append((x / 100 - 180, y / 100 - 90))
            arcs.append(simplify(pts, tol))
        self.rings, small = [], set()
        for _, *polys in w["land"]:
            for poly in polys:
                for ids in poly:
                    ring: list = []
                    for i in ids:
                        ring += (arcs[i] if i >= 0 else arcs[~i][::-1])[1 if ring else 0:]
                    lons = [p[0] for p in ring]
                    if max(lons) - min(lons) > 180:             # over the edge at 180 degrees
                        ring = [(p[0] + 360 if p[0] < 0 else p[0], p[1]) for p in ring]
                    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))) / 2
                    if area * math.cos(math.radians(ring[0][1])) < smallest:
                        small |= {i if i >= 0 else ~i for i in ids}
                    else:
                        self.rings.append(ring)
        self.coast = [arcs[i] for i in w["coast"] if i not in small and len(arcs[i]) > 1]


class Globe:
    """The earth seen from far above one place."""

    def __init__(self, lon: float, lat: float, x: float, y: float, r: float):
        self.lon, self.lat, self.x, self.y, self.r = math.radians(lon), math.radians(lat), x, y, r

    def at(self, lon: float, lat: float) -> tuple[float, float, float]:
        """Place on the picture, and how far it is on this side of the edge (negative: hidden)."""
        a, b = math.radians(lon) - self.lon, math.radians(lat)
        u = math.cos(b) * math.sin(a)
        v = math.cos(self.lat) * math.sin(b) - math.sin(self.lat) * math.cos(b) * math.cos(a)
        w = math.sin(self.lat) * math.sin(b) + math.cos(self.lat) * math.cos(b) * math.cos(a)
        return self.x + u * self.r, self.y - v * self.r, w

    def line(self, pts: list) -> str:
        """The visible parts of a line."""
        out, cur, last = [], [], None
        for p in pts:
            q = self.at(*p)
            if last and (q[2] > 0) != (last[2] > 0):
                t = last[2] / (last[2] - q[2])
                edge = [last[i] + (q[i] - last[i]) * t for i in (0, 1)]
                d = math.hypot(edge[0] - self.x, edge[1] - self.y) or 1
                edge = (self.x + (edge[0] - self.x) * self.r / d, self.y + (edge[1] - self.y) * self.r / d)
                cur.append(edge)
                if q[2] <= 0:
                    out.append(cur)
                    cur = []
            if q[2] > 0:
                cur.append(q[:2])
            last = q
        out.append(cur)
        return "".join(path(c) for c in out if len(c) > 1)

    def fill(self, ring: list) -> str:
        """A ring of land, with its hidden part pressed against the edge of the globe."""
        pts = [self.at(*p) for p in ring]
        if all(p[2] <= 0 for p in pts):
            return ""
        out = []
        for x, y, w in pts:
            if w <= 0:
                d = math.hypot(x - self.x, y - self.y) or 1
                x, y = self.x + (x - self.x) * self.r / d, self.y + (y - self.y) * self.r / d
            out.append((x, y))
        return path(out, True)


def path(pts: list, close: bool = False) -> str:
    cells = [(round(x, 1), round(y, 1)) for x, y in pts]
    cells = [c for i, c in enumerate(cells) if not i or c != cells[i - 1]]
    if len(cells) < (3 if close else 2):
        return ""
    steps = " ".join(f"{n(b[0] - a[0])} {n(b[1] - a[1])}" for a, b in zip(cells, cells[1:]))
    return f"M{n(cells[0][0])} {n(cells[0][1])}l{steps}{'z' if close else ''}".replace(" -", "-")


def great_circle(a: tuple, b: tuple, step: float = 4) -> list:
    """Places between two places (lon, lat), a step of a few degrees at a time."""
    def vec(lon, lat):
        lon, lat = math.radians(lon), math.radians(lat)
        return math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)
    p, q = vec(*a), vec(*b)
    w = math.acos(max(-1, min(1, sum(i * j for i, j in zip(p, q)))))
    m = max(1, round(math.degrees(w) / step))
    out = []
    for i in range(m + 1):
        t = i / m
        s, u = (math.sin((1 - t) * w) / math.sin(w), math.sin(t * w) / math.sin(w)) if w else (1 - t, t)
        x, y, z = (i * s + j * u for i, j in zip(p, q))
        out.append((math.degrees(math.atan2(y, x)), math.degrees(math.asin(max(-1, min(1, z))))))
    return out


def stars() -> list:
    """(right ascension, declination, magnitude, colour) of the stars of the site."""
    s = load("assets", "geo", "sky.json")["stars"]
    tint = lambda bv: "#c9d6ff" if bv < 0 else "#f4f4ff" if bv < 6 else "#ffeec9" if bv < 11 else "#ffd3a1"
    return [(s[i] / 10, s[i + 1] / 10, s[i + 2] / 10, tint(s[i + 3])) for i in range(0, len(s), 4)]


def dots(pts: list) -> str:
    """Stars as (x, y, radius, colour, opacity): one path for each kind, so that there are few elements."""
    kinds: dict = {}
    for x, y, r, color, opacity in pts:
        kinds.setdefault((color, round(r * 2.5) / 2.5 or .4, round(opacity, 1)), []).append((x, y))
    return "".join(f'<path stroke="{c}" stroke-width="{n(2 * r)}" stroke-opacity="{n(o)}" d="' + "".join(f"M{n(x)} {n(y)}h0" for x, y in at) + '"/>'
                   for (c, r, o), at in sorted(kinds.items()))


def night(ra0: float, dec0: float, cx: float, cy: float, k: float, W: int, H: int, where=lambda x, y: True, dim: float = 1) -> str:
    """The stars of a picture, as they stand in the sky around one place in it. `k`: units for one degree."""
    out, c0 = [], math.radians(dec0)
    for ra, dec, mag, color in stars():
        a, b = math.radians(ra - ra0), math.radians(dec)
        w = 1 + math.sin(c0) * math.sin(b) + math.cos(c0) * math.cos(b) * math.cos(a)
        if w < .4:
            continue
        x = cx - 2 * math.degrees(math.cos(b) * math.sin(a) / w) * k                                     # east is on the left
        y = cy - 2 * math.degrees((math.cos(c0) * math.sin(b) - math.sin(c0) * math.cos(b) * math.cos(a)) / w) * k
        if 0 < x < W and 0 < y < H and where(x, y):
            out.append((x, y, max(.6, 3.3 - .56 * mag), color, max(.3, 1 - .13 * mag) * dim))
    return f'<g stroke-linecap="round">{dots(out)}</g>'


def light(color: str, name: str) -> str:
    """The light around a star, as a gradient."""
    return (f'<radialGradient id="{name}"><stop offset="0" stop-color="{color}" stop-opacity=".5"/><stop offset=".3" stop-color="{color}" stop-opacity=".16"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>')


def star(x: float, y: float, r: float, color: str, glow: str, rays: bool = False) -> str:
    out = f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r * 4)}" fill="url(#{glow})"/>'
    if rays:
        out += f'<path stroke="{color}" stroke-width="{n(max(.8, r * .22))}" stroke-opacity=".75" d="M{n(x - r * 3)} {n(y)}h{n(r * 6)}M{n(x)} {n(y - r * 3)}v{n(r * 6)}"/>'
    return out + f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{color}"/>'


def ground(coast: float) -> str:
    """The land (a path called "land"): what shows of the wide line behind it is the coast, the thin line on top is the borders."""
    return (f'<use href="#land" fill="none" stroke="{COAST}" stroke-width="{n(2 * coast)}" stroke-linejoin="round"/>'
            f'<use href="#land" fill="{NIGHT}" stroke="{BORDER}" stroke-width="{n(coast * .7)}" stroke-linejoin="round"/>')


def hairline(x1: float, y: float, x2: float, opacity: float = .55) -> str:
    return (f'<path stroke="{NODE}" stroke-opacity="{opacity}" stroke-width="1.6" d="M{n(x1)} {n(y)}H{n(x2)}"/>'
            f'<path fill="{NODE}" d="M{n(x1 - 3)} {n(y - 3)}h6v6h-6zM{n(x2 - 3)} {n(y - 3)}h6v6h-6z"/>')


def projector(x: float, y: float, width: float, turn: float) -> str:
    """templates/projector.svg with its colours written in; (x, y) is the middle of its foot."""
    k = width / 200
    with open(os.path.join(ROOT, "templates", "projector.svg"), encoding="utf-8") as fh:
        body = fh.read().split(">", 1)[1].rsplit("</svg>", 1)[0]
    for a, b in (('class="stand"', 'fill="none" stroke="#5f74c2"'), ('class="cage"', 'fill="none" stroke="#5f74c2"'), ('class="foot"', 'fill="#080e28" stroke="#8ea0e0"'),
                 ('class="body"', 'fill="#080e28" stroke="#8ea0e0"'), ('class="lens"', f'fill="{GOLD}"'), ('class="head"', f'transform="rotate({turn} 100 74)"')):
        body = body.replace(a, b)
    return f'<g transform="translate({n(x - 100 * k)} {n(y - 166 * k)}) scale({n(k, 3)})" stroke-width="{n(1.5 / k, 2)}" stroke-linejoin="round">{" ".join(body.split())}</g>'


def svg(w: int, h: int, defs: str, body: str, title: str, style: str = "") -> str:
    title = html.escape(title)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{title}"><title>{title}</title>'
            + (f"<style>{style}</style>" if style else "") + f'<defs>{defs}</defs>{body}</svg>\n')


def save(name: str, data: str):
    file = os.path.join(OUT, name)
    os.makedirs(os.path.dirname(file), exist_ok=True)
    with open(file, "w", encoding="utf-8") as fh:
        fh.write(data)
    print(f"docs/{name}: {len(data.encode()) / 1024:.0f} KB")


# ---------- the globe at the top ----------
HERO = (1600, 690)
SHOWN = (("life", "iubmb"), ("physics", "cospar"), ("math", "isi-wsc"))      # one after another; the last one stays
SLOT, STEP = 6.4, .3        # seconds for one conference, and for the line from one city to the next


def places(stops: list, globe: Globe, W: int) -> list:
    """Where the name of each city goes: the best of eight places beside its star, clear of the lines, the
    other names and the edge. (stop, x, y, anchor)"""
    seen = [(s, *globe.at(s[2], s[1])) for s in stops]
    lines = [great_circle((a[2], a[1]), (b[2], b[1]), 6) for a, b in zip(stops, stops[1:])]
    marks = [globe.at(*p)[:2] for l in lines for p in l if globe.at(*p)[2] > 0]
    boxes, out = [], []
    for s, x, y, w in sorted(seen, key=lambda s: -s[0][0]):
        if w < .05:
            continue
        size, far = (28, 1.75) if s is stops[-1] else (21, 1)      # the coming edition has a ring around its star
        long = wide(f"{s[0]} {s[3]}", SERIF, size)
        best = None
        for i, (dx, dy, a) in enumerate(((16, .33, "start"), (-16, .33, "end"), (0, 1.5, "middle"), (0, -.85, "middle"), (12, -.5, "start"), (12, 1.2, "start"), (-12, -.5, "end"), (-12, 1.2, "end"))):
            dx, dy = dx * far, dy + (far - 1) * .5 * (dy > 1) - (far - 1) * .5 * (dy < 0)
            left, base = x + dx - {"start": 0, "middle": long / 2, "end": long}[a], y + dy * size
            box = (left - 4, base - size * .8, left + long + 4, base + size * .28)
            cost = i + 400 * sum(b[0] < box[2] and box[0] < b[2] and b[1] < box[3] and box[1] < b[3] for b in boxes)
            cost += 14 * sum(box[0] < p[0] < box[2] and box[1] < p[1] < box[3] for p in marks)
            cost += 900 * (box[2] > W - 24)
            cost += 45 * (max(math.hypot(u - globe.x, v - globe.y) for u in (box[0], box[2]) for v in (box[1], box[3])) > globe.r - 2 and a != "start")
            cost += 45 * (a == "start" and min(math.hypot(box[0] - globe.x, v - globe.y) for v in (box[1], box[3])) < globe.r < max(math.hypot(box[2] - globe.x, v - globe.y) for v in (box[1], box[3])) and abs(dx) < 16 * far)
            cost += 120 * sum(o is not s and box[0] - 6 < ox < box[2] + 6 and box[1] - 6 < oy < box[3] + 6 for o, ox, oy, ow in seen if ow > 0)
            if best is None or cost < best[0]:
                best = (cost, box, x + dx, base, a)
        if best[0] < 400:
            boxes.append(best[1])
            out.append((s, size, *best[2:]))
    return out


def hero(lang: str):
    zh, (W, H), ink = lang == "zh", HERO, Ink()
    globe = Globe(30, 20, 1206, 332, 274)
    trails = load("data", "trails.json")
    info = {(s, c["series"]): c for s in {s for s, _ in SHOWN} for c in load("data", f"{s}.json")["confs"]}
    body = [f'<rect width="{W}" height="{H}" fill="{NIGHT}"/><rect width="{W}" height="{H}" fill="url(#air)"/>']
    # the sky behind: the stars around Orion as they stand in the sky, between the title and the globe
    body.append(night(83.5, 1, 668, 352, 9.6, W, H, lambda x, y: math.hypot(x - globe.x, y - globe.y) > globe.r + 34))
    # the globe
    grid = "".join(globe.line([(lon, lat) for lat in range(-84, 85, 6)]) for lon in range(-180, 180, 15))
    grid += "".join(globe.line([(lon, lat) for lon in range(-180, 181, 6)]) for lat in range(-75, 76, 15))
    sidereal, sea = 250, []
    for ra, dec, mag, color in stars():
        x, y, w = globe.at(ra - sidereal, dec)
        if w > .08 and mag < 4.9:
            sea.append((x, y, max(.5, 2.1 - .36 * mag), color, max(.3, .9 - .13 * mag) * min(1, w * 2.5)))
    around = f'cx="{globe.x}" cy="{globe.y}"'
    body.append(f'<circle {around} r="{globe.r * 1.5:.0f}" fill="url(#halo)"/><circle {around} r="{globe.r}" fill="url(#sea)"/>')
    body.append(f'<path fill="none" stroke="{GRID}" stroke-width="1.1" d="{grid}"/><g stroke-linecap="round">{dots(sea)}</g>')
    land = "".join(globe.fill(r) for r in World(.3, .4).rings)
    body.append(ground(1.3))
    ring = "".join(f"M{n(globe.x + c * globe.r)} {n(globe.y + s * globe.r)}l{n(c * l)} {n(s * l)}"
                   for a in range(0, 360, 2) for c, s, l in [(math.cos(math.radians(a)), math.sin(math.radians(a)), 6 if a % 10 else 12 if a % 30 else 20)])
    body.append(f'<g fill="none" stroke="#8399e0"><circle {around} r="{globe.r}" stroke-width="1.5"/><circle {around} r="{globe.r + 20}" stroke-width="1.2"/><path stroke-width="1.1" d="{ring}"/></g>')
    # the conferences, one after another
    css = ["@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}@keyframes rise{from{opacity:0}to{opacity:1}}@keyframes set{from{opacity:1}to{opacity:0}}",
           ".l{stroke-dasharray:1;animation:draw .34s cubic-bezier(.4,0,.6,1) both}.s{animation:rise .35s ease-out both}"]
    for i, key in enumerate(SHOWN):
        stops, conf, last = trails[key[0]][key[1]], info[key], i == len(SHOWN) - 1
        t0, out = .6 + i * SLOT, []
        for j, (a, b) in enumerate(zip(stops, stops[1:])):
            d = globe.line(great_circle((a[2], a[1]), (b[2], b[1]), 5))
            if d:
                out.append(f'<path class="l" pathLength="1" style="animation-delay:{t0 + j * STEP:.1f}s" d="{d}"/>')
        out = [f'<g fill="none" stroke="{LINE}" stroke-opacity=".78" stroke-width="1.8">{"".join(out)}</g>']
        name = {}
        for s, size, x, y, anchor in places(stops, globe, W):
            left = x - {"start": 0, "middle": .5, "end": 1}[anchor] * wide(f"{s[0]} {s[3]}", SERIF, size)
            name[s[0]] = (ink.text(str(s[0]), SERIF, size, left, y, INK, halo=3)
                          + ink.text(s[3], SERIF, size, left + wide(f"{s[0]} ", SERIF, size), y, INK if s is stops[-1] else MUTE, halo=3))
        marks, words = "", ""
        for j, s in enumerate(stops):
            (x, y, w), nxt = globe.at(s[2], s[1]), j == len(stops) - 1
            when = f'<g class="s" style="animation-delay:{t0 + j * STEP:.1f}s">'
            if w > 0:
                marks += when + star(x, y, 8 if nxt else 4.8, GOLD if nxt else LINE, "gold" if nxt else "pale", nxt)
                marks += f'<circle cx="{n(x)}" cy="{n(y)}" r="17" fill="none" stroke="{GOLD}" stroke-opacity=".8" stroke-width="1.5"/></g>' if nxt else "</g>"
            if s[0] in name:
                words += f"{when}{name[s[0]]}</g>"
        label, size, track = (conf["title_zh"], 32, .04) if zh else (conf["full"], 31, 0)      # its name, under the title
        if wide(label, SERIF, size, track) > 540:       # up to the projector, with the years
            label = conf["title"]
        head = ink.text(label, SERIF, size, 92, 622, track=track) + ink.text(f"{stops[0][0]}–{stops[-1][0]}", SERIF, 28, 92 + wide(label, SERIF, size, track) + 24, 622, MUTE)
        out.append(f'{marks}{words}<g class="s" style="animation-delay:{t0 - .3:.1f}s">{head}</g>')
        hide = "" if last else f' style="animation:set .5s {t0 + SLOT - .6:.1f}s both"'
        body.append(f'<g class="{"last" if last else "turn"}"{hide}>{"".join(out)}</g>')
    css.append("@media (prefers-reduced-motion:reduce){*{animation:none!important}.turn{display:none}}")
    # the title
    body.append(ink.text("Conference", SERIF, 172, 82, 222) + ink.text("Map", SERIF, 172, 80, 380))
    body.append(ink.text("学术会议的举办城市、会期与截稿时间", SERIF, 37, 91, 492, MUTE, track=.05) if zh else ink.text("Host cities, dates and deadlines of academic conferences", ITALIC, 34, 91, 488, MUTE))
    body.append(hairline(94, 560, 770) + projector(866, 664, 160, -34))
    defs = (light(GOLD, "gold") + light(LINE, "pale") + f'<path id="land" d="{land}"/>'
            + '<radialGradient id="sea" cx=".4" cy=".34" r=".72"><stop offset="0" stop-color="#2c429d"/><stop offset=".65" stop-color="#1e2f74"/><stop offset="1" stop-color="#16235a"/></radialGradient>'
            + '<radialGradient id="halo"><stop offset=".6" stop-color="#3f5fd0" stop-opacity=".3"/><stop offset="1" stop-color="#3f5fd0" stop-opacity="0"/></radialGradient>'
            + f'<radialGradient id="air" cx=".76" cy=".5" r=".8"><stop offset="0" stop-color="#1a2963"/><stop offset="1" stop-color="{NIGHT}" stop-opacity="0"/></radialGradient>')
    save(f"hero.{lang}.svg", svg(W, H, defs + "".join(ink.defs), "".join(body), "Conference Map", "".join(css)))


# ---------- ten small skies ----------
def skies(lang: str):
    """For each discipline a map with the host cities of the next twelve months, its name and the number of its series."""
    zh, today = lang == "zh", dt.date.today()
    W, H, M, w, tall = 334, 224, 8, 318, 170       # the map has a dark margin, because the pictures stand side by side
    k = w / 316
    at = lambda lon, lat: ((lon + 158) * k, (77 - lat) * 1.32)        # from 158 W to 158 E, 77 N to 53 S
    land = ""
    for ring in World(1.1, 10).rings:
        land += path([at(*p) for p in ring], True)
    trails, counts = load("data", "trails.json"), {}
    for d in load("data", "manifest.json")["disciplines"]:
        slug, ink, cities = d["slug"], Ink(), {}
        data = load("data", f"{slug}.json")
        rank = data["ranks"][0]["key"]
        for c in data["confs"]:
            if not c["start"] or not today <= dt.date.fromisoformat(c["start"]) < today.replace(year=today.year + 1):
                continue
            top = c["rank"].get(rank) in ("1", "A")
            if slug == "cs" and not top:            # as the page opens: CCF-A
                continue
            for l in c["locs"]:
                if l.get("lat") is not None:
                    n0, t0 = cities.get((l["lat"], l["lon"]), (0, False))
                    cities[l["lat"], l["lon"]] = (n0 + 1, t0 or top)
        marks = ""
        for (lat, lon), (count, top) in sorted(cities.items(), key=lambda c: (c[1][1], -c[1][0])):
            x, y = at(lon if lon > -158 else lon + 360, lat)
            if 2 < x < w - 2 and 2 < y < tall - 2:
                marks += star(x, y, 1.9 + .9 * math.sqrt(count), GOLD if top else PALE, "gold" if top else "pale")
        series = sum(1 for _ in os.scandir(os.path.join(SITE, slug)) if _.is_dir())
        counts[slug] = series
        name = d["name"] if zh else {"social": "Social Sciences", "earth": "Earth & Environment"}.get(slug, d["name_en"])
        size = 25 if zh else min(25, 25 * 250 / wide(name, SERIF, 25))
        grid = "".join(f"M{n(x)} 0V{tall}" for x in (at(lon, 0)[0] for lon in range(-150, 151, 30))) + "".join(f"M0 {n(y)}H{w}" for y in (at(0, lat)[1] for lat in range(-30, 61, 30)) if y < tall)
        body = (f'<rect width="{W}" height="{H}" fill="{NIGHT}"/><g transform="translate({M} {M})"><g clip-path="url(#map)"><rect width="{w}" height="{tall}" fill="url(#sea)"/><path stroke="{GRID}" stroke-width=".7" d="{grid}"/>'
                f'{ground(.55)}{marks}</g>{hairline(0, tall, w, .45)}</g>'
                + ink.text(name, SERIF, size, M, 209) + ink.text(str(series), SERIF, 23, W - M, 209, MUTE, "end"))
        defs = (light(GOLD, "gold") + light(PALE, "pale") + f'<clipPath id="map"><path d="M0 0H{w}V{tall}H0z"/></clipPath><path id="land" d="{land}"/>'
                f'<radialGradient id="sea" cx=".5" cy=".4" r=".75"><stop offset="0" stop-color="#23367f"/><stop offset="1" stop-color="{SKY}"/></radialGradient>')
        save(f"skies/{slug}.{lang}.svg", svg(W, H, defs + "".join(ink.defs), body, name))
    return counts


# ---------- a year as ten spectra ----------
def spectra(lang: str, year: int):
    """The meetings of a year: a band for each discipline, a line for each meeting at the day it opens."""
    zh, ink, W, left, right = lang == "zh", Ink(), 1600, 214, 1562
    all_ = load("data", "manifest.json")["disciplines"]
    top, step, tall = 64, 47, 32
    H = top + step * len(all_) + 62
    days = 366 if calendar.isleap(year) else 365
    at = lambda d: left + (d - dt.date(year, 1, 1)).days / days * (right - left)
    body = [f'<rect width="{W}" height="{H}" fill="{NIGHT}"/>', night(200, 55, 860, H / 2, 9.6, W, H, dim=.45)]
    for i, d in enumerate(all_):
        y, data = top + i * step, load("data", f"{d['slug']}.json")
        key, lines = data["ranks"][0]["key"], {True: "", False: ""}
        for c in data["confs"]:
            level = c["rank"].get(key)
            if c["start"] and c["start"][:4] == str(year) and level in ("1", "2", "A"):
                lines[level != "2"] += f"M{n(at(dt.date.fromisoformat(c['start'])))} {y}v{tall}"
        body.append(f'<path fill="{SKY}" fill-opacity=".72" d="M{left} {y}H{right}v{tall}H{left}z"/>')
        body.append(f'<path stroke="{PALE}" stroke-opacity=".8" stroke-width="1.7" d="{lines[False]}"/><path stroke="{GOLD}" stroke-width="2.3" d="{lines[True]}"/>')
        body.append(ink.text(d["short"][lang], SERIF, 25, left - 24, y + 25, INK, "end"))
    y = top + step * len(all_) + 2
    ticks = "".join(f"M{n(at(dt.date(year, 1, 1) + dt.timedelta(k)))} {y}v{5 if k % 5 else 9}" for k in range(0, days, 5))
    body.append(hairline(left, y, right) + f'<path stroke="{NODE}" stroke-opacity=".5" stroke-width="1.2" d="{ticks}"/>')
    for m in range(1, 13):
        name = f"{m}月" if zh else calendar.month_abbr[m]
        a, b = at(dt.date(year, m, 1)), at(dt.date(year, m, calendar.monthrange(year, m)[1]))
        body.append((f'<path stroke="{NODE}" stroke-opacity=".7" stroke-width="1.4" d="M{n(a)} {y}v18"/>' if m > 1 else "") + ink.text(name, SERIF, 23, (a + b) / 2, y + 38, MUTE, "middle"))
    body.append(ink.text(str(year), SERIF, 34, left - 24, y + 38, INK, "end") + hairline(left, top - 22, right, .4))
    save(f"year.{lang}.svg", svg(W, H, "".join(ink.defs), "".join(body), f"{year} 年各学科的会议" if zh else f"Conferences of {year} by discipline"))


# ---------- where the data comes from ----------
def sources(lang: str):
    """The way of the data as a constellation. Stars: (x, y, name, what happens there, where the words go)."""
    zh, ink, (W, H) = lang == "zh", Ink(), (1600, 500)
    t = (lambda a, b: a) if zh else (lambda a, b: b)
    points = {
        "web": (150, 118, t("会议官网", "Official websites"), t("九个学科", "nine disciplines"), "below"),
        "codex": (520, 92, t("Codex 核对", "Codex"), t("日期、地点和截稿时间", "looks up dates, places, deadlines"), "below"),
        "script": (872, 158, t("脚本复查", "A script"), t("到来源页面上再找一遍", "finds them on the page again"), "above"),
        "ccf": (232, 398, "ccf-deadlines", t("计算机", "computer science"), "below"),
        "sync": (668, 346, t("每天同步", "Daily sync"), "", "below"),
        "people": (420, 262, t("报错和 PR", "Reports and pull requests"), t("对照官网核对", "compared with the official page"), "below"),
        "data": (1120, 262, t("数据", "The data"), t("这个仓库", "this repository"), "below"),
        "site": (1338, 96, t("网站", "Website"), "", "right"),
        "ics": (1404, 254, t("日历", "Calendars"), "", "right"),
        "json": (1330, 402, "JSON", "", "right"),
    }
    lines = [("web", "codex"), ("codex", "script"), ("script", "data"), ("ccf", "sync"), ("sync", "data"), ("people", "data"), ("data", "site"), ("data", "ics"), ("data", "json")]
    body = [f'<rect width="{W}" height="{H}" fill="{NIGHT}"/><rect width="{W}" height="{H}" fill="url(#air)"/>', night(172, 56, 760, 250, 9.6, W, H, dim=.55)]
    d = ""
    for a, b in lines:           # each line stops a little before the stars
        (x1, y1), (x2, y2) = points[a][:2], points[b][:2]
        q = math.hypot(x2 - x1, y2 - y1)
        g1, g2 = (32 if k == "data" else 17 for k in (a, b))
        d += f"M{n(x1 + (x2 - x1) * g1 / q)} {n(y1 + (y2 - y1) * g1 / q)}L{n(x2 - (x2 - x1) * g2 / q)} {n(y2 - (y2 - y1) * g2 / q)}"
    body.append(f'<path fill="none" stroke="{LINE}" stroke-opacity=".7" stroke-width="1.7" d="{d}"/>')
    for key, (x, y, name, what, side) in points.items():
        gold = key == "data"
        body.append(star(x, y, 11 if gold else 6, GOLD if gold else LINE, "gold" if gold else "pale", gold))
        if gold:
            body.append(f'<circle cx="{x}" cy="{y}" r="24" fill="none" stroke="{GOLD}" stroke-opacity=".8" stroke-width="1.6"/>')
        if side == "right":
            body.append(ink.text(name, SERIF, 32, x + 26, y + 11, halo=4))
        elif side == "above":
            body.append(ink.text(name, SERIF, 32, x - 12, y - 56, halo=4) + ink.text(what, SANS, 21, x - 12, y - 27, MUTE, halo=4))
        else:
            body.append(ink.text(name, SERIF, 32, x, y + (68 if gold else 48), anchor="middle", halo=4))
            if what:
                body.append(ink.text(what, SANS, 21, x, y + (98 if gold else 78), MUTE, "middle", halo=4))
    defs = light(GOLD, "gold") + light(LINE, "pale") + f'<radialGradient id="air" cx=".7" cy=".5" r=".6"><stop offset="0" stop-color="#1c2c6b"/><stop offset="1" stop-color="{NIGHT}" stop-opacity="0"/></radialGradient>'
    save(f"data.{lang}.svg", svg(W, H, defs + "".join(ink.defs), "".join(body), t("数据从哪里来", "Where the data comes from")))


if __name__ == "__main__":
    for lang in ("zh", "en"):
        hero(lang)
        skies(lang)
        spectra(lang, 2027)
        sources(lang)
