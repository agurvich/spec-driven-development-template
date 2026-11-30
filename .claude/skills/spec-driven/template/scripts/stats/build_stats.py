"""Writes the stats page: every spec, the state each is in, and how the commits fell.

Run from the repo root, with Python 3 and nothing beyond its standard library:

    python3 scripts/stats/build_stats.py --out <dir>

It writes `index.html` and `stats.json` into `--out`, and nothing anywhere else. It only reads:
the spec files' frontmatter, through the repo's own reader (`scripts/frontmatter.awk`), and git.

It stops where the lint would. It runs `sh scripts/spec-lint.sh docs/specs` first, and when that
fails it prints the lint's output, writes nothing, and exits 1: the page reads `main` and trusts
it, and the lint is what keeps `main` honest, so the page never shows a tree the lint refuses.

Every spec is one row in the table and one piece of its system's bar. Blocked is worked out each
run: a Ready spec whose `depends_on` names a spec that is not Completed. It is never written. An
In Progress spec names its branch; an Unproven spec's run is read from the Evidence section on its
branch, without switching to it. The timeline reads each spec's `spec_status` on HEAD's
first-parent line. It runs no program but `git`, `sh scripts/spec-lint.sh` and `awk`, and writes
nothing back into a spec, the index or a branch.
"""

from __future__ import annotations

import argparse
import html
import json
import math
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

UTC = timezone.utc

SPEC_DIR = "docs/specs"
LINT = "scripts/spec-lint.sh"
READER = "scripts/frontmatter.awk"

WRITTEN = ("Planned", "Ready", "In Progress", "Unproven", "Completed")
"""What `spec_status` may say on `main` (docs/process/spec-lifecycle.md)."""
NEEDS_BRANCH = ("In Progress", "Unproven")
SHOWN = ("Completed", "Unproven", "In Progress", "Ready", "Blocked", "Planned")
"""The status chart, stacked from the base in this order."""
LIFECYCLE = ("Planned", "Draft", "Blocked", "Ready", "In Progress", "Unproven", "Completed")
"""The order a spec meets the statuses: the timeline's legend."""

FILE_ID_RE = re.compile(r"(SPEC-(?:[a-z][a-z0-9]*-)?[0-9]+)(?:-[^/]*)?\.md")
SYSTEM_RE = re.compile(r"SPEC-([a-z][a-z0-9]*)-[0-9]+")
NO_SYSTEM = "(no system)"

EVIDENCE_LABELS = ("Command", "Rebased onto", "Code", "Started", "Finished", "Result")
STAMP_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2} UTC")
FENCE_RE = re.compile(r"[ \t]*(```|~~~)")

RUN_REASONS = (
    "branch not found",
    "no spec file on the branch",
    "no Evidence section",
    "Evidence lines do not fit a run state",
    "rebased onto a commit not in main's history",
)
"""Why an Unproven spec's run is "not readable"."""


class Stop(Exception):
    """The command stops before anything is written. Its message names only relative paths."""


# -- git and the reader -------------------------------------------------------------------------


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True, errors="replace"
    ).stdout


def _git_try(repo: Path, *args: str) -> str | None:
    """`git` output, or None when git exits non-zero (a ref or a path that is not there)."""
    result = subprocess.run(
        ["git", *args], cwd=repo, check=False, capture_output=True, text=True, errors="replace"
    )
    return result.stdout if result.returncode == 0 else None


def read_frontmatter(repo: Path, text: str) -> dict | None:
    """One file's frontmatter, read by the repo's own `scripts/frontmatter.awk` from stdin.

    Returns {"scalars": {...}, "lists": {...}}, or None when the reader refused a line. The two
    checks the reader's header asks of every caller are both made: its exit status, and exactly
    one F record. A reader that prints nothing is a reader that failed, never an empty file."""
    result = subprocess.run(
        ["awk", "-f", READER, "/dev/stdin"],
        cwd=repo,
        input=text.encode("utf-8"),
        capture_output=True,
        check=False,
        env={**os.environ, "LC_ALL": "C"},
    )
    if result.returncode != 0:
        raise Stop(f"{READER} failed (exit {result.returncode})")
    scalars: dict[str, str] = {}
    lists: dict[str, list[str]] = {}
    verdicts = []
    for line in result.stdout.decode("utf-8", errors="replace").split("\n"):
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        kind = parts[1]
        if kind == "K" and len(parts) >= 4:
            scalars[parts[2]] = parts[3]
        elif kind == "L":
            lists[parts[2]] = []
        elif kind == "I" and len(parts) >= 4:
            lists.setdefault(parts[2], []).append(parts[3])
        elif kind == "F":
            verdicts.append(parts[2])
    if len(verdicts) != 1:
        raise Stop(f"{READER} returned {len(verdicts)} verdicts for one file, not one")
    if verdicts[0] != "ok":
        return None
    return {"scalars": scalars, "lists": lists}


def run_lint(repo: Path) -> None:
    """Stops where the lint would: `sh scripts/spec-lint.sh docs/specs`, its output on a fail."""
    if not (repo / LINT).is_file():
        raise Stop(f"{LINT} is not in this checkout; the page reads only specs the lint passed")
    if not (repo / READER).is_file():
        raise Stop(f"{READER} is not in this checkout; it is the one frontmatter reader")
    result = subprocess.run(
        ["sh", LINT, SPEC_DIR], cwd=repo, capture_output=True, text=True, errors="replace"
    )
    if result.returncode != 0:
        output = (result.stdout + result.stderr).rstrip("\n")
        raise Stop(
            f"spec-lint failed (exit {result.returncode}), so the page was not written. "
            f"Its output:\n{output}"
        )


