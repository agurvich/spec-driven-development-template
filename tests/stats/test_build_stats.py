"""Tests for scripts/stats/build_stats.py, on small fixture repos made in a temp dir.

Run from the repo root:  python3 -m unittest discover -s tests/stats -v

Each fixture repo carries this checkout's own `scripts/frontmatter.awk`, so the command reads
frontmatter with the one reader. Its `scripts/spec-lint.sh` is a stub that passes, so these tests
hold the page's behaviour apart from the lint's vocabulary; the lint stop is tested with a stub
that fails and with the real lint over a spec it refuses.
"""

from __future__ import annotations

import html
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "stats" / "build_stats.py"
READER = ROOT / "scripts" / "frontmatter.awk"
LINT = ROOT / "scripts" / "spec-lint.sh"
WORKFLOW = ROOT / ".github" / "workflows" / "stats-pages.yml"
TEST_WORKFLOW = ROOT / ".github" / "workflows" / "stats-test.yml"

_spec = importlib.util.spec_from_file_location("build_stats", SCRIPT)
stats = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stats)

PASSING_LINT = "#!/bin/sh\nexit 0\n"
EVIDENCE_LABELS = ("Command", "Rebased onto", "Code", "Started", "Finished", "Result")
NOT_STARTED = ("not yet",) * 6
BODY = """
## Overview

Text.

## Scope

- DECISION: x

## Functional Requirements

### FR-001: x

#### Acceptance Criteria:

- [ ] x

## Implementation Phases

### Phase 1: x
"""


def evidence(values) -> str:
    lines = [f"- **{label}:** {value}" for label, value in zip(EVIDENCE_LABELS, values)]
    return "\n## Evidence\n\n" + "\n".join(lines) + "\n"


class Repo:
    """A fixture repo in a temp dir, with the reader and a lint stub in `scripts/`."""

    def __init__(self, path: Path, lint: str = PASSING_LINT) -> None:
        self.path = path
        self.clock = 1_767_225_600  # 2026-01-01 00:00 UTC; each commit moves it on an hour
        path.mkdir(parents=True)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "T")
        self.git("config", "commit.gpgsign", "false")
        (path / "scripts").mkdir()
        shutil.copy(READER, path / "scripts" / "frontmatter.awk")
        (path / "scripts" / "spec-lint.sh").write_text(lint)
        (path / "docs" / "specs").mkdir(parents=True)

    def git(self, *args: str, env: dict | None = None) -> str:
        return subprocess.run(
            ["git", *args],
            cwd=self.path,
            env={**os.environ, **(env or {})},
            check=True,
            capture_output=True,
            text=True,
        ).stdout

    def spec(
        self,
        spec_id: str,
        status: str,
        depends_on=(),
        branch: str | None = None,
        title: str | None = None,
        body: str | None = None,
    ) -> str:
        """Writes a spec file; a Planned spec is a frontmatter-only stub. Returns its path."""
        lines = [
            "---",
            "type: Spec",
            f"id: {spec_id}",
            f'title: "{title or "Title of " + spec_id}"',
        ]
        lines += [
            'description: "What it delivers."',
            f"spec_status: {status}",
            f"depends_on: [{', '.join(depends_on)}]",
        ]
        if branch:
            lines.append(f"branch: {branch}")
        lines.append("---")
        text = "\n".join(lines) + "\n"
        if status != "Planned":
            text += BODY if body is None else body
        rel = f"docs/specs/{spec_id}-x.md"
        (self.path / rel).write_text(text)
        return rel

    def commit(self, msg: str = "c", author_at: int | None = None, at: int | None = None) -> str:
        self.clock += 3600
        when = at if at is not None else self.clock
        env = {
            "GIT_AUTHOR_DATE": f"@{author_at if author_at is not None else when} +0000",
            "GIT_COMMITTER_DATE": f"@{when} +0000",
        }
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", msg, env=env)
        return self.git("rev-parse", "HEAD").strip()

    def merge(self, branch: str, msg: str = "merge") -> str:
        self.clock += 3600
        env = {"GIT_AUTHOR_DATE": f"@{self.clock} +0000", "GIT_COMMITTER_DATE": f"@{self.clock} +0000"}
        self.git("merge", "-q", "--no-ff", "-m", msg, branch, env=env)
        return self.git("rev-parse", "HEAD").strip()

    def run(self, out: Path) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--out", str(out)],
            cwd=self.path,
            capture_output=True,
            text=True,
        )


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.out = self.tmp / "out"

    def repo(self, lint: str = PASSING_LINT) -> Repo:
        self.repos = getattr(self, "repos", 0) + 1
        return Repo(self.tmp / f"repo{self.repos}", lint)

    def build(self, repo: Repo) -> tuple[dict, str]:
        result = repo.run(self.out)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads((self.out / "stats.json").read_text())
        page = (self.out / "index.html").read_text()
        return data, page

    def stopped(self, repo: Repo) -> str:
        result = repo.run(self.out)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertFalse(self.out.exists(), "a stopped run wrote its output folder")
        return result.stderr

    @staticmethod
    def by_id(data: dict) -> dict:
        return {s["id"]: s for s in data["repo"]["specs"]}


