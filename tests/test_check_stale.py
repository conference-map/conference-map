"""check_stale.scan() lists what is due for a check, and leaves alone what was checked recently."""
import datetime as dt
import os
import tempfile
import unittest

import _path  # noqa: F401
import check_stale

TODAY = dt.date(2026, 12, 22)


def series(*editions: str, checked: str = "") -> str:
    return f"title: X\ntier: 1\n{checked}confs:\n" + "".join(editions)


def edition(year: int, date: str, place: str = "Paris, France", more: str = "") -> str:
    return f"  - year: {year}\n    date: {date}\n    place: {place}\n{more}"


DEADLINE = "    timezone: UTC\n    timeline:\n      - deadline: '{}'\n"
CASES = {  # name -> (file, kinds expected)
    "deadline-next-week": (series(edition(2027, "June 1-4, 2027", more=DEADLINE.format("2026-12-28"))), ["near"]),
    "deadline-last-week": (series(edition(2027, "June 1-4, 2027", more=DEADLINE.format("2026-12-16"))), ["near"]),
    "deadline-far-off": (series(edition(2027, "June 1-4, 2027", more=DEADLINE.format("2027-02-01"))), []),
    "no-deadline": (series(edition(2027, "June 1-4, 2027")), ["call"]),
    "no-deadline-checked": (series(edition(2027, "June 1-4, 2027", more="    checked: 2026-12-10\n")), []),
    "no-deadline-checked-long-ago": (series(edition(2027, "June 1-4, 2027", more="    checked: 2026-11-01\n")), ["call"]),
    "place-unknown": (series(edition(2027, "June 1-4, 2027", "TBD")), ["tbd"]),
    "over": (series(edition(2026, "June 1-4, 2026")), ["next"]),
    "over-checked": (series(edition(2026, "June 1-4, 2026"), checked="checked: 2026-12-10\n"), []),
    "far-ahead": (series(edition(2030, "TBD", "Glasgow, UK")), []),
}


class Scan(unittest.TestCase):
    def test_what_is_due(self):
        for name, (text, want) in CASES.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                os.makedirs(os.path.join(tmp, "x"))
                for file, body in (("_discipline.yml", "name: X\nname_en: X\norder: 1\nsubs: {}\n"), (f"{name}.yml", text)):
                    with open(os.path.join(tmp, "x", file), "w", encoding="utf-8") as fh:
                        fh.write(body)
                items, thin = check_stale.scan(tmp, TODAY)
                self.assertEqual([x["kind"] for x in items], want)
                self.assertTrue(all(x["file"] == f"disciplines/x/{name}.yml" for x in items))
                self.assertEqual(len(thin), 1)  # one series is fewer than five


if __name__ == "__main__":
    unittest.main()