# -- the specs ----------------------------------------------------------------------------------


def system_of(spec_id: str) -> str:
    match = SYSTEM_RE.fullmatch(spec_id)
    return match.group(1) if match else NO_SYSTEM


def _spec_key(spec_id: str) -> tuple:
    number = re.search(r"[0-9]+$", spec_id)
    return (system_of(spec_id), int(number.group()) if number else 0, spec_id)


def read_specs(repo: Path) -> list[dict]:
    """Every spec file in `docs/specs`, with Blocked worked out; run after the lint."""
    specs: list[dict] = []
    folder = repo / SPEC_DIR
    paths = sorted(folder.glob("SPEC-*.md")) if folder.is_dir() else []
    for path in paths:
        rel = f"{SPEC_DIR}/{path.name}"
        fm = read_frontmatter(repo, path.read_text(encoding="utf-8"))
        if fm is None:
            raise Stop(f"{rel}: its frontmatter does not read, though the lint passed it")
        scalars, lists = fm["scalars"], fm["lists"]
        spec_id = scalars.get("id", "")
        status = scalars.get("spec_status", "")
        if status not in WRITTEN:
            raise Stop(
                f"{rel}: spec_status \"{status}\" is not one the page shows on main "
                f"({', '.join(WRITTEN)})"
            )
        branch = scalars.get("branch") or None
        if status in NEEDS_BRANCH and branch is None:
            raise Stop(f"{rel}: spec_status is {status}, and it names no branch")
        specs.append(
            {
                "id": spec_id,
                "system": system_of(spec_id),
                "title": scalars.get("title", ""),
                "status": status,
                "written": status,
                "depends_on": lists.get("depends_on", []),
                "waits_on": [],
                "branch": branch if status in NEEDS_BRANCH else None,
                "run": None,
                "arc": scalars.get("arc"),
                "arc_order": scalars.get("arc_order"),
                "path": rel,
            }
        )
    specs.sort(key=lambda s: _spec_key(s["id"]))
    written = {s["id"]: s["written"] for s in specs}
    for spec in specs:
        if spec["written"] == "Ready":
            spec["waits_on"] = [
                d for d in dict.fromkeys(spec["depends_on"]) if written.get(d) != "Completed"
            ]
            if spec["waits_on"]:
                spec["status"] = "Blocked"
    return specs


# -- where an In Progress or Unproven spec stands -----------------------------------------------


def _lines(text: str) -> list[str]:
    """Lines with one trailing CR stripped, as the lint reads them."""
    return [line[:-1] if line.endswith("\r") else line for line in text.split("\n")]


def outside_code(text: str) -> list[tuple[int, str, bool]]:
    """Each line as (number, what is outside HTML comments, whether it is fenced or a fence line).

    A fenced line keeps its own text; a comment may span lines, and a fence opens or closes only
    outside a comment."""
    out = []
    in_fence = in_comment = False
    for number, line in enumerate(_lines(text), start=1):
        if not in_comment and in_fence:
            out.append((number, line, True))
            if FENCE_RE.match(line):
                in_fence = False
            continue
        if not in_comment and FENCE_RE.match(line):
            out.append((number, line, True))
            in_fence = True
            continue
        vis, rest = "", line
        while rest:
            if in_comment:
                i = rest.find("-->")
                if i < 0:
                    rest = ""
                    break
                rest, in_comment = rest[i + 3 :], False
            else:
                i = rest.find("<!--")
                if i < 0:
                    vis, rest = vis + rest, ""
                    break
                vis, rest, in_comment = vis + rest[:i], rest[i + 4 :], True
        out.append((number, vis, False))
    return out


def evidence_lines(text: str) -> list[tuple[int, str]] | None:
    """The lines of the spec's own Evidence section (outside fences and comments), or None when
    it has no `## Evidence` heading. A fenced line inside the section is a line it holds."""
    found, lines = False, []
    for number, vis, fenced in outside_code(text):
        if fenced:
            if found:
                lines.append((number, vis))
            continue
        if re.fullmatch(r"## Evidence[ \t]*", vis):
            if found:
                break
            found = True
            continue
        if found and vis.startswith("## "):
            break
        if found and vis.strip(" \t"):
            lines.append((number, vis))
    return lines if found else None


def evidence_values(lines: list[tuple[int, str]]) -> list[str] | None:
    """The six values in order, or None when the lines are not exactly the six labelled lines."""
    if len(lines) != len(EVIDENCE_LABELS):
        return None
    values = []
    for (_, line), label in zip(lines, EVIDENCE_LABELS):
        prefix = f"- **{label}:**"
        if not line.startswith(prefix):
            return None
        values.append(line[len(prefix) :].strip(" \t"))
    return values


def _stamp(value: str) -> str:
    """`2026-11-14 09:12 UTC` as an ISO time."""
    return datetime.strptime(value, "%Y-%m-%d %H:%M UTC").replace(tzinfo=UTC).isoformat()


def _is_stamp(value: str) -> bool:
    """A UTC date and time in the form `2026-11-14 09:12 UTC` that is a real moment."""
    if not STAMP_RE.fullmatch(value):
        return False
    try:
        _stamp(value)
    except ValueError:
        return False
    return True


