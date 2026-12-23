#!/usr/bin/env python3
"""Build one data file per discipline for the Conference Map site.

Outputs
  * site/data/<slug>.json   this year's and later editions, with city coordinates and UTC deadlines
  * site/data/manifest.json per-discipline counts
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
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conferences  # noqa: E402
import curated  # noqa: E402
from geocode import OVERRIDES  # noqa: E402
from times import WARNINGS  # noqa: E402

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
        "count": len(confs), "series": len({c["series"] for c in confs}),
        "deadlines": sum(1 for c in confs if any(x["at"] for x in c["dl"])), "generated": generated,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=conferences.CS_SRC, help="checkout of ccfddl/ccf-deadlines")
    ap.add_argument("--curated", default=curated.CURATED, help="directory of the curated disciplines")
    ap.add_argument("--out", default="site/data")
    ap.add_argument("--min-year", type=int, default=dt.date.today().year,
                    help="oldest conference year to include (default: this year)")
    ap.add_argument("--overrides", default=OVERRIDES)
    ap.add_argument("--strict", action="store_true", help="exit 1 if any place is unresolved or any warning is raised")
    args = ap.parse_args()

    places = conferences.Places(args.overrides)
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if os.path.isdir(os.path.join(args.src, "conference")):
        copy_cs_license(args.src, args.out)

    manifest = []
    for d in conferences.load(places, args.src, args.curated, args.min_year):
        confs = sorted((c for s in d.series for c in s["editions"]), key=lambda x: (x["start"] or f"{x['year']}-12-31", x["title"]))
        payload = dict(d.meta, generated=now, confs=confs)
        path = os.path.join(args.out, f"{d.slug}.json")
        write_if_changed(path, payload)
        manifest.append(summary(d.meta, d.short, confs, payload["generated"]))
        n_loc = sum(1 for x in confs if x["locs"])
        print(f"{d.slug:>12}: {len(confs):4d} editions, {n_loc} located, "
              f"{sum(1 for x in confs if x['start'])} dated -> {path}")
    write_if_changed(os.path.join(args.out, "manifest.json"),
                     {"generated": now, "disciplines": manifest})

    gha = bool(os.environ.get("GITHUB_ACTIONS"))
    esc = lambda v: str(v).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")  # workflow-command safe
    if places.unresolved:
        print(f"\n{len(places.unresolved)} unresolved place(s) — add them to {os.path.relpath(args.overrides)}:")
        for p, ids in sorted(places.unresolved.items()):
            print(f"  {p!r}: {', '.join(ids)}")
            if gha:  # surface as an annotation on the run
                print(f"::warning title=Unresolved place::{esc(p)} ({esc(', '.join(ids))}) - add it to scripts/geo_overrides.yml")
    if WARNINGS:
        print(f"\n{len(WARNINGS)} warning(s):")
        for w in WARNINGS:
            print(f"  {w}")
            if gha:
                print(f"::warning title=Data warning::{esc(w)}")
    if args.strict and (places.unresolved or WARNINGS):
        sys.exit(1)


if __name__ == "__main__":
    main()