# -- SPEC-tooling-001 FR-001: one command writes the page, and only reads -----------------------


class OneCommand(Base):
    def test_writes_the_page_and_json_with_sections_in_order(self) -> None:
        r = self.repo()
        r.spec("SPEC-tooling-001", "Completed")
        sha = r.commit()
        data, page = self.build(r)
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["index.html", "stats.json"])
        order = re.findall(r'<section data-section="([a-z-]+)"', page)
        self.assertEqual(order, ["opening", "headline", "specs", "not-built", "glossary"])
        self.assertIn(f"<code>{sha[:7]}</code>", page)
        self.assertEqual(data["commit"], sha[:7])

    def test_every_section_names_its_source_and_read_time(self) -> None:
        r = self.repo()
        r.commit()
        data, page = self.build(r)
        for name, body in re.findall(r'<section data-section="([a-z-]+)">(.*?)</section>', page, re.S):
            self.assertRegex(body, r"Source: .* · read \d{4}-\d{2}-\d{2}T", name)

    def test_the_page_is_self_contained_and_themed_both_ways(self) -> None:
        r = self.repo()
        r.commit()
        _, page = self.build(r)
        self.assertNotRegex(page, r"""(src|href)=["']?https?:""")
        self.assertNotIn("<script", page)
        self.assertIn("prefers-color-scheme: dark", page)

    def test_it_only_reads(self) -> None:
        r = self.repo()
        r.spec("SPEC-tooling-001", "Ready")
        r.spec("SPEC-tooling-002", "Unproven", branch="build-two")
        r.commit()
        r.git("branch", "build-two")
        refs = r.git("for-each-ref")
        self.build(r)
        self.assertEqual(r.git("status", "--porcelain", "--ignored"), "")
        self.assertEqual(r.git("for-each-ref"), refs)

    def test_zero_specs_still_writes_the_page(self) -> None:
        r = self.repo()
        r.commit()
        data, page = self.build(r)
        self.assertEqual(data["repo"]["spec_count"], 0)
        self.assertIn("No spec files in docs/specs yet.", page)
        self.assertIsNone(data["repo"]["timeline"])

    def test_it_stops_outside_the_repo_root(self) -> None:
        r = self.repo()
        r.commit()
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--out", str(self.out)],
            cwd=r.path / "docs",
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("run it from the repo root", result.stderr)
        self.assertFalse(self.out.exists())

    def test_it_stops_with_no_commits(self) -> None:
        r = self.repo()
        self.assertIn("no commits", self.stopped(r))

    def test_it_stops_on_a_shallow_clone(self) -> None:
        r = self.repo()
        r.commit()
        r.commit()
        clone = self.tmp / "shallow"
        subprocess.run(
            ["git", "clone", "-q", "--depth", "1", f"file://{r.path}", str(clone)], check=True
        )
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--out", str(self.out)],
            cwd=clone,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("shallow clone", result.stderr)

    def test_no_absolute_path_reaches_the_output(self) -> None:
        r = self.repo()
        r.spec("SPEC-tooling-001", "Unproven", branch="missing")
        r.commit()
        result = r.run(self.out)
        for text in (result.stdout, result.stderr, *(p.read_text() for p in self.out.iterdir())):
            self.assertNotIn(str(self.tmp), text)


