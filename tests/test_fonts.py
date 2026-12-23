"""The Chinese font on the site holds only the characters it needs: does it have all of them?"""
import os
import re
import unittest

import _path
import fonts


class Fonts(unittest.TestCase):
    def test_every_character_has_a_font(self):
        with open(os.path.join(_path.ROOT, "site", "assets", "fonts.css"), encoding="utf-8") as fh:
            css = fh.read()
        have = set()
        for face in re.findall(r"@font-face\{(.*?)\}", css):
            file = re.search(r"url\((.*?)\)", face)[1]
            self.assertTrue(os.path.exists(os.path.join(_path.ROOT, "site", "assets", file)), file)
            if '"Atlas Song"' in face:
                for part in re.search("unicode-range:([^;]*)", face)[1].split(","):
                    a, _, b = part[2:].partition("-")
                    have |= set(range(int(a, 16), int(b or a, 16) + 1))
        interface, names = fonts.used()
        missing = lambda chars: "".join(sorted(c for c in chars if ord(c) not in have))
        self.assertEqual(missing(interface), "", "characters of the interface without a font: run scripts/fonts.py")
        if missing(names):      # shown in the font of the visitor's system; no reason to stop a deployment
            print("\nnot in the Chinese font of the site:", missing(names))


if __name__ == "__main__":
    unittest.main()
