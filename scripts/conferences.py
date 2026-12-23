"""Every conference series with all its editions, from both sources, in one shape.

  * cs               ccfddl/ccf-deadlines, cloned to vendor/ccf-deadlines
  * everything else  the curated files in disciplines/

build_data.py writes the current editions to site/data/*.json; build_pages.py makes the pages and
calendars, which also show earlier years. Places become cities with coordinates here, and deadlines
become UTC times.
"""
from __future__ import annotations

import glob
import os
import re
import sys
from typing import NamedTuple

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import curated  # noqa: E402
from geocode import OVERRIDES, Geocoder, load_overrides, split_place  # noqa: E402
from times import parse_event_dates, parse_timeline  # noqa: E402

CS_SRC = os.path.join(curated.ROOT, "vendor", "ccf-deadlines")

# The levels are stars on the map: the higher the level, the brighter and warmer.
GOLD, ICE, BLUE, DIM, FAINT = "#ffe3a1", "#cddaff", "#8ea6ee", "#7086cf", "#5f70b0"
# Labels are a plain string when both languages use the same text, else {"zh", "en"}.
UNRANKED = {"zh": "未收录", "en": "Unranked"}
RANKS_CS = [
    {"key": "ccf", "name": "CCF", "default": ["A"],
     "levels": [["A", "CCF-A", GOLD], ["B", "CCF-B", ICE], ["C", "CCF-C", BLUE],
                ["N", {"zh": "非 CCF", "en": "Not in CCF"}, FAINT]]},
    {"key": "core", "name": "CORE", "default": ["A*"],
     "levels": [["A*", "A*", GOLD], ["A", "A", ICE], ["B", "B", BLUE], ["C", "C", DIM], ["N", UNRANKED, FAINT]]},
    {"key": "thcpl", "name": {"zh": "清华 TH-CPL", "en": "Tsinghua TH-CPL"}, "default": ["A"],
     "levels": [["A", {"zh": "A 类", "en": "A"}, GOLD], ["B", {"zh": "B 类", "en": "B"}, ICE], ["N", UNRANKED, FAINT]]},
]
RANKS_TIER = [
    {"key": "tier", "name": {"zh": "级别", "en": "Tier"}, "default": ["1", "2"],
     "levels": [["1", {"zh": "旗舰", "en": "Flagship"}, GOLD], ["2", {"zh": "重要", "en": "Major"}, ICE]]},
]
CS_META = {"slug": "cs", "name": "计算机科学", "name_en": "Computer Science"}
CS_SHORT = {"zh": "计算机", "en": "CS"}  # in the discipline bar
# Short labels for the ccf-deadlines sub-fields (its own names are long).
CS_SUBS = {
    "AI": {"zh": "人工智能", "en": "AI"},
    "CG": {"zh": "图形与多媒体", "en": "Graphics & Multimedia"},
    "CT": {"zh": "计算理论", "en": "Theory"},
    "DB": {"zh": "数据库与数据挖掘", "en": "Databases & Data Mining"},
    "DS": {"zh": "体系结构与并行计算", "en": "Architecture & Parallel Computing"},
    "HI": {"zh": "人机交互", "en": "HCI"},
    "MX": {"zh": "交叉与综合", "en": "Interdisciplinary"},
    "NW": {"zh": "计算机网络", "en": "Networking"},
    "SC": {"zh": "网络与信息安全", "en": "Security"},
    "SE": {"zh": "软件、系统与编程语言", "en": "Software, Systems & PL"},
}


class Discipline(NamedTuple):
    meta: dict      # slug, names, fields, ranking systems, source
    short: dict     # {"zh", "en"}: the name in the discipline bar
    series: list    # see series_record()

    @property
    def slug(self) -> str:
        return self.meta["slug"]


class Places:
    """Geocodes places, each one once, and remembers what it could not find."""

    def __init__(self, overrides: str = OVERRIDES):
        self.geo = Geocoder(load_overrides(overrides))
        self.cache: dict[str, dict | None] = {}
        self.unresolved: dict[str, list[str]] = {}   # place -> ids of the editions that name it

    def __call__(self, place, where: str) -> tuple[list[dict], bool, bool]:
        parts, hybrid, online = split_place(place, self.geo.names_country)
        locs = []
        for p in parts:
            if p not in self.cache:
                self.cache[p] = self.geo.locate(p)
            if self.cache[p]:
                locs.append(self.cache[p])
            else:
                self.unresolved.setdefault(p, []).append(where)
        return locs, hybrid, online


