"""Dates, time zones and deadlines."""
import datetime as dt
import unittest

import _path  # noqa: F401
import times

OFFSETS_MIN = {  # UTC offset in minutes on 2026-01-15 (winter)
    "AoE": -720, "AoE (UTC-12)": -720, "UTC": 0, "UTC+8": 480, "UTC+5:30": 330, "UTC-0:30": -30,
    "UTC−7": -420, "GMT+8": 480, "PST": -480, "ET": -300, "CET": 60, "Asia/Beijing": 480, "UTC+8 (Beijing)": 480,
}

LOCAL = {
    "2026-10-20": (23, 59, 59),
    "2026-10-20 23:59:59": (23, 59, 59),
    "2026-10-20 23:59:59 AoE": (23, 59, 59),
    "2026-10-20 12:00": (12, 0, 0),
    "2026-10-20T12:00:00": (12, 0, 0),
    "2026-10-20 11:59 PM": (23, 59, 0),
    "2026-10-20 12:00 AM": (0, 0, 0),
}

DATES = {
    ("June 29-July 1, 2026", 2026): ("2026-06-29", "2026-07-01"),
    ("March 15-20, 2026", 2026): ("2026-03-15", "2026-03-20"),
    ("December 28 - January 3, 2027", 2027): ("2026-12-28", "2027-01-03"),
    ("December 28, 2026 - January 3, 2027", 2027): ("2026-12-28", "2027-01-03"),
    ("TBD", 2027): (None, None),
}

# (edition's timezone, timeline) -> (at, until, tz) of each deadline
TIMELINES = [
    ("Asia/Tokyo", [{"deadline": "2027-01-25 23:59:59"}], [("2027-01-25T14:59:59Z", None, None)]),
    # no zone given: counted from the end of the date at UTC+14, over at its end at UTC-12
    ("unstated", [{"deadline": "2027-01-13"}], [("2027-01-13T09:59:59Z", "2027-01-14T11:59:59Z", None)]),
    ("unstated", [{"abstract_deadline": "2027-02-01 17:00"}], [("2027-02-01T03:00:00Z", "2027-02-02T05:00:00Z", None)]),
    ("submitter", [{"deadline": "2027-01-12 23:59:00"}], [("2027-01-12T09:59:00Z", None, None)]),
    # an entry's own zone wins over the edition's
    ("America/Los_Angeles", [{"deadline": "2027-03-17 23:59:00"}, {"deadline": "2027-03-31", "timezone": "unstated"}],
     [("2027-03-18T06:59:00Z", None, None), ("2027-03-31T09:59:59Z", "2027-04-01T11:59:59Z", "unstated")]),
]


class Times(unittest.TestCase):
    def setUp(self):
        times.WARNINGS.clear()

    def test_time_zones(self):
        for name, want in OFFSETS_MIN.items():
            with self.subTest(name):
                self.assertEqual(dt.datetime(2026, 1, 15, 12, tzinfo=times.tz_of(name)).utcoffset(), dt.timedelta(minutes=want))
        self.assertEqual(times.WARNINGS, [])

    def test_an_unknown_time_zone_warns(self):
        times.tz_of("Mars/Olympus")
        self.assertEqual(len(times.WARNINGS), 1)

    def test_deadlines_as_written(self):
        for raw, want in LOCAL.items():
            with self.subTest(raw):
                got = times.parse_local(raw)
                self.assertEqual((got.hour, got.minute, got.second), want)

    def test_event_dates(self):
        for (text, year), want in DATES.items():
            with self.subTest(text):
                self.assertEqual(times.parse_event_dates(text, year), want)

    def test_timelines(self):
        for zone, timeline, want in TIMELINES:
            with self.subTest(zone):
                got = [(d["at"], d.get("until"), d.get("tz")) for d in times.parse_timeline(timeline, zone)]
                self.assertEqual(got, want)
        self.assertEqual(times.WARNINGS, [])


if __name__ == "__main__":
    unittest.main()