def _run_state(values: list[str]) -> str | None:
    """The run state the six Evidence values give, or None when they fit none."""
    waiting = [v == "not yet" for v in values]
    if all(waiting):
        return "not started"
    if any(waiting[:4]) or not _is_stamp(values[3]):
        return None
    if waiting[4] and waiting[5]:
        return "underway"
    if _is_stamp(values[4]) and values[5].startswith(("passed:", "failed:")):
        return values[5].split(":", 1)[0]
    return None


def read_run(repo: Path, branch: str, path: str, first_parent: set[str]) -> dict:
    """An Unproven spec's run, read from the Evidence section on its branch, local or pushed,
    without switching to it. Nothing on a branch stops the command."""
    run = {"state": "not readable", "reason": None, "started": None, "finished": None}
    run["main_moved"] = None
    ref = next(
        (
            ref
            for ref in (f"refs/heads/{branch}", f"refs/remotes/origin/{branch}")
            if _git_try(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
        ),
        None,
    )
    if ref is None:
        return {**run, "reason": "branch not found"}
    text = _git_try(repo, "cat-file", "-p", f"{ref}:{path}")
    if text is None:
        return {**run, "reason": "no spec file on the branch"}
    lines = evidence_lines(text)
    if lines is None:
        return {**run, "reason": "no Evidence section"}
    values = evidence_values(lines)
    state = _run_state(values) if values is not None else None
    if state is None:
        return {**run, "reason": "Evidence lines do not fit a run state"}
    if state == "not started":
        return {**run, "state": state}
    rebased = values[1].split()[0].strip("`") if values[1].split() else ""
    sha = None
    if re.fullmatch(r"[0-9a-f]{4,40}", rebased):
        sha = _git_try(repo, "rev-parse", "--verify", "--quiet", f"{rebased}^{{commit}}")
    if sha is None or sha.strip() not in first_parent:
        return {**run, "reason": "rebased onto a commit not in main's history"}
    moved = _git(repo, "rev-list", "--count", "--first-parent", "--merges", f"{sha.strip()}..HEAD")
    return {
        "state": state,
        "reason": None,
        "started": _stamp(values[3]),
        "finished": _stamp(values[4]) if state != "underway" else None,
        "main_moved": int(moved),
    }


def read_runs(repo: Path, specs: list[dict]) -> None:
    """Fills in each Unproven spec's run."""
    unproven = [s for s in specs if s["status"] == "Unproven"]
    if not unproven:
        return
    first_parent = set(_git(repo, "rev-list", "--first-parent", "HEAD").split())
    for spec in unproven:
        spec["run"] = read_run(repo, spec["branch"], spec["path"], first_parent)


# -- each spec's history on the first-parent line -----------------------------------------------


def _first_parent_commits(repo: Path) -> list[dict]:
    """HEAD's first-parent line, oldest first: sha, committer time and parents."""
    commits = []
    out = _git(repo, "log", "--first-parent", "--reverse", "--format=%H %ct %P", "HEAD")
    for line in out.split("\n"):
        if line:
            sha, time, *parents = line.split()
            commits.append({"sha": sha, "time": int(time), "parents": parents})
    return commits


def _cat_blobs(repo: Path, blobs: list[str]) -> dict[str, str]:
    """Each blob's text, by sha; one `git cat-file --batch` for all of them."""
    blobs = list(dict.fromkeys(blobs))
    if not blobs:
        return {}
    out = subprocess.run(
        ["git", "cat-file", "--batch"],
        cwd=repo,
        input=("\n".join(blobs) + "\n").encode(),
        check=True,
        capture_output=True,
    ).stdout
    found: dict[str, str] = {}
    at = 0
    for blob in blobs:
        end = out.index(b"\n", at)
        head = out[at:end].split()
        at = end + 1
        if len(head) < 3 or head[-1] == b"missing":
            continue
        size = int(head[2])
        found[blob] = out[at : at + size].decode("utf-8", errors="replace")
        at += size + 1
    return found


def _spec_trees(repo: Path, commits: list[dict]) -> list[dict[str, tuple[str, str]]]:
    """For each commit, each spec file's (blob, path) by the id its file name carries."""
    trees = []
    for commit in commits:
        files: dict[str, tuple[str, str]] = {}
        for line in _git(repo, "ls-tree", commit["sha"], f"{SPEC_DIR}/").split("\n"):
            if "\t" not in line:
                continue
            meta, path = line.split("\t", 1)
            kind, blob = meta.split()[1:3]
            match = FILE_ID_RE.fullmatch(path.rsplit("/", 1)[-1])
            if kind == "blob" and match:
                files[match.group(1)] = (blob, path)
        trees.append(files)
    return trees


def _moments(repo: Path, commits: list[dict]) -> tuple[list[dict], list[dict]]:
    """Each commit's shown status per spec, and its spec file paths by id.

    A status on the five `main` may hold reads as written; anything else, or a frontmatter the
    reader refuses, reads as the status before it, or as Ready with none before it. Blocked is
    worked out at each moment from the `depends_on` then and the status then of each spec it
    names. Nothing read from history stops the command."""
    trees = _spec_trees(repo, commits)
    texts = _cat_blobs(repo, [blob for files in trees for blob, _ in files.values()])
    read: dict[str, tuple[str | None, list[str]]] = {}
    shown_at, paths_at = [], []
    base: dict[str, str] = {}
    for files in trees:
        now: dict[str, str] = {}
        deps: dict[str, list[str]] = {}
        paths: dict[str, str] = {}
        for spec_id, (blob, path) in files.items():
            if blob not in read:
                fm = read_frontmatter(repo, texts.get(blob, ""))
                if fm is None:
                    read[blob] = (None, [])
                else:
                    read[blob] = (
                        fm["scalars"].get("spec_status"),
                        fm["lists"].get("depends_on", []),
                    )
            status, depends = read[blob]
            now[spec_id] = status if status in WRITTEN else base.get(spec_id, "Ready")
            deps[spec_id] = depends
            paths[spec_id] = path
        shown_at.append(
            {
                spec_id: "Blocked"
                if status == "Ready" and any(now.get(d) != "Completed" for d in deps[spec_id])
                else status
                for spec_id, status in now.items()
            }
        )
        paths_at.append(paths)
        base = now
    return shown_at, paths_at


def _draft_start(repo: Path, merge: dict, path: str) -> tuple[int, str] | None:
    """When a Draft started: the author date and sha of the oldest of the merge's branch commits
    (`git log --no-renames <merge>^1..<merge>^2`) that touches the spec's file. None when the
    commit is not a merge, or no branch commit touches the file."""
    if len(merge["parents"]) < 2:
        return None
    first, second = merge["parents"][0], merge["parents"][1]
    out = _git(
        repo, "log", "--no-renames", "--name-only", "--format=@%H %at", f"{first}..{second}"
    )
    commits: list[dict] = []
    for line in out.split("\n"):
        if line.startswith("@"):
            sha, at = line[1:].split()
            commits.append({"sha": sha, "at": int(at), "touched": set()})
        elif line and commits:
            commits[-1]["touched"].add(line)
    commits.reverse()  # git lists newest first; ties keep the older-listed first
    touching = sorted((c for c in commits if path in c["touched"]), key=lambda c: c["at"])
    return (touching[0]["at"], touching[0]["sha"][:7]) if touching else None


def _iso(time: int) -> str:
    return datetime.fromtimestamp(time, UTC).isoformat()


def read_history(repo: Path) -> tuple[dict | None, dict[str, list[dict]]]:
    """The timeline's axis and each spec's stretches, read from HEAD's first-parent line.

    Only the state each first-parent commit leaves counts; a stretch starts at that commit's
    committer date. A Draft is the spec branch's work: it starts at the author date of the
    oldest branch commit that touches the spec's file, and ends at the merge that took the spec
    out of Planned, onto the line, or out of Completed (a reopening)."""
    if _git(repo, "rev-parse", "--is-shallow-repository").strip() == "true":
        raise Stop("the checkout is a shallow clone; the timeline needs its whole history")
    commits = _first_parent_commits(repo)
    shown_at, paths_at = _moments(repo, commits)
    first = next((i for i, paths in enumerate(paths_at) if paths), None)
    if first is None:
        return None, {}
    t0, t_end = commits[first]["time"], commits[-1]["time"]
    raw: dict[str, list[dict]] = {}
    for spec_id in sorted({s for shown in shown_at for s in shown}, key=_spec_key):
        stretches: list[dict] = []
        open_stretch: dict | None = None
        floor: int | None = None
        prev: str | None = None
        for i, commit in enumerate(commits):
            status = shown_at[i].get(spec_id)
            if status == prev:
                continue
            at, sha = commit["time"], commit["sha"][:7]
            start = None
            if status not in (None, "Planned") and prev in (None, "Planned", "Completed"):
                start = _draft_start(repo, commit, paths_at[i][spec_id])
            draft_at = at
            if start is not None:
                draft_at = min(max(start[0], floor if floor is not None else start[0]), at)
            if open_stretch is not None:
                open_stretch["end"] = draft_at
            if start is not None and draft_at < at:
                stretches.append(
                    {"status": "Draft", "start": draft_at, "end": at, "commit": start[1]}
                )
            if status is None or status == "Completed":
                if status == "Completed":
                    stretches.append(
                        {"status": "Completed", "start": at, "end": None, "commit": sha}
                    )
                open_stretch, floor = None, at
            else:
                open_stretch = {"status": status, "start": at, "end": None, "commit": sha}
                stretches.append(open_stretch)
                floor = at
            prev = status
        raw[spec_id] = stretches
    history = {}
    for spec_id, stretches in raw.items():
        kept = []
        for stretch in stretches:
            end = stretch["end"]
            if end is not None and (end <= stretch["start"] or end <= t0):
                continue
            kept.append(
                {
                    "status": stretch["status"],
                    "start": _iso(max(stretch["start"], t0)),
                    "end": _iso(end) if end is not None else None,
                    "commit": stretch["commit"],
                }
            )
        history[spec_id] = kept
    return {"start": _iso(t0), "end": _iso(t_end)}, history


def days_text(seconds: float) -> str:
    """Days rounded half up to one decimal first: under 0.1, one decimal below 10, whole from 10."""
    tenth = (Decimal(seconds) / 86400).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    if tenth < Decimal("0.1"):
        return "under 0.1 days"
    if tenth < 10:
        return f"{tenth} days"
    return f"{tenth.quantize(Decimal(1), rounding=ROUND_HALF_UP)} days"


# -- the repo numbers ---------------------------------------------------------------------------


def _heatmap(repo: Path, today: date) -> dict:
    """Commits per author date (the author's own local date, as GitHub counts)."""
    days = Counter(_git(repo, "log", "--format=%ad", "--date=short").split())
    first = min(date.fromisoformat(d) for d in days)
    last = max(today, max(date.fromisoformat(d) for d in days))
    span = {}
    day = first
    while day <= last:
        span[day.isoformat()] = days.get(day.isoformat(), 0)
        day += timedelta(days=1)
    return {"first_day": first.isoformat(), "last_day": last.isoformat(), "days": span}


def _commit(repo: Path) -> str:
    if _git_try(repo, "rev-parse", "--verify", "--quiet", "HEAD^{commit}") is None:
        raise Stop("the checkout has no commits")
    return _git(repo, "rev-parse", "--short", "HEAD").strip()


def read_repo(repo: Path, now: datetime) -> dict:
    """Every spec, the headline numbers, each system's state, and the commit heatmap."""
    specs = read_specs(repo)
    read_runs(repo, specs)
    timeline, history = read_history(repo)
    for spec in specs:
        spec["history"] = history.get(spec["id"], [])
    systems = sorted({s["system"] for s in specs}, key=lambda s: (s == NO_SYSTEM, s))
    heatmap = _heatmap(repo, now.astimezone().date())
    return {
        "source": "spec frontmatter in docs/specs, read after spec-lint passed, and git history",
        "read_at": now.isoformat(),
        "commits": sum(heatmap["days"].values()),
        "spec_count": len(specs),
        "completed_count": sum(1 for s in specs if s["status"] == "Completed"),
        "specs": specs,
        "systems": systems,
        "status_counts": {
            system: dict(Counter(s["status"] for s in specs if s["system"] == system))
            for system in systems
        },
        "completed_counts": {
            system: [
                sum(1 for s in specs if s["system"] == system and s["status"] == "Completed"),
                sum(1 for s in specs if s["system"] == system),
            ]
            for system in systems
        },
        "timeline": timeline,
        "heatmap": heatmap,
    }


def collect(repo: Path, now: datetime) -> dict:
    """Every number on the page, read now. Raises `Stop` before anything is written."""
    if (_git_try(repo, "rev-parse", "--show-cdup") or "x").strip():
        raise Stop("run it from the repo root; it reads docs/specs and scripts/ from there")
    commit = _commit(repo)
    run_lint(repo)
    return {"read_at": now.isoformat(), "commit": commit, "repo": read_repo(repo, now)}


# -- the page -----------------------------------------------------------------------------------

E = html.escape


def _provenance(section: dict) -> str:
    return f'<p class="prov">Source: {E(section["source"])} · read {E(section["read_at"])}</p>'


def _section(name: str, title: str, provenance: str, body: str) -> str:
    return f'<section data-section="{name}"><h2>{E(title)}</h2>{provenance}{body}</section>\n'


def _intro() -> str:
    return (
        "<p>Every spec in this repo and the state each is in, and how the commits fell across "
        "the calendar. The page is rebuilt from the checkout by "
        "<code>scripts/stats/build_stats.py</code>, which only reads, and which writes nothing "
        "when <code>spec-lint</code> fails.</p>"
    )


def _headline(repo: dict) -> str:
    cells = [
        (repo["commits"], "commits"),
        (repo["spec_count"], "specs"),
        (repo["completed_count"], "specs Completed"),
    ]
    return (
        '<div class="tiles">'
        + "".join(
            f'<div class="tile"><span class="num">{n:,}</span><span>{E(label)}</span></div>'
            for n, label in cells
        )
        + "</div>"
    )


def _boxes(repo: dict) -> str:
    """One box per system: its Completed specs out of all of them."""
    if not repo["systems"]:
        return '<p class="muted">No specs yet.</p>'
    boxes = []
    for system in repo["systems"]:
        done, total = repo["completed_counts"][system]
        css = "built" if done else "specs"
        boxes.append(
            f'<div class="box {css}" data-system="{E(system)}" data-completed="{done}/{total}">'
            f"<strong>{E(system)}</strong><span>{done}/{total} Completed</span></div>"
        )
    return (
        "<p>One box per system, with how many of its specs are Completed.</p>"
        f'<div class="boxes">{"".join(boxes)}</div>'
    )


def _css_status(status: str) -> str:
    return "s-" + status.lower().replace(" ", "-")


def _status_chart(repo: dict) -> str:
    """One bar per system, as long as its spec count, stacked from the base in `SHOWN` order."""
    top = max((sum(c.values()) for c in repo["status_counts"].values()), default=0) or 1
    rows = []
    for system in repo["systems"]:
        counts = repo["status_counts"][system]
        segments = "".join(
            f'<span class="seg {_css_status(status)}" data-status="{E(status)}" '
            f'data-count="{counts[status]}" style="flex:{counts[status]}" '
            f'title="{E(system)}: {counts[status]} {E(status)}">{counts[status]}</span>'
            for status in SHOWN
            if status in counts
        )
        width = 100 * sum(counts.values()) / top
        rows.append(
            f'<div class="status-row" data-system="{E(system)}"><span class="bar-label">'
            f'{E(system)}</span><span class="segs" style="width:{width:.1f}%">{segments}</span>'
            "</div>"
        )
    legend = "".join(f'<span class="seg {_css_status(s)}">{s}</span>' for s in SHOWN)
    return f'<div class="status-chart">{"".join(rows)}</div><p class="legend">{legend}</p>'


def _level(count: int, top: int) -> int:
    """Five shades: 0 for no commits, then 1-4 rising with the count."""
    if count == 0:
        return 0
    return min(4, math.ceil(4 * count / top))


def _heatmap_html(heatmap: dict) -> str:
    days = heatmap["days"]
    top = max(days.values()) or 1
    first = date.fromisoformat(heatmap["first_day"])
    lead = (first.weekday() + 1) % 7  # Weeks start on Sunday, as on GitHub.
    cells = ['<span class="cell pad"></span>'] * lead
    for day, count in days.items():
        noun = "commit" if count == 1 else "commits"
        cells.append(
            f'<span class="cell l{_level(count, top)}" data-date="{day}" data-count="{count}" '
            f'data-level="{_level(count, top)}" title="{day}: {count} {noun}"></span>'
        )
    return (
        '<p class="muted">Commits per day, counted by author date. Hover a cell for its count.</p>'
        f'<div class="heatmap">{"".join(cells)}</div>'
    )


def status_text(spec: dict) -> str:
    """The status a reader sees for one spec."""
    status = spec["status"]
    if status == "Blocked":
        return f"Blocked: waits on {', '.join(spec['waits_on'])}"
    if status == "In Progress":
        return f"In Progress on {spec['branch']}"
    if status == "Unproven" and spec["run"] is not None:
        return run_text(spec["branch"], spec["run"])
    return status


def run_text(branch: str, run: dict) -> str:
    """Where an Unproven spec's run stands, read from its branch."""
    state = run["state"]
    if state == "not readable":
        return f"Unproven: run not readable on {branch}: {run['reason']}"
    if state == "not started":
        return f"Unproven: run not started on {branch}"
    if state == "underway":
        text = f"Unproven: run underway on {branch} since {run['started'][:10]}"
    elif state == "passed":
        text = f"Unproven: run passed on {branch} on {run['finished'][:10]}, waiting to merge"
    else:
        text = f"Unproven: run failed on {branch} on {run['finished'][:10]}"
    moved = run["main_moved"]
    if moved:
        text += f"; main has moved {moved} merge{'s' if moved != 1 else ''} since"
    return text


def _spec_table(repo: dict) -> str:
    if not repo["specs"]:
        return '<p class="muted">No spec files in docs/specs yet.</p>'
    rows = []
    for s in repo["specs"]:
        rows.append(
            f'<tr data-spec="{E(s["id"])}" data-status="{E(s["status"])}"><td>{E(s["id"])}</td>'
            f"<td>{E(s['system'])}</td><td>{E(s['title'])}</td>"
            f"<td>{E(status_text(s))}</td></tr>"
        )
    return (
        '<table class="specs"><tr><th>ID</th><th>System</th><th>Title</th><th>Status</th></tr>'
        f"{''.join(rows)}</table>"
    )


def _utc(iso: str) -> str:
    return datetime.fromisoformat(iso).astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")


def hover_text(spec_id: str, stretch: dict, end_iso: str) -> str:
    """A stretch's hover: the spec, the status, its start and end, its days and its commit."""
    status, start, end = stretch["status"], stretch["start"], stretch["end"]
    by = f"(set by {stretch['commit']})"
    if status == "Completed":
        return f"{spec_id} Completed, {_utc(start)} {by}"
    seconds = (
        datetime.fromisoformat(end or end_iso) - datetime.fromisoformat(start)
    ).total_seconds()
    if end is None:
        return f"{spec_id} {status}, since {_utc(start)}: {days_text(seconds)} so far {by}"
    return f"{spec_id} {status}, {_utc(start)} to {_utc(end)}: {days_text(seconds)} {by}"


def _ticks(t0: datetime, t1: datetime) -> list[datetime]:
    """Midnight UTC marks along the axis, at most about eight of them."""
    days = max(1, (t1 - t0).days)
    step = max(1, math.ceil(days / 8))
    day = datetime(t0.year, t0.month, t0.day, tzinfo=UTC) + timedelta(days=1)
    ticks = []
    while day < t1:
        ticks.append(day)
        day += timedelta(days=step)
    return ticks


def _timeline_html(repo: dict) -> str:
    """One track per spec, grouped by system, along the axis of HEAD's first-parent line."""
    axis = repo["timeline"]
    if axis is None:
        return '<p class="muted">No spec history yet: no commit on this line holds a spec file.</p>'
    t0, t1 = datetime.fromisoformat(axis["start"]), datetime.fromisoformat(axis["end"])
    span = max((t1 - t0).total_seconds(), 1.0)

    def pct(iso: str) -> float:
        return 100 * (datetime.fromisoformat(iso) - t0).total_seconds() / span

    ticks = "".join(
        f'<span style="left:{pct(t.isoformat()):.3f}%">{t.strftime("%m-%d")}</span>'
        for t in _ticks(t0, t1)
    )
    out = [f'<div class="tl"><span></span><div class="axis">{ticks}</div>']
    for system in repo["systems"]:
        own = [s for s in repo["specs"] if s["system"] == system and s["history"]]
        if not own:
            continue
        out.append(f'<div class="sys">{E(system)}</div>')
        for spec in own:
            spans = []
            for stretch in spec["history"]:
                hover = E(hover_text(spec["id"], stretch, axis["end"]))
                left = pct(stretch["start"])
                if stretch["status"] == "Completed":
                    spans.append(
                        f'<span class="done" data-status="Completed" style="left:{left:.3f}%" '
                        f'title="{hover}"></span>'
                    )
                    continue
                width = max(0.0, pct(stretch["end"] or axis["end"]) - left)
                spans.append(
                    f'<span class="{_css_status(stretch["status"])}" '
                    f'data-status="{E(stretch["status"])}" '
                    f'style="left:{left:.3f}%;width:{width:.3f}%" title="{hover}"></span>'
                )
            out.append(
                f'<div class="lbl">{E(spec["id"])}</div>'
                f'<div class="track" data-track="{E(spec["id"])}">{"".join(spans)}</div>'
            )
    out.append("</div>")
    legend = "".join(
        '<span class="mark" data-legend="Completed"><i class="done"></i>Completed (the track '
        "ends)</span>"
        if status == "Completed"
        else f'<span class="seg {_css_status(status)}" data-legend="{status}">{status}</span>'
        for status in LIFECYCLE
    )
    return (
        "<p class=\"muted\">Each spec's <code>spec_status</code> on this commit's first-parent "
        "line. Hover a stretch for its dates, days and the commit that set it.</p>"
        f'<div class="timeline">{"".join(out)}</div>'
        f'<p class="legend tl-legend">{legend}</p>'
    )


def _not_built(repo: dict) -> str:
    """Each system with specs and none Completed."""
    items = [
        f'<li data-system="{E(s)}">{E(s)}: specs only</li>'
        for s in repo["systems"]
        if repo["completed_counts"][s][0] == 0
    ]
    if not items:
        return '<p class="muted">Every system with a spec has a Completed one.</p>'
    return "<ul>" + "".join(items) + "</ul>"


GLOSSARY = (
    ("Planned", "A number is reserved: the spec file holds only its frontmatter."),
    ("Draft", "Being written on its spec branch; never on main, so shown only on the timeline."),
    ("Ready", "Written, reviewed, and called ready; not started."),
    ("Blocked", "Ready, but a spec in its depends_on is not Completed. Worked out, never written."),
    ("In Progress", "Being built on the branch the spec names."),
    ("Unproven", "Built and reviewed; its real run is waiting to start or underway on its branch."),
    ("Completed", "Its run passed, and its build branch merged with that evidence."),
)


def render(data: dict) -> str:
    """The whole page, one self-contained file with no script."""
    repo = data["repo"]
    prov = _provenance(repo)
    glossary = "".join(f"<dt>{E(t)}</dt><dd>{E(d)}</dd>" for t, d in GLOSSARY)
    commits = (
        '<aside class="commits"><h3>Commits</h3>'
        f'<p class="prov">Source: git history · read {E(repo["read_at"])}</p>'
        f"{_heatmap_html(repo['heatmap'])}</aside>"
    )
    sections = [
        _section("opening", "Where the project stands", "", commits + _intro()),
        _section("headline", "Headline numbers", prov, _headline(repo)),
        _section(
            "specs",
            "Specs",
            prov,
            _boxes(repo)
            + "<h3>Specs by system and status</h3>"
            + _status_chart(repo)
            + "<h3>Every spec</h3>"
            + _spec_table(repo)
            + "<h3>Each spec's history</h3>"
            + _timeline_html(repo),
        ),
        _section("not-built", "Not built", prov, _not_built(repo)),
        _section(
            "glossary",
            "Glossary",
            f'<p class="prov">Source: docs/process/spec-lifecycle.md · read {E(data["read_at"])}</p>',
            f"<dl>{glossary}</dl>",
        ),
    ]
    header = (
        f'<p class="stamp">Read {E(data["read_at"])} from commit <code>{E(data["commit"])}'
        "</code>.</p>"
    )
    return PAGE.format(header=header, body="".join(sections))


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Project stats</title>
<style>
:root {{ --bg:#fbfaf7; --fg:#1d1c1a; --muted:#6b6862; --line:#dedbd3; --card:#ffffff;
  --accent:#2f6f5e; --h0:#ebe8e1; --h1:#c6dccf; --h2:#8dbba3; --h3:#4f9578;
  --h4:#2a6a50; --planned:#c9c3b6; --draft:#e0b25a; --inprog:#5b8fd1; --done:#2f8f62;
  --unproven:#8c6bc2; --ready:#7fb7c9; --blocked:#c9665a; }}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{ --bg:#161614; --fg:#ecebe6; --muted:#a29f97;
    --line:#34322e; --card:#1f1e1b; --accent:#7cc4a8; --h0:#262521;
    --h1:#1f4a3a; --h2:#2c6b52; --h3:#3f9673; --h4:#6cc79d; --planned:#5d594f;
    --draft:#b08a3c; --inprog:#4f7fbf; --done:#3fae7a; --unproven:#9a7fd0; --ready:#4e8fa3;
    --blocked:#b85a4f; }}
}}
:root[data-theme="dark"] {{ --bg:#161614; --fg:#ecebe6; --muted:#a29f97; --line:#34322e;
  --card:#1f1e1b; --accent:#7cc4a8; --h0:#262521; --h1:#1f4a3a; --h2:#2c6b52;
  --h3:#3f9673; --h4:#6cc79d; --planned:#5d594f; --draft:#b08a3c; --inprog:#4f7fbf;
  --done:#3fae7a; --unproven:#9a7fd0; --ready:#4e8fa3; --blocked:#b85a4f; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--fg);
  font:15px/1.5 -apple-system, "Segoe UI", system-ui, sans-serif; }}
main {{ max-width:1000px; margin:0 auto; padding:24px 16px 64px; }}
section {{ border-top:1px solid var(--line); padding:16px 0; }}
h1 {{ font-size:1.6rem; margin:0 0 4px; }} h2 {{ font-size:1.25rem; margin:0 0 4px; }}
.prov, .stamp, .muted, .legend {{ color:var(--muted); font-size:.85rem; margin:2px 0 10px; }}
.boxes, .tiles {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(140px,1fr)); gap:8px; }}
.box, .tile {{ background:var(--card); border:1px solid var(--line); border-radius:8px;
  padding:10px; display:flex; flex-direction:column; gap:2px; }}
