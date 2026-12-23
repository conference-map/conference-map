"""Turn a place as written in the data into cities with coordinates, offline.

City names are matched against the GeoNames city database shipped in the `geonamescache` package,
within the country (and US state or Canadian province) named in the same place. What it cannot
resolve comes from geo_overrides.yml, or is reported by the build.
"""
from __future__ import annotations

import os
import re
import unicodedata

import geonamescache
import yaml

OVERRIDES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "geo_overrides.yml")


def load_overrides(path: str = OVERRIDES) -> dict:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def fold(s: str) -> str:
    """ASCII-fold and lowercase, keep letters/digits/spaces."""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.replace("ı", "i").replace("ł", "l").replace("ø", "o").replace("đ", "d")
    s = s.lower()
    s = re.sub(r"[‘’'`´]", "", s)
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    s = re.sub(r"\bsaint\b|\bste?\b", "st", s)
    return s


def key(s: str) -> str:
    """Matching key: folded with spaces removed ("Saint-Malo" == "St Malo")."""
    return fold(s).replace(" ", "")


US_STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California",
    "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware", "FL": "Florida", "GA": "Georgia",
    "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa",
    "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland",
    "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi",
    "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire",
    "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York", "NC": "North Carolina",
    "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania",
    "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee",
    "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
    "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming", "DC": "District of Columbia",
}
# GeoNames admin1 codes for Canadian provinces.
CA_PROVINCES = {
    "alberta": "01", "ab": "01", "britishcolumbia": "02", "bc": "02", "manitoba": "03",
    "mb": "03", "newbrunswick": "04", "nb": "04", "newfoundlandandlabrador": "05", "nl": "05",
    "novascotia": "07", "ns": "07", "ontario": "08", "on": "08", "princeedwardisland": "09",
    "pei": "09", "quebec": "10", "qc": "10", "saskatchewan": "11", "sk": "11",
}
REGION_TO_COUNTRY = {
    "england": "GB", "scotland": "GB", "wales": "GB", "northernireland": "GB",
    "nsw": "AU", "newsouthwales": "AU", "victoria": "AU", "queensland": "AU",
    "bavaria": "DE", "sicily": "IT", "crete": "GR", "algarve": "PT", "zhejiang": "CN",
    "henan": "CN",
}
COUNTRY_ALIASES = {
    "usa": "US", "us": "US", "unitedstates": "US", "unitedstate": "US",
    "unitedstatesofamerica": "US", "america": "US",
    "uk": "GB", "unitedkingdom": "GB", "greatbritain": "GB", "britain": "GB",
    "korea": "KR", "southkorea": "KR", "republicofkorea": "KR",
    "turkiye": "TR", "turkey": "TR", "netherlands": "NL", "thenetherlands": "NL",
    "holland": "NL", "czechia": "CZ", "czechrepublic": "CZ", "uae": "AE",
    "unitedarabemirates": "AE", "hongkong": "HK", "hongkongsar": "HK", "macau": "MO",
    "macao": "MO", "macausar": "MO", "macaosar": "MO", "taiwan": "TW", "vietnam": "VN",
    "russia": "RU", "stkitts": "KN",
}
# GeoNames English names that read badly mid-sentence ("Eindhoven, The Netherlands").
COUNTRY_NAME_FIX = {"NL": "Netherlands"}

ONLINE = re.compile(r"(?:online|virtual)(?: (?:event|conference|meeting|only))?(?:,.*)?", re.I)
TBD_WORDS = {"tbd", "tba", "tbc", ""}


# Places that GeoNames lists as countries of their own win over the country they belong to
# when both are named ("Hong Kong, China"; "San Juan, Puerto Rico, USA", which must not become
# San Juan, Texas), and their cities are also found when a string names only that country.
PARTS = {"CN": ("HK", "MO", "TW"), "US": ("PR", "GU", "VI", "AS", "MP")}
ALL_PARTS = {p for ps in PARTS.values() for p in ps}


