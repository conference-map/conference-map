#!/usr/bin/env python3
"""Look for the dates and cities of curated meetings on the pages given as their sources.

    python scripts/check_sources.py                                editions changed since the last commit
    python scripts/check_sources.py disciplines/physics/icrc.yml   every edition in these files

For each edition it says whether the source pages carry its first and last day, its city and the day
of every deadline, and which of them it cannot find. That does not prove an entry right (the hour,
the time zone and what a deadline is for are not looked at), but it finds slips and pages that have
moved on to another year. Many pages write "10 November" and leave the year out; that is noted. Pages that a script cannot read (PDFs, pages drawn by scripts, sites that
turn scripts away) are listed for a look by hand. Bot checks are never worked around.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import functools
import html
import os
import re
import subprocess
import sys
import unicodedata

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import curated  # noqa: E402
from geocode import split_place  # noqa: E402
from times import parse_event_dates  # noqa: E402

MONTHS = "january february march april may june july august september october november december".split()
AROUND = 400      # characters around a date in which its year is looked for
WEEKDAY = re.compile(r"\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b,? ?")


def plain(text: str) -> str:
    """Visible text of an HTML page (or of a quote), lower-cased, with quotes, dashes and spaces unified."""
    text = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", text)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = text.translate(str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-",
                                         "\u2014": "-", "\u2212": "-", "\u00a0": " ", "\u2009": " ", "\u202f": " "}))
    return " ".join(text.split()).lower()


def live_text(url: str) -> tuple[str | None, str]:
    """(the page's text as it is now, "") or (None, why it cannot be read here: a PDF, an error, a site
    that turns scripts away, a page drawn by scripts).
    Through curl, because it can also read sites that forget to send their intermediate certificate."""
    if not url.startswith(("https://", "http://")):
        return None, "not a web address"
    p = subprocess.run(["curl", "-sSL", "--compressed", "--proto", "=http,https", "--proto-redir", "=http,https", "--max-time", "30",
                        "--max-filesize", "8000000", "-A", "Mozilla/5.0 (Macintosh) conference-map-check",
                        "-H", "Accept: text/html,text/plain;q=0.9", "-w", "\n%{http_code} %{content_type}", "--", url],
                       capture_output=True)
    body, _, tail = p.stdout.rpartition(b"\n")
    code, _, kind = tail.decode("ascii", "replace").partition(" ")
    if p.returncode:
        return None, (p.stderr.decode("utf-8", "replace").strip().splitlines() or ["cannot be opened"])[0][:80]
    if code != "200":
        return None, f"HTTP {code}"
    if "html" not in kind and "text/plain" not in kind:
        return None, kind.split(";")[0] or "not a web page"
    charset = re.search(r"charset=[\"']?([\w-]+)", kind)
    try:
        text = plain(body.decode(charset.group(1) if charset else "utf-8", "replace"))
    except LookupError:
        text = plain(body.decode("utf-8", "replace"))
    return (text, "") if len(text) > 500 else (None, "page drawn by scripts")


def flat(text: str) -> str:
    """"são paulo" -> "sao paulo\""""
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def searchable(text: str) -> str:
    """plain() text without accents and weekdays: "monday 28 - wednesday 30 june" -> "28 - 30 june\""""
    return WEEKDAY.sub("", flat(text))


@functools.lru_cache(maxsize=None)
def page(url: str) -> tuple[str | None, str]:
    text, why = live_text(url)
    return text and searchable(text), why


def day_on(text: str, d: dt.date) -> str:
    """Is this day written in the text? "yes", "no year" (written, but its year is not near it) or "no"."""
    m, n, th, found = MONTHS[d.month - 1], d.day, "(?: ?(?:st|nd|rd|th)\\b)?", False
    mon = rf"(?:{m}|{m[:4]}\.?|{m[:3]}\.?)"
    for pattern in (rf"\b{mon} ?0?{n}{th}\b", rf"\b0?{n}\.?{th}(?: ?(?:-|to|and|&) ?\d\d?\.?{th})?(?: of)? {mon}\b",   # "july 20", "20-29 july"
                    rf"\b{mon} ?\d\d?{th},? ?(?:-|to|through|until) ?0?{n}{th}\b", rf"\b\d\d?\.?{th} ?(?:-|to) ?0?{n}\.?{th} {mon}\b",
                    rf"\b{d.year}-{d.month:02d}-{n:02d}\b", rf"\b0?{n}[./]0?{d.month}[./]{d.year}\b", rf"\b0?{d.month}/0?{n}/{d.year}\b"):
        for hit in re.finditer(pattern, text):
            found = True
            if str(d.year) in text[max(0, hit.start() - AROUND):hit.end() + AROUND]:
                return "yes"
    return "no year" if found else "no"


def missing(text: str, day: dt.date, what: str, url: str) -> list[str]:
    return {"yes": [], "no year": [f"{what} is on {url}, but without its year"], "no": [f"{what} is not on {url}"]}[day_on(text, day)]


def look(c: dict) -> list[str]:
    """What of one edition is not on its sources, or cannot be looked up. Empty: everything was found."""
    text, why = page(c["source"])
    out = [f"cannot read {c['source']} ({why})"] if text is None else []
    if text is not None:
        for day in dict.fromkeys(parse_event_dates(str(c.get("date") or ""), c["year"])):
            if day:
                out += missing(text, dt.date.fromisoformat(day), day, c["source"])
        for p in split_place(c.get("place"), lambda t: True)[0]:
            parts = [searchable(plain(x)) for x in p.split(",")]
            if not any(x in text for x in parts[:-1] or parts):
                out.append(f'"{p}" is not on {c["source"]}')
    for t in c.get("timeline") or []:
        url, raw = t.get("source") or c["source"], str(t.get("abstract_deadline") or t.get("deadline"))[:10]
        text, why = page(url)
        if text is None:
            out.append(f"cannot read {url} ({why})")
        else:
            out += missing(text, dt.date.fromisoformat(raw), f"the deadline {raw}", url)
    return list(dict.fromkeys(out))


def changed() -> list[tuple[str, dict]]:
    """The editions that differ from the last commit, apart from `checked`."""
    git = lambda *a: subprocess.run(["git", *a], cwd=curated.ROOT, text=True, capture_output=True).stdout
    strip = lambda c: {k: v for k, v in c.items() if k != "checked"}
    out = []
    for path in sorted({line[3:] for line in git("status", "--porcelain", "--untracked-files=all", "disciplines").splitlines()}):
        if not path.endswith(".yml") or path.endswith("_discipline.yml") or not os.path.exists(os.path.join(curated.ROOT, path)):
            continue
        before = {c["year"]: strip(c) for c in (yaml.safe_load(git("show", f"HEAD:{path}")) or {}).get("confs") or []}
        s = curated.read_series(os.path.join(curated.ROOT, path))
        out += [(f"{s.slug}/{c['id']}", c) for c in s.data["confs"]
                if strip({k: v for k, v in c.items() if k != "id"}) != before.get(c["year"])]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*", help="series files; without any, the editions changed since the last commit")
    args = ap.parse_args()
    if args.files:
        todo = [(f"{s.slug}/{c['id']}", c) for s in map(curated.read_series, args.files) for c in s.data["confs"]]
    else:
        todo = changed()
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        found = list(pool.map(lambda x: look(x[1]), todo))
    for (name, _), problems in zip(todo, found):
        print(f"{name}: " + ("; ".join(problems) if problems else "found"))
    wrong = sum(any(" is not on " in p for p in problems) for problems in found)
    print(f"{len(todo)} edition(s) looked up, {wrong} with something that is not on its source")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
