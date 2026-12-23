"""The weekly update keeps GPT to its list. GPT and the web are played by the tests."""
import argparse
import datetime as dt
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from _path import ROOT

TODAY = dt.date(2026, 12, 22)
SERIES = """\
# Every two years.
title: ICRC
title_zh: 国际宇宙线大会
description: International Cosmic Ray Conference
sub: ASTRO
tier: 2
link: https://www.icrc2027.ar/
confs:
  - year: 2025
    date: July 14-24, 2025
    place: Geneva, Switzerland
    link: https://indico.cern.ch/event/1258933/
    source: https://indico.cern.ch/event/1258933/
  # No abstract deadline yet.
  - year: 2027
    date: July 20-29, 2027
    place: Buenos Aires, Argentina
    link: https://www.icrc2027.ar/
    source: https://www.icrc2027.ar/
    checked: 2026-11-01
"""
CHECKED = ("checked: 2026-11-01", "checked: 2026-12-22")
DEADLINE = ("    checked: 2026-11-01\n", "    checked: 2026-12-22\n    timezone: unstated\n    timeline:\n"
            "      - abstract_deadline: '2027-02-08'\n        comment: Abstract submission\n")
NEXT = ("    checked: 2026-11-01\n", "    checked: 2026-11-01\n  - year: 2029\n    date: TBD\n    place: Nagoya, Japan\n"
        "    link: https://icrc2029.jp/\n    source: https://icrc2029.jp/\n")
PAGE = "Important dates. February 8, 2027: abstract submission deadline. ICRC 2029 will be held in Nagoya, Japan."
ICRC = "disciplines/physics/icrc.yml"
FLAG = {"kind": "call", "file": ICRC, "series": "ICRC", "year": 2027, "text": "ICRC 2027"}


