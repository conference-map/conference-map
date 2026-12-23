<p align="center">
  <a href="https://confmap.xiangzi34.com/?lang=en"><img src="docs/hero.en.svg" width="100%" alt="Conference Map: host cities, dates and deadlines of academic conferences"></a>
</p>

<p align="center">
  <a href="https://confmap.xiangzi34.com/?lang=en"><b>Open the site</b></a> &nbsp;·&nbsp;
  <a href="https://github.com/conference-map/conference-map/releases">Releases</a> &nbsp;·&nbsp;
  <a href="CONTRIBUTING.en.md">Contributing</a> &nbsp;·&nbsp;
  <a href="README.md">中文</a>
</p>

Conference Map puts academic conferences on a map of the world: the city, the dates, and when submissions close. It covers more than 700 conference series in ten disciplines, from computer science and medicine to physics and the humanities, in English and Chinese.

The map is a star chart. A host city is a star, gold for the highest level. The sea shows the sky of this moment, with every star over the place where it is overhead. On the scale of months below, each conference is a line.

<p align="center">
  <a href="https://confmap.xiangzi34.com/cs/?lang=en"><img src="docs/map.en.jpg" width="100%" alt="The map of computer science, with the conferences in order of their deadlines"></a>
</p>

Filter by level, field, region and time, sort by deadline or by date, or list only what is still open for submissions. Deadlines are shown in your own time zone, and a city with a deadline within two weeks has a ring around it.

## A page for every conference