class Geocoder:
    """Offline place-name matcher over the GeoNames cities in geonamescache.

    A place is read as "[venue, ]city[, state][, country]". When a string is
    unclear the place is left unresolved (and reported) rather than guessed:
    a wrong city on the map is worse than a missing one."""

    SMALL_KM2 = 3000          # city-states and small islands: the capital stands for the place
    PARTIAL_MIN_POP = 20000   # a city found inside a longer phrase must be this large...
    PARTIAL_MIN_LEN = 3       # ...its name this long, and if the phrase matches only one of the
    ALT_MIN_LEN = 4           # city's other names (Padua for Padova), that name this long and
    GENERIC = {"lake", "center", "centre", "porto", "port", "puerto", "santa", "santo", "saint",
               "bay", "beach", "city", "park", "island", "valley", "falls", "springs", "harbor",
               "harbour", "nova", "novo", "nueva", "nuevo", "grand", "great", "north", "south",
               "east", "west", "upper", "lower", "university", "college", "hotel", "resort",
               "convention", "expo", "plaza", "garden", "gardens"}  # not one of these words
    AMBIGUOUS_RATIO = 3       # with no country given, the largest match must be this many times
                              # larger than any same-name city in another country

    def __init__(self, overrides: dict):
        gc = geonamescache.GeonamesCache(min_city_population=1000)
        self.countries = gc.get_countries()
        self.country_by_key = {}
        for cc, c in self.countries.items():
            self.country_by_key[key(c["name"])] = cc
        self.country_by_key.update(COUNTRY_ALIASES)
        self.state_by_key = {key(v): a for a, v in US_STATES.items()}
        self.cities: dict[str, list[dict]] = {}
        for c in gc.get_cities().values():
            names = {c["name"]} | {n for n in c.get("alternatenames", []) if n.isascii() or re.search(r"[A-Za-zÀ-ž]", n)}
            for n in names:
                k = key(n)
                if not k:
                    continue
                self.cities.setdefault(k, []).append(c)
                if k.startswith("the") and len(k) > 5:
                    self.cities.setdefault(k[3:], []).append(c)
        self.overrides = {key(k): v for k, v in (overrides or {}).items()}

    # -- helpers --------------------------------------------------------
    def _lookup(self, name: str, cc: str | None, admin1: str | None, min_pop: int = 0):
        cands = self.cities.get(key(name), [])
        if cc:
            ok = {cc, *PARTS.get(cc, ())}   # "Taipei, China"
            cands = [c for c in cands if c["countrycode"] in ok]
        if admin1:  # strict: "Buena Vista, FL" must not match Buena Vista, CA
            cands = [c for c in cands if c.get("admin1code") == admin1]
        cands = [c for c in cands if c["population"] >= min_pop]
        if not cands:
            return None
        best = max(cands, key=lambda c: c["population"])
        if not cc:  # "Cambridge" alone: England or Massachusetts? (Amman, once "Philadelphia", does not count)
            other = max((c["population"] for c in cands
                         if c["countrycode"] != best["countrycode"] and key(c["name"]) == key(name)), default=0)
            if other and best["population"] < self.AMBIGUOUS_RATIO * other:
                return None
        return best

    def _read(self, text: str, i: int, segs: list[str], has_us: bool, tail: bool = False):
        """What `text` (segment i, or the end of it) names, as (kind, code), or None.
        kind is country, state (US), province (CA) or region."""
        k = key(text)
        if not k:
            return None
        raw = text.strip().replace(".", "")
        if k == "georgia":  # the country, unless the string is about the USA
            return ("state", "GA") if has_us and i > 0 else ("country", "GE")
        if i > 0:  # a state, province or region is never the first segment ("New York, USA")
            # "Washington" followed by "DC" is the city ("... Center, Washington, DC, USA")
            dc_next = k == "washington" and any(x.strip().upper().replace(".", "") == "DC" for x in segs[i + 1:])
            # abbreviations: any case for a whole segment ("Atlanta, Ga"), upper case at the end of one
            abbr = raw if tail else raw.upper()
            if not dc_next and (abbr in US_STATES or k in self.state_by_key):
                return ("state", abbr if abbr in US_STATES else self.state_by_key[k])
            if k in CA_PROVINCES and (not tail or len(k) > 2 or raw.isupper()):
                return ("province", "CA:" + CA_PROVINCES[k])
            if k in REGION_TO_COUNTRY:
                return ("region", REGION_TO_COUNTRY[k])
        if k in self.country_by_key:
            return ("country", self.country_by_key[k])
        return None

    def _context(self, segs: list[str]):
        """Country code, admin1 (state/province) and the texts left to search for a city."""
        def us_word(x):
            ws = x.split()
            return any(self.country_by_key.get(key(" ".join(ws[-j:]))) == "US" for j in (1, 2, 3) if len(ws) >= j)
        has_us = any(us_word(x) for x in segs)
        found, texts = [], []        # found: (kind, code, segment index); texts: (segment index, text)
        for i, s in enumerate(segs):
            r = self._read(s, i, segs, has_us)
            if r:
                found.append((*r, i)); texts.append((i, s, s)); continue
            # the end of a segment: "Florida USA", "Radisson Grenada Beach Resort Grenada"
            words, rest, shown = s.split(), s, s
            while len(words) > 1:
                for j in (3, 2, 1):
                    if len(words) > j:
                        r = self._read(" ".join(words[-j:]), max(i, 1), segs, has_us, tail=True)
                        if r:
                            found.append((*r, i)); words = words[:-j]; rest = " ".join(words)
                            if r != ("state", "DC"):
                                shown = rest
                            break
                else:
                    break
            texts.append((i, rest, shown))
        countries = [code for kind, code, _ in found if kind == "country"]
        cc = next((c for c in countries if c in ALL_PARTS), None) or (countries[-1] if countries else None)
        if not cc:
            kinds = {kind: code for kind, code, _ in reversed(found)}
            cc = "US" if "state" in kinds else "CA" if "province" in kinds else kinds.get("region")
        admin1, used = None, set()
        for kind, code, i in found:
            if (kind == "country" and code == cc) or (kind == "state" and cc == "US") \
                    or (kind == "province" and cc == "CA") or (kind == "region" and code == cc):
                if kind == "state":
                    admin1 = admin1 or code
                elif kind == "province":
                    admin1 = admin1 or code[3:]
                # a segment that was entirely a country/state/region is not searched for a city
                if self._read(segs[i], i, segs, has_us) is not None:
                    used.add(i)
        cands = [(t, shown) for i, t, shown in texts if i not in used and t]
        return cc, admin1, cands

    def names_country(self, text: str) -> bool:
        """Does the last segment of `text` name a country or a US state ("Atlanta, USA")?"""
        last = re.split(r",|，", text)[-1].strip()
        k, up = key(last), last.upper().replace(".", "")
        return bool(k) and (k in self.country_by_key or k in self.state_by_key or up in US_STATES)

    def _result(self, city: dict, label: str, name: str | None = None):
        """`name` is the data's own spelling of the city ("Ghent", not "Gent")."""
        cc = city["countrycode"]
        country = self.countries.get(cc, {})
        name = (name or city["name"]).strip()
        if name.isupper() and len(name) > 3:  # "MONTREAL"
            name = name.title()
        if cc == "US" and city.get("admin1code") == "DC":  # not to be read as the state of Washington
            name = "Washington DC"
        return {
            "label": label,
            "city": name,
            "cc": cc,
            "country": COUNTRY_NAME_FIX.get(cc, country.get("name", cc)),
            "cont": country.get("continentcode", ""),
            "num": country.get("isonumeric"),
            "lat": round(city["latitude"], 4),
            "lon": round(city["longitude"], 4),
        }

    # -- public ---------------------------------------------------------
    def locate(self, text: str):
        """Return a location dict, or None if unresolved."""
        r = self._locate(text)
        if r is None and re.search(r"\bgeorgia\b", text, re.I):  # "Atlanta, Georgia": the state after all
            r = self._locate(re.sub(r"\bgeorgia\b", "GA", text, flags=re.I))
            if r:
                r["label"] = text.strip()
        return r

    def _locate(self, text: str):
        label = text.strip()
        k = key(label)
        if k in self.overrides:
            o = self.overrides[k]
            country = self.countries.get(o["cc"], {})
            return {"label": label, "city": o["city"], "cc": o["cc"],
                    "country": COUNTRY_NAME_FIX.get(o["cc"], country.get("name", o["cc"])),
                    "cont": country.get("continentcode", ""), "num": country.get("isonumeric"),
                    "lat": o["lat"], "lon": o["lon"]}
        segs = [s.strip() for s in re.split(r",|，", label) if s.strip()]
        segs = [re.sub(r"\bSAR\b|\([^)]*\)", "", s).strip() for s in segs]  # "(hybrid)", "(Sept 1 talks)"
        segs = [s for s in segs if s]
        cc, admin1, cands = self._context(segs)
        # Pass 1: a whole segment is a city name.
        for s, shown in cands:
            c = self._lookup(s, cc, admin1)
            if c:
                return self._result(c, label, shown)
        # Pass 2: a run of words inside a segment ("University of Padua"); only a
        # reasonably large city counts, so "Lake Tahoe" does not become "Lake", Ohio.
        for s, _ in cands:
            words = [w for w in re.split(r"[\s\-–/()&]+", s) if w]
            for n in range(len(words) - 1, 0, -1):
                best, best_name = None, None
                for i in range(len(words) - n + 1):
                    name = " ".join(words[i:i + n])
                    k = key(name)
                    if len(k) < self.PARTIAL_MIN_LEN:
                        continue
                    c = self._lookup(name, cc, admin1, self.PARTIAL_MIN_POP)
                    if c and key(c["name"]) != k and (len(k) < self.ALT_MIN_LEN or fold(name) in self.GENERIC):
                        c = None  # "Porto" is also a name of Santana, Amapa; "Lake" of Uniontown, Ohio
                    if c and (best is None or c["population"] > best["population"]):
                        best, best_name = c, name
                if best:
                    return self._result(best, label, best_name)
        # Pass 3: a city-state or small island ("Barbados", "Cordis, Hong Kong SAR"): its capital.
        country = self.countries.get(cc or "", {})
        if cc and float(country.get("areakm2") or 1e9) < self.SMALL_KM2:
            cap = country.get("capital")
            c = cap and self._lookup(cap, cc, None)
            if c:
                return self._result(c, label)
        return None