# -- SPEC-tooling-001 FR-002: the repo numbers and the spec table --------------------------------


class RepoNumbers(Base):
    def test_headline_boxes_chart_and_not_built(self) -> None:
        r = self.repo()
        r.spec("SPEC-api-001", "Completed")
        r.spec("SPEC-api-002", "Ready")
        r.spec("SPEC-api-003", "Planned")
        r.spec("SPEC-web-001", "Ready", depends_on=["SPEC-api-002"])
        r.commit()
        r.commit()
        data, page = self.build(r)
        repo = data["repo"]
        self.assertEqual(repo["spec_count"], 4)
        self.assertEqual(repo["completed_count"], 1)
        self.assertEqual(repo["commits"], 2)
        self.assertEqual(repo["systems"], ["api", "web"])
        self.assertEqual(repo["completed_counts"], {"api": [1, 3], "web": [0, 1]})
        self.assertIn('data-system="api" data-completed="1/3"', page)
        self.assertEqual(repo["status_counts"]["api"], {"Completed": 1, "Ready": 1, "Planned": 1})
        self.assertEqual(repo["status_counts"]["web"], {"Blocked": 1})
        api_row = re.search(r'<div class="status-row" data-system="api">.*?</div>', page).group()
        self.assertEqual(re.findall(r'data-status="([^"]+)"', api_row), ["Completed", "Ready", "Planned"])
        legend = re.search(r'<p class="legend">(.*?)</p>', page).group(1)
        self.assertEqual(re.findall(r">([A-Za-z ]+)</span>", legend), list(stats.SHOWN))
        not_built = re.search(r'data-section="not-built">(.*?)</section>', page, re.S).group(1)
        self.assertIn('data-system="web"', not_built)
        self.assertNotIn('data-system="api"', not_built)
        rows = re.findall(r'<tr data-spec="([^"]+)"', page)
        self.assertEqual(rows, ["SPEC-api-001", "SPEC-api-002", "SPEC-api-003", "SPEC-web-001"])

    def test_a_planned_stub_is_one_row_with_its_title(self) -> None:
        r = self.repo()
        r.spec("SPEC-api-001", "Planned", title="Reserved number")
        r.commit()
        data, page = self.build(r)
        spec = self.by_id(data)["SPEC-api-001"]
        self.assertEqual((spec["status"], spec["title"]), ("Planned", "Reserved number"))
        self.assertRegex(page, r'data-spec="SPEC-api-001".*?Reserved number</td><td>Planned</td>')

    def test_a_status_main_may_not_hold_stops_the_command(self) -> None:
        r = self.repo()
        r.spec("SPEC-api-001", "Draft")
        r.commit()
        self.assertIn('docs/specs/SPEC-api-001-x.md: spec_status "Draft"', self.stopped(r))

    def test_an_in_progress_spec_with_no_branch_stops_the_command(self) -> None:
        r = self.repo()
        r.spec("SPEC-api-001", "In Progress")
        r.commit()
        self.assertIn("names no branch", self.stopped(r))


# -- SPEC-tooling-001 FR-003: the commit heatmap -------------------------------------------------


class Heatmap(Base):
    DAY = 86400

    def test_one_cell_per_day_from_the_first_commit_to_today(self) -> None:
        r = self.repo()
        start = 1_767_268_800  # 2026-01-01 12:00 UTC, a Thursday
        r.commit(at=start)
        r.commit(at=start + 2 * self.DAY)
        r.commit(at=start + 2 * self.DAY + 60)
        r.commit(at=start + 9 * self.DAY)
        data, page = self.build(r)
        days = data["repo"]["heatmap"]["days"]
        first, today = date(2026, 1, 1), datetime.now(timezone.utc).astimezone().date()
        self.assertEqual(len(days), (max(today, date(2026, 1, 10)) - first).days + 1)
        self.assertEqual((days["2026-01-01"], days["2026-01-03"], days["2026-01-10"]), (1, 2, 1))
        self.assertIn('title="2026-01-03: 2 commits"', page)
        self.assertIn('title="2026-01-02: 0 commits"', page)
        self.assertRegex(page, r'class="cell l0" data-date="2026-01-02"')
        self.assertIn("counted by author date", page)

    def test_a_commit_counts_on_its_author_date(self) -> None:
        r = self.repo()
        r.commit(author_at=1_767_268_800, at=1_767_268_800 + 5 * self.DAY)
        data, _ = self.build(r)
        self.assertEqual(data["repo"]["heatmap"]["days"]["2026-01-01"], 1)
        self.assertEqual(data["repo"]["heatmap"]["days"]["2026-01-06"], 0)

    def test_five_shades_never_lighter_for_more(self) -> None:
        levels = [stats._level(n, 8) for n in range(9)]
        self.assertEqual(levels, sorted(levels))
        self.assertEqual(set(levels), {0, 1, 2, 3, 4})


