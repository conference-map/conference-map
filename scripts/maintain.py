#!/usr/bin/env python3
"""The weekly check: GPT, through the Codex CLI, looks up the meetings that check_stale.py lists on
their official pages, and what is confirmed is committed and pushed.

A LaunchAgent on the maintainer's Mac runs it on Mondays at 09:30, in a clone of its own, so it never
touches a working copy someone is editing. Each run takes the most urgent items of
check_stale.scan(), at most --limit (none: it stops without calling GPT), in batches of BATCH. Each
batch gets its own GPT session and commit:

  1. GPT gets the batch with prompts/update.md. It may search the web and write inside the clone; its
     shell commands have no network, so it cannot push;
  2. its edits are kept only if they touch nothing but the listed meetings (and geo_overrides.yml),
     delete nothing, and pass check_data.py and a strict build. Otherwise the batch's edits are thrown
     away and the run goes on with the next batch;
  3. when GPT changed what an edition says (anything but `checked`), a second GPT that has not seen
     the first one's work gets prompts/verify.md: it opens the sources and must find every new value
     there, quoting it. The script then looks for each quote on the live page, because a search engine
     can serve an old copy. An edition that fails is put back as it was, with `checked` and a note;
  4. the batch is committed, with both reports as the message.

At the end it pushes what was committed (CI rebuilds and deploys) and, if a batch failed, shows a
notification.

Usage:
    python scripts/maintain.py --install      # the clone, its venv and the LaunchAgent (Mondays 09:30)
    launchctl kickstart gui/$(id -u)/io.github.xzx34.conference-map.maintain   # run it now
    python scripts/maintain.py --uninstall    # remove the LaunchAgent; the clone stays
    python scripts/maintain.py [--limit 24] [--no-push] [--model gpt-6.2-astra] [--effort high]
                                              # one run, in the clone (or --here)
    python scripts/maintain.py --ids physics/icrc-2027,agu-2027   # check these editions, whatever is due
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import check_stale  # noqa: E402
import curated  # noqa: E402

REPO_URL = "git@github.com:conference-map/conference-map.git"
JOB = "io.github.xzx34.conference-map.maintain"
HOME = os.path.expanduser("~")
CLONE = os.path.join(HOME, ".local", "share", "conference-map-maintain")
PLIST = os.path.join(HOME, "Library", "LaunchAgents", f"{JOB}.plist")
LOG = os.path.join(HOME, "Library", "Logs", "conference-map-maintain.log")
CODEX_HOME = os.environ.get("CONFMAP_CODEX_HOME", os.path.join(HOME, ".codex-lab"))
CURATED = os.path.join(ROOT, "disciplines")
BATCH = 8           # items per GPT session


def log(msg: str):
    print(f"[{dt.datetime.now():%Y-%m-%d %H:%M}] {msg}", flush=True)


def notify(msg: str):
    script = f"display notification {json.dumps(msg, ensure_ascii=False)} with title \"Conference Map\""
    subprocess.run(["osascript", "-e", script], capture_output=True)


def fail(msg: str):
    log(f"FAILED: {msg}")
    notify(f"自动核对没有完成：{msg[:100]}（日志：~/Library/Logs/conference-map-maintain.log）")
    sys.exit(1)


class BatchFailed(Exception):
    """A batch went wrong. Its edits are thrown away and the run goes on with the next batch."""


def drop(msg: str):
    discard()
    raise BatchFailed(msg)


def git(*args: str, check: bool = True) -> str:
    p = subprocess.run(["git", *args], cwd=ROOT, text=True, capture_output=True)
    if check and p.returncode:
        fail(f"git {args[0]}：{(p.stderr or p.stdout).strip()[-300:]}")
    return p.stdout.strip()


def discard():
    """Throw away GPT's edits. The tree was clean when the run began, and run() works only in the
    maintenance clone (unless --here), so nobody else's work is lost."""
    git("reset", "-q", "--hard", "HEAD")
    git("clean", "-fdq")


# --------------------------------------------------------------------------
# What GPT may change
# --------------------------------------------------------------------------