def split_place(place: str, names_country=lambda text: False):
    """'Sydney, Australia; Atlanta, USA' → (['Sydney, Australia', 'Atlanta, USA'], hybrid, online).
    `names_country` tells whether a text ends in a country or state, so that "Atlanta, USA and
    Cambridge, UK" is split but "St. John's, Newfoundland and Labrador, Canada" is not."""
    p = (place or "").strip()
    hybrid = bool(re.search(r"hybrid|online|virtual", p, re.I))
    p = re.sub(r"\((?:hybrid|online|virtual)[^)]*\)", "", p, flags=re.I)
    p = re.sub(r"\s*(?:/|&|\band\b)\s*(?:online|virtual|hybrid)\b", "", p, flags=re.I)
    parts = []
    for x in re.split(r";", p):
        # "Atlanta, USA and Cambridge, UK" is two places; "Port of Spain, Trinidad and Tobago" is one
        pieces = re.split(r"\s+(?:and|&)\s+", x)
        two = len(pieces) == 2 and all("," in q for q in pieces) and names_country(pieces[0])
        parts += pieces if two else [x]
    parts = [x.strip(" ,") for x in parts]
    parts = [x for x in parts if x]
    if not parts or fold(parts[0]) in TBD_WORDS:
        return [], False, False
    on_site = [x for x in parts if not ONLINE.fullmatch(x)]   # "Shanghai, China; Phoenix, USA; Virtual"
    return (on_site, hybrid, False) if on_site else ([], False, True)
