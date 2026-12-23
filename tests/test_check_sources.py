"""check_sources.py finds a date however the page writes it, and does not take one year for another."""
import datetime as dt
import unittest
from unittest import mock

import _path  # noqa: F401
import check_sources
from check_sources import day_on, plain, searchable

JULY = dt.date(2027, 7, 20)
YES = ["July 20-29, 2027", "20–29 July 2027", "Jul. 20, 2027", "20th July 2027", "2027-07-20", "20.07.2027", "20/7/2027", "7/20/2027",
       "20. - 29. July 2027", "Tuesday, July 20th &ndash; Thursday, July 29th, 2027", "The 40th edition (2027) opens on 20 July",
       "20<sup>th</sup> July 2027", "Tuesday 20 - Thursday 29 July 2027"]
NO_YEAR = ["July 20-29, 2025", "Opening: 20 July"]
NO = ["July 21-29, 2027", "June 20, 2027", "20 people, July 2027", "120 July 2027"]
PAGE = """<title>ICRC</title><p>40th ICRC, July 20 to 29, 2027, S&atilde;o Paulo, Brazil</p>
<p>Abstract submission closes on February 8, 2027.</p>"""
ICRC = {"year": 2027, "date": "July 20-29, 2027", "place": "Convention Center, São Paulo, Brazil", "source": "https://example.org/",
        "timeline": [{"abstract_deadline": "2027-02-08", "comment": "Abstracts"}]}


class Sources(unittest.TestCase):
    def test_days(self):
        for want, texts in (("yes", YES), ("no year", NO_YEAR), ("no", NO)):
            for text in texts:
                with self.subTest(text):
                    self.assertEqual(day_on(searchable(plain(text)), JULY), want)

    def look(self, page, **kw):
        check_sources.page.cache_clear()
        with mock.patch.object(check_sources, "live_text", lambda url: page):
            return check_sources.look({**ICRC, **kw})

    def test_an_edition(self):
        page = (plain(PAGE), "")
        self.assertEqual(self.look(page), [])
        self.assertEqual(self.look(page, date="July 21-29, 2027"), ["2027-07-21 is not on https://example.org/"])
        self.assertEqual(self.look(page, place="Santiago, Chile"), ['"Santiago, Chile" is not on https://example.org/'])
        self.assertEqual(self.look(page, timeline=[{"deadline": "2027-02-18 23:59", "comment": "Papers"}]),
                         ["the deadline 2027-02-18 is not on https://example.org/"])
        self.assertEqual(self.look((None, "HTTP 403")), ["cannot read https://example.org/ (HTTP 403)"])

    def test_nothing_announced(self):
        self.assertEqual(self.look((plain(PAGE), ""), date="TBD", place="TBD", timeline=[]), [])


if __name__ == "__main__":
    unittest.main()