SERIES_FILE = re.compile(r"disciplines/[a-z0-9-]+/[a-z0-9][a-z0-9-]*\.yml")  # not _discipline.yml


def parse(text: str) -> tuple[dict, dict]:
    """(the fields of a series, its editions by year)"""
    doc = yaml.safe_load(text) or {}
    return {k: v for k, v in doc.items() if k != "confs"}, {c.get("year"): c for c in doc.get("confs") or []}


def before(path: str) -> tuple[dict, dict]:
    return parse(git("show", f"HEAD:{path}"))


def now(path: str) -> tuple[dict, dict]:
    return parse(curated.text(os.path.join(ROOT, path)))


def edited_files() -> tuple[list[str], list[str]]:
    """(changed series files, problems with any other change in the tree)"""
    changed, out = [], []
    status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"],
                            cwd=ROOT, text=True, capture_output=True).stdout  # unstripped: " M path"
    for line in status.splitlines():
        code, path = line[:2], line[3:]
        if code.strip() != "M":
            out.append(f"新增或删除了文件：{path}")
        elif SERIES_FILE.fullmatch(path):
            changed.append(path)
        elif path != "scripts/geo_overrides.yml":
            out.append(f"改了不该改的文件：{path}")
    return changed, out


def problems_with_edits(flags: list[dict]) -> list[str]:
    """What GPT did beyond its list. Missing sources, bad dates and the like are for check_data.py."""
    files = {x["file"] for x in flags}
    listed = {(x["file"], x["year"]) for x in flags if x["year"]}
    changed, out = edited_files()
    for path in changed:
        if path not in files:
            out.append(f"改了清单外的文件：{path}")
            continue
        fields0, confs0 = before(path)
        try:
            fields, confs = now(path)
        except (yaml.YAMLError, AttributeError) as err:
            out.append(f"{path} 读不了：{str(err)[:200]}")
            continue
        if any(fields.get(k) != fields0.get(k) for k in set(fields) | set(fields0) if k != "checked"):
            out.append(f"{path}：改了系列的信息（系列上只能写 checked）")
        out += [f"{path}：删掉了 {year} 年那一届" for year in confs0 if year not in confs]
        out += [f"{path}：改了清单外的 {year} 年那一届" for year, c in confs.items()
                if year in confs0 and c != confs0[year] and (path, year) not in listed]
    return out


def failed_check() -> str | None:
    with tempfile.TemporaryDirectory() as tmp:
        for cmd in ([sys.executable, "scripts/check_data.py"],
                    [sys.executable, "scripts/build_data.py", "--src", os.path.join(tmp, "none"),
                     "--out", tmp, "--strict"]):
            p = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
            if p.returncode:
                return f"{os.path.basename(cmd[1])} 没通过：{(p.stdout + p.stderr).strip()[-400:]}"
    return None


# --------------------------------------------------------------------------
# GPT
# --------------------------------------------------------------------------

def codex_ready():
    codex = shutil.which("codex")
    if not codex:
        fail("找不到 codex 命令")
    status = subprocess.run([codex, "login", "status"], env=dict(os.environ, CODEX_HOME=CODEX_HOME),
                            text=True, capture_output=True, stdin=subprocess.DEVNULL)
    if "Logged in" not in status.stdout + status.stderr:
        fail("codex-lab 没有登录，请运行 codex-lab login")


def codex_run(prompt: str, args, sandbox: str, schema: dict | None = None) -> tuple[str | None, str | None]:
    """Run GPT once through the Codex CLI, with web search. Returns (last message, None) or (None, error)."""
    codex = shutil.which("codex")
    env = dict(os.environ, CODEX_HOME=CODEX_HOME)
    with tempfile.TemporaryDirectory() as tmp:
        last = os.path.join(tmp, "last.md")
        cmd = [codex, "--search", "exec", "--ephemeral", "--ignore-user-config", "--ignore-rules",
               "-s", sandbox, "-C", ROOT, "-m", args.model, "-c", f'model_reasoning_effort="{args.effort}"',
               "--color", "never", "-o", last]
        if schema:
            with open(os.path.join(tmp, "schema.json"), "w") as fh:
                json.dump(schema, fh)
            cmd += ["--output-schema", os.path.join(tmp, "schema.json")]
        try:
            p = subprocess.run(cmd + ["-"], cwd=ROOT, env=env, input=prompt, text=True, capture_output=True,
                               timeout=args.timeout)
        except subprocess.TimeoutExpired:
            return None, f"超过 {args.timeout // 60} 分钟没有完成"
        reply = curated.text(last).strip() if os.path.exists(last) else ""
    tokens = re.search(r"tokens used\D*([\d,]+)", p.stdout + p.stderr, flags=re.I)
    log(f"GPT（{sandbox}）结束，退出码 {p.returncode}" + (f"，用了 {tokens.group(1)} tokens" if tokens else ""))
    if p.returncode or not reply:
        return None, f"退出码 {p.returncode}：{(p.stderr or p.stdout).strip()[-300:]}"
    return reply, None