class Weekly(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        shutil.copytree(os.path.join(ROOT, "scripts"), os.path.join(self.root, "scripts"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        os.makedirs(os.path.join(self.root, "disciplines", "physics"))
        shutil.copy(os.path.join(ROOT, "disciplines", "physics", "_discipline.yml"), os.path.join(self.root, "disciplines", "physics"))
        self.write(ICRC, SERIES)
        self.write("disciplines/physics/ichep.yml", SERIES.replace("title: ICRC", "title: ICHEP"))
        self.write(".gitignore", "__pycache__/\n")
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "test")
        self.git("config", "user.email", "test@example.com")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "start")
        spec = importlib.util.spec_from_file_location("maintain_under_test", os.path.join(self.root, "scripts", "maintain.py"))
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)
        self.m.log = lambda msg: None
        self.sessions = []

    def write(self, path: str, text: str):
        with open(os.path.join(self.root, path), "w", encoding="utf-8") as fh:
            fh.write(text)

    def read(self, path: str = ICRC) -> str:
        with open(os.path.join(self.root, path), encoding="utf-8") as fh:
            return fh.read()

    def git(self, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=self.root, check=True, text=True, capture_output=True).stdout

    def run_batch(self, *edits, confirmed: bool = True, quote: str = "February 8, 2027: abstract submission deadline",
                  flag: dict = FLAG, format_ok: bool = True):
        """`edits`: (path, old text, new text) or a function; what the first GPT does to the files."""
        def gpt(prompt, args, sandbox, schema=None):
            self.sessions.append(sandbox)
            if sandbox == "read-only":
                ref = next(c["ref"] for c in self.m.content_changes())
                return json.dumps({"results": [{"id": ref, "confirmed": confirmed, "evidence": "The page says so.",
                                                "quotes": [{"url": "https://www.icrc2027.ar/", "text": quote}]}]}), None
            for e in edits:
                if callable(e):
                    e()
                else:
                    path, old, new = e
                    self.assertEqual(self.read(path).count(old), 1)
                    self.write(path, self.read(path).replace(old, new))
            return "ICRC 2027：……", None
        with mock.patch.object(self.m, "codex_run", gpt), \
                mock.patch.object(self.m, "live_text", lambda url: (self.m.plain(PAGE), "")), \
                (mock.patch.object(self.m, "failed_check", lambda: None) if format_ok else mock.MagicMock()):
            self.m.check_batch([flag], TODAY, argparse.Namespace())

    def refused(self, *edits, **kw):
        with self.assertRaises(self.m.BatchFailed) as caught:
            self.run_batch(*edits, **kw)
        self.assertEqual(self.git("status", "--porcelain"), "")       # nothing left behind
        self.assertEqual(self.git("log", "--format=%s").split(), ["start"])
        return str(caught.exception)

    # -- what goes through ------------------------------------------------
    def test_nothing_new(self):
        self.run_batch((ICRC, *CHECKED))
        self.assertEqual(self.sessions, ["workspace-write"])           # no second GPT needed
        self.assertIn("data: GPT checked 1 curated meetings", self.git("log", "-1", "--format=%s"))

    def test_a_confirmed_deadline_passes_every_check(self):
        self.run_batch((ICRC, *DEADLINE), format_ok=False)             # with check_data.py and the strict build
        self.assertEqual(self.sessions, ["workspace-write", "read-only"])
        self.assertIn("abstract_deadline: '2027-02-08'", self.read())
        self.assertIn("physics/icrc-2027", self.git("log", "-1", "--format=%b"))

    def test_a_confirmed_next_edition(self):
        self.run_batch((ICRC, *NEXT), quote="ICRC 2029 will be held in Nagoya, Japan", flag=dict(FLAG, kind="next", year=None))
        self.assertIn("- year: 2029", self.read())

    # -- what the second GPT or the live page turns down --------------------
    def test_an_unconfirmed_deadline_is_put_back(self):
        for kw in ({"confirmed": False}, {"quote": "February 9, 2027: abstract submission deadline"}):
            with self.subTest(kw):
                self.git("reset", "-q", "--hard", self.git("rev-list", "--max-parents=0", "HEAD").strip())
                self.run_batch((ICRC, *DEADLINE), **kw)
                text = self.read()
                self.assertNotIn("abstract_deadline", text)
                self.assertIn("  # 2026-12-22: a change proposed by GPT was not confirmed", text)
                self.assertIn("  # No abstract deadline yet.\n  - year: 2027\n", text)
                self.assertIn("    source: https://www.icrc2027.ar/\n    checked: 2026-12-22\n", text)
                self.assertNotIn("2026-11-01", text)

    def test_an_unconfirmed_next_edition_goes_away(self):
        self.run_batch((ICRC, *NEXT), confirmed=False, flag=dict(FLAG, kind="next", year=None))
        self.assertNotIn("- year: 2029", self.read())
        self.assertIn("- year: 2027", self.read())

    # -- what is refused ----------------------------------------------------
    def test_a_file_off_the_list(self):
        self.assertIn("清单外", self.refused(("disciplines/physics/ichep.yml", *CHECKED)))

    def test_an_edition_off_the_list(self):
        self.assertIn("2025", self.refused((ICRC, "place: Geneva, Switzerland", "place: Lyon, France")))

    def test_the_series_itself(self):
        self.assertIn("系列", self.refused((ICRC, "tier: 2", "tier: 1")))

    def test_a_deleted_edition(self):
        text = SERIES[SERIES.index("  - year: 2025"):SERIES.index("  # No abstract")]
        self.assertIn("删掉了", self.refused((ICRC, text, "")))

    def test_other_files(self):
        self.assertIn("新增或删除", self.refused(lambda: self.write("disciplines/physics/new.yml", SERIES)))
        self.assertIn("不该改", self.refused(("scripts/maintain.py", "BATCH = 8", "BATCH = 9")))
        self.assertIn("不该改", self.refused(("disciplines/physics/_discipline.yml", "order: 30", "order: 1")))

    def test_broken_format(self):
        self.assertIn("check_data.py", self.refused((ICRC, "checked: 2026-11-01", "checkd: 2026-12-22"), format_ok=False))


if __name__ == "__main__":
    unittest.main()
