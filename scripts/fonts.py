#!/usr/bin/env python3
"""Make the web fonts in site/assets/fonts/ and the style sheet that names them, site/assets/fonts.css.

    npm pack @fontsource-variable/noto-serif-sc @fontsource-variable/eb-garamond @fontsource-variable/hanken-grotesk
    (unpack the three packages into one directory, each in a directory of its own)
    pip install "fonttools[woff]"
    python scripts/fonts.py <directory>

The Chinese headings are set in Noto Serif SC, cut down to the characters the site uses. They are
split into files that a browser fetches only when a page needs one of their characters:

    song-ui.woff2       the interface, the disciplines and their fields
    song-names.woff2    the Chinese names of the conferences and of countries
    song-more-*.woff2   other common characters, for conferences that are added later

A character that is in none of them is shown in the serif font of the visitor's system, so nothing
breaks when a new conference uses one. Run this again when that has happened a few times;
tests/test_fonts.py prints the characters that are missing.
"""
from __future__ import annotations

import glob
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import conferences  # noqa: E402
import curated  # noqa: E402

SITE = os.path.join(curated.ROOT, "site", "assets")
MORE, FILES = 1200, 4       # how many other common characters, in how many files
WEIGHT = 500                # of the Chinese font
LATIN = [*range(0x20, 0x7F), *range(0xA0, 0x180), 0x18F, 0x1A0, 0x1A1, 0x1AF, 0x1B0, 0x218, 0x219, 0x21A, 0x21B, 0x259, 0x2C6, 0x2DA, 0x2DC,
         *range(0x1EA0, 0x1EFA), *range(0x2010, 0x2015), *range(0x2018, 0x201F), 0x2020, 0x2022, 0x2026, 0x2032, 0x2033, 0x2039, 0x203A,
         0x2044, 0x20AC, 0x2116, 0x2122, 0x2190, 0x2191, 0x2192, 0x2193, 0x2197, 0x2212, 0x2248, 0x00D7]
CJK = re.compile(r"[\u3000-\u303f\u3400-\u9fff\uff00-\uffef]")


def used() -> tuple[set, set]:
    """The Chinese characters of the interface, and those only in the names of conferences and countries."""
    with open(os.path.join(SITE, "i18n.js"), encoding="utf-8") as fh:
        text = fh.read()
    for f in glob.glob(os.path.join(curated.ROOT, "templates", "*.html")):
        with open(f, encoding="utf-8") as fh:
            text += re.sub(r"\{#.*?#\}", "", fh.read(), flags=re.S)
    text += str(conferences.CS_META) + str(conferences.CS_SHORT) + str(conferences.CS_SUBS) + str(conferences.RANKS_CS) + str(conferences.RANKS_TIER)
    with open(os.path.join(SITE, "common.js"), encoding="utf-8") as fh:
        names = fh.read()      # the names of countries
    for d in curated.load(curated.CURATED):
        text += yaml.safe_dump(d.meta, allow_unicode=True)
        names += "".join(s.data.get("title_zh") or "" for s in d.series)
    ui = set(CJK.findall(text))
    return ui, set(CJK.findall(names)) - ui


def ranges(chars) -> str:
    """{0x4e00, 0x4e01, 0x4e03} -> "U+4E00-4E01,U+4E03" """
    out, codes = [], sorted(chars)
    for c in codes:
        if out and c == out[-1][1] + 1:
            out[-1][1] = c
        else:
            out.append([c, c])
    return ",".join(f"U+{a:X}" + (f"-{b:X}" if b > a else "") for a, b in out)