def content_changes() -> list[dict]:
    """Editions GPT added, or changed in anything but `checked`."""
    out = []
    strip = lambda d: {k: v for k, v in (d or {}).items() if k != "checked"}
    for path in edited_files()[0]:
        confs0, (fields, confs) = before(path)[1], now(path)
        for year, c in confs.items():
            if strip(c) != strip(confs0.get(year)):
                out.append({"file": path, "year": year, "series": fields.get("title"), "before": confs0.get(year), "after": c,
                            "ref": f"{path[len('disciplines/'):-len('.yml')]}-{year}"})
    return out


VERDICTS = {
    "type": "object", "additionalProperties": False, "required": ["results"],
    "properties": {"results": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["id", "confirmed", "evidence", "quotes"],
        "properties": {
            "id": {"type": "string"}, "confirmed": {"type": "boolean"}, "evidence": {"type": "string"},
            "quotes": {"type": "array", "items": {
                "type": "object", "additionalProperties": False, "required": ["url", "text"],
                "properties": {"url": {"type": "string"}, "text": {"type": "string"}}}}}}}},
}


def verify(changes: list[dict], today: str, args) -> dict[str, dict]:
    """A second GPT, which has not seen the first one's work, opens the sources and confirms each change."""
    show = lambda d: yaml.safe_dump(d, allow_unicode=True, sort_keys=False).strip() if d else "（这一届是新加的）"
    blocks = [f"### {i}. `{c['ref']}`（{c['series']}）\n\n修改前：\n\n```yaml\n{show(c['before'])}\n```\n\n"
              f"修改后：\n\n```yaml\n{show(c['after'])}\n```" for i, c in enumerate(changes, 1)]
    prompt = curated.text(os.path.join(HERE, "prompts", "verify.md"))
    prompt = prompt.replace("{today}", today).replace("{changes}", "\n\n".join(blocks))
    reply, err = codex_run(prompt, args, "read-only", VERDICTS)
    if err:
        drop(f"复核没有完成，这一批的改动已撤销：{err}")
    try:
        return {r["id"]: r for r in json.loads(reply)["results"]}
    except (ValueError, KeyError, TypeError):
        drop("复核的回复不合格式，这一批的改动已撤销")


def plain(text: str) -> str:
    """Visible text of an HTML page (or of a quote), lower-cased, with quotes, dashes and spaces unified."""
    text = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", text)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = text.translate(str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-",
                                         "\u2014": "-", "\u2212": "-", "\u00a0": " ", "\u2009": " ", "\u202f": " "}))
    return " ".join(text.split()).lower()


