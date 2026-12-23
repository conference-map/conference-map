#!/usr/bin/env python3
"""Build one data file per discipline for the Conference Map site.

Sources
  * cs               ccfddl/ccf-deadlines (cloned to --src), synced daily in CI
  * everything else  the curated files in disciplines/ (see disciplines/README.md)

Outputs
  * site/data/<slug>.json   conferences with city coordinates and UTC deadlines
  * site/data/manifest.json per-discipline counts, read by build_pages.py
  * site/data/ccf-deadlines-LICENSE.txt  the upstream license, which MIT asks
                            to ship with every copy of its data (with cs.json)

Places that geocode.py cannot resolve are listed at the end of the build; give them coordinates in
scripts/geo_overrides.yml. When a discipline's content is unchanged, its `generated` timestamp is
kept, so a scheduled build that finds nothing new produces no git diff.

Usage:
    python scripts/build_data.py --src vendor/ccf-deadlines
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import curated  # noqa: E402
from geocode import OVERRIDES, Geocoder, load_overrides, split_place  # noqa: E402
from times import WARNINGS, parse_event_dates, parse_timeline  # noqa: E402

# --------------------------------------------------------------------------
# Ranking systems and computer science
# --------------------------------------------------------------------------

PINK, AMBER, SKY, WHITE, GREY = "#ff5c8a", "#ffb547", "#7cc8ff", "#eef4fa", "#7b8fa8"
# Labels are a plain string when both languages use the same text, else {"zh", "en"}.
UNRANKED = {"zh": "未收录", "en": "Unranked"}
RANKS_CS = [
    {"key": "ccf", "name": "CCF", "default": ["A"],
     "levels": [["A", "CCF-A", PINK], ["B", "CCF-B", SKY], ["C", "CCF-C", WHITE],
                ["N", {"zh": "非 CCF", "en": "Not in CCF"}, GREY]]},
    {"key": "core", "name": "CORE", "default": ["A*"],
     "levels": [["A*", "A*", PINK], ["A", "A", AMBER], ["B", "B", SKY], ["C", "C", WHITE], ["N", UNRANKED, GREY]]},
    {"key": "thcpl", "name": {"zh": "清华 TH-CPL", "en": "Tsinghua TH-CPL"}, "default": ["A"],
     "levels": [["A", {"zh": "A 类", "en": "A"}, PINK], ["B", {"zh": "B 类", "en": "B"}, SKY], ["N", UNRANKED, GREY]]},
]
RANKS_TIER = [
    {"key": "tier", "name": {"zh": "级别", "en": "Tier"}, "default": ["1", "2"],
     "levels": [["1", {"zh": "旗舰", "en": "Flagship"}, PINK], ["2", {"zh": "重要", "en": "Major"}, SKY]]},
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


def edition_record(series: dict, c: dict, rank: dict, geo: Geocoder, cache: dict, unresolved: dict):
    year = int(c.get("year") or 0)
    parts, hybrid, online = split_place(c.get("place"), geo.names_country)
    locs = []
    for p in parts:
        if p not in cache:
            cache[p] = geo.locate(p)
        if cache[p]:
            locs.append(cache[p])
        else:
            unresolved.setdefault(p, []).append(str(c.get("id")))
    start, end = parse_event_dates(str(c.get("date") or ""), year)
    rec = {
        "id": str(c.get("id")),
        "title": series.get("title"),
        "full": series.get("description") or "",
        "sub": series.get("sub"),
        "rank": rank,
        "year": year,
        "link": c.get("link") or series.get("link") or "",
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
    for k_in, k_out in (("title_zh", "title_zh"), ("society", "society")):
        if series.get(k_in):
            rec[k_out] = series[k_in]
    if c.get("source"):
        rec["src"] = c["source"]
    return rec


def load_cs(src: str, min_year: int, geo, cache, unresolved):
    types = yaml.safe_load(curated.text(os.path.join(src, "conference", "types.yml")))
    subs = {t["sub"]: CS_SUBS.get(t["sub"], {"zh": t["name"], "en": t.get("name_en") or t["name"]}) for t in types}
    meta = dict(CS_META, subs=subs, ranks=RANKS_CS,
                source={"name": "ccfddl/ccf-deadlines", "url": "https://github.com/ccfddl/ccf-deadlines"})
    confs = []
    for f in sorted(glob.glob(os.path.join(src, "conference", "*", "*.yml"))):
        if os.path.basename(f) == "types.yml":
            continue
        for series in yaml.safe_load(curated.text(f)) or []:
            r = series.get("rank") or {}
            rank = {
                "ccf": r.get("ccf") if r.get("ccf") in ("A", "B", "C") else "N",
                "core": r.get("core") if r.get("core") in ("A*", "A", "B", "C") else "N",
                "thcpl": r.get("thcpl") if r.get("thcpl") in ("A", "B") else "N",
            }
            for c in series.get("confs") or []:
                if int(c.get("year") or 0) >= min_year:
                    confs.append(edition_record(series, c, rank, geo, cache, unresolved))
    return meta, confs


CS_LICENSE = "ccf-deadlines-LICENSE.txt"
CS_LICENSE_HEAD = """\
site/data/cs.json 由 ccfddl/ccf-deadlines 的会议数据转换而来，沿用其许可。
以下是该项目的许可原文，构建时从其仓库复制。

