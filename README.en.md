# Conference Map

[![Sync data & deploy](https://github.com/conference-map/conference-map/actions/workflows/deploy.yml/badge.svg)](https://github.com/conference-map/conference-map/actions/workflows/deploy.yml)

Website: <https://confmap.xiangzi34.com/> · [Releases](https://github.com/conference-map/conference-map/releases) · [中文](README.md)

Where and when academic conferences take place, with their submission deadlines, on a world map. The interface is available in English and Chinese. The map is drawn as a star chart: a host city is a star, and the sea shows the sky of this moment, with every star over the place where it is overhead.

[![The computer science page of Conference Map](docs/map.en.jpg)](https://confmap.xiangzi34.com/?lang=en)

- **A page for every conference**: dates, place and deadlines of the next edition, and where and when earlier ones took place and closed, with the official sources. See [ICRC](https://confmap.xiangzi34.com/physics/icrc/?lang=en), for example.
- **Calendars to subscribe to**: for one conference, or for the conferences of a discipline by level and field. They update themselves when a date changes.
- **Search**: finds conferences of every discipline from any page, by name, city, country or year.

[![The page of the Human Genome Meeting (HGM), with its past host cities joined by a line on the map](docs/conference.en.jpg)](https://confmap.xiangzi34.com/life/hgm/?lang=en)

## What is covered

- **Computer science**: synced daily from [ccfddl/ccf-deadlines](https://github.com/ccfddl/ccf-deadlines), with filters for the CCF, CORE and Tsinghua TH-CPL rankings.
- **Medicine, life sciences, physics and astronomy, chemistry and materials, mathematics and statistics, earth and environmental sciences, engineering, economics and management, social sciences and humanities**: the main meetings of each field, compiled by this project from their official websites and marked as "flagship" or "major". See [what is listed](CONTRIBUTING.en.md#what-is-listed).

Deadlines are shown in your own time zone. Where the organiser gives no time zone, the deadline keeps its published date, is marked as such, and is counted in the first time zone on Earth to reach it (UTC+14), so the countdown never runs later than the organiser's. Check the official site before you submit.

## How the data is kept up to date

- Computer science is synced from ccf-deadlines every day.
- The other disciplines are updated regularly by an AI assistant (Codex). It looks up on the official websites the meetings whose deadline has just passed (was it extended?), whose date or place is still open, whose next edition is missing, or whose deadline should be out by now but is not listed. A script then looks for the changed dates, cities and deadline days on the source pages, and whatever it cannot find is checked on the page again.
- To report a mistake or a missing conference, [fill in a form](https://github.com/conference-map/conference-map/issues/new/choose) or open a pull request; see [Contributing](CONTRIBUTING.en.md).

## Using the data

Each discipline has a JSON file that is updated together with the site and can be read directly:

```
https://confmap.xiangzi34.com/data/<discipline>.json
```

`<discipline>` is `cs`, `medicine`, `life`, `physics`, `chemistry`, `math`, `earth`, `engineering`, `econ` or `social`. The conferences are in `confs`, one entry per edition:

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

The files hold this year's and later editions. Earlier ones are in [`disciplines/`](disciplines) and in ccf-deadlines. Please credit the source, see "License" below.

The calendars are iCalendar files, for calendar apps and for programs. Replace `en` with `zh` for Chinese:

```
https://confmap.xiangzi34.com/physics/icrc/calendar.en.ics      one conference
https://confmap.xiangzi34.com/calendar/physics/all.en.ics       one discipline
https://confmap.xiangzi34.com/calendar/physics/flagship.en.ics  the flagship conferences of a discipline
https://confmap.xiangzi34.com/calendar/cs/ccf-a.ai.en.ics       the AI conferences ranked CCF-A
```

## Running it locally

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
git clone --depth 1 https://github.com/ccfddl/ccf-deadlines.git vendor/ccf-deadlines
export SITE_URL=https://confmap.xiangzi34.com/   # your own address if you deploy a copy
.venv/bin/python scripts/build_data.py           # writes site/data/*.json
.venv/bin/python scripts/build_pages.py          # writes the pages and calendars
python3 -m http.server -d site 8000              # open http://localhost:8000
```

To deploy a copy of your own, fork this repository, set Source to GitHub Actions under Settings → Pages, and run "Sync data & deploy" once by hand. With a custom domain, put the address in the repository variable `SITE_URL`.

## License

The code is under the [MIT License](LICENSE). The conference data compiled in `disciplines/` is under [CC BY 4.0](disciplines/LICENSE.md). [`NOTICE`](NOTICE) says what each of them covers.

Third-party content:

- The computer science data (`site/data/cs.json`) is converted from [ccfddl/ccf-deadlines](https://github.com/ccfddl/ccf-deadlines) and keeps its MIT License, reproduced in [`site/data/ccf-deadlines-LICENSE.txt`](site/data/ccf-deadlines-LICENSE.txt).
- City coordinates come from [GeoNames](https://www.geonames.org/) (CC BY 4.0), through geonamescache.
- Country outlines come from [Natural Earth](https://www.naturalearthdata.com/) (public domain), through world-atlas (ISC).
- The map is drawn with [MapLibre GL JS](https://maplibre.org/) (BSD-3-Clause).
- The night sky on the sea comes from [d3-celestial](https://github.com/ofrohn/d3-celestial) (BSD-3-Clause): the stars from XHIP, an extended Hipparcos catalogue, the Milky Way from the Milky Way Outline Catalog by Jose R. Vieira.
- The fonts are EB Garamond, Noto Serif SC and Hanken Grotesk (all SIL OFL 1.1), cut down to the characters the site uses; see [`site/assets/fonts/OFL.txt`](site/assets/fonts/OFL.txt).