def live_text(url: str) -> tuple[str | None, str]:
    """(the page's text as it is now, "") or (None, why it cannot be read here: a PDF, an error, a site
    that turns scripts away, a page drawn by scripts). Bot checks are never worked around.
    Through curl, because it can also read sites that forget to send their intermediate certificate."""
    if not url.startswith(("https://", "http://")):
        return None, "not a web address"
    p = subprocess.run(["curl", "-sSL", "--compressed", "--proto", "=http,https", "--proto-redir", "=http,https", "--max-time", "30",
                        "--max-filesize", "8000000", "-A", "Mozilla/5.0 (Macintosh) conference-map-check",
                        "-H", "Accept: text/html,text/plain;q=0.9", "-w", "\n%{http_code} %{content_type}", "--", url],
                       capture_output=True)
    body, _, tail = p.stdout.rpartition(b"\n")
    code, _, kind = tail.decode("ascii", "replace").partition(" ")
    if p.returncode:
        return None, (p.stderr.decode("utf-8", "replace").strip().splitlines() or ["cannot be opened"])[0][:80]
    if code != "200":
        return None, f"HTTP {code}"
    if "html" not in kind and "text/plain" not in kind:
        return None, kind.split(";")[0] or "not a web page"
    charset = re.search(r"charset=[\"']?([\w-]+)", kind)
    try:
        text = plain(body.decode(charset.group(1) if charset else "utf-8", "replace"))
    except LookupError:
        text = plain(body.decode("utf-8", "replace"))
    return (text, "") if len(text) > 500 else (None, "page drawn by scripts")


def on_live_pages(verdict: dict) -> tuple[bool, str]:
    """Look for each quote of a confirmed change on the live page. Search engines can serve an old copy
    of a page (the first trial run met one), so a quote that the live page no longer carries fails."""
    squash = lambda t: re.sub(r"[\W_]+", "", t)  # letters and digits only: markup splits "2026, at" into "2026 , at"
    notes, looked_up = [], 0
    for q in verdict.get("quotes") or []:
        parts = [squash(plain(p)) for p in re.split(r"\.\.\.|\u2026", q["text"])]
        # a date will do ("15march2027", "1april"); a couple of words without a figure prove nothing
        parts = [p for p in parts if len(p) >= 20 or (len(p) >= 5 and re.search(r"\d", p))]
        if not parts:
            continue
        looked_up += 1
        page, why = live_text(q["url"])
        if page is None:
            notes.append(f"script could not read {q['url']} ({why})")
        elif any(p not in squash(page) for p in parts):
            return False, f"the quoted text is not on the live page {q['url']}"
    if not looked_up:
        return False, "no quote was given that could be looked up"
    return True, "; ".join(notes)


def unit(lines: list[str], year: int) -> tuple[int, int] | None:
    """(start, end) of an edition in the lines of its file, with the comment lines right above it."""
    for s, ln in enumerate(lines):
        if not re.fullmatch(rf" *- year: *{year} *", ln):
            continue
        ind, e = len(ln) - len(ln.lstrip()), s + 1
        while e < len(lines) and lines[e].strip() and len(lines[e]) - len(lines[e].lstrip()) > ind:
            e += 1
        while s > 0 and lines[s - 1].startswith(" " * ind + "#"):
            s -= 1
        return s, e
    return None


def undo(change: dict, why: str, today: str) -> bool:
    """Put one edition back as it was (a new one goes away), keep `checked`, and leave a note."""
    path = os.path.join(ROOT, change["file"])
    lines = curated.text(path).split("\n")
    here = unit(lines, change["year"])
    if not here:
        return False
    why = " ".join(why.split())[:200]
    new = [f"  # {today}: a change proposed by GPT was not confirmed on its source, so it was not made: {why}"]
    head = git("show", f"HEAD:{change['file']}").split("\n")
    if was := unit(head, change["year"]):
        old = [ln for ln in head[was[0]:was[1]] if not ln.strip().startswith("checked:")]
        k = next(i for i, ln in enumerate(old) if ln.strip().startswith("- year:"))
        k = next((i for i, ln in enumerate(old) if ln.startswith("    source:")), k)   # `checked` goes below `source`
        new += old[:k + 1] + [f"    checked: {today}"] + old[k + 1:]
    lines[here[0]:here[1]] = new
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return True


# --------------------------------------------------------------------------
# One run
# --------------------------------------------------------------------------

