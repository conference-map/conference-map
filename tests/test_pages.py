"""Builds a small site and looks at it the way a visitor and a search engine would."""
import contextlib
import html.parser
import io
import json
import os
import re
import shutil
import tempfile
import unittest
from unittest import mock

import _path
import build_data
import build_pages
import worldmap

URL = "https://example.org/"
PHYSICS = """\
name: 物理与天文
name_en: Physics & Astronomy
short_en: Physics
order: 30
subs:
  HEP: {zh: "粒子与核物理", en: "Particle & Nuclear Physics"}
"""
SERIES = """\
title: %s
title_zh: 某某大会
description: Conference on <Something> & More
sub: HEP
tier: 2
link: https://example.com/
past:
  source: https://example.com/past
  places:
    2023: Hamburg, Germany
    2021: Online
    2020: Cancelled
confs:
  - year: 2025
    date: July 7-11, 2025
    place: Marseille, France
    link: https://example.com/2025
    source: https://example.com/2025
    timezone: unstated
    timeline:
      - abstract_deadline: '2025-01-10'
        comment: Abstracts
  - year: 2099
    date: July 26-30, 2099
    place: Main Hall, Bucharest, Romania
    link: https://example.com/2099
    source: https://example.com/2099
    checked: 2026-12-22
    timezone: Europe/Bucharest
    timeline:
      - abstract_deadline: '2099-02-10'
        comment: Talks; the second call says 2099-02-11
        source: https://example.com/call
      - abstract_deadline: '2099-05-10'
        comment: Posters
"""
CCF = """\
- title: %s
  description: Conference on Machines
  sub: AI
  rank: {ccf: A, core: A*, thcpl: N}
  dblp: x
  confs:
    - year: 2099
      id: x99
      link: https://example.net/
      timeline:
        - deadline: '2099-01-10 23:59:59'
      timezone: AoE
      date: July 1-3, 2099
      place: Vienna, Austria
"""


class Page(html.parser.HTMLParser):
    """Links, ids, scripts, and the text of every element with data-t."""

    def __init__(self, text: str):
        super().__init__()
        self.links, self.files, self.labels, self.stack, self.json, self.words = [], [], [], [], [], []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a":
            self.links.append(a.get("href"))
        if tag in ("script", "link", "use") and not a.get("rel", "").startswith(("preconnect", "canonical")):
            self.files.append(a.get("src") or a.get("href"))
        if tag not in ("meta", "link", "input", "img", "br"):
            self.stack.append([tag, a, ""])

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_data(self, data):
        self.words.append(data)
        for x in self.stack[-1:]:
            x[2] += data

    def handle_endtag(self, tag):
        while self.stack:
            name, a, text = self.stack.pop()
            if "data-t" in a and "data-t-arg" not in a:
                self.labels.append((a["data-t"], text.strip()))
            if a.get("type") == "application/ld+json":
                self.json.append(json.loads(text))
            if name == tag:
                break


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        put = lambda name, text: build_pages.write(os.path.join(cls.tmp.name, name), text)
        put("disciplines/physics/_discipline.yml", PHYSICS)
        for n in range(5):
            put(f"disciplines/physics/conf-{n}.yml", SERIES % f"Conf {n}")
        put("ccf/LICENSE", "Permission is hereby granted, free of charge")
        put("ccf/conference/types.yml", "- {name: 人工智能, name_en: AI, sub: AI}\n")
        put("ccf/conference/AI/x.yml", CCF % "S&P")
        cls.site = os.path.join(cls.tmp.name, "site")
        shutil.copytree(os.path.join(_path.ROOT, "site", "assets"), os.path.join(cls.site, "assets"))
        src, own = os.path.join(cls.tmp.name, "ccf"), os.path.join(cls.tmp.name, "disciplines")
        with contextlib.redirect_stdout(io.StringIO()):
            with mock.patch("sys.argv", ["x", "--src", src, "--curated", own, "--out", os.path.join(cls.site, "data"), "--min-year", "2025"]):
                build_data.main()
            with mock.patch("sys.argv", ["x", "--src", src, "--curated", own, "--site", cls.site, "--site-url", URL]):
                build_pages.main()
        cls.pages = {}
        for here, _, names in os.walk(cls.site):
            for name in names:
                if name.endswith(".html"):
                    path = os.path.relpath(os.path.join(here, name), cls.site)
                    with open(os.path.join(here, name), encoding="utf-8") as fh:
                        cls.pages[path] = (fh.read(), None)
        cls.pages = {k: (t, Page(t)) for k, (t, _) in cls.pages.items()}

    def test_every_page_is_there(self):
        self.assertEqual(sorted(self.pages), sorted(
            ["index.html", "404.html", "conferences/index.html", "cs/index.html", "cs/sp/index.html", "physics/index.html"]
            + [f"physics/conf-{n}/index.html" for n in range(5)]))

    def test_links_and_files_exist(self):
        for path, (_, page) in self.pages.items():
            here = os.path.dirname(path) if path != "404.html" else ""
            for href in page.links + page.files:
                if not href or href.startswith(("http", "#")):
                    continue
                file = re.sub(r"[?#].*", "", href)
                file = file[1:] if file.startswith("/") else os.path.join(here, file)
                full = os.path.join(self.site, file)
                with self.subTest(page=path, href=href):
                    self.assertTrue(os.path.exists(os.path.join(full, "index.html") if os.path.isdir(full) else full))

    def test_text_is_the_chinese_of_i18n(self):
        with open(os.path.join(_path.ROOT, "site", "assets", "i18n.js"), encoding="utf-8") as fh:
            script = fh.read()
        zh, en = script.split("\n  zh: {", 1)[1].split("\n  en: {", 1)
        table = dict(re.findall(r"'([\w.]+)': '([^']*)'", zh))
        for path, (_, page) in self.pages.items():
            for key, text in page.labels:
                with self.subTest(page=path, key=key):
                    self.assertIn(f"'{key}':", en)
                    if key in table:
                        self.assertEqual(text, table[key])

    def test_a_conference(self):
        text, page = self.pages["physics/conf-0/index.html"]
        words = " ".join(" ".join(page.words).split())
        for part in ("Conf 0", "某某大会", "Conference on <Something> & More", "Main Hall", "2099-02-10 Europe/Bucharest", "Talks", "Posters",
                     "2026-12-22 核对过官网", "Hamburg, Germany", "取消", "线上", "2025-01-10"):
            with self.subTest(part):
                self.assertIn(part, words)
        self.assertNotIn("second call", text)        # a remark for maintainers
        self.assertIn("https://example.com/call", page.links)
        event = page.json[0]
        self.assertEqual((len(page.json), event["name"], event["startDate"], event["location"]["address"]["addressCountry"]),
                         (1, "Conf 0 2099", "2099-07-26", "RO"))

    def test_the_map_page_knows_every_discipline(self):
        """It goes from one to the other without loading another page."""
        text, _ = self.pages["physics/index.html"]
        site = json.loads(re.search(r'<script type="application/json" id="site">(.*?)</script>', text, re.S)[1])
        self.assertEqual(list(site["disciplines"]), ["cs", "physics"])
        cs = site["disciplines"]["cs"]
        self.assertEqual((cs["name"], cs["rank"], cs["levels"][0]["key"]), ({"zh": "计算机科学", "en": "Computer Science"}, "f.rank", "all"))
        for file in (site["trails"], cs["src"], site["disciplines"]["physics"]["src"]):
            self.assertRegex(file, r"^data/\w+\.json\?v=[0-9a-f]{8}$")
            self.assertTrue(os.path.exists(os.path.join(self.site, file.split("?")[0])))

    def test_trails(self):
        with open(os.path.join(self.site, "data", "trails.json"), encoding="utf-8") as fh:
            trail = json.load(fh)["physics"]["conf-0"]
        self.assertEqual([(year, city) for year, _, _, city in trail], [(2023, "Hamburg"), (2025, "Marseille"), (2099, "Bucharest")])

    def test_search_index(self):
        with open(os.path.join(self.site, "data", "search.json"), encoding="utf-8") as fh:
            index = json.load(fh)
        self.assertEqual([r[:3] for r in index["series"]][:2], [["cs", "sp", "S&P"], ["physics", "conf-0", "Conf 0"]])
        self.assertEqual(index["series"][1][5][-1], [2099, "2099-07-26", [["Bucharest", "RO", "Romania"]]])

    def test_sitemap_and_calendars(self):
        with open(os.path.join(self.site, "sitemap.xml"), encoding="utf-8") as fh:
            urls = re.findall("<loc>(.*?)</loc>", fh.read())
        self.assertIn(URL + "physics/conf-0/", urls)
        self.assertEqual(len(urls), 9)
        for name in ("cs/sp/calendar.zh.ics", "calendar/cs/ccf-a.ai.en.ics", "calendar/physics/flagship.zh.ics", "calendar/physics/all.hep.en.ics"):
            self.assertTrue(os.path.exists(os.path.join(self.site, name)), name)
        with open(os.path.join(self.site, "calendar/physics/all.en.ics"), encoding="utf-8") as fh:
            self.assertEqual(fh.read().count("BEGIN:VEVENT"), 5 * 3)    # two deadlines and the conference; not the one of 2025