# -- SPEC-tooling-002 FR-001 and FR-002: Blocked worked out, every spec one row -------------------


class Blocked(Base):
    def test_blocked_is_worked_out_from_depends_on(self) -> None:
        r = self.repo()
        r.spec("SPEC-api-001", "Completed")
        r.spec("SPEC-api-002", "Unproven", branch="b2")
        r.spec("SPEC-api-003", "Planned")
        r.spec("SPEC-api-004", "Ready", depends_on=["SPEC-api-001", "SPEC-api-002"])
        r.spec("SPEC-api-005", "Ready", depends_on=["SPEC-api-003"])
        r.spec("SPEC-api-006", "Ready", depends_on=["SPEC-api-001"])
        r.spec("SPEC-api-007", "Ready")
        r.spec("SPEC-api-008", "In Progress", depends_on=["SPEC-api-003"], branch="b8")
        r.commit()
        data, page = self.build(r)
        s = self.by_id(data)
        self.assertEqual((s["SPEC-api-004"]["status"], s["SPEC-api-004"]["waits_on"]), ("Blocked", ["SPEC-api-002"]))
        self.assertIn("Blocked: waits on SPEC-api-002</td>", page)
        self.assertEqual(s["SPEC-api-005"]["waits_on"], ["SPEC-api-003"])
        self.assertEqual(s["SPEC-api-006"]["status"], "Ready")
        self.assertEqual(s["SPEC-api-007"]["status"], "Ready")
        self.assertEqual(s["SPEC-api-008"]["status"], "In Progress")
        self.assertEqual(data["repo"]["status_counts"]["api"]["Blocked"], 2)
        # Never written back.
        self.assertIn("spec_status: Ready", (r.path / "docs/specs/SPEC-api-004-x.md").read_text())

    def test_in_progress_names_its_branch(self) -> None:
        r = self.repo()
        r.spec("SPEC-api-001", "In Progress", branch="build-api-001")
        r.commit()
        data, page = self.build(r)
        self.assertEqual(self.by_id(data)["SPEC-api-001"]["branch"], "build-api-001")
        self.assertIn("In Progress on build-api-001</td>", page)


# -- SPEC-tooling-002 FR-003: where each Unproven spec's run stands ------------------------------