def check_batch(flags: list[dict], today: dt.date, args):
    """One GPT session over one batch of flags, then the checks, then one commit. Raises BatchFailed."""
    log(f"交给 GPT 核对 {len(flags)} 条：" + "；".join(f"{x['series']} {x['year'] or ''}".strip() for x in flags))
    listing = "\n".join(f"{i}. 【{check_stale.KINDS[x['kind']]}】{x['text']}" for i, x in enumerate(flags, 1))
    prompt = curated.text(os.path.join(HERE, "prompts", "update.md"))
    reply, err = codex_run(prompt.replace("{today}", today.isoformat()).replace("{items}", listing), args, "workspace-write")
    if err:
        drop(f"GPT 没有完成核对：{err}")
    log("GPT 的报告：\n" + reply)

    def check(stage: str):
        problems = problems_with_edits(flags)
        if not problems:
            err = failed_check()
            problems = [err] if err else []
        if problems:
            drop(f"{stage}的改动没有通过检查，已撤销：" + "；".join(problems)[:600])

    check("GPT ")
    if not git("status", "--porcelain"):
        drop("GPT 没有改动任何文件，连 checked 也没写")

    confirmed, undone = [], []
    changes = content_changes()
    if changes:
        log(f"交给第二个 GPT 复核 {len(changes)} 处改动")
        verdicts = verify(changes, today.isoformat(), args)
        for c in changes:
            v = verdicts.get(c["ref"]) or {"confirmed": False, "evidence": "the check gave no verdict"}
            why = " ".join(v["evidence"].split())
            if v["confirmed"]:
                ok, note = on_live_pages(v)
                if ok:
                    confirmed.append(f"- {c['ref']}: {why[:300]}" + (f" ({note})" if note else ""))
                    continue
                why = f"{note}. The checker had said: {why}"
            if undo(c, why, today.isoformat()):
                undone.append(f"- {c['ref']}: {why[:300]}")
            else:
                drop(f"复核没通过的 {c['ref']} 没能撤回，这一批的改动已撤销")
        if undone:
            log("复核没通过、已撤回：\n" + "\n".join(undone))
            check("撤回后")

    left = {(x["file"], x["year"]) for x in check_stale.scan(CURATED, today)[0]}
    pending = [f"{x['series']} {x['year'] or ''}".strip() for x in flags if (x["file"], x["year"]) in left]
    message = f"data: GPT checked {len(flags)} curated meetings on official pages\n\n{reply}\n"
    if confirmed:
        message += "\n第二个 GPT 复核通过（附原文）：\n" + "\n".join(confirmed) + "\n"
    if undone:
        message += "\n第二个 GPT 复核没通过，没有采用：\n" + "\n".join(undone) + "\n"
    if pending:
        message += "\n还没核对完（下次再核对）：" + "；".join(pending) + "\n"
    git("add", "disciplines", "scripts/geo_overrides.yml")
    p = subprocess.run(["git", "commit", "-q", "-F", "-"], cwd=ROOT, input=message, text=True, capture_output=True)
    if p.returncode:
        drop(f"git commit：{(p.stderr or p.stdout).strip()[-300:]}")
    log(f"已提交 {git('rev-parse', '--short', 'HEAD')}")


def asked(ids: list[str]) -> list[dict]:
    """The editions named by --ids as items to check, whatever their `checked` date says: "agu-2027", or
    "social/aha-2027" where two disciplines have a series of that name."""
    out, found = [], set()
    for d in curated.load(CURATED):
        for s in d.series:
            for c in s.data["confs"]:
                if hit := {c["id"], f"{d.slug}/{c['id']}"} & set(ids):
                    found |= hit
                    out.append({"kind": "call", "file": s.file, "series": s.data["title"], "year": c["year"],
                                "text": f"**{s.data['title']} {c['year']}**（`{s.file}`）：查这一届的全部截稿时间，"
                                        "包括已经截止的；`source` 打不开的，换成现行的官方页面"})
    if missing := set(ids) - found:
        sys.exit("no such edition: " + ", ".join(sorted(missing)))
    return out