class SmallMap(unittest.TestCase):
    def test_one_city(self):
        m = worldmap.host_cities([{"year": 2027, "city": "Kyoto", "lat": 35.0, "lon": 135.8, "next": True},
                                  {"year": 2019, "city": "Kyoto", "lat": 35.0, "lon": 135.8, "next": False}])
        self.assertEqual([(d["text"], d["next"]) for d in m["dots"]], [("Kyoto 2027, 2019", True)])

    def test_everything_is_inside(self):
        cities = {"Honolulu": (21.3, -157.9), "Auckland": (-36.8, 174.8), "Ushuaia": (-54.8, -68.3), "Tromso": (69.6, 18.9), "Vienna": (48.2, 16.4)}
        m = worldmap.host_cities([{"year": 2020 + i, "city": c, "lat": a, "lon": o, "next": False} for i, (c, (a, o)) in enumerate(cities.items())])
        self.assertTrue(all(0 < d["x"] < 100 and 0 < d["y"] < 100 for d in m["dots"]), m)
        x, y, w, h = map(float, m["view"].split())
        self.assertTrue(x >= -worldmap.WIDTH / 2 - .1 and x + w <= worldmap.WIDTH / 2 + .1 and y >= worldmap.TOP - .1 and y + h <= worldmap.BOTTOM + .1)

    def test_no_city(self):
        self.assertIsNone(worldmap.host_cities([]))

    def test_trail(self):
        stop = lambda year, lat, lon: {"year": year, "lat": lat, "lon": lon}
        self.assertEqual(worldmap.trail([stop(2027, 0, 20), stop(2026, 10, 10), stop(2025, 10, 10)]), "M8.5 -10.0L17.0 0.0")
        # Tokyo to Vancouver is shorter over the Pacific: out at one edge of the map, in at the other
        self.assertEqual(worldmap.trail([stop(2025, 35, 140), stop(2026, 49, -123)]).count("M"), 2)
        self.assertEqual(worldmap.trail([stop(2027, 0, 20)]), "")


if __name__ == "__main__":
    unittest.main()
