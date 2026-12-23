#!/usr/bin/env python3
"""The outlines of the big map, and the small map on the conference pages.

    python scripts/worldmap.py    writes site/assets/geo/world.json, the outlines for sky.js, and draws
                                  site/assets/geo/world.svg, both from scripts/countries-50m.json
                                  (Natural Earth, public domain) and the stars in sky.json. Only
                                  needed again when the outlines, the stars or the colours change.

host_cities() places the cities of one conference on the small map, for build_pages.py. One unit is one
degree of latitude; longitudes are squeezed by SQUEEZE, which keeps the shapes right at about 32
degrees north and south.
"""
from __future__ import annotations

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
GEO = os.path.join(os.path.dirname(HERE), "site", "assets", "geo")
SQUEEZE = 0.85
WIDTH, TOP, BOTTOM = 360 * SQUEEZE, -84, 57     # in the units of the drawing, where south is positive
TOLERANCE = 0.22                                # detail smaller than this is dropped
SMALLEST = 0.35                                 # and so are islands smaller than this (square units)
ANTARCTICA = "010"
FINE = 0.03                                     # the same tolerance for the big map, in degrees
NIGHT, COAST, BORDER, MILKY = "#0c1433", "#5f79cb", "#22306b", "#8fa6ea"   # as in style.css and sky.js
SIDEREAL = 85                                   # the turn of the sky on the small map: puts the Milky Way over the oceans


def project(lon: float, lat: float) -> tuple[float, float]:
    return lon * SQUEEZE, -lat


SMALLEST_VIEW = 78                              # width shown around a single city, in the same units
MAP_PX, PHONE_PX = 620, 340                     # widths on a desktop screen and on a phone, for placing the labels


def trail(stops: list[dict]) -> str:
    """The way of a conference from city to city, as an SVG path. A step of more than half the world goes
    over the edge of the map and comes in again on the other side."""
    first = {}
    for s in stops:
        first.setdefault(s["year"], project(s["lon"], s["lat"]))
    pts = [first[y] for y in sorted(first)]
    out = []
    for a, b in zip(pts, pts[1:]):
        if a == b:
            continue
        over = WIDTH if b[0] - a[0] < -WIDTH / 2 else -WIDTH if b[0] - a[0] > WIDTH / 2 else 0
        out.append(f"M{a[0]:.1f} {a[1]:.1f}L{b[0] + over:.1f} {b[1]:.1f}")
        if over:
            out.append(f"M{a[0] - over:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}")
    return "".join(out)


def host_cities(stops: list[dict]) -> dict | None:
    """What to draw for the stops {year, city, lat, lon, next: is it still ahead?}, newest first:
    {"view": the viewBox around them, "line": see trail(), "dots": [{x, y (percent), years, city, next, side, phone}]}.
    `side` is where the label goes; None when there is no room for one. `phone`: it also fits on a phone."""
    groups: dict = {}
    for s in stops:
        g = groups.setdefault((round(s["lat"], 1), round(s["lon"], 1)), dict(s, years=[], next=False))
        g["years"].append(s["year"])
        g["next"] |= s["next"]
    if not groups:
        return None
    dots = sorted(groups.values(), key=lambda g: not g["next"])   # the coming edition gets its label first
    pts = [project(g["lon"], g["lat"]) for g in dots]
    (x1, x2), (y1, y2) = [(min(v), max(v)) for v in zip(*pts)]
    ratio, tall = WIDTH / (BOTTOM - TOP), BOTTOM - TOP
    w = min(WIDTH, max(SMALLEST_VIEW, (x2 - x1) / .74, (y2 - y1) / .68 * ratio))
    h = w / ratio
    x0 = min(max((x1 + x2 - w) / 2, -WIDTH / 2), WIDTH / 2 - w)
    y0 = min(max((y1 + y2 - h) / 2, TOP), TOP + tall - h)
    px = MAP_PX / w
    at = [((x - x0) * px, (y - y0) * px) for x, y in pts]
    taken = [(x - 7, y - 7, x + 7, y + 7) for x, y in at]
    out = []
    for g, (x, y) in zip(dots, at):
        years = [str(v) for v in sorted(set(g["years"]), reverse=True)]
        text = (g["city"] + " " if g["next"] else "") + ", ".join(years[:3]) + ("…" if len(years) > 3 else "")
        long, side = len(text) * (7 if g["next"] else 6.4) + 4, None
        px_phone = x / MAP_PX * PHONE_PX
        phone = {"r": px_phone + 9 + long < PHONE_PX, "l": px_phone - 9 - long > 0}
        phone["t"] = phone["b"] = long / 2 < min(px_phone, PHONE_PX - px_phone)
        for name, box in (("r", (x + 9, y - 8, x + 9 + long, y + 8)), ("l", (x - 9 - long, y - 8, x - 9, y + 8)),
                          ("b", (x - long / 2, y + 9, x + long / 2, y + 25)), ("t", (x - long / 2, y - 25, x + long / 2, y - 9))):
            inside = box[0] > 2 and box[1] > 2 and box[2] < MAP_PX - 2 and box[3] < h * px - 2
            if inside and not any(box[0] < t[2] and t[0] < box[2] and box[1] < t[3] and t[1] < box[3] for t in taken):
                side = name
                taken.append(box)
                break
        out.append({"x": round(x / MAP_PX * 100, 2), "y": round(y / (h * px) * 100, 2), "city": g["city"], "text": text,
                    "all": ", ".join(years), "next": g["next"], "side": side or ("r" if g["next"] else None),
                    "phone": g["next"] and phone[side or "r"]})
    return {"view": f"{x0:.1f} {y0:.1f} {w:.1f} {h:.1f}", "line": trail(stops), "dots": out[::-1]}   # drawn last = on top


