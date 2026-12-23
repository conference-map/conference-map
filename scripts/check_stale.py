#!/usr/bin/env python3
"""Find curated meetings (disciplines/) whose information needs checking on official pages.

Flags, most urgent first
  * deadline near        - a deadline has passed since the edition was last looked at (was it
                           extended?), or is at most BEFORE days ahead and nobody has looked for 40 days
  * still TBD            - an edition due within about a year whose date or place is still "TBD"
  * next edition missing - the latest listed edition has ended (or ends within --horizon days)
                           and no later edition is listed
  * no deadline listed   - an edition within a year lists no deadline although its call may be out by
                           now: from EARLY days before submission closed for the edition before it (or,
                           when that is not known, from CALL_TO days before the meeting)
  * thin discipline      - fewer than --min-series series (not published yet)

An edition (or, for a missing next edition, a series) that was looked at on its official pages carries
`checked: YYYY-MM-DD`. It is flagged again after RECHECK days, and once more after each deadline.

Without options it prints a Markdown report. With --github-issue it keeps one open issue (label
`data-update`) in sync through the `gh` CLI, and closes it when nothing is left. GitHub failures
only print a warning, so the daily build never breaks because of this step. The assistant that updates
the data starts from this report (scripts/prompts/solo.md).
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import curated  # noqa: E402
from times import parse_event_dates  # noqa: E402

LABEL = "data-update"
TITLE = "需要更新的会议信息（自动生成）"
RECHECK = {"near": 40, "tbd": 60, "next": 45, "call": 40}   # days until the same thing is looked at again
BEFORE, AFTER = 10, 21               # "deadline near": from this many days ahead to this many days past
EARLY, CALL_FROM, CALL_TO = 60, 30, 270

# kind -> heading in the issue; also the order in which they are worked through
KINDS = {
    "near": "截稿前后，查有没有延期",
    "tbd": "日期或地点仍为 TBD",
    "next": "需要补充下一届",
    "call": "还没列截稿时间",
}


def span(c) -> tuple[dt.date | None, dt.date | None]:
    start, end = parse_event_dates(str(c.get("date") or ""), int(c.get("year") or 0))
    return (dt.date.fromisoformat(start) if start else None,
            dt.date.fromisoformat(end or start) if (end or start) else None)


def end_of(c) -> dt.date:
    return span(c)[1] or dt.date(int(c.get("year") or 1970), 12, 31)


def is_tbd(v) -> bool:
    return str(v or "").strip().upper() in ("", "TBD", "TBA", "TBC")


def deadlines(c) -> list[dt.date]:
    out = []
    for t in c.get("timeline") or []:
        for k in ("deadline", "abstract_deadline"):
            try:
                out.append(dt.date.fromisoformat(str(t.get(k) or "")[:10]))
            except ValueError:
                pass
    return out


def checked_on(x: dict) -> dt.date:
    """The day an edition or a series was last looked at; long ago when it never was."""
    v = x.get("checked")
    try:
        return v if isinstance(v, dt.date) else dt.date.fromisoformat(str(v))
    except ValueError:
        return dt.date.min


def near_deadline(c: dict, today: dt.date) -> dt.date | None:
    """The deadline that makes it worth looking at this edition now."""
    seen = checked_on(c)
    for x in sorted(deadlines(c)):
        passed = today - dt.timedelta(days=AFTER) <= x < today and seen <= x
        soon = today <= x <= today + dt.timedelta(days=BEFORE) and (today - seen).days >= RECHECK["near"]
        if passed or soon:
            return x
    return None


def call_may_be_out(confs: list, c: dict, today: dt.date) -> bool:
    start = span(c)[0]
    if not start or not today + dt.timedelta(days=CALL_FROM) < start <= today + dt.timedelta(days=365):
        return False
    for p in sorted((p for p in confs if int(p["year"]) < int(c["year"])), key=lambda p: -int(p["year"])):
        if span(p)[0] and deadlines(p):    # submission will close about as long before the meeting as last time
            return today >= min(deadlines(p)) + (start - span(p)[0]) - dt.timedelta(days=EARLY)
    return start <= today + dt.timedelta(days=CALL_TO)


def scan(root: str, today: dt.date, horizon: int = 45, min_series: int = 5):
    """Return (items, thin). An item is a dict: kind, file, discipline, series, year (None when the next
    edition is missing), sort, text."""
    items, thin = [], []
    for d in curated.load(root):
        name = d.meta["name"]
        # counted as the site counts them: series with an edition this year or later
        live = [s for s in d.series if any(int(c["year"]) >= today.year for c in s.data["confs"])]
        if len(live) < min_series:
            thin.append(f"- **{name}**（`disciplines/{d.slug}/`）有 {len(live)} 个会议系列，少于 {min_series} 个，暂不发布")
        for s in d.series:
            confs, title = s.data["confs"], s.data["title"]

            def add(kind, c, sort, text):
                items.append({"kind": kind, "file": s.file, "discipline": name, "series": title,
                              "year": c["year"] if c else None, "sort": sort.isoformat(), "text": text})

            last = max(confs, key=lambda c: (int(c["year"]), end_of(c)))
            if end_of(last) <= today + dt.timedelta(days=horizon) and (today - checked_on(s.data)).days >= RECHECK["next"]:
                add("next", None, end_of(last),
                    f"**{title}**（{name}，`{s.file}`）：最新一届是 {last['year']} 年（{last.get('date')}），"
                    f"已结束或将在 {horizon} 天内结束，请补充下一届的日期和地点")
            for c in confs:
                if end_of(c) < today:
                    continue
                start = span(c)[0]
                label = f"**{title} {c['year']}**（{name}，`{s.file}`）"
                age = (today - checked_on(c)).days
                if x := near_deadline(c, today):
                    add("near", c, x, f"{label}：截止时间 {x.isoformat()}，请看官方有没有延期")
                    continue
                # only editions due within about a year: an announced ICM 2030 has no date yet, and that is fine
                if int(c["year"]) <= today.year + 1 and (is_tbd(c.get("date")) or is_tbd(c.get("place"))):
                    if age < RECHECK["tbd"]:
                        continue
                    what = "、".join(x for x, v in (("日期", c.get("date")), ("地点", c.get("place"))) if is_tbd(v))
                    add("tbd", c, start or end_of(c), f"{label}：{what}待定，请确认官方是否已公布")
                elif not deadlines(c) and age >= RECHECK["call"] and call_may_be_out(confs, c, today):
                    add("call", c, start, f"{label}：{start.isoformat()} 开幕，还没列截稿时间，请看官方是否已公布征稿")
    items.sort(key=lambda x: (list(KINDS).index(x["kind"]), x["sort"]))
    return items, thin


def report(items, thin, today) -> str:
    parts = [f"由 `scripts/check_stale.py` 于 {today.isoformat()} 自动生成。改好对应的文件后，"
             "这里会在下一次构建时自动更新；全部处理完后 issue 会自动关闭。\n"
             "格式说明见 `disciplines/README.md`。每一届都请附上官方来源（`source`）。"
             f"核对过、官方还没公布的，在那一届（缺下一届的写在系列上）加 `checked: {today.isoformat()}`，"
             f"{min(RECHECK.values())} 天内不再列出；截稿以后会再列一次，看有没有延期。"]
    for kind, heading in KINDS.items():
        lines = [f"- {x['text']}" for x in items if x["kind"] == kind]
        if lines:
            parts.append(f"### {heading}（{len(lines)}）\n" + "\n".join(lines))
    if thin:
        parts.append(f"### 待完善的学科（{len(thin)}）\n" + "\n".join(thin))
    return "\n\n".join(parts) + "\n"


def gh(*args, stdin=None):
    return subprocess.run(["gh", *args], input=stdin, text=True, capture_output=True, check=True).stdout.strip()


def sync_issue(body: str | None):
    try:
        gh("label", "create", LABEL, "--color", "ff5c8a", "--description", "会议数据需要人工更新", "--force")
        found = gh("issue", "list", "--label", LABEL, "--state", "open", "--json", "number", "--jq", ".[0].number")
        if body:
            if found:
                gh("issue", "edit", found, "--body-file", "-", stdin=body)
                print(f"updated issue #{found}")
            else:
                print(gh("issue", "create", "--title", TITLE, "--label", LABEL, "--body-file", "-", stdin=body))
        elif found:
            gh("issue", "close", found, "--comment", "所有会议信息都已是最新，自动关闭。")
            print(f"closed issue #{found}")
    except (subprocess.CalledProcessError, FileNotFoundError) as err:
        detail = getattr(err, "stderr", "") or str(err)
        print(f"::warning title=check_stale::could not sync the GitHub issue: {detail.strip()}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--curated", default=curated.CURATED)
    ap.add_argument("--horizon", type=int, default=45, help="flag series whose last edition ends within N days")
    ap.add_argument("--min-series", type=int, default=5)
    ap.add_argument("--github-issue", action="store_true", help="create/update/close the tracking issue via gh")
    args = ap.parse_args()

    today = dt.date.today()
    items, thin = scan(args.curated, today, args.horizon, args.min_series)
    body = report(items, thin, today) if items or thin else None
    print(body or "nothing to update")
    if args.github_issue:
        sync_issue(body)


if __name__ == "__main__":
    main()
