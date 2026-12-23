"""The calendar files: valid iCalendar, and each kind of deadline at the right moment."""
import re
import unittest

import _path  # noqa: F401
import calendars
import conferences
from times import parse_timeline

SERIES = {"title": "EPS-HEP", "full": "European Physical Society Conference on High Energy Physics"}


def edition(zone: str, *timeline: dict, **kw) -> dict:
    return {**SERIES, "title_zh": "欧洲物理学会高能物理大会", "id": "eps-hep-2027", "year": 2027, "link": "https://www.eps-hep2027.eu/",
            "start": "2027-07-26", "end": "2027-07-30", "place": "Bucharest, Romania", "online": False, "tz": zone,
            "dl": parse_timeline(list(timeline), zone), **kw}


def read(data: bytes) -> list[dict]:
    """The events of a calendar, the way a calendar app reads them."""
    text = data.decode()
    assert text.endswith("\r\n") and "\n" not in text.replace("\r\n", "")
    assert all(len(line.encode()) <= 75 for line in text.split("\r\n")), "a line is longer than 75 bytes"
    lines = re.sub(r"\r\n ", "", text).split("\r\n")
    assert lines[0] == "BEGIN:VCALENDAR" and lines[-2] == "END:VCALENDAR"
    out, cur = [], None
    for line in lines[1:-2]:
        if line == "BEGIN:VEVENT":
            cur = {}
        elif line == "END:VEVENT":
            out.append(cur)
            cur = None
        elif cur is not None:
            name, value = re.fullmatch(r"([A-Z-]+(?:;[^:]*)?):(.*)", line).groups()
            assert name not in cur, f"{name} is written twice"
            cur[name] = re.sub(r"\\([,;\\])", r"\1", value).replace("\\n", "\n")
    return out


def events(c: dict, lang: str = "en") -> list[dict]:
    lines = calendars.events("physics", c, lang, "https://example.org/physics/eps-hep/", "example.org", "20261222T000000Z")
    return read(calendars.calendar("EPS-HEP", "https://example.org/a.ics", lines))


class Calendars(unittest.TestCase):
    def test_a_deadline_with_a_time_zone(self):
        e = events(edition("Europe/Bucharest", {"deadline": "2027-04-29 23:59:00", "comment": "Papers"}))[0]
        self.assertEqual((e["DTSTART"], e["DTEND"]), ("20270429T205900Z", "20270429T210000Z"))
        self.assertEqual(e["SUMMARY"], "EPS-HEP 2027 paper deadline")
        self.assertIn("2027-04-29 23:59:00 Europe/Bucharest", e["DESCRIPTION"])

    def test_without_one_it_is_the_whole_day(self):
        e = events(edition("unstated", {"abstract_deadline": "2027-04-29", "comment": "Abstracts"}), "zh")[0]
        self.assertEqual((e["DTSTART;VALUE=DATE"], e["DTEND;VALUE=DATE"]), ("20270429", "20270430"))
        self.assertEqual(e["SUMMARY"], "EPS-HEP 2027 摘要截稿")
        self.assertIn("没写时区", e["DESCRIPTION"])

    def test_local_time_of_the_submitter_has_no_zone(self):
        e = events(edition("submitter", {"deadline": "2027-04-29 17:00", "comment": "Papers"}))[0]
        self.assertEqual(e["DTSTART"], "20270429T170000")

    def test_the_conference_ends_after_its_last_day(self):
        e = events(edition(""))[0]
        self.assertEqual((e["DTSTART;VALUE=DATE"], e["DTEND;VALUE=DATE"], e["LOCATION"]), ("20270726", "20270731", "Bucharest, Romania"))

    def test_several_deadlines_say_which_is_which(self):
        found = events(edition("unstated", {"abstract_deadline": "2027-04-01", "comment": "Talks; extended from 2027-03-01"},
                               {"abstract_deadline": "2027-06-01", "comment": "Posters"}))
        self.assertEqual([e["SUMMARY"] for e in found],
                         ["EPS-HEP 2027 abstract deadline (Talks)", "EPS-HEP 2027 abstract deadline (Posters)", "EPS-HEP 2027"])
        self.assertEqual(len({e["UID"] for e in found}), 3)

    def test_an_empty_calendar(self):
        self.assertEqual(read(calendars.calendar("x", "https://example.org/a.ics", [])), [])

    def test_levels_include_the_ones_above(self):
        ccf = [x for x in calendars.level_sets(conferences.RANKS_CS) if x["sys"] == "ccf"]
        self.assertEqual([(x["key"], x["levels"]) for x in ccf], [("ccf-a", ["A"]), ("ccf-a-b", ["A", "B"]), ("ccf-a-b-c", ["A", "B", "C"])])


if __name__ == "__main__":
    unittest.main()