def main(src: str):
    from fontTools import subset
    from fontTools.merge import Merger
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer

    os.makedirs(os.path.join(SITE, "fonts"), exist_ok=True)
    tmp = os.path.join(src, "parts")
    os.makedirs(tmp, exist_ok=True)

    def files(package: str, pattern: str) -> list[str]:
        found = glob.glob(os.path.join(src, f"*{package}*", "**", "files", pattern), recursive=True)
        return found or sys.exit(f"error: {package} not found in {src}")

    def cut(font: TTFont, codes, features) -> TTFont:
        # all names stay: without that of the weight axis, Safari shows every weight as the thinnest one
        opt = subset.Options(layout_features=features, hinting=False, notdef_outline=True, name_IDs=["*"], drop_tables=["DSIG"])
        s = subset.Subsetter(opt)
        s.populate(unicodes=codes)
        s.subset(font)
        return font

    def save(font: TTFont, name: str) -> str:
        path = os.path.join(SITE, "fonts", f"{name}.woff2")
        font.flavor = "woff2"
        font.save(path)
        print(f"  {name:20} {os.path.getsize(path) / 1024:6.1f} KB  {len(font.getBestCmap())} characters")
        return path

    # Chinese: the package has it in about 100 files, the most common characters in the last ones
    slices = sorted(files("noto-serif-sc", "*-wght-normal.woff2"), key=lambda f: -int(re.search(r"-(\d+|[a-z-]+)-wght", f)[1]) if re.search(r"-(\d+)-wght", f) else 1)
    where, order = {}, []
    for f in slices:
        for c in TTFont(f, lazy=True).getBestCmap():
            if c not in where and CJK.match(chr(c)):
                where[c] = f
                order.append(c)
    ui, names = ({ord(c) for c in chars} for chars in used())
    if lost := {chr(c) for c in ui | names if c not in where}:
        print("  not in Noto Serif SC:", "".join(sorted(lost)))
    more = [c for c in order if c not in ui | names and chr(c) >= "\u4e00"][:MORE]
    sets = {"song-ui": ui, "song-names": names} | {f"song-more-{i + 1}": set(more[i::FILES]) for i in range(FILES)}
    css = []
    face = lambda family, file, weight, codes=None, style="normal": css.append(
        f'@font-face{{font-family:"{family}";src:url(fonts/{file}.woff2) format("woff2");font-weight:{weight};font-style:{style};font-display:swap'
        + (f";unicode-range:{ranges(codes)}" if codes else "") + "}")
    for name, codes in sets.items():
        parts = []
        for i, f in enumerate(sorted({where[c] for c in codes if c in where})):
            font = instancer.instantiateVariableFont(TTFont(f), {"wght": WEIGHT})
            part = os.path.join(tmp, f"{name}-{i}.ttf")
            cut(font, [c for c in codes if where.get(c) == f], []).save(part)
            parts.append(part)
        font = Merger().merge(parts) if len(parts) > 1 else TTFont(parts[0])
        save(font, name)
        face("Atlas Song", name, WEIGHT, [c for c in codes if c in where])

    # Latin: the plain letters and the accented ones of place names, one file per style
    for family, package, out in (("Atlas Serif", "eb-garamond", "serif"), ("Atlas Sans", "hanken-grotesk", "sans")):
        for style in ("normal", "italic") if out == "serif" else ("normal",):
            pieces = {}
            for part in ("latin", "latin-ext"):
                font = TTFont(files(package, f"*-{part}-wght-{style}.woff2")[0])
                pieces[part] = [c for c in LATIN if c in font.getBestCmap() and c not in pieces.get("latin", [])]
                name = f"{out}{'-italic' if style == 'italic' else ''}{'-ext' if part == 'latin-ext' else ''}"
                if style == "italic" and part == "latin-ext":
                    continue
                save(cut(font, pieces[part], ["kern", "liga", "mark", "mkmk", "ccmp", "locl", "lnum", "tnum", "pnum", "case"]), name)
                axis = next(a for a in font["fvar"].axes if a.axisTag == "wght")
                face(family, name, f"{axis.minValue:g} {axis.maxValue:g}", pieces[part], style)
                if out == "serif" and style == "normal":   # the labels on the map ask for a font by name, weight included
                    face("Atlas Serif Medium", name, 500, pieces[part])
    with open(os.path.join(SITE, "fonts.css"), "w") as fh:
        fh.write("/* Written by scripts/fonts.py. EB Garamond, Noto Serif SC and Hanken Grotesk, all SIL OFL 1.1: see fonts/OFL.txt. */\n" + "\n".join(css) + "\n")
    print(f"  fonts.css            {os.path.getsize(os.path.join(SITE, 'fonts.css')) / 1024:6.1f} KB")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