class Runs(Base):
    def unproven(self, values=None, body=None, on_origin=False, branch="build-x"):
        """A repo whose main says Unproven, and a build branch with the given Evidence."""
        r = self.repo()
        path = r.spec("SPEC-api-001", "Unproven", branch=branch)
        base = r.commit("status")
        r.git("checkout", "-q", "-b", branch)
        text = (r.path / path).read_text()
        if body is not None:
            text += body
        elif values is not None:
            text += evidence(tuple(v.replace("BASE", base[:7]) for v in values))
        (r.path / path).write_text(text)
        r.commit("evidence")
        r.git("checkout", "-q", "main")
        if on_origin:
            r.git("update-ref", f"refs/remotes/origin/{branch}", branch)
            r.git("branch", "-D", branch)
        return r, base

    def status(self, r: Repo) -> tuple[str, dict]:
        data, page = self.build(r)
        spec = self.by_id(data)["SPEC-api-001"]
        text = re.search(r'data-spec="SPEC-api-001".*?<td>([^<]*)</td></tr>', page).group(1)
        return html.unescape(text), spec

    UNDERWAY = ("`cmd`", "BASE", "abc1234", "2026-11-14 09:12 UTC", "not yet", "not yet")
    PASSED = ("`cmd`", "BASE", "abc1234", "2026-11-14 09:12 UTC", "2026-11-15 10:00 UTC", "passed: 3 ok")
    FAILED = PASSED[:5] + ("failed: 1 broke",)

    def test_each_run_state(self) -> None:
        cases = [
            (NOT_STARTED, "Unproven: run not started on build-x"),
            (self.UNDERWAY, "Unproven: run underway on build-x since 2026-11-14"),
            (self.PASSED, "Unproven: run passed on build-x on 2026-11-15, waiting to merge"),
            (self.FAILED, "Unproven: run failed on build-x on 2026-11-15"),
        ]
        for values, expected in cases:
            with self.subTest(expected=expected):
                self.out = self.tmp / f"out-{len(expected)}"
                r, _ = self.unproven(values)
                text, spec = self.status(r)
                self.assertEqual(text, expected)
                shutil.rmtree(r.path)

    def test_a_fenced_example_above_the_real_section_is_not_read(self) -> None:
        body = "\n```\n" + evidence(self.PASSED) + "```\n" + evidence(NOT_STARTED)
        r, _ = self.unproven(body=body)
        self.assertEqual(self.status(r)[0], "Unproven: run not started on build-x")

    def test_the_pushed_branch_is_read_when_there_is_no_local_one(self) -> None:
        r, _ = self.unproven(self.UNDERWAY, on_origin=True)
        self.assertIn("run underway on build-x since", self.status(r)[0])

    def test_main_moved_counts_merges_since_rebased_onto(self) -> None:
        r, _ = self.unproven(self.UNDERWAY)
        self.assertNotIn("main has moved", self.status(r)[0])
        for n in (1, 2):
            r.git("checkout", "-q", "-b", f"side{n}")
            for _ in range(3):
                r.commit(f"side {n}")
            r.git("checkout", "-q", "main")
            r.merge(f"side{n}")
            self.out = self.tmp / f"out{n}"
            noun = "merge" if n == 1 else "merges"
            text, spec = self.status(r)
            self.assertTrue(text.endswith(f"; main has moved {n} {noun} since"), text)
            self.assertEqual(spec["run"]["main_moved"], n)

    def test_not_readable_reasons_and_exit_zero(self) -> None:
        maybe = self.PASSED[:5] + ("maybe",)
        started_not_yet = self.PASSED[:3] + ("not yet",) + self.PASSED[4:]
        other_form = self.UNDERWAY[:3] + ("2026-11-14T09:12Z",) + self.UNDERWAY[4:]
        not_in_main = ("`cmd`", "deadbee", *self.UNDERWAY[2:])
        cases = [
            (dict(values=maybe), "Evidence lines do not fit a run state"),
            (dict(values=started_not_yet), "Evidence lines do not fit a run state"),
            (dict(values=other_form), "Evidence lines do not fit a run state"),
            (dict(values=not_in_main), "rebased onto a commit not in main's history"),
            (dict(body="\n## Notes\n"), "no Evidence section"),
        ]
        for i, (kwargs, reason) in enumerate(cases):
            with self.subTest(reason=reason, i=i):
                self.out = self.tmp / f"out{i}"
                r, _ = self.unproven(**kwargs)
                text, spec = self.status(r)
                self.assertEqual(text, f"Unproven: run not readable on build-x: {reason}")
                self.assertEqual(spec["run"]["reason"], reason)
                shutil.rmtree(r.path)

    def test_a_missing_branch_and_a_branch_with_no_spec_file(self) -> None:
        r = self.repo()
        r.spec("SPEC-api-001", "Unproven", branch="gone")
        r.spec("SPEC-api-002", "Unproven", branch="empty")
        r.commit()
        empty_tree = r.git("hash-object", "-t", "tree", "/dev/null").strip()
        orphan = r.git("commit-tree", empty_tree, "-m", "nothing").strip()
        r.git("update-ref", "refs/heads/empty", orphan)
        data, _ = self.build(r)
        s = self.by_id(data)
        self.assertEqual(s["SPEC-api-001"]["run"]["reason"], "branch not found")
        self.assertEqual(s["SPEC-api-002"]["run"]["reason"], "no spec file on the branch")


