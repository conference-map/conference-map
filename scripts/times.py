"""Read dates, time zones and deadlines as written in the data."""
from __future__ import annotations

import datetime as dt
import re
from zoneinfo import ZoneInfo

# Problems that do not stop the build but must be looked at (all of them fail it under --strict).
WARNINGS: list[str] = []


def warn(msg: str):
    if msg not in WARNINGS:
        WARNINGS.append(msg)


MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
MONTH_RE = r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"


def parse_event_dates(text: str, year: int):
    """Free-text 'June 29-July 1, 2026' → ('2026-06-29', '2026-07-01'); None when unknown."""
    t = (text or "").lower()
    ys = [(m.start(), int(m.group(1))) for m in re.finditer(r"\b(20\d\d)\b", t)]
    y = ys[0][1] if ys else year
    t = re.sub(r"\b20\d\d\b", "    ", t)                          # keep character positions
    t = re.sub(r"\([^)]*\)", lambda m: " " * len(m.group(0)), t)  # "(Sydney)", "(In-person)"
    points, month = [], None  # (month, day, position in the text)
    for tok in re.finditer(MONTH_RE + r"|\b\d{1,2}\b", t):
        s = tok.group(0)
        if s[0].isdigit():
            if month:
                points.append((month, int(s), tok.start()))
        else:
            month = MONTHS[s[:3]]
    if not points:
        return None, None
    try:
        first_m = points[0][0]
        # a month far "before" the first one means the event wraps into next year
        wrap = [pos for m, _, pos in points if m < first_m - 6]
        if wrap and len({yy for _, yy in ys}) == 1 and ys[0][0] > wrap[0]:
            y -= 1  # "December 28 - January 3, 2027": a single year written after the turn of the year is the end's
        dates = [dt.date(y + (1 if m < first_m - 6 else 0), m, d) for m, d, _ in points]
        start, end = dates[0], max(dates)
        if (end - start).days > 40:  # e.g. virtual days months apart
            end = start
        return start.isoformat(), end.isoformat()
    except ValueError:
        return None, None


TZ_ABBREV = {"PT": "America/Los_Angeles", "PST": "America/Los_Angeles", "PDT": "America/Los_Angeles",
             "ET": "America/New_York", "EST": "America/New_York", "EDT": "America/New_York",
             "CT": "America/Chicago", "CDT": "America/Chicago",
             "MT": "America/Denver", "MST": "America/Denver", "MDT": "America/Denver",
             "CET": "Europe/Paris", "CEST": "Europe/Paris", "GMT": "Europe/London", "BST": "Europe/London",
             "JST": "Asia/Tokyo", "KST": "Asia/Seoul", "CST": "Asia/Shanghai"}  # CST: China, as in ccf-deadlines
TZ_ALIAS = {"asia/beijing": "Asia/Shanghai"}


def tz_of(name: str, where: str = ""):
    n = (name or "UTC").strip().replace("−", "-").replace("–", "-")
    n = re.sub(r"\s*\(.*\)\s*$", "", n).strip() or "UTC"  # "AoE (UTC-12)", "UTC+8 (Beijing)"
    if n.upper() in ("AOE", "ANYWHERE ON EARTH"):
        return dt.timezone(dt.timedelta(hours=-12))
    if n.upper() in TZ_ABBREV:
        return ZoneInfo(TZ_ABBREV[n.upper()])
    if "/" in n:
        try:
            return ZoneInfo(TZ_ALIAS.get(n.lower(), n))
        except Exception:
            pass
    m = re.fullmatch(r"(?:UTC|GMT)\s*(?:([+-])\s*(\d{1,2})(?::?(\d\d))?)?", n, re.I)
    if m:
        delta = dt.timedelta(hours=int(m.group(2) or 0), minutes=int(m.group(3) or 0))
        return dt.timezone(-delta if m.group(1) == "-" else delta)
    warn(f"unknown time zone {name!r}{where}: its deadlines are read as UTC")
    return dt.timezone.utc


# "2026-10-20", "2026-10-20 23:59:59", "2026-10-20 12:00", "2026-10-20T12:00", "2026-10-20 11:59 PM"
DEADLINE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})(?:[ T]+(\d{1,2}):(\d{2})(?::(\d{2}))?(?:\s*([ap])\.?m\b\.?)?)?", re.I)


def parse_local(raw: str):
    """A deadline as written in the data → naive local datetime; a bare date means 23:59:59."""
    m = DEADLINE_RE.match(raw)
    if not m:
        return None
    d = dt.date.fromisoformat(m.group(1))
    if m.group(2) is None:
        return dt.datetime(d.year, d.month, d.day, 23, 59, 59)
    h, mi, sec = int(m.group(2)), int(m.group(3)), int(m.group(4) or 0)
    if m.group(5):  # 12-hour clock
        h = h % 12 + (12 if m.group(5).lower() == "p" else 0)
    return dt.datetime(d.year, d.month, d.day, h, mi, sec)


# Two values of `timezone` that name no zone. UNSTATED: the organiser gives none. The page shows the
# date as published and counts down in the first zone on Earth to finish it (`at`), so nobody is told
# they have more time than they do; the deadline counts as over once the date has ended everywhere
# (`until`). SUBMITTER: the deadline is in each submitter's own local time, which app.js works out.
UNSTATED, SUBMITTER = "unstated", "submitter"
FIRST_ZONE, LAST_ZONE = dt.timezone(dt.timedelta(hours=14)), dt.timezone(dt.timedelta(hours=-12))


def parse_timeline(timeline, tzname: str, where: str = ""):
    """One entry per deadline. An entry may carry a `timezone` of its own; else the edition's holds."""
    out = []
    utc = lambda local, tz: local.replace(tzinfo=tz).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for rnd, t in enumerate(timeline or [], 1):
        name = str(t.get("timezone") or tzname or "")
        zone_free = name in (UNSTATED, SUBMITTER)
        tz = FIRST_ZONE if zone_free else tz_of(name, where)
        if not name and any(t.get(k) for k in ("abstract_deadline", "deadline")):
            warn(f"deadlines without a time zone{where}: read as UTC")
        for kind in ("abstract_deadline", "deadline", "rebuttal_deadline", "decision_deadline"):
            raw = t.get(kind)
            if raw is None:
                continue
            raw = str(raw).strip()
            at = None
            if raw and raw.upper() != "TBD":
                try:
                    local = parse_local(raw)
                except ValueError:
                    local = None
                if local is None:
                    warn(f"unreadable {kind} {raw!r}{where}")
                if local:
                    at = utc(local, tz)
            d = {"k": kind.replace("_deadline", "") if kind != "deadline" else "paper",
                 "round": rnd, "at": at, "raw": raw, "note": t.get("comment") or ""}
            if t.get("timezone"):
                d["tz"] = name
            if t.get("source"):
                d["src"] = t["source"]
            if at and name == UNSTATED:
                d["until"] = utc(local, LAST_ZONE)
            out.append(d)
    return out