def run(args):
    if os.path.realpath(ROOT) != os.path.realpath(CLONE) and not args.here:
        sys.exit(f"this runs in the maintenance clone ({CLONE}): launchctl kickstart gui/{os.getuid()}/{JOB}\n"
                 "or pass --here to run in this checkout, which nobody may edit until the run ends")
    os.chdir(ROOT)
    if git("status", "--porcelain"):
        fail(f"{ROOT} 有未提交的改动，这次不运行")
    git("pull", "-q", "--rebase", "origin", "main")
    today = dt.date.today()
    flags = asked(args.ids.split(",")) if args.ids else check_stale.scan(CURATED, today)[0][:args.limit]
    if not flags:
        log("没有要核对的条目")
        return
    codex_ready()
    log(f"这次核对 {len(flags)} 条，每批 {BATCH} 条")
    done, failures = 0, []
    for start in range(0, len(flags), BATCH):
        try:
            check_batch(flags[start:start + BATCH], today, args)
            done += 1
        except BatchFailed as err:
            log(f"第 {start // BATCH + 1} 批没有完成：{err}")
            failures.append(str(err))
    if done and args.no_push:
        log("--no-push：没有推送")
    elif done:
        git("pull", "-q", "--rebase", "origin", "main")
        git("push", "-q", "origin", "HEAD:main")
        log(f"已推送 {done} 批")
    if failures:
        fail(f"{len(failures)} 批没有完成：" + "；".join(failures)[:200])


# --------------------------------------------------------------------------
# The LaunchAgent
# --------------------------------------------------------------------------

def install():
    if not os.path.isdir(os.path.join(CLONE, ".git")):
        subprocess.run(["git", "clone", "-q", REPO_URL, CLONE], check=True)
    if not os.path.exists(os.path.join(CLONE, ".venv", "bin", "python")):
        subprocess.run([sys.executable, "-m", "venv", os.path.join(CLONE, ".venv")], check=True)
    subprocess.run([os.path.join(CLONE, ".venv", "bin", "pip"), "install", "-q", "--disable-pip-version-check",
                    "-r", os.path.join(CLONE, "requirements.txt")], check=True)
    dirs = [os.path.dirname(shutil.which(x) or "") for x in ("git", "codex")] + ["/usr/bin", "/bin", "/usr/sbin", "/sbin"]
    # Every run starts from origin/main, so a run that died half-way leaves nothing behind, and an
    # updated maintain.py or requirements.txt takes effect at the next run.
    shell = ('cd "$CLONE" && git fetch -q origin && git reset -q --hard origin/main && git clean -fdq'
             ' && .venv/bin/pip install -q --disable-pip-version-check -r requirements.txt'
             ' && exec .venv/bin/python scripts/maintain.py')
    os.makedirs(os.path.dirname(PLIST), exist_ok=True)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(PLIST, "wb") as fh:
        plistlib.dump({
            "Label": JOB,
            "ProgramArguments": ["/bin/sh", "-c", shell],
            "EnvironmentVariables": {"PATH": ":".join(dict.fromkeys(d for d in dirs if d)), "CLONE": CLONE},
            "StartCalendarInterval": {"Weekday": 1, "Hour": 9, "Minute": 30},  # Mondays; after sleep, on waking
            "StandardOutPath": LOG,
            "StandardErrorPath": LOG,
            "ProcessType": "Background",
        }, fh)
    domain = f"gui/{os.getuid()}"
    subprocess.run(["launchctl", "bootout", domain, PLIST], capture_output=True)
    subprocess.run(["launchctl", "bootstrap", domain, PLIST], check=True)
    print(f"installed {JOB}: Mondays at 09:30, clone {CLONE}, log {LOG}")
    print(f"run it now: launchctl kickstart {domain}/{JOB}")


def uninstall():
    subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}", PLIST], capture_output=True)
    if os.path.exists(PLIST):
        os.remove(PLIST)
    print(f"removed {JOB}; the clone stays at {CLONE}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=24, help=f"most items checked in one run, {BATCH} per GPT session")
    ap.add_argument("--ids", help="check these editions (comma-separated ids) instead of the ones that are due")
    ap.add_argument("--model", default="gpt-6.2-astra")
    ap.add_argument("--effort", default="high")
    ap.add_argument("--timeout", type=int, default=2700, help="seconds GPT may take")
    ap.add_argument("--no-push", action="store_true", help="commit but do not push")
    ap.add_argument("--here", action="store_true", help="run in this checkout instead of the maintenance clone")
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--uninstall", action="store_true")
    args = ap.parse_args()
    if args.install:
        install()
    elif args.uninstall:
        uninstall()
    else:
        run(args)


if __name__ == "__main__":
    main()
