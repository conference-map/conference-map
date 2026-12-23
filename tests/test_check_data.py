"""check_data.py finds each kind of mistake, on the right line."""
import datetime as dt
import os
import tempfile
import unittest

import _path  # noqa: F401
from check_data import Checker
from geocode import Geocoder

DISCIPLINE = """\
name: 物理与天文
name_en: Physics & Astronomy
order: 30
subs:
  HEP: {zh: "粒子与核物理", en: "Particle & Nuclear Physics"}
"""
SERIES = """\
# Biennial (odd years).
title: EPS-HEP
title_zh: 欧洲物理学会高能物理大会
description: European Physical Society Conference on High Energy Physics
sub: HEP
tier: 2
link: https://eps-hepp.web.cern.ch/
past:
  source: https://eps-hepp.web.cern.ch/conferences
  places:
    2023: Hamburg, Germany
    2021: Online
    2019: {place: "Ghent, Belgium", source: https://eps-hep2019.eu/}
confs:
  - year: 2025
    date: July 7-11, 2025
    place: Marseille, France
    link: https://www.eps-hep2025.eu/
    source: https://www.eps-hep2025.eu/
  - year: 2027
    date: July 26-30, 2027
    place: University of Bucharest, Bucharest, Romania
    link: https://www.eps-hep2027.eu/
    source: https://www.eps-hep2027.eu/
    checked: 2026-12-22
    timezone: unstated
    timeline:
      - abstract_deadline: '2027-04-29'
        comment: Conference abstracts
        source: https://www.eps-hep2027.eu/registration.html
"""
# (text in SERIES, what someone wrote instead, line of the problem, words in the message)
MISTAKES = [
    ("tier: 2", "tier: 3", 6, "1 (flagship) or 2 (major)"),
    ("sub: HEP", "sub: ASTRO", 5, "one of the fields"),
    ("title_zh: 欧洲物理学会高能物理大会\n", "", 2, 'no "title_zh"'),
    ("title: EPS-HEP\n", "title: EPS-HEP\ntitle: EPS\n", 3, "written twice"),
    ("description: European", "description: EPS: European", 4, "in quotes"),
    ("    place: Marseille, France\n", "    palce: Marseille, France\n", 17, 'did you mean "place"'),
    ("    date: July 7-11, 2025", "    date: 2025年7月7日", 16, "cannot read the date"),
    ("    date: July 7-11, 2025", "    date: July 7-11, 2026", 16, "is not in 2025"),
    ("    place: Marseille, France", "    place: Main Building, Narnia", 17, "cannot find the city"),
    ("    source: https://www.eps-hep2025.eu/\n", "", 15, 'no "source"'),
    ("    source: https://www.eps-hep2025.eu/\n", "    source: eps-hep2025.eu\n", 19, "full address"),
    ("    source: https://www.eps-hep2025.eu/\n", "    source: https://www.eps-hep2025.eu/?utm_source=x\n", 19, "tracking"),
    ("  - year: 2027", "  - year: 2025", 20, "from the oldest to the newest"),
    ("    checked: 2026-12-22", "    checked: 2027-12-22", 25, "in the future"),
    ("    timezone: unstated\n", "", 27, "which time zone"),
    ("    timezone: unstated", "    timezone: Bucharest", 26, "unknown time zone"),
    ("'2027-04-29'", "'April 29'", 28, "cannot read"),
    ("'2027-04-29'", "'2028-04-29'", 28, "after the meeting"),
    ("comment: Conference abstracts", "comment: 会议摘要", 29, "in English"),
    ("        comment: Conference abstracts\n", "", 28, 'no "comment"'),
    ("abstract_deadline: ", "submission_deadline: ", 28, "unknown field"),
    ("        comment: Conference abstracts\n", "        comment: Talks\n      - abstract_deadline: '2027-04-29'\n        comment: Posters\n",
     30, "closes at the same moment"),
    ("  source: https://eps-hepp.web.cern.ch/conferences\n", "", 10, "which page lists this place"),
    ("    2021: Online", "    2024: Online", 12, "from the newest to the oldest"),
    ("    2023: Hamburg, Germany", "    2025: Hamburg, Germany", 11, "end before the first one"),
    ("    2023: Hamburg, Germany", "    2023: Hambourgh, Germany", 11, "cannot find the city"),
    (", source: https://eps-hep2019.eu/}", "}", 13, 'no "source"'),
]


class CheckData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geo = Geocoder({})

    def check(self, files: dict[str, str]) -> list[tuple[str, int, str]]:
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in files.items():
                os.makedirs(os.path.dirname(os.path.join(tmp, name)), exist_ok=True)
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as fh:
                    fh.write(text)
            found = Checker(tmp, dt.date(2026, 12, 22), self.geo).run()
            return [(os.path.relpath(path, tmp), line, text) for path, line, text in found]

    def test_a_correct_series_passes(self):
        self.assertEqual(self.check({"physics/_discipline.yml": DISCIPLINE, "physics/eps-hep.yml": SERIES}), [])

    def test_mistakes(self):
        for right, wrong, line, words in MISTAKES:
            with self.subTest(wrong or f"without {right.strip()}"):
                self.assertEqual(SERIES.count(right), 1)
                found = self.check({"physics/_discipline.yml": DISCIPLINE, "physics/eps-hep.yml": SERIES.replace(right, wrong)})
                self.assertTrue(any(n == line and words in text for _, n, text in found), found)

    def test_file_names(self):
        for name, words in (("physics/EPS-HEP.yml", "lower-case"), ("physics/eps-hep-2027.yml", "year out"),
                            ("physics/eps-hep.yaml", "unexpected file"), ("eps-hep.yml", "unexpected file")):
            with self.subTest(name):
                found = self.check({"physics/_discipline.yml": DISCIPLINE, name: SERIES})
                self.assertTrue(any(path == name and words in text for path, _, text in found), found)

    def test_a_series_listed_twice(self):
        found = self.check({"physics/_discipline.yml": DISCIPLINE, "physics/eps-hep.yml": SERIES, "physics/eps.yml": SERIES})
        self.assertTrue(any("already lists" in text for _, _, text in found), found)


if __name__ == "__main__":
    unittest.main()
