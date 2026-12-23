#!/usr/bin/env python3
"""Check the curated files in disciplines/ against the format in disciplines/README.md.

Prints every problem with its file and line, and exits 1 if there is any. In GitHub Actions the
problems also show up next to the changed lines of a pull request. No page is opened: whether a
date is right is for the reviewer to see on the official page.

Usage:
    python scripts/check_data.py                                # everything
    python scripts/check_data.py disciplines/physics/icrc.yml   # only what is wrong in these files
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import os
import re
import sys
from zoneinfo import available_timezones

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from curated import CANCELLED, CURATED, ROOT, text  # noqa: E402
from geocode import Geocoder, load_overrides, split_place  # noqa: E402
from times import SUBMITTER, UNSTATED, parse_event_dates, parse_local  # noqa: E402

NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
CJK = re.compile(r"[\u3000-\u9fff\uff00-\uffef]")
TRACKING = re.compile(r"[?&](utm_\w+|fbclid|gclid|mc_cid|_zl)=")
ZONES = {z for z in available_timezones() if "/" in z} | {"AoE", "UTC", "CET", UNSTATED, SUBMITTER}
KINDS = ("abstract_deadline", "deadline")

# field -> must it be there?
DISCIPLINE = {"name": True, "name_en": True, "short_en": False, "order": True, "subs": True}
SERIES = {"title": True, "title_zh": True, "description": True, "society": False, "sub": True, "tier": True,
          "link": True, "checked": False, "past": False, "confs": True}
PAST = {"source": False, "places": True}
PAST_PLACE = {"place": True, "source": True}
EDITION = {"year": True, "date": True, "place": True, "link": True, "source": True, "checked": False,
           "timezone": False, "timeline": False}
DEADLINE = {"abstract_deadline": False, "deadline": False, "timezone": False, "comment": True, "source": False}


class Map(dict):
    """A YAML mapping that knows the line it starts on (`line`) and the line of each key (`at`)."""

    def __init__(self, line: int):
        super().__init__()
        self.line, self.at = line, {}


class Loader(yaml.SafeLoader):
    pass


def _mapping(loader, node):
    out = Map(node.start_mark.line + 1)
    for k, v in node.value:
        key, line = loader.construct_object(k, deep=True), k.start_mark.line + 1
        if key in out:
            raise yaml.constructor.ConstructorError(None, None, f'"{key}" is written twice', k.start_mark)
        out[key], out.at[key] = loader.construct_object(v, deep=True), line
    return out


Loader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


class Checker:
    def __init__(self, root: str = CURATED, today: dt.date | None = None, geo: Geocoder | None = None):
        self.root, self.today = root, today or dt.date.today()
        self.geo = geo or Geocoder(load_overrides())
        self.problems: list[tuple[str, int, str]] = []   # (file, line, what is wrong)
        self.path = ""

    def say(self, line: int, text: str):
        self.problems.append((self.path, line, text))

    # -- pieces ---------------------------------------------------------
    def read(self, path: str) -> Map | None:
        self.path = path
        try:
            doc = yaml.load(text(path), Loader)  # a SafeLoader
        except yaml.YAMLError as err:
            mark = getattr(err, "problem_mark", None)
            what = getattr(err, "problem", None) or "not valid YAML"
            if "mapping values" in what:
                what += '; a text that contains ": " must be in quotes'
            self.say(mark.line + 1 if mark else 1, what)
            return None
        if not isinstance(doc, Map):
            self.say(1, "the file is empty or not a list of fields")
            return None
        return doc

    def fields(self, m, allowed: dict, what: str) -> bool:
        """Unknown, missing and empty fields. False when `m` is not a mapping at all."""
        if not isinstance(m, Map):
            self.say(1, f"{what} must be a list of fields such as `year: 2027`")
            return False
        for k in m:
            if k not in allowed:
                near = difflib.get_close_matches(str(k), allowed, 1)
                self.say(m.at[k], f'unknown field "{k}"' + (f', did you mean "{near[0]}"?' if near else ""))
            elif m[k] in (None, "", [], {}):
                self.say(m.at[k], f'"{k}" is empty; fill it in or remove the line')
        missing = [k for k, need in allowed.items() if need and k not in m]
        if missing:
            self.say(m.line, f"{what} has no " + ", ".join(f'"{k}"' for k in missing))
        return True

    def text(self, m: Map, *keys: str):
        for k in keys:
            if m.get(k) not in (None, "") and not isinstance(m[k], str):
                self.say(m.at[k], f'"{k}" must be text; put it in quotes')

    def url(self, m: Map, *keys: str):
        for k in keys:
            v = m.get(k)
            if v in (None, ""):
                continue
            if not re.fullmatch(r"https?://[^\s/]+\.[^\s]+", str(v)):
                self.say(m.at[k], f'"{k}" must be a full address that starts with https://')
            elif TRACKING.search(v):
                self.say(m.at[k], f'"{k}" carries a tracking parameter (utm_… or similar); remove it')

    def checked(self, m: Map):
        v = m.get("checked")
        if v is None:
            return
        try:
            day = v if isinstance(v, dt.date) else dt.date.fromisoformat(str(v))
        except ValueError:
            self.say(m.at["checked"], '"checked" must be a date like 2026-12-22')
            return
        if day > self.today + dt.timedelta(days=1):  # a day ahead of us is still today somewhere
            self.say(m.at["checked"], '"checked" is in the future')

    def zone(self, m: Map):
        v = m.get("timezone")
        if v not in (None, "") and v not in ZONES:
            self.say(m.at["timezone"], f'unknown time zone "{v}"; use a name like America/New_York, UTC or AoE, '
                                       f'"{UNSTATED}" when the organiser gives none, or "{SUBMITTER}" for each '
                                       "submitter's own local time")

    # -- one edition ----------------------------------------------------
    def edition(self, c, before: int | None) -> int | None:
        if not self.fields(c, EDITION, "an edition"):
            return before
        year = c.get("year")
        if not isinstance(year, int) or not 2000 < year < 2100:
            self.say(c.at.get("year", c.line), '"year" must be a year like 2027')
            return before
        if next(iter(c)) != "year":
            self.say(c.line, 'start each edition with "year"')
        if before is not None and year <= before:
            self.say(c.at["year"], f"editions go from the oldest to the newest, one per year; {year} comes after {before}")
        self.text(c, "place")
        self.url(c, "link", "source")
        self.checked(c)
        self.zone(c)
        start, end = self.date(c, year)
        if isinstance(c.get("place"), str):
            self.locate(c["place"], c.at["place"])
        moments = set()
        for t in c.get("timeline") or []:
            self.deadline(t, c, start, end)
            if isinstance(t, Map):
                moment = tuple(str(t.get(k)) for k in (*KINDS, "timezone"))
                if moment in moments:
                    self.say(t.line, "another entry closes at the same moment; write them as one and name both in \"comment\"")
                moments.add(moment)
        if c.get("timezone") and not c.get("timeline"):
            self.say(c.at["timezone"], '"timezone" without a "timeline"; it is only needed with deadlines')
        return year

    def date(self, c: Map, year: int):
        v = str(c.get("date") or "")
        if not v or v == "TBD":
            return None, None
        start, end = parse_event_dates(v, year)
        if not start:
            self.say(c.at["date"], f'cannot read the date "{v}"; write it like "July 20-29, 2027" or '
                                   '"June 29-July 1, 2027", or TBD')
            return None, None
        if str(year) not in (start[:4], end[:4]):
            self.say(c.at["date"], f'the date "{v}" is not in {year}')
        return dt.date.fromisoformat(start), dt.date.fromisoformat(end)

    def locate(self, place: str, line: int):
        for p in split_place(place, self.geo.names_country)[0]:
            if not self.geo.locate(p):
                self.say(line, f'cannot find the city in "{p}"; write "Venue, City, Country" (with the state in '
                               "the USA and Canada), or give its coordinates in scripts/geo_overrides.yml")

    def past(self, m, first: int | None):
        """Where the editions before the first one in `confs` took place."""
        if not self.fields(m, PAST, '"past"'):
            return
        self.url(m, "source")
        places, before = m.get("places"), first
        if places and not isinstance(places, Map):
            self.say(m.at["places"], '"places" must be a list of years such as `2025: Geneva, Switzerland`')
            return
        for year, v in (places or {}).items():
            line = places.at[year]
            if not isinstance(year, int) or not 1800 < year < 2100:
                self.say(line, f'"{year}" is not a year')
                continue
            if before is not None and year >= before:
                self.say(line, f"earlier editions go from the newest to the oldest and end before the first one in \"confs\"; "
                               f"{year} comes after {before}")
            before = year
            own = isinstance(v, Map)
            if own:
                if not self.fields(v, PAST_PLACE, "an edition"):
                    continue
                self.url(v, "source")
            elif v and not m.get("source"):
                self.say(line, 'which page lists this place? add "source" to "past"')
            place = v.get("place") if own else v
            if isinstance(place, str) and place != CANCELLED:
                self.locate(place, line)

    def deadline(self, t, c: Map, start, end):
        if not self.fields(t, DEADLINE, "a deadline"):
            return
        self.text(t, "comment")
        self.url(t, "source")
        self.zone(t)
        kinds = [k for k in KINDS if k in t]
        if len(kinds) != 1:
            self.say(t.line, 'each entry has either "abstract_deadline" or "deadline"')
            return
        k, raw = kinds[0], str(t[kinds[0]] or "")
        if not (t.get("timezone") or c.get("timezone")):
            self.say(t.at[k], f'which time zone? add "timezone" to the edition ("{UNSTATED}" when the organiser gives none)')
        if isinstance(t.get("comment"), str) and CJK.search(t["comment"]):
            self.say(t.at["comment"], '"comment" is shown on the English pages too; write it in English')
        try:
            day = parse_local(raw) if re.fullmatch(r"\d{4}-\d\d-\d\d( \d\d?:\d\d(:\d\d)?)?", raw) else None
        except ValueError:
            day = None
        if raw and not day:
            self.say(t.at[k], f'cannot read "{raw}"; write \'2027-01-15 23:59:00\', or \'2027-01-15\' when no hour is given')
        elif day and end and day.date() > end:
            self.say(t.at[k], "this deadline is after the meeting; is the year right?")
        elif day and start and day.date() < start - dt.timedelta(days=730):
            self.say(t.at[k], "this deadline is more than two years before the meeting; is the year right?")

    # -- files ----------------------------------------------------------
    def series(self, path: str, subs: set[str], titles: dict[str, str]):
        key = os.path.basename(path)[:-len(".yml")]
        doc = self.read(path)
        if not NAME.fullmatch(key):
            self.say(1, "file names are lower-case letters, digits and hyphens: aps-summit.yml")
        elif re.search(r"(^|-)20\d\d$", key):
            self.say(1, "leave the year out of the file name; one file holds every edition of the series")
        if doc is None or not self.fields(doc, SERIES, "the series"):
            return
        self.text(doc, "title", "title_zh", "description", "society")
        self.url(doc, "link")
        self.checked(doc)
        if doc.get("sub") and str(doc["sub"]) not in subs:
            self.say(doc.at["sub"], f'"sub" must be one of the fields in _discipline.yml: {", ".join(sorted(subs))}')
        if "tier" in doc and doc["tier"] not in (1, 2):
            self.say(doc.at["tier"], '"tier" is 1 (flagship) or 2 (major), see CONTRIBUTING.md')
        title = str(doc.get("title") or "").lower()
        if title and title in titles:
            self.say(doc.at["title"], f"{titles[title]} already lists a series with this title")
        titles[title] = os.path.basename(path)
        confs = doc.get("confs")
        if confs and not isinstance(confs, list):
            self.say(doc.at["confs"], '"confs" must be a list; start each edition with "- year:"')
            return
        last = None
        for c in confs or []:
            last = self.edition(c, last)
        if "past" in doc and doc["past"]:
            years = [c.get("year") for c in confs or [] if isinstance(c, Map) and isinstance(c.get("year"), int)]
            self.past(doc["past"], min(years, default=None))

    def discipline(self, here: str):
        slug, path = os.path.basename(here), os.path.join(here, "_discipline.yml")
        subs: set[str] = set()
        if not os.path.exists(path):
            self.path = here
            self.say(1, "a discipline needs a _discipline.yml with its names and fields")
        elif (doc := self.read(path)) is not None and self.fields(doc, DISCIPLINE, "the discipline"):
            if not NAME.fullmatch(slug):
                self.say(1, "directory names are lower-case letters, digits and hyphens")
            if "order" in doc and not isinstance(doc["order"], int):
                self.say(doc.at["order"], '"order" must be a number')
            for code, v in (doc.get("subs") or {}).items():
                subs.add(str(code))
                if not (isinstance(v, dict) and v.get("zh") and v.get("en")):
                    self.say(doc["subs"].at[code], f'{code} needs a label in both languages: {{zh: "…", en: "…"}}')
        titles: dict[str, str] = {}
        for name in sorted(os.listdir(here)):
            if name.startswith((".", "_discipline.yml")):
                continue
            path = os.path.join(here, name)
            if name.endswith(".yml") and os.path.isfile(path):
                self.series(path, subs, titles)
            else:
                self.path = path
                self.say(1, "unexpected file; a discipline holds _discipline.yml and one .yml file per series")

    def run(self) -> list[tuple[str, int, str]]:
        for name in sorted(os.listdir(self.root)):
            path = os.path.join(self.root, name)
            if os.path.isdir(path):
                self.discipline(path)
            elif not name.endswith(".md") and not name.startswith("."):
                self.path = path
                self.say(1, "unexpected file; series go into the directory of their discipline")
        return self.problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*", help="report only what is wrong in these files")
    ap.add_argument("--curated", default=CURATED)
    args = ap.parse_args()
    only = {os.path.realpath(f) for f in args.files}
    found = [p for p in Checker(args.curated).run() if not only or os.path.realpath(p[0]) in only]
    for path, line, text in found:
        rel = os.path.relpath(path, ROOT)
        print(f"{rel}:{line}: {text}")
        if os.environ.get("GITHUB_ACTIONS"):
            esc = text.replace("%", "%25").replace("\n", "%0A")
            print(f"::error file={rel},line={line},title=disciplines/README.md::{esc}")
    print(f"{len(found)} problem(s)" if found else "the curated data is in order")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