# -- SPEC-tooling-002 FR-004: it stops where the lint would, and says what it showed --------------


class LintStop(Base):
    def test_a_failing_lint_stops_with_its_output(self) -> None:
        r = self.repo(lint='#!/bin/sh\necho "FAIL  docs/specs/SPEC-api-001-x.md: broken"\nexit 1\n')
        r.spec("SPEC-api-001", "Ready")
        r.commit()
        err = self.stopped(r)
        self.assertIn("spec-lint failed (exit 1)", err)
        self.assertIn("FAIL  docs/specs/SPEC-api-001-x.md: broken", err)

    def test_the_real_lint_stops_a_spec_it_refuses(self) -> None:
        r = self.repo(lint=LINT.read_text())
        (r.path / "docs/specs/SPEC-api-001-x.md").write_text("# no frontmatter\n" + BODY)
        r.commit()
        err = self.stopped(r)
        self.assertIn("spec-lint failed", err)
        self.assertIn("FAIL", err)

    def test_the_real_lint_passes_an_empty_spec_directory(self) -> None:
        r = self.repo(lint=LINT.read_text())
        r.commit()
        self.build(r)

    def test_a_missing_lint_stops_the_command(self) -> None:
        r = self.repo()
        (r.path / "scripts/spec-lint.sh").unlink()
        r.commit()
        self.assertIn("scripts/spec-lint.sh is not in this checkout", self.stopped(r))

    def test_the_json_carries_every_spec_shown(self) -> None:
        r = self.repo()
        r.spec("SPEC-api-001", "Ready", depends_on=["SPEC-api-002"])
        r.spec("SPEC-api-002", "Unproven", branch="b")
        r.commit()
        data, _ = self.build(r)
        self.assertEqual(data["repo"]["spec_count"], len(data["repo"]["specs"]))
        s = self.by_id(data)
        self.assertEqual(s["SPEC-api-001"]["waits_on"], ["SPEC-api-002"])
        self.assertEqual(s["SPEC-api-002"]["branch"], "b")
        self.assertEqual(s["SPEC-api-002"]["run"]["state"], "not readable")
        self.assertIn("history", s["SPEC-api-001"])


# -- SPEC-tooling-002 FR-005: each spec's history on a timeline ----------------------------------