def edition_record(s: dict, c: dict, places: Places) -> dict:
    """One edition, as published in site/data/<slug>.json (its fields are described in the README)."""
    year = int(c.get("year") or 0)
    locs, hybrid, online = places(c.get("place"), str(c.get("id")))
    start, end = parse_event_dates(str(c.get("date") or ""), year)
    rec = {
        "id": str(c.get("id")),
        "series": s["key"],
        "title": s["title"],
        "full": s["full"],
        "sub": s["sub"],
        "rank": s["rank"],
        "year": year,
        "link": c.get("link") or s["link"],
        "date": str(c.get("date") or ""),
        "start": start,
        "end": end,
        "place": str(c.get("place") or ""),
        "hybrid": hybrid,
        "online": online,
        "locs": locs,
        "tz": str(c.get("timezone") or ""),
        "dl": parse_timeline(c.get("timeline"), c.get("timezone"), f" ({c.get('id')})"),
    }
    for k in ("title_zh", "society"):
        if s[k]:
            rec[k] = s[k]
    if c.get("source"):
        rec["src"] = c["source"]
    return rec


def series_record(key: str, s: dict, rank: dict, file: str, places: Places, min_year: int) -> dict:
    """`key` is the name of the series in addresses: /physics/icrc/."""
    out = {
        "key": key, "title": s.get("title"), "title_zh": s.get("title_zh") or "", "full": s.get("description") or "",
        "society": s.get("society") or "", "sub": s.get("sub"), "rank": rank, "link": s.get("link") or "", "file": file,
    }
    confs = [c for c in s.get("confs") or [] if int(c.get("year") or 0) >= min_year]
    out["editions"] = sorted((edition_record(out, c, places) for c in confs), key=lambda r: (r["year"], r["start"] or ""))
    out["checked"] = {c["id"]: str(c["checked"]) for c in confs if c.get("checked")}
    # editions before the first one above: only the year and the place are known
    out["past"], past = [], s.get("past") or {}
    for year, v in (past.get("places") or {}).items():
        own = isinstance(v, dict)
        place, source = (v["place"], v["source"]) if own else (v, past.get("source"))
        gone = place == curated.CANCELLED
        locs, _, online = ([], False, False) if gone else places(place, f"{key}-{year}")
        out["past"].append({"year": year, "place": place, "locs": locs, "online": online, "cancelled": gone, "src": source})
    return out


def address(title: str) -> str:
    """"ACM MM" -> acm-mm, "S&P" -> sp"""
    return re.sub(r"[^a-z0-9]+", "-", title.lower().replace("&", "")).strip("-")


def load_cs(src: str, places: Places, min_year: int) -> Discipline:
    types = yaml.safe_load(curated.text(os.path.join(src, "conference", "types.yml")))
    subs = {t["sub"]: CS_SUBS.get(t["sub"], {"zh": t["name"], "en": t.get("name_en") or t["name"]}) for t in types}
    meta = dict(CS_META, subs=subs, ranks=RANKS_CS,
                source={"name": "ccfddl/ccf-deadlines", "url": "https://github.com/ccfddl/ccf-deadlines"})
    found = []   # (address, series, file)
    for f in sorted(glob.glob(os.path.join(src, "conference", "*", "*.yml"))):
        if os.path.basename(f) != "types.yml":
            found += [(address(s["title"]), s, os.path.relpath(f, src)) for s in yaml.safe_load(curated.text(f)) or []]
    keys = [k for k, _, _ in found]
    series = []
    for key, s, file in found:
        r = s.get("rank") or {}
        rank = {
            "ccf": r.get("ccf") if r.get("ccf") in ("A", "B", "C") else "N",
            "core": r.get("core") if r.get("core") in ("A*", "A", "B", "C") else "N",
            "thcpl": r.get("thcpl") if r.get("thcpl") in ("A", "B") else "N",
        }
        if keys.count(key) > 1:   # FSE is a conference in security and another one in software engineering
            key += "-" + str(s["sub"]).lower()
        series.append(series_record(key, s, rank, file, places, min_year))
    return Discipline(meta, CS_SHORT, series)


def load_curated(d: curated.Discipline, places: Places, min_year: int) -> Discipline:
    meta = {
        "slug": d.slug, "name": d.meta["name"], "name_en": d.meta["name_en"],
        "subs": {str(code): {"zh": v["zh"], "en": v["en"]} for code, v in d.meta["subs"].items()},
        "ranks": RANKS_TIER, "source": {"name": f"disciplines/{d.slug}", "url": ""},
    }
    short = {"zh": d.meta["name"], "en": d.meta.get("short_en") or d.meta["name_en"]}
    return Discipline(meta, short, [series_record(s.key, s.data, {"tier": str(s.data["tier"])}, s.file, places, min_year)
                                    for s in d.series])


def load(places: Places, src: str = CS_SRC, root: str = curated.CURATED, min_year: int = 0) -> list[Discipline]:
    """Every discipline in the order of the discipline bar, computer science first."""
    out = []
    if os.path.isdir(os.path.join(src, "conference")):
        out.append(load_cs(src, places, min_year))
    else:
        print(f"warning: {src} not found, skipping the cs discipline", file=sys.stderr)
    return out + [load_curated(d, places, min_year) for d in curated.load(root)]