.box.built {{ border-color:var(--accent); }} .box.built span {{ color:var(--accent); }}
.box.specs span {{ color:var(--muted); }}
.num {{ font-size:1.5rem; font-weight:600; }}
table {{ border-collapse:collapse; width:100%; font-size:.85rem; display:block; overflow-x:auto; }}
th, td {{ text-align:left; padding:4px 8px; border-bottom:1px solid var(--line); white-space:nowrap; }}
.status-row {{ display:grid; grid-template-columns:110px 1fr; gap:8px; align-items:center;
  font-size:.8rem; margin-bottom:2px; }}
.segs {{ display:flex; border-radius:2px; overflow:hidden; }}
.seg {{ padding:0 6px; color:#fff; font-size:.75rem; border-radius:2px; }}
.segs .seg {{ border-radius:0; }}
.s-planned {{ background:var(--planned); color:var(--fg); }} .s-draft {{ background:var(--draft); }}
.s-in-progress {{ background:var(--inprog); }} .s-completed {{ background:var(--done); }}
.s-unproven {{ background:var(--unproven); }} .s-ready {{ background:var(--ready); color:#10262e; }}
.s-blocked {{ background:var(--blocked); background-image:repeating-linear-gradient(45deg,
  transparent 0 4px, rgba(255,255,255,.25) 4px 7px); }}
.legend .seg {{ margin-right:4px; }}
.heatmap {{ display:grid; grid-template-rows:repeat(7,11px); grid-auto-flow:column;
  grid-auto-columns:11px; gap:2px; overflow-x:auto; padding-bottom:4px; }}
.cell {{ width:11px; height:11px; border-radius:2px; background:var(--h0); }}
.cell.pad {{ background:transparent; }}
.l1 {{ background:var(--h1); }} .l2 {{ background:var(--h2); }}
.l3 {{ background:var(--h3); }} .l4 {{ background:var(--h4); }}
.commits {{ float:right; width:min(45%, 420px); margin:0 0 12px 16px; }}
.commits h3 {{ margin:0; }}
section[data-section="opening"]::after {{ content:""; display:block; clear:both; }}
@media (max-width: 700px) {{ .commits {{ float:none; width:auto; margin:0 0 12px; }} }}
dt {{ font-weight:600; }} dd {{ margin:0 0 8px; }}
.tl {{ display:grid; grid-template-columns:150px 1fr; column-gap:8px; row-gap:3px;
  font-size:.8rem; align-items:center; overflow-x:auto; }}
.tl .sys {{ grid-column:1 / -1; font-weight:600; color:var(--muted); margin-top:8px;
  border-bottom:1px solid var(--line); }}
.tl .lbl {{ white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.track {{ position:relative; height:16px; min-width:560px; background:var(--card); }}
.track span {{ position:absolute; top:0; bottom:0; min-width:2px; }}
.track span.done {{ width:18px; height:18px; top:50%; bottom:auto; border-radius:50%;
  background:var(--done); transform:translate(-50%,-50%); z-index:1; color:#fff;
  font-size:12px; line-height:18px; text-align:center; font-weight:700;
  box-shadow:0 0 0 2px var(--bg); }}
.track span.done::after, .legend i.done::after {{ content:"\\2713"; }}
.axis {{ position:relative; height:18px; min-width:560px; color:var(--muted); font-size:.72rem; }}
.axis span {{ position:absolute; transform:translateX(-50%); white-space:nowrap; }}
.legend .mark {{ display:inline-flex; align-items:center; gap:4px; margin-right:10px; }}
.legend i.done {{ display:inline-block; width:18px; height:18px; border-radius:50%;
  background:var(--done); color:#fff; font:700 12px/18px sans-serif; text-align:center;
  font-style:normal; }}
</style></head>
<body><main>
<h1>Project stats</h1>
{header}
{body}
</main></body></html>
"""


# -- the command --------------------------------------------------------------------------------


def run(out: Path, repo: Path, now: datetime) -> int:
    try:
        data = collect(repo, now)
    except Stop as stop:
        print(f"stats: stopped: {stop}", file=sys.stderr)
        return 1
    page = render(data)
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")
    (out / "stats.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    repo_data = data["repo"]
    print(
        f"stats: wrote index.html and stats.json to the output folder: "
        f"{repo_data['spec_count']} specs, {repo_data['commits']} commits, commit {data['commit']}"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Writes the stats page. Reads only.")
    parser.add_argument("--out", required=True, type=Path, help="output folder")
    args = parser.parse_args(argv)
    # The outermost boundary: an unexpected failure is reported by its type alone, since its
    # message and traceback can carry an absolute path.
    try:
        return run(args.out, Path.cwd(), datetime.now(UTC).replace(microsecond=0))
    except Exception as err:  # noqa: BLE001
        print(f"stats: stopped: unexpected {type(err).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
