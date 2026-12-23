"""Read the curated meetings.

    disciplines/<slug>/_discipline.yml   names, fields and position of one discipline
    disciplines/<slug>/<series>.yml      one meeting series and its editions

The file name is the short name of the series, so an edition's id is "<series>-<year>" and is not
written in the file. The format is described in disciplines/README.md.
"""
from __future__ import annotations

import glob
import os
from typing import NamedTuple

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CURATED = os.path.join(ROOT, "disciplines")
CANCELLED = "Cancelled"   # in `past`: an edition that did not take place


class Series(NamedTuple):
    slug: str    # discipline, "physics"
    key: str     # short name, "icrc"
    path: str
    data: dict   # the file, with an `id` added to every edition

    @property
    def file(self) -> str:
        """The path as people write it: disciplines/physics/icrc.yml"""
        return f"disciplines/{self.slug}/{self.key}.yml"


class Discipline(NamedTuple):
    slug: str
    path: str
    meta: dict
    series: list[Series]


def text(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def read_series(path: str) -> Series:
    slug, key = os.path.basename(os.path.dirname(path)), os.path.basename(path)[:-len(".yml")]
    data = yaml.safe_load(text(path)) or {}
    data["confs"] = [dict(c, id=f"{key}-{c.get('year')}") for c in data.get("confs") or []]
    return Series(slug, key, path, data)


def load(root: str = CURATED) -> list[Discipline]:
    """Every discipline, in the order of the discipline bar."""
    out = []
    for path in glob.glob(os.path.join(root, "*", "_discipline.yml")):
        here = os.path.dirname(path)
        files = sorted(f for f in glob.glob(os.path.join(here, "*.yml")) if not os.path.basename(f).startswith("_"))
        out.append(Discipline(os.path.basename(here), path, yaml.safe_load(text(path)) or {}, [read_series(f) for f in files]))
    return sorted(out, key=lambda d: (d.meta.get("order", 999), d.slug))