def simplify(pts: list, tol: float) -> list:
    """Douglas-Peucker."""
    if len(pts) < 3:
        return pts
    keep, stack = {0, len(pts) - 1}, [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = pts[a], pts[b]
        dx, dy = x2 - x1, y2 - y1
        n = dx * dx + dy * dy
        far, at = tol * tol, None
        for i in range(a + 1, b):
            x, y = pts[i]
            t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / n)) if n else 0
            d = (x - x1 - t * dx) ** 2 + (y - y1 - t * dy) ** 2
            if d > far:
                far, at = d, i
        if at is not None:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return [pts[i] for i in sorted(keep)]


def unwrap(pts: list) -> tuple[list, bool]:
    """A ring that jumps from one edge of the map to the other, as one that runs over the edge."""
    out, shift = [pts[0]], 0
    for a, b in zip(pts, pts[1:]):
        if abs(b[0] - a[0]) > WIDTH / 2:
            shift += WIDTH if b[0] < a[0] else -WIDTH
        out.append((b[0] + shift, b[1]))
    return out, len({round(q[0] - p[0]) for p, q in zip(pts, out)}) > 1


def big_map(arcs: list, countries: list):
    """world.json: {"arcs": [[x, y, dx, dy, ...]], "land": [[country number, polygon, ...]], "coast": [arc, ...],
    "borders": [arc, ...]}. Coordinates are hundredths of a degree from 180 W, 90 S; a polygon is a list of
    rings, a ring a list of arcs, and ~i is arc i backwards, as in TopoJSON."""
    keep, used, land = {}, {}, []
    for g in countries:
        polys = [g["arcs"]] if g["type"] == "Polygon" else g["arcs"]
        land.append([int(g.get("id") or 0), *polys])
        for i in {i if i >= 0 else ~i for poly in polys for ring in poly for i in ring}:
            used[i] = used.get(i, 0) + 1
    out = []
    for i in sorted(used):
        keep[i] = len(out)
        cells = [(round((lon + 180) * 100), round((lat + 90) * 100)) for lon, lat in simplify(arcs[i], FINE)]
        out.append([*cells[0], *(v for a, b in zip(cells, cells[1:]) for v in (b[0] - a[0], b[1] - a[1]))])
    new = lambda i: keep[i] if i >= 0 else ~keep[~i]
    land = [[num, *([[new(i) for i in ring] for ring in poly] for poly in polys)] for num, *polys in land]
    data = {"arcs": out, "land": land, "coast": [keep[i] for i in sorted(used) if used[i] == 1],
            "borders": [keep[i] for i in sorted(used) if used[i] > 1]}
    path = os.path.join(GEO, "world.json")
    with open(path, "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
        fh.write("\n")
    print(f"{path}: {os.path.getsize(path) / 1024:.0f} KB, {sum(len(a) // 2 for a in out)} points")


def night_sky() -> str:
    """The Milky Way and the brighter stars, for the small map."""
    with open(os.path.join(GEO, "sky.json")) as fh:
        sky = json.load(fh)
    lon = lambda ra: (ra - SIDEREAL + 540) % 360 - 180
    out = []
    for level in sky["milkyWay"]:
        d = ""
        for rings in level:
            shift = lon(rings[0][0][0] / 10) - rings[0][0][0] / 10
            for turn in (0, -360, 360):                 # what runs over one edge comes in at the other
                xs = [x / 10 + shift + turn for x, _ in rings[0]]
                if max(xs) < -180 or min(xs) > 180:
                    continue
                for ring in rings:
                    pts = [project(x / 10 + shift + turn, y / 10) for x, y in ring]
                    d += "M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in pts) + "z"
        out.append(f'<path fill="{MILKY}" fill-opacity=".085" fill-rule="evenodd" d="{d}"/>')
    stars = [sky["stars"][i:i + 4] for i in range(0, len(sky["stars"]), 4)]
    # thin: Safari draws strokes of a fixed width about twice as wide as Chrome
    for low, high, width, opacity in ((-20, 22, 1.3, .9), (22, 36, .95, .65), (36, 47, .75, .45)):
        pts = [project(lon(ra / 10), dec / 10) for ra, dec, mag, _ in stars if low <= mag < high]
        out.append(f'<path fill="none" stroke="#f4efe2" stroke-opacity="{opacity}" stroke-width="{width}" stroke-linecap="round" vector-effect="non-scaling-stroke" d="'
                   + "".join(f"M{x:.1f} {y:.1f}h0" for x, y in pts if TOP <= y <= BOTTOM) + '"/>')
    return "".join(out)


def main():
    with open(os.path.join(HERE, "countries-50m.json")) as fh:
        topo = json.load(fh)
    (kx, ky), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
    raw = []
    for arc in topo["arcs"]:
        x = y = 0
        pts = []
        for dx, dy in arc:
            x, y = x + dx, y + dy
            pts.append((x * kx + tx, y * ky + ty))
        raw.append(pts)
    countries = [g for g in topo["objects"]["countries"]["geometries"] if g.get("id") != ANTARCTICA and g.get("type")]
    big_map(raw, countries)
    arcs = [simplify([project(*p) for p in pts], TOLERANCE) for pts in raw]

    used = {}       # arc -> the countries it belongs to
    rings = []
    for g in countries:
        for poly in [g["arcs"]] if g["type"] == "Polygon" else g["arcs"]:
            for ring in poly:
                pts = []
                for i in ring:
                    pts += (arcs[i] if i >= 0 else arcs[~i][::-1])[1 if pts else 0:]
                pts, crosses = unwrap(pts)
                area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:]))) / 2
                if area < SMALLEST:
                    continue
                rings.append(pts)
                if crosses:      # Chukotka and Fiji: once at each edge of the map
                    rings.append([(x - WIDTH if max(q[0] for q in pts) > WIDTH / 2 else x + WIDTH, y) for x, y in pts])
                for i in ring:
                    used.setdefault(i if i >= 0 else ~i, set()).add(id(g))

    num = lambda v: f"{v:.1f}".rstrip("0").rstrip(".").replace("-0.", "-.").removeprefix("0") or "0"

    def path(lines: list, close: bool) -> str:
        out = []
        for pts in lines:
            cells = [(round(x, 1), round(y, 1)) for x, y in pts]
            cells = [c for i, c in enumerate(cells) if not i or c != cells[i - 1]]
            if len(cells) < (4 if close else 2):
                continue
            d = f"M{num(cells[0][0])} {num(cells[0][1])}l"
            steps = [f"{num(round(b[0] - a[0], 1))} {num(round(b[1] - a[1], 1))}" for a, b in zip(cells, cells[1:])]
            out.append(d + " ".join(steps[:-1] if close else steps) + ("z" if close else ""))
        return "".join(out).replace(" -", "-")

    def cut(pts: list) -> list:
        """Split a line where it jumps from one edge of the map to the other, and leave out the straight
        edges along 180 degrees, where the outlines are cut in two."""
        edge = 179.9 * SQUEEZE
        lines, cur = [], [pts[0]]
        for a, b in zip(pts, pts[1:]):
            if abs(a[0] - b[0]) > WIDTH / 2 or (abs(a[0]) > edge and abs(b[0]) > edge):
                lines, cur = lines + [cur], [b]
            else:
                cur.append(b)
        return [x for x in lines + [cur] if len(x) > 1]

    coast = [x for i, who in used.items() if len(who) == 1 for x in cut(arcs[i])]
    borders = [x for i, who in used.items() if len(who) > 1 for x in cut(arcs[i])]
    line = 'fill="none" stroke-linejoin="round" vector-effect="non-scaling-stroke"'
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-WIDTH / 2:g} {TOP} {WIDTH:g} {BOTTOM - TOP}"><g id="world">'
           f'{night_sky()}<path fill="{NIGHT}" d="{path(rings, True)}"/>'
           f'<path {line} stroke="{BORDER}" stroke-width=".6" d="{path(borders, False)}"/>'
           f'<path {line} stroke="{COAST}" stroke-width=".7" d="{path(coast, False)}"/></g></svg>\n')
    out = os.path.join(GEO, "world.svg")
    with open(out, "w") as fh:
        fh.write(svg)
    print(f"{out}: {len(svg) / 1024:.0f} KB, {len(rings)} outlines")


if __name__ == "__main__":
    main()