Open a conference, and a line joins the cities where it has taken place. Beside it are the dates, the place and the deadlines of the next edition, followed by the earlier ones, with their official sources. Every conference has an address of its own, such as the [Human Genome Meeting](https://confmap.xiangzi34.com/life/hgm/?lang=en).

<p align="center">
  <a href="https://confmap.xiangzi34.com/life/hgm/?lang=en"><img src="docs/conference.en.jpg" width="100%" alt="The page of the Human Genome Meeting, with its host cities from 2014 to 2027 joined by a line"></a>
</p>

## Search and calendars

Any page finds conferences of every discipline, by name, city, country or year. Conferences can be subscribed to in Google Calendar, Apple Calendar or Outlook: a single one, or those of a discipline by level and field. The calendar updates itself when a date changes.

<p align="center">
  <img src="docs/search.en.jpg" width="33.33%" align="top" alt="Searching for Japan on a phone"><img
  src="docs/calendar.en.jpg" width="33.33%" align="top" alt="Subscribing to the calendar of physics and astronomy"><img
  src="docs/page.en.jpg" width="33.33%" align="top" alt="The International Astronautical Congress on a phone">
</p>

## Ten disciplines

<p align="center">
  <a href="https://confmap.xiangzi34.com/cs/?lang=en"><img src="docs/skies/cs.en.svg" width="167" align="top" alt="Computer Science"></a><a
  href="https://confmap.xiangzi34.com/medicine/?lang=en"><img src="docs/skies/medicine.en.svg" width="167" align="top" alt="Medicine"></a><a
  href="https://confmap.xiangzi34.com/life/?lang=en"><img src="docs/skies/life.en.svg" width="167" align="top" alt="Life Sciences"></a><a
  href="https://confmap.xiangzi34.com/physics/?lang=en"><img src="docs/skies/physics.en.svg" width="167" align="top" alt="Physics &amp; Astronomy"></a><a
  href="https://confmap.xiangzi34.com/chemistry/?lang=en"><img src="docs/skies/chemistry.en.svg" width="167" align="top" alt="Chemistry &amp; Materials"></a><a
  href="https://confmap.xiangzi34.com/math/?lang=en"><img src="docs/skies/math.en.svg" width="167" align="top" alt="Mathematics &amp; Statistics"></a><a
  href="https://confmap.xiangzi34.com/earth/?lang=en"><img src="docs/skies/earth.en.svg" width="167" align="top" alt="Earth &amp; Environment"></a><a
  href="https://confmap.xiangzi34.com/engineering/?lang=en"><img src="docs/skies/engineering.en.svg" width="167" align="top" alt="Engineering"></a><a
  href="https://confmap.xiangzi34.com/econ/?lang=en"><img src="docs/skies/econ.en.svg" width="167" align="top" alt="Economics &amp; Management"></a><a
  href="https://confmap.xiangzi34.com/social/?lang=en"><img src="docs/skies/social.en.svg" width="167" align="top" alt="Social Sciences"></a>
</p>

The number is that of the conference series; the stars are the host cities of the next 12 months (for computer science only those of the CCF-A conferences). Each picture opens the map of its discipline.

- **Computer science** comes from [ccf-deadlines](https://github.com/ccfddl/ccf-deadlines), synced every day, with filters for the CCF, CORE and Tsinghua TH-CPL rankings.
- **The other nine disciplines** are compiled by this project from the official websites. They hold the main conferences of each field, marked as "flagship" or "major"; see [what is listed](CONTRIBUTING.en.md#what-is-listed).

<p align="center">
  <img src="docs/year.en.svg" width="100%" alt="The conferences of 2027 in ten disciplines, one line each">
</p>

These are the conferences of 2027 whose dates have been announced, one line each, on the day they open. Gold lines are flagship conferences (CCF-A in computer science), pale lines are major ones.

## Where the data comes from

<p align="center">
  <img src="docs/data.en.svg" width="100%" alt="Official websites are looked up by Codex and checked by a script, ccf-deadlines is synced daily, readers send reports and pull requests; together they make the data in this repository, from which the website, the calendars and the JSON files are built">
</p>

- **Looked up on the official sites.** An AI assistant (Codex) regularly opens the websites of the conferences: was a deadline extended, is an open date or place settled, are the next edition and its deadlines out? A script then looks for the changed dates, cities and deadline days on the source pages, and whatever it cannot find is checked on the page again.
- **With the source.** Every edition names the official page it comes from, and its page on the site links there. What has not been announced stays empty; nothing is guessed from earlier years.
- **Clear about time zones.** Where the organiser gives no time zone, the deadline keeps its published date and is marked. It is counted in the first time zone on Earth to reach it (UTC+14), so the countdown never runs later than the organiser's.

Check the official site before you submit. To report a mistake or a missing conference, [fill in a form](https://github.com/conference-map/conference-map/issues/new/choose) or open a pull request; see [Contributing](CONTRIBUTING.en.md).

## Using the data

Each discipline has a JSON file that is updated together with the site and can be read directly. This lists the coming deadlines in physics:

```python
import json, urllib.request
from datetime import datetime, timezone

now = datetime.now(timezone.utc).isoformat()
data = json.load(urllib.request.urlopen("https://confmap.xiangzi34.com/data/physics.json"))
for c in data["confs"]:
    for d in c["dl"]:
        if d["at"] and d["at"] > now:
            print(d["raw"], c["title"], c["year"], c["place"], sep=" | ")
```

Instead of `physics`: `cs`, `medicine`, `life`, `chemistry`, `math`, `earth`, `engineering`, `econ` or `social`. The files hold this year's and later editions; earlier ones are in [`disciplines/`](disciplines) and in ccf-deadlines. Please credit the source, see "License" below.

<details>
<summary><b>The fields</b></summary>

The conferences are in `confs`, one entry per edition:

| Field | Content |
|---|---|
| `id` | identifier, such as `icrc-2027` |
| `series` | the conference series, also its address on the site: `/physics/icrc/` |
| `title`, `full`, `title_zh` | short name, full name, Chinese name (not for computer science) |
| `sub`, `rank` | code of the field, named in `subs` at the top of the file; the level: `tier` for the disciplines compiled here (`1` flagship, `2` major), `ccf`, `core` and `thcpl` for computer science |
| `start`, `end` | dates as `YYYY-MM-DD`, or `null` when not announced |
| `locs` | host cities: `city`, country code `cc`, coordinates `lat` and `lon` |
| `dl` | deadlines: `k` is the kind (`abstract` or `paper`; computer science also has `rebuttal` and `decision`), `note` what is submitted or another remark, `round` which batch it is, `at` the time in UTC, `raw` the time as the organiser wrote it, `src` the page that states it (absent when it is the page with the dates) |
| `tz` | time zone of `raw`, unless the entry in `dl` has a `tz` of its own. `unstated` means that the organiser gives none; `at` is then counted in UTC+14, and `until` is the moment when that day is over everywhere on Earth. `submitter` means each submitter's local time |
| `link`, `src` | official website; page where the date and place were confirmed (only for the disciplines compiled here) |

</details>

<details>
<summary><b>Addresses of the calendars</b></summary>

The calendars are iCalendar files, for calendar apps and for programs. Replace `en` with `zh` for Chinese:

```
https://confmap.xiangzi34.com/physics/icrc/calendar.en.ics      one conference
https://confmap.xiangzi34.com/calendar/physics/all.en.ics       one discipline
https://confmap.xiangzi34.com/calendar/physics/flagship.en.ics  the flagship conferences of a discipline
https://confmap.xiangzi34.com/calendar/cs/ccf-a.ai.en.ics       the AI conferences ranked CCF-A
```

</details>

## Running it locally

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
git clone --depth 1 https://github.com/ccfddl/ccf-deadlines.git vendor/ccf-deadlines
export SITE_URL=https://confmap.xiangzi34.com/   # your own address if you deploy a copy
.venv/bin/python scripts/build_data.py           # writes site/data/*.json
.venv/bin/python scripts/build_pages.py          # writes the pages and calendars
python3 -m http.server -d site 8000              # open http://localhost:8000
```

To deploy a copy of your own, fork this repository, set Source to GitHub Actions under Settings → Pages, and run "Sync data & deploy" once by hand. With a custom domain, put the address in the repository variable `SITE_URL`. The layout of the code is described in [Contributing](CONTRIBUTING.en.md#changing-the-code).

## License

The code is under the [MIT License](LICENSE). The conference data compiled in `disciplines/` is under [CC BY 4.0](disciplines/LICENSE.md). [`NOTICE`](NOTICE) says what each of them covers.

<details>
<summary><b>Third-party content</b></summary>

- The computer science data (`site/data/cs.json`) is converted from [ccfddl/ccf-deadlines](https://github.com/ccfddl/ccf-deadlines) and keeps its MIT License, reproduced in [`site/data/ccf-deadlines-LICENSE.txt`](site/data/ccf-deadlines-LICENSE.txt).
- City coordinates come from [GeoNames](https://www.geonames.org/) (CC BY 4.0), through geonamescache.
- Country outlines come from [Natural Earth](https://www.naturalearthdata.com/) (public domain), through world-atlas (ISC).
- The map is drawn with [MapLibre GL JS](https://maplibre.org/) (BSD-3-Clause).
- The night sky on the sea comes from [d3-celestial](https://github.com/ofrohn/d3-celestial) (BSD-3-Clause): the stars from XHIP, an extended Hipparcos catalogue, the Milky Way from the Milky Way Outline Catalog by Jose R. Vieira.
- The fonts are EB Garamond, Noto Serif SC and Hanken Grotesk (all SIL OFL 1.1), cut down to the characters the site uses; see [`site/assets/fonts/OFL.txt`](site/assets/fonts/OFL.txt).

</details>