class Timeline(Base):
    def lifecycle(self) -> tuple[Repo, dict]:
        """SPEC-api-001 goes Planned stub -> spec branch -> Ready -> In Progress -> Unproven ->
        Completed, each by a merge to main; SPEC-api-002 is Ready on SPEC-api-001 throughout."""
        r = self.repo()
        shas = {}
        r.spec("SPEC-api-001", "Planned")
        shas["planned"] = r.commit("reserve")
        r.git("checkout", "-q", "-b", "spec-api-001")
        r.commit("unrelated")  # on the branch, but it does not touch the spec's file
        r.spec("SPEC-api-001", "Draft")
        shas["draft"] = r.commit("write the spec")
        r.spec("SPEC-api-001", "Ready")
        r.spec("SPEC-api-002", "Ready", depends_on=["SPEC-api-001"])
        r.commit("ready")
        r.git("checkout", "-q", "main")
        shas["ready"] = r.merge("spec-api-001")
        for status, name in (("In Progress", "s1"), ("Unproven", "s2"), ("Completed", "s3")):
            r.git("checkout", "-q", "-b", name)
            r.spec("SPEC-api-001", status, branch=None if status == "Completed" else "build-api-001")
            r.commit(status)
            r.git("checkout", "-q", "main")
            shas[status] = r.merge(name)
        return r, shas

    def test_a_spec_meets_each_status_in_order(self) -> None:
        r, shas = self.lifecycle()
        data, page = self.build(r)
        s = self.by_id(data)
        history = s["SPEC-api-001"]["history"]
        self.assertEqual(
            [h["status"] for h in history],
            ["Planned", "Draft", "Ready", "In Progress", "Unproven", "Completed"],
        )
        self.assertEqual(history[1]["commit"], shas["draft"][:7])
        self.assertEqual(history[2]["commit"], shas["ready"][:7])
        self.assertEqual(history[-1]["end"], None)
        for a, b in zip(history, history[1:]):
            self.assertLessEqual(a["end"], b["start"])
        self.assertIn('class="done" data-status="Completed"', page)
        # Blocked up to SPEC-api-001's mark, Ready after it.
        self.assertEqual(
            [h["status"] for h in s["SPEC-api-002"]["history"]], ["Draft", "Blocked", "Ready"]
        )
        self.assertEqual(s["SPEC-api-002"]["history"][2]["commit"], shas["Completed"][:7])

    def test_the_legend_is_in_lifecycle_order(self) -> None:
        r, _ = self.lifecycle()
        _, page = self.build(r)
        legend = re.search(r'<p class="legend tl-legend">(.*?)</p>', page).group(1)
        self.assertEqual(re.findall(r'data-legend="([^"]+)"', legend), list(stats.LIFECYCLE))

    def test_a_reopened_spec_drafts_again_after_its_mark(self) -> None:
        r, _ = self.lifecycle()
        r.git("checkout", "-q", "-b", "reopen")
        r.spec("SPEC-api-001", "Ready")
        reopen = r.commit("reopen")
        r.git("checkout", "-q", "main")
        r.merge("reopen")
        data, _ = self.build(r)
        statuses = [h["status"] for h in self.by_id(data)["SPEC-api-001"]["history"]]
        self.assertEqual(statuses[-3:], ["Completed", "Draft", "Ready"])
        self.assertEqual(self.by_id(data)["SPEC-api-001"]["history"][-2]["commit"], reopen[:7])

    def test_a_status_set_on_a_branch_counts_only_at_its_merge(self) -> None:
        r = self.repo()
        r.spec("SPEC-api-001", "Ready")
        r.commit()
        r.git("checkout", "-q", "-b", "never-merged")
        r.spec("SPEC-api-001", "In Progress", branch="x")
        r.commit()
        r.git("checkout", "-q", "main")
        data, _ = self.build(r)
        self.assertEqual([h["status"] for h in self.by_id(data)["SPEC-api-001"]["history"]], ["Ready"])

    def test_days_are_rounded_half_up(self) -> None:
        day = 86400
        self.assertEqual(stats.days_text(3600), "under 0.1 days")
        self.assertEqual(stats.days_text(4.26 * day), "4.3 days")
        self.assertEqual(stats.days_text(9.96 * day), "10 days")
        self.assertEqual(stats.days_text(12.4 * day), "12 days")

    def test_hover_text(self) -> None:
        closed = {"status": "Ready", "start": "2026-11-09T03:24:00+00:00", "end": "2026-11-14T13:38:00+00:00", "commit": "906304f"}
        self.assertEqual(
            stats.hover_text("SPEC-api-002", closed, ""),
            "SPEC-api-002 Ready, 2026-11-09 03:24 UTC to 2026-11-14 13:38 UTC: 5.4 days (set by 906304f)",
        )
        open_ = {**closed, "end": None}
        self.assertIn("so far", stats.hover_text("SPEC-api-002", open_, "2026-11-10T03:24:00+00:00"))
        mark = {**closed, "status": "Completed", "end": None}
        self.assertNotIn("days", stats.hover_text("SPEC-api-002", mark, ""))


# -- SPEC-tooling-001 FR-007: the Pages site -----------------------------------------------------


class Workflows(unittest.TestCase):
    def test_pages_workflow_builds_the_whole_history_and_gates_the_deploy(self) -> None:
        text = WORKFLOW.read_text()
        self.assertIn("fetch-depth: 0", text)
        self.assertIn("python3 scripts/stats/build_stats.py --out", text)
        self.assertIn("if: vars.STATS_PAGES == 'on'", text)
        self.assertIn("workflow_dispatch", text)
        for line in re.findall(r"uses: (\S+)", text):
            self.assertRegex(line, r"@[0-9a-f]{40}$", "every action is pinned to a commit")

    def test_the_suite_runs_on_pull_requests(self) -> None:
        text = TEST_WORKFLOW.read_text()
        self.assertIn("pull_request", text)
        self.assertIn("python3 -m unittest discover -s tests/stats", text)


if __name__ == "__main__":
    unittest.main()