site/data/cs.json is converted from the conference data of ccfddl/ccf-deadlines
(https://github.com/ccfddl/ccf-deadlines) and keeps its license. The text below
is copied from that repository at build time.

---

"""


def copy_cs_license(src: str, out: str):
    """Put ccf-deadlines' license next to cs.json, as MIT asks of every copy.

    Stops the build when the license is gone or no longer MIT: their data must not
    be republished under terms nobody here has read."""
    text = ""
    for name in ("LICENSE", "LICENSE.md", "LICENSE.txt"):
        if os.path.exists(os.path.join(src, name)):
            text = curated.text(os.path.join(src, name))
            break
    if "Permission is hereby granted, free of charge" not in " ".join(text.split()):
        sys.exit(f"error: the license of {src} is missing or no longer MIT. Read the new terms; "
                 "update this build and the license notes before syncing computer science again.")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, CS_LICENSE), "w", encoding="utf-8") as fh:
        fh.write(CS_LICENSE_HEAD + text.rstrip() + "\n")


def load_curated(d: curated.Discipline, min_year: int, geo, cache, unresolved):
    meta = {
        "slug": d.slug, "name": d.meta["name"], "name_en": d.meta["name_en"],
        "subs": {str(code): {"zh": v["zh"], "en": v["en"]} for code, v in d.meta["subs"].items()},
        "ranks": RANKS_TIER, "source": {"name": f"disciplines/{d.slug}", "url": ""},
    }
    confs = []
    for s in d.series:
        rank = {"tier": str(s.data["tier"])}
        confs += [edition_record(s.data, c, rank, geo, cache, unresolved)
                  for c in s.data["confs"] if int(c["year"]) >= min_year]
    return meta, confs


def write_if_changed(path: str, payload: dict):
    """Write JSON; keep the old `generated` stamp when nothing else changed."""
    if os.path.exists(path):
        try:
            old = json.loads(curated.text(path))
            if {k: v for k, v in old.items() if k != "generated"} == {k: v for k, v in payload.items() if k != "generated"}:
                payload["generated"] = old.get("generated", payload["generated"])
        except (ValueError, OSError):
            pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))


def summary(meta: dict, short: dict, confs: list, generated: str):
    """Only what changes with the data itself, so an unchanged day leaves no diff."""
    return {
        "slug": meta["slug"], "name": meta["name"], "name_en": meta["name_en"], "short": short,
        "count": len(confs), "series": len({c["title"] for c in confs}),
        "deadlines": sum(1 for c in confs if any(x["at"] for x in c["dl"])), "generated": generated,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="vendor/ccf-deadlines", help="checkout of ccfddl/ccf-deadlines")
    ap.add_argument("--curated", default=curated.CURATED, help="directory of the curated disciplines")
    ap.add_argument("--out", default="site/data")
    ap.add_argument("--min-year", type=int, default=dt.date.today().year,
                    help="oldest conference year to include (default: this year)")
    ap.add_argument("--overrides", default=OVERRIDES)
    ap.add_argument("--strict", action="store_true", help="exit 1 if any place is unresolved or any warning is raised")
    args = ap.parse_args()

    geo = Geocoder(load_overrides(args.overrides))
    cache, unresolved = {}, {}
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    loaded = []  # (meta, conferences, short name), in the order of the discipline bar
    if os.path.isdir(os.path.join(args.src, "conference")):
        copy_cs_license(args.src, args.out)
        loaded.append((*load_cs(args.src, args.min_year, geo, cache, unresolved), CS_SHORT))
    else:
        print(f"warning: {args.src} not found, skipping the cs discipline", file=sys.stderr)
    for d in curated.load(args.curated):
        short = {"zh": d.meta["name"], "en": d.meta.get("short_en") or d.meta["name_en"]}
        loaded.append((*load_curated(d, args.min_year, geo, cache, unresolved), short))

    manifest = []
    for meta, confs, short in loaded:
        confs.sort(key=lambda x: (x["start"] or f"{x['year']}-12-31", x["title"]))
        payload = dict(meta, generated=now, confs=confs)
        path = os.path.join(args.out, f"{meta['slug']}.json")
        write_if_changed(path, payload)
        manifest.append(summary(meta, short, confs, payload["generated"]))
        n_loc = sum(1 for x in confs if x["locs"])
        print(f"{meta['slug']:>12}: {len(confs):4d} editions, {n_loc} located, "
              f"{sum(1 for x in confs if x['start'])} dated -> {path}")
    write_if_changed(os.path.join(args.out, "manifest.json"),
                     {"generated": now, "disciplines": manifest})

    gha = bool(os.environ.get("GITHUB_ACTIONS"))
    esc = lambda v: str(v).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")  # workflow-command safe
    if unresolved:
        print(f"\n{len(unresolved)} unresolved place(s) — add them to {os.path.relpath(args.overrides)}:")
        for p, ids in sorted(unresolved.items()):
            print(f"  {p!r}: {', '.join(ids)}")
            if gha:  # surface as an annotation on the run
                print(f"::warning title=Unresolved place::{esc(p)} ({esc(', '.join(ids))}) - add it to scripts/geo_overrides.yml")
    if WARNINGS:
        print(f"\n{len(WARNINGS)} warning(s):")
        for w in WARNINGS:
            print(f"  {w}")
            if gha:
                print(f"::warning title=Data warning::{esc(w)}")
    if args.strict and (unresolved or WARNINGS):
        sys.exit(1)


if __name__ == "__main__":
    main()
