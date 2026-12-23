"""The copy of ccf-deadlines' license that ships with its data, and the ids of our own editions."""
import os
import tempfile
import unittest

import _path  # noqa: F401
import build_data
import curated


class License(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src, self.out = os.path.join(tmp.name, "src"), os.path.join(tmp.name, "out")
        os.makedirs(self.src)

    def write(self, text: str):
        with open(os.path.join(self.src, "LICENSE"), "w", encoding="utf-8") as fh:
            fh.write(text)

    def test_the_notice_ships_with_the_data(self):
        self.write("MIT License\n\nCopyright (c) 2021 CCFDDL\n\nPermission is hereby granted, free\n"  # wrapped on purpose
                   "of charge, to any person obtaining a copy of this software\n")
        build_data.copy_cs_license(self.src, self.out)
        with open(os.path.join(self.out, build_data.CS_LICENSE), encoding="utf-8") as fh:
            self.assertIn("Copyright (c) 2021 CCFDDL", fh.read())

    def test_another_license_stops_the_build(self):
        self.write("Copyright (c) 2030 CCFDDL. All rights reserved.\n")
        with self.assertRaises(SystemExit):
            build_data.copy_cs_license(self.src, self.out)


class Curated(unittest.TestCase):
    def test_ids_come_from_the_file_name(self):
        series = curated.read_series(os.path.join(curated.CURATED, "physics", "icrc.yml"))
        self.assertEqual((series.slug, series.key, series.file), ("physics", "icrc", "disciplines/physics/icrc.yml"))
        self.assertEqual(series.data["confs"][0]["id"], f"icrc-{series.data['confs'][0]['year']}")

    def test_disciplines_follow_their_order(self):
        order = [d.meta["order"] for d in curated.load()]
        self.assertEqual(order, sorted(order))


if __name__ == "__main__":
    unittest.main()
