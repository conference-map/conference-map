# Data format

[中文](README.md) · Which conferences can be listed: [What is listed](../CONTRIBUTING.en.md#what-is-listed)

There is one directory per discipline and one file per conference series:

```
disciplines/physics/_discipline.yml   names and fields of the discipline
disciplines/physics/icrc.yml          one conference series with all its editions
```

The file name is the short name of the conference, in lower-case letters, digits and hyphens, without a year. `python scripts/check_data.py` checks the format, and so does every pull request.

## Example

```yaml
title: VLSI Symposium
title_zh: VLSI 技术与电路研讨会
description: Symposium on VLSI Technology and Circuits
society: IEEE and Japan Society of Applied Physics (JSAP)
sub: IC
tier: 2
link: https://www.vlsisymposium.org/
confs:
  - year: 2027
    date: June 20-24, 2027
    place: Rihga Royal Hotel Kyoto, Kyoto, Japan
    link: https://www.vlsisymposium.org/
    source: https://www.vlsisymposium.org/assets/pdf/VLSI2027_1stCFP.pdf
    timezone: Asia/Tokyo
    timeline:
      - deadline: '2027-01-25 23:59:59'
        comment: Paper submission
```

## The series

| Field | Required | Meaning |
|---|---|---|
| `title` | yes | short name in common use |
| `title_zh` | yes | Chinese name; translate it if there is no established one |
| `description` | yes | full name in English |
| `society` | | society or organisation that runs it |
| `sub` | yes | field, one of the codes under `subs` in `_discipline.yml` |
| `tier` | yes | `1` flagship, `2` major, see [What is listed](../CONTRIBUTING.en.md#what-is-listed) |
| `link` | yes | website of the series |
| `checked` | | day on which the official website was last searched for the next edition without finding one |
| `past` | | where earlier editions took place, see below |
| `confs` | yes | the editions, oldest first |

## Each edition

| Field | Required | Meaning |
|---|---|---|
| `year` | yes | the year, always first |
| `date` | yes | dates with English month names: `July 20-29, 2027`, `June 29-July 1, 2027`. `TBD` when not announced |
| `place` | yes | `Venue, City, Country`; the venue is optional. Add the state or province in the USA and Canada: `McCormick Place, Chicago, Illinois, USA`. Separate several cities with semicolons. `Online` for an online meeting, `TBD` when not announced |
| `link` | yes | website of this edition, or of the series |
| `source` | yes | official page that states the dates and the place |
| `checked` | | day of the last look at the official website, whether or not anything changed |
| `timezone` | with deadlines | time zone of the deadlines, see below |
| `timeline` | | the deadlines, one entry per kind of submission, see below |

## Deadlines

Each entry has either `abstract_deadline` (an abstract or a proposal, shown as "Abstract") or `deadline` (a full paper, shown as "Paper"):

```yaml
    timezone: America/New_York
    timeline:
      - abstract_deadline: '2026-11-17 23:59:00'
        comment: Regular abstracts
        source: https://example.org/abstracts     # only when it is not on the edition's source page
      - abstract_deadline: '2027-01-27'            # just the date when the organiser gives no hour
        comment: Late-breaking abstracts
        timezone: unstated                         # only when it differs from the edition's
```

- **The time zone** is the one the organiser uses, written like `America/New_York` or `Europe/Paris`; `UTC`, `CET` and `AoE` are fine too.
  - Write `unstated` when the organiser gives none. The site then shows the published date, says that no time zone is given, and counts down in the first time zone on Earth to reach it (UTC+14), so nobody is late because of us. If another official page of the same meeting states the time zone of all its deadlines, use that one.
  - Write `submitter` when the deadline is in each submitter's local time.
- **`comment`** says in a few English words which kind of submission it is. The site shows it when an edition has several deadlines. Remarks for maintainers follow after a semicolon and are not shown: `Papers; extended from 2026-11-10`.
- **List the main kinds only**: abstracts, papers, posters, late-breaking. Leave out prizes, affiliated societies and satellite meetings. Leave out calls for sessions or workshops too, unless proposals are the main way to take part (APA and ISA, for example). Kinds that close at the same moment share one entry: `Papers, posters and session proposals`.
- **When in doubt, list the earlier time.** If two official pages differ, or one can be read two ways ("12:00 midnight" on a date), use the earlier time and explain it in `comment` after a semicolon. If only the date is announced and submission closed at an earlier hour that day last time, use that hour and explain it too.
- **List deadlines that have passed** as long as the meeting is still ahead. The site then says "Closed" instead of "Deadline not listed".

## Which editions to list

This year's edition and every later one that has been announced, up to two years ahead. A meeting held every few years also lists its next edition, however far ahead. When only the dates or only the city have been announced, write `TBD` for the other; leave the edition out as long as neither is known.

Editions that are over stay in `confs`: the page of the conference lists their dates and deadlines.

## Earlier editions

For editions before the first one in `confs`, give only the year and the city, newest first, ten at most:

```yaml
past:
  source: https://example.org/past-meetings        # official page that lists the places
  places:
    2025: Geneva, Switzerland
    2023: Nagoya, Japan
    2021: Online                                    # held online only
    2020: Cancelled                                 # did not take place
    2019: {place: "Madison, Wisconsin, USA", source: https://example.org/2019}   # when it is not on the page above
```

Leave it out when the official website does not say.

## Other notes

- Put a text in quotes if it contains a colon followed by a space.
- Explain anything unusual in a `#` comment above the edition, or at the top of the file if it concerns the whole series.
- If the check cannot find a city, look at the spelling and the country first. If the place really cannot be recognised, give its coordinates in `scripts/geo_overrides.yml`.
- An edition with a `checked` date is not listed as due for a check again for 40 days, except once after each deadline, to see whether it was extended.

## Adding a discipline

Create a directory with a `_discipline.yml`:

```yaml
name: 物理与天文
name_en: Physics & Astronomy
short_en: Physics          # English name in the discipline bar, if it differs from name_en
order: 30                  # position in the discipline bar, lowest first
subs:                      # fields; choose the codes yourself and use plain names
  HEP: {zh: "粒子与核物理", en: "Particle & Nuclear Physics"}
```

A discipline goes online once it has at least five series.
