"""The documents: do the pictures and files they link to exist, and do both languages show the same?"""
import os
import re
import unittest

import _path

PAIRS = ("README", "CONTRIBUTING", os.path.join("disciplines", "README"))


def read(name):
    with open(os.path.join(_path.ROOT, name), encoding="utf-8") as fh:
        return re.sub(r"```.*?```", "", fh.read(), flags=re.S)


def links(text):
    """The links and pictures that lead to a file of the repository."""
    found = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'(?:href|src)="([^"]+)"', text)
    return [x.split("#")[0] for x in found if not re.match(r"[a-z]+:|#", x)]


class Documents(unittest.TestCase):
    def test_every_file_exists(self):
        for name in [f"{p}{lang}.md" for p in PAIRS for lang in ("", ".en")] + ["CLAUDE.md"]:
            for link in links(read(name)):
                self.assertTrue(os.path.exists(os.path.join(_path.ROOT, os.path.dirname(name), link)), f"{name}: {link}")

    def test_both_languages_have_the_same_pictures(self):
        pictures = lambda text: [re.sub(r"\.(zh|en)\.", ".", x) for x in links(text) if x.startswith("docs/")]
        self.assertEqual(pictures(read("README.md")), pictures(read("README.en.md")))
        for name, lang in (("README.md", "zh"), ("README.en.md", "en")):
            self.assertEqual({x.split(".")[-2] for x in links(read(name)) if x.startswith("docs/")}, {lang}, name)

    def test_headings_that_others_link_to(self):
        for name in [f"{p}{lang}.md" for p in PAIRS for lang in ("", ".en")]:
            for target, heading in re.findall(r"\]\(([^)#\s:]*)#([^)\s]+)\)", read(name)):
                file = os.path.normpath(os.path.join(os.path.dirname(name), target)) if target else name
                have = {re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-") for h in re.findall(r"^#+ (.*)$", read(file), re.M)}
                self.assertIn(heading, have, f"{name} -> {file}")


if __name__ == "__main__":
    unittest.main()
