"""Calendar files (iCalendar, RFC 5545) that calendar apps subscribe to: the deadlines and the dates
of a conference, or of the conferences of a discipline.

  * a deadline with a time zone is an event of one minute at that moment (UTC);
  * without one ("unstated"), an all-day event on the published date, because no hour can be given;
  * in the submitter's local time, an event without a zone, which every calendar shows in its own;
  * the conference itself is an all-day event over its dates.

Addresses must not change once published: people have subscribed to them.
"""
from __future__ import annotations

import datetime as dt
import re

KIND = {"zh": {"abstract": "摘要截稿", "paper": "全文截稿"}, "en": {"abstract": "abstract deadline", "paper": "paper deadline"}}
SAY = {
    "zh": {"official": "官方截止时间：{raw} {tz}", "unstated": "官方截止时间：{raw}，没写时区", "submitter": "官方截止时间：{raw}（投稿人当地时间）",
           "site": "官网：{url}", "check": "投稿前请以会议官网为准。", "online": "线上"},
    "en": {"official": "Official deadline: {raw} {tz}", "unstated": "Official deadline: {raw}, no time zone given",
           "submitter": "Official deadline: {raw}, submitter's local time",
           "site": "Website: {url}", "check": "Check the official site before submitting.", "online": "Online"},
}


def level_sets(ranks: list[dict]) -> list[dict]:
    """The choices of level in the subscription dialog: each level of a ranking system together with the
    ones above it. {"key" (part of the address), "label", "sys", "levels"}; the first one takes everything."""
    out = [{"key": "all", "label": {"zh": "全部", "en": "All"}, "sys": None, "levels": []}]
    for r in ranks:
        ranked = [lv for lv in r["levels"] if lv[0] != "N"]
        if r["key"] == "tier":     # "flagship and major" is everything
            out.append({"key": "flagship", "label": ranked[0][1], "sys": "tier", "levels": ["1"]})
            continue
        name = r["name"] if isinstance(r["name"], dict) else {"zh": r["name"], "en": r["name"]}
        for n in range(1, len(ranked) + 1):
            codes = [lv[0] for lv in ranked[:n]]
            key = r["key"] + "-" + "-".join(re.sub(r"\*", "-star", c).lower() for c in codes)
            out.append({"key": key, "label": {"zh": f"{name['zh']} {'、'.join(codes)}", "en": f"{name['en']} {', '.join(codes)}"},
                        "sys": r["key"], "levels": codes})
    return out


def _text(s: str) -> str:
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _fold(line: str) -> str:
    """Lines are at most 75 bytes; a longer one goes on in the next line after a space."""
    out, cur = [], ""
    for ch in line:
        if len((cur + ch).encode()) > (75 if not out else 74):
            out.append(cur)
            cur = ""
        cur += ch
    return "\r\n ".join(out + [cur])


def _minute(at: str, hours: int, zone: str) -> list[str]:
    t = dt.datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ") + dt.timedelta(hours=hours)
    return [f"DTSTART:{t:%Y%m%dT%H%M%S}{zone}", f"DTEND:{t + dt.timedelta(minutes=1):%Y%m%dT%H%M%S}{zone}"]


def _day(s: str, plus: int = 0) -> str:
    return (dt.date.fromisoformat(s) + dt.timedelta(days=plus)).strftime("%Y%m%d")


def _event(uid: str, when: list[str], title: str, where: str, about: list[str], url: str, stamp: str) -> list[str]:
    return ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{stamp}", *when, f"SUMMARY:{_text(title)}",
            *([f"LOCATION:{_text(where)}"] if where else []), f"DESCRIPTION:{_text(chr(10).join(x for x in about if x))}",
            f"URL:{url}", "TRANSP:TRANSPARENT", "END:VEVENT"]


def events(slug: str, c: dict, lang: str, page: str, host: str, stamp: str) -> list[str]:
    """The events of one edition `c` (as in site/data/<slug>.json)."""
    say, name = SAY[lang], f"{c['title']} {c['year']}"
    full = c.get("title_zh") if lang == "zh" and c.get("title_zh") else c["full"]
    tail = [page, say["site"].format(url=c["link"]) if c["link"] else "", say["check"]]
    out = []
    for n, x in enumerate(c["dl"]):
        if x["k"] not in KIND[lang] or not x["at"]:
            continue
        zone = x.get("tz") or c["tz"]
        note = x["note"].split("; ")[0] if len(c["dl"]) > 1 else ""
        if zone == "unstated":
            when = [f"DTSTART;VALUE=DATE:{_day(x['raw'][:10])}", f"DTEND;VALUE=DATE:{_day(x['raw'][:10], 1)}"]
        elif zone == "submitter":     # `at` is counted in UTC+14; the hour as written is what matters here
            when = _minute(x["at"], 14, "")
        else:
            when = _minute(x["at"], 0, "Z")
        title = f"{name} {KIND[lang][x['k']]}" + (f"（{note}）" if note and lang == "zh" else f" ({note})" if note else "")
        official = say[zone if zone in say else "official"].format(raw=x["raw"], tz=zone).strip()
        out += _event(f"{slug}-{re.sub(r'[^A-Za-z0-9-]', '-', c['id'])}-{x['k']}-{n}@{host}", when, title, "", [full, official, *tail], page, stamp)
    if c["start"]:
        where = say["online"] if c["online"] else c["place"]
        out += _event(f"{slug}-{re.sub(r'[^A-Za-z0-9-]', '-', c['id'])}@{host}",
                      [f"DTSTART;VALUE=DATE:{_day(c['start'])}", f"DTEND;VALUE=DATE:{_day(c['end'] or c['start'], 1)}"],
                      name, where, [full, *tail], page, stamp)
    return out


def calendar(name: str, url: str, lines: list[str]) -> bytes:
    head = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Conference Map//confmap//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
            f"NAME:{_text(name)}", f"X-WR-CALNAME:{_text(name)}", f"SOURCE;VALUE=URI:{url}", f"URL:{url}",
            "REFRESH-INTERVAL;VALUE=DURATION:PT12H", "X-PUBLISHED-TTL:PT12H"]
    return ("\r\n".join(_fold(x) for x in [*head, *lines, "END:VCALENDAR"]) + "\r\n").encode()
