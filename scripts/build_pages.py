#!/usr/bin/env python3
"""Write the pages of the site from templates/, and what goes with them.

    site/<slug>/index.html                    the map of one discipline
    site/<slug>/<series>/index.html           one conference: next edition, deadlines, host cities
    site/<slug>/<series>/calendar.<lang>.ics  its calendar
    site/calendar/<slug>/<level>[.<field>].<lang>.ics   calendars of a discipline, by level and field
    site/conferences/index.html               all conferences on one page
    site/data/search.json                     what the search box looks through
    site/data/trails.json                     the cities of every conference, year by year, for the map
    site/index.html, 404.html, sitemap.xml, robots.txt

Run build_data.py first: the maps read its site/data/<slug>.json. Everything written here is left out
of git and made again by every deployment.

Pages are written in Chinese with the English text alongside (data-en, or data-t with a key of
site/assets/i18n.js, which switches between them in the browser). A discipline goes online once it
has at least MIN_SERIES series, so half-researched disciplines stay off the site.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import sys
from urllib.parse import quote, urlsplit

import jinja2
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calendars  # noqa: E402
import conferences  # noqa: E402
import curated  # noqa: E402
import worldmap  # noqa: E402

DEFAULT = "cs"             # where the root of the site leads
MIN_SERIES = 5
REPO = "https://github.com/conference-map/conference-map"
CCF = "https://github.com/ccfddl/ccf-deadlines"
LANGS = ("zh", "en")
MOVED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "moved.yml")


def write(path: str, content: str | bytes):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(content if isinstance(content, bytes) else content.encode())


def two(label) -> dict:
    """A label from the data as {"zh", "en"}."""
    return label if isinstance(label, dict) else {"zh": label, "en": label}


# --------------------------------------------------------------------------
# One conference
# --------------------------------------------------------------------------

def venue(loc: dict) -> str:
    """The part of a place before its city: "McCormick Place, Chicago, Illinois, USA" -> "McCormick Place"."""
    parts = [p.strip() for p in loc["label"].split(",")]
    city = loc["city"].lower()
    n = next((i for i, p in enumerate(parts) if p.lower() == city), 0)
    return ", ".join(parts[:n])


def places(e: dict) -> list:
    return [[x["city"], x["cc"], x["country"]] for x in e["locs"]]


def place_text(e: dict) -> str:
    """The place in English, for the page before its script has run."""
    return " / ".join(x["city"] if x["city"] == x["country"] else f"{x['city']}, {x['country']}" for x in e["locs"]) or e["place"]


def deadline_rows(e: dict) -> list[dict]:
    kinds = {"abstract": "摘要", "paper": "全文", "rebuttal": "Rebuttal", "decision": "录用通知"}
    rows = []
    for x in e["dl"]:
        if x["at"]:
            rows.append({"until": "", "src": "", **x, "zone": x.get("tz") or e["tz"], "kind": kinds[x["k"]], "what": x["note"].split("; ")[0],
                         "main": x["k"] in ("abstract", "paper")})
    return sorted(rows, key=lambda x: x["at"])


def past_deadlines(e: dict) -> list[dict]:
    """The days on which submission closed, per kind; a long series of rounds as its first and last day."""
    out = []
    for k, label in (("abstract", "摘要"), ("paper", "全文")):
        days = sorted({x["raw"][:10] for x in e["dl"] if x["k"] == k and x["at"]})
        if days:
            out.append({"k": k, "label": label, "days": days if len(days) <= 3 else [days[0], days[-1]], "n": len(days)})
    return out


def is_over(e: dict, today: str) -> bool:
    return (e["end"] or e["start"] or f"{e['year']}-12-31") < today


def json_ld(d: conferences.Discipline, s: dict, e: dict) -> dict | None:
    """schema.org Event, from which search engines take dates and places."""
    if not e["start"]:
        return None
    mode = "Online" if e["online"] else "Mixed" if e["hybrid"] else "Offline"
    where = [{"@type": "Place", "name": venue(x) or x["city"],
              "address": {"@type": "PostalAddress", "addressLocality": x["city"], "addressCountry": x["cc"]}} for x in e["locs"]]
    if e["online"]:
        where = [{"@type": "VirtualLocation", "url": e["link"]}]
    if not where:
        return None
    out = {"@context": "https://schema.org", "@type": "Event", "name": f"{s['title']} {e['year']}", "description": s["full"],
           "startDate": e["start"], "endDate": e["end"] or e["start"], "url": e["link"],
           "eventStatus": "https://schema.org/EventScheduled",
           "eventAttendanceMode": f"https://schema.org/{mode}EventAttendanceMode", "location": where[0] if len(where) == 1 else where}
    if s["society"]:
        out["organizer"] = {"@type": "Organization", "name": s["society"]}
    return out


def ranks(d: conferences.Discipline, s: dict) -> list[dict]:
    """The labels next to the name: "CCF-A", "CORE A*"; "旗舰"."""
    out = []
    for r in d.meta["ranks"]:
        code = s["rank"].get(r["key"], "N")
        level = next((lv for lv in r["levels"] if lv[0] == code), None)
        if level is None or code == "N":
            continue
        name, label = two(r["name"]), two(level[1])
        if r["key"] in ("core", "thcpl"):    # "A*" alone would not say whose A*
            label = {k: f"{name[k]} {label[k]}" for k in LANGS}
        out.append({"label": label, "color": level[2]})
    return out


def conference(d: conferences.Discipline, s: dict, today: str) -> dict:
    """What templates/conference.html shows."""
    coming = [e for e in s["editions"] if not is_over(e, today)]
    over = [e for e in s["editions"] if is_over(e, today)][::-1]
    stops = [{"year": e["year"], "city": x["city"], "lat": x["lat"], "lon": x["lon"], "next": e in coming}
             for e in coming[::-1] + over + s["past"] for x in e["locs"]]
    cs = d.slug == "cs"
    return {
        "s": s, "ranks": ranks(d, s), "sub": two(d.meta["subs"].get(s["sub"], s["sub"])),
        "coming": [{"src": "", **e, "places": places(e), "where": place_text(e), "venue": " / ".join(filter(None, map(venue, e["locs"]))),
                    "deadlines": deadline_rows(e), "checked": s["checked"].get(e["id"])} for e in coming],
        "past": [{**e, "cancelled": False, "places": places(e), "where": place_text(e), "deadlines": past_deadlines(e)} for e in over]
                + [{**p, "places": places(p), "where": place_text(p), "deadlines": [], "start": None, "link": ""} for p in s["past"]],
        "website": s["link"] or next((e["link"] for e in coming + over if e["link"]), ""),
        "map": worldmap.host_cities(stops),
        "events": [x for e in coming if (x := json_ld(d, s, e))],
        "file": f"{CCF}/blob/main/{s['file']}" if cs else f"{REPO}/blob/main/{s['file']}",
        "edit": "" if cs else f"{REPO}/edit/main/{s['file']}",
        "report": f"{CCF}/issues" if cs else f"{REPO}/issues/new?template=report.yml&conference={quote(s['title'])}",
    }


def describe(s: dict, coming: list[dict]) -> tuple[str, str, str]:
    """Title in both languages, and the description that search engines show."""
    e = coming[0] if coming else None
    name = f"{s['title']} {e['year']}" if e else s["title"]
    where = f"，{e['date']}，{place_text(e)}" if e and e["start"] else ""
    raw = [f"{x['kind']}截稿 {x['raw'][:10]}" for x in e["deadlines"] if x["main"]][:3] if e else []
    desc = f"{name}（{s['full']}）{where}。" + (f"{'，'.join(raw)}。" if raw else "") + "会期、举办城市、投稿截止时间和往届信息。"
    zh = f"（{s['title_zh']}）" if s["title_zh"] else " "
    en = f" ({s['full']})" if s["full"] and s["full"] != s["title"] else ""
    return (f"{name}{zh}截稿时间、会期和地点 · Conference Map", f"{name}{en}: deadlines, dates and place · Conference Map", desc)


# --------------------------------------------------------------------------
# The site
# --------------------------------------------------------------------------

class Site:
    def __init__(self, out: str, templates: str, site_url: str, disciplines: list[conferences.Discipline], today: str):
        self.out, self.url, self.today = out, site_url.rstrip("/") + "/" if site_url else "", today
        self.all, self.paths = disciplines, []
        env = jinja2.Environment(loader=jinja2.FileSystemLoader(templates), autoescape=True, trim_blocks=True,
                                 lstrip_blocks=True, undefined=jinja2.StrictUndefined)
        env.globals.update(site_url=self.url, home=DEFAULT, v=self.version, nav=[{"slug": d.slug, "short": d.short} for d in disciplines])
        env.policies["json.dumps_kwargs"] = {"ensure_ascii": False}
        self.env = env

    def version(self, file: str) -> str:
        """The address of a file with a mark of its content, so that a browser never combines a new page
        with an old copy of its script, style or data."""
        with open(os.path.join(self.out, file), "rb") as fh:
            return f"{file}?v={hashlib.sha256(fh.read()).hexdigest()[:8]}"

    def page(self, template: str, path: str, **kw):
        """`path` is the address below the root: "physics/icrc/"."""
        kw = {"base": "../" * path.count("/"), "path": path, "slug": "", **kw}
        write(os.path.join(self.out, path, "index.html"), self.env.get_template(template).render(**kw))
        self.paths.append(path)

    def clean(self):
        """Take away what an earlier build wrote for conferences and disciplines that are gone."""
        if not os.path.exists(os.path.join(self.out, "assets", "i18n.js")):
            sys.exit(f"error: {self.out} is not the directory of this site")   # nothing else may be deleted
        for name in os.listdir(self.out):
            if name not in ("assets", "data") and os.path.isdir(os.path.join(self.out, name)):
                shutil.rmtree(os.path.join(self.out, name))

    def maps(self):
        # what the map page needs to know to go from one discipline to another
        site = {"trails": self.version("data/trails.json"), "disciplines": {d.slug: {
            "name": {"zh": d.meta["name"], "en": d.meta["name_en"]}, "rank": "f.rank" if d.slug == "cs" else "f.tier",
            "src": self.version(f"data/{d.slug}.json"), "levels": calendars.level_sets(d.meta["ranks"])} for d in self.all}}
        for d in self.all:
            name, name_en = d.meta["name"], d.meta["name_en"]
            if d.slug == "cs":
                desc = f"{name}学术会议的举办城市、会期与投稿截止时间，可按 CCF、CORE、清华 TH-CPL 分级筛选。"
                rank = ("f.rank", "等级")
            else:
                desc = f"{name}领域主要学术会议的举办城市、会期与投稿截止时间。"
                rank = ("f.tier", "级别")
            self.page("discipline.html", f"{d.slug}/", kind="app", slug=d.slug, name=name, name_en=name_en, desc=desc,
                      title=f"{name} · Conference Map", title_en=f"{name_en} · Conference Map", rank_key=rank[0], rank_label=rank[1], site=site)

    def conferences(self):
        for d in self.all:
            for s in d.series:
                c = conference(d, s, self.today)
                title, title_en, desc = describe(s, c["coming"])
                self.page("conference.html", f"{d.slug}/{s['key']}/", kind="conf", slug=d.slug, d=d.meta, title=title,
                          title_en=title_en, desc=desc, cs=d.slug == "cs", **c)

    def directory(self):
        self.page("conferences.html", "conferences/", kind="list", title="全部会议 · Conference Map", title_en="All conferences · Conference Map",
                  desc="Conference Map 收录的全部学术会议，按学科和领域排列。", count=sum(len(d.series) for d in self.all),
                  disciplines=[{"d": d.meta, "fields": [
                      {"name": two(label), "series": sorted((s for s in d.series if s["sub"] == code), key=lambda s: s["title"].lower())}
                      for code, label in d.meta["subs"].items() if any(s["sub"] == code for s in d.series)]} for d in self.all])

    def search_index(self):
        year = self.today[:4]
        other = lambda s: os.path.basename(s["file"])[:-len(".yml")]     # "nips" for NeurIPS, "uss" for USENIX Security
        rows = [[d.slug, s["key"], s["title"], s["full"], s["title_zh"],
                 [[e["year"], e["start"], places(e)] for e in s["editions"] if str(e["year"]) >= year],
                 *([other(s)] if other(s) != s["key"] else [])]
                for d in self.all for s in d.series]
        write(os.path.join(self.out, "data", "search.json"), json.dumps(
            {"disciplines": [{"slug": d.slug, "short": d.short} for d in self.all], "series": rows}, ensure_ascii=False, separators=(",", ":")))

    def trails(self):
        """{discipline: {series: [[year, latitude, longitude, city], ...]}}, oldest first. A conference in
        two cities has two entries for that year."""
        rows = {d.slug: {s["key"]: stops for s in d.series if (stops := [
                    [e["year"], round(x["lat"], 2), round(x["lon"], 2), x["city"]]
                    for e in s["past"][::-1] + s["editions"] for x in e["locs"]])} for d in self.all}
        write(os.path.join(self.out, "data", "trails.json"), json.dumps(rows, ensure_ascii=False, separators=(",", ":")))

    def calendars(self):
        base = self.url or "http://localhost/"
        host, stamp = urlsplit(base).netloc, dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        soon = (dt.date.fromisoformat(self.today) - dt.timedelta(days=60)).isoformat()
        last_year = int(self.today[:4]) - 1
        n = 0
        for d in self.all:
            for lang in LANGS:
                made = {}      # series -> [(edition, its events)]
                for s in d.series:
                    page = f"{base}{d.slug}/{s['key']}/"
                    made[s["key"]] = [(e, calendars.events(d.slug, e, lang, page, host, stamp)) for e in s["editions"] if e["year"] >= last_year]
                    write(os.path.join(self.out, d.slug, s["key"], f"calendar.{lang}.ics"),
                          calendars.calendar(s["title"], f"{page}calendar.{lang}.ics", [x for _, ev in made[s["key"]] for x in ev]))
                    n += 1
                for lv in calendars.level_sets(d.meta["ranks"]):
                    for code in [None, *d.meta["subs"]]:
                        lines = [x for s in d.series if (code is None or s["sub"] == code)
                                 and (not lv["sys"] or s["rank"].get(lv["sys"]) in lv["levels"])
                                 for e, ev in made[s["key"]] if not is_over(e, soon) for x in ev]
                        name = " · ".join([two(d.short)[lang]] + ([lv["label"][lang]] if lv["sys"] else [])
                                          + ([two(d.meta["subs"][code])[lang]] if code else []))
                        path = f"calendar/{d.slug}/{lv['key']}{'.' + code.lower() if code else ''}.{lang}.ics"
                        write(os.path.join(self.out, path), calendars.calendar(name, base + path, lines))
                        n += 1
        return n

    def moved(self):
        """Conferences whose address has changed (moved.yml): the old page leads to the new one, and the
        old calendar goes on for those who have subscribed to it."""
        for old, new in (yaml.safe_load(curated.text(MOVED)) or {}).items():
            if f"{new}/" not in self.paths or f"{old}/" in self.paths:
                sys.exit(f"error: moved.yml: {old} -> {new}: " + ("no such page" if f"{old}/" not in self.paths else "the old address is in use"))
            write(os.path.join(self.out, old, "index.html"), self.env.get_template("redirect.html").render(
                target=f"../../{new}/", path=f"{new}/", base="../../", desc=""))
            for lang in LANGS:
                shutil.copy(os.path.join(self.out, new, f"calendar.{lang}.ics"), os.path.join(self.out, old, f"calendar.{lang}.ics"))

    def rest(self):
        root = urlsplit(self.url).path if self.url else "/"
        shorts = "、".join(d.short["zh"] for d in self.all)
        write(os.path.join(self.out, "index.html"), self.env.get_template("redirect.html").render(
            target=f"{DEFAULT}/", path=f"{DEFAULT}/", base="", desc=f"学术会议的举办城市、会期和投稿截止时间，标在一张世界地图上。学科：{shorts}。"))
        write(os.path.join(self.out, "404.html"), self.env.get_template("404.html").render(
            kind="gone", base=root, slug="", path="404.html", title="没有这个页面 · Conference Map", title_en="Page not found · Conference Map",
            desc="没有这个页面"))
        if self.url:
            write(os.path.join(self.out, "sitemap.xml"), '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                  + "".join(f"<url><loc>{self.url}{p}</loc></url>\n" for p in self.paths) + "</urlset>\n")
            write(os.path.join(self.out, "robots.txt"), f"User-agent: *\nAllow: /\nSitemap: {self.url}sitemap.xml\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=conferences.CS_SRC, help="checkout of ccfddl/ccf-deadlines")
    ap.add_argument("--curated", default=curated.CURATED, help="directory of the curated disciplines")
    ap.add_argument("--site", default=os.path.join(curated.ROOT, "site"))
    ap.add_argument("--site-url", default=os.environ.get("SITE_URL", ""),
                    help="public base URL, e.g. https://user.github.io/repo/ (for canonical links, calendars and the sitemap)")
    args = ap.parse_args()

    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    places = conferences.Places()
    found = conferences.load(places, args.src, args.curated)
    live = lambda d: d.slug == DEFAULT or sum(any(e["year"] >= int(today[:4]) for e in s["editions"]) for s in d.series) >= MIN_SERIES
    site = Site(args.site, os.path.join(curated.ROOT, "templates"), args.site_url, [d for d in found if live(d)], today)
    site.clean()
    site.trails()
    site.maps()
    site.conferences()
    site.directory()
    site.search_index()
    n = site.calendars()
    site.moved()
    site.rest()
    print(f"{len(site.paths)} pages and {n} calendars for {', '.join(d.slug for d in site.all)}")
    if hidden := [d.slug for d in found if not live(d)]:
        print(f"not online yet, fewer than {MIN_SERIES} series: {', '.join(hidden)}")


if __name__ == "__main__":
    main()
