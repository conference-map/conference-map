"""Place names -> cities. Every place has appeared in ccf-deadlines or in our own data. None means the
place must be left unresolved (and reported) rather than put on the map in the wrong city."""
import unittest

import _path  # noqa: F401
from geocode import Geocoder, split_place

PLACES = {
    # country beats region, the last country wins, Georgia, China, Puerto Rico
    "Victoria, Canada": ("Victoria", "CA"),
    "Victoria, BC, Canada": ("Victoria", "CA"),
    "Tbilisi, Georgia": ("Tbilisi", "GE"),
    "Atlanta, Georgia, USA": ("Atlanta", "US"),
    "Atlanta, Georgia": ("Atlanta", "US"),
    "Lebanon, NH, USA": ("Lebanon", "US"),
    "Taipei, China": ("Taipei", "TW"),
    "Hong Kong, China": ("Hong Kong", "HK"),
    "Macau SAR, China": ("Macau", "MO"),
    "Puerto Rico Convention Center, San Juan, Puerto Rico, USA": ("San Juan", "PR"),
    "San Juan, Puerto Rico": ("San Juan", "PR"),
    "Singapore": ("Singapore", "SG"),
    "Seattle, Washington, USA": ("Seattle", "US"),
    "Walter E. Washington Convention Center, Washington, DC, USA": ("Washington DC", "US"),
    "Washington, D.C., USA": ("Washington DC", "US"),
    "Washington DC, USA": ("Washington DC", "US"),
    # country or state written without a comma
    "St. Petersburg, Florida USA": ("St. Petersburg", "US"),
    "Bedford, PA USA": ("Bedford", "US"),
    "Greenville, South Carolina USA": ("Greenville", "US"),
    "Cambridge, MA USA": ("Cambridge", "US"),
    "Portland, Maine USA": ("Portland", "US"),
    "Radisson Grenada Beach Resort Grenada": ("Saint George's", "GD"),
    # a city inside a longer phrase
    "Omni La Costa Resort & Spa in Carlsbad, CA, USA": ("Carlsbad", "US"),
    "Conference center of the School of Psychology, University of Padua, Italy": ("Padua", "IT"),
    "Jeju Island, South Korea": ("Jeju", "KR"),
    "Westin Philadelphia": ("Philadelphia", "US"),
    "Vancouver": ("Vancouver", "CA"),
    # unclear: leave unresolved
    "Australia": None,
    "Greece": None,
    "EPFL, Switzerland": None,
    "Lake Tahoe, USA": None,
    "Porto de Galinhas, Brazil": None,
    "Oakland Center, Michigan, USA": None,
    "Cambridge": None,
}

SPLITS = {
    "Atlanta, USA and Cambridge, UK": ["Atlanta, USA", "Cambridge, UK"],
    "Sydney, Australia; Atlanta, USA": ["Sydney, Australia", "Atlanta, USA"],
    "St. John's, Newfoundland and Labrador, Canada": ["St. John's, Newfoundland and Labrador, Canada"],
    "Port of Spain, Trinidad and Tobago": ["Port of Spain, Trinidad and Tobago"],
}


class Geocoding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geo = Geocoder({})

    def test_places(self):
        for place, want in PLACES.items():
            with self.subTest(place):
                r = self.geo.locate(place)
                self.assertEqual(r and (r["city"], r["cc"]), want)

    def test_several_cities_in_one_place(self):
        for place, want in SPLITS.items():
            with self.subTest(place):
                self.assertEqual(split_place(place, self.geo.names_country)[0], want)

    def test_online(self):
        """(cities, hybrid, online)"""
        for place in ("Online", "Virtual conference", "Virtual Event, Ireland"):
            with self.subTest(place):
                self.assertEqual(split_place(place), ([], False, True))
        self.assertEqual(split_place("Shanghai, China; Phoenix, USA; Virtual"), (["Shanghai, China", "Phoenix, USA"], True, False))


if __name__ == "__main__":
    unittest.main()
