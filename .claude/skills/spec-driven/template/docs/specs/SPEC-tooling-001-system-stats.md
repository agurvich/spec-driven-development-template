---
type: Spec
id: SPEC-tooling-001
title: "System stats page"
description: "One command writes a page of where the repo stands, its specs and its commits, published to GitHub Pages, for anyone who wants the state without reading the specs."
spec_status: Completed
depends_on: [SPEC-tooling-000]
---

## Overview

One command reads where the repo stands and writes it as one web page: which specs exist and what
state each is in, how many commits there are, and how the commits fall across the calendar. Every
section of the page says where its numbers came from and when they were read.

The page is a GitHub Pages site, rebuilt on every merge to `main` once the repo turns it on. The
command reads only the checkout: the spec files' frontmatter and `git`. It writes nothing but the
page and a JSON file of the same numbers, and it writes neither when `spec-lint` fails.

What the page shows for each status, and the timeline of each spec's statuses, are
SPEC-tooling-002.

## Scope

### In Scope

- NEW FEATURE: One command writes the stats page and its JSON file, and each section of the page
  says where its numbers came from and when they were read (FR-001)
- DECISION: The command only reads: it writes nothing outside its output folder, makes no network
  request, and prints no absolute path (FR-001)
- DECISION: The command stops, writing nothing, where `spec-lint` fails (FR-001)
- NEW FEATURE: The page's repo numbers: the headline numbers, one box per system, and the systems
  not built (FR-002)
- DECISION: The systems are the ones the spec ids name; the command holds no list of its own
  (FR-002)
- NEW FEATURE: A commit heatmap, one cell per day, like GitHub's (FR-003)
- NEW FEATURE: A workflow rebuilds the page on every push to `main` and publishes it to GitHub
  Pages once the repo turns the deploy on (FR-004)
- DECISION: The site is public, and the deploy waits for the repository variable `STATS_PAGES` to
  read `on` (FR-004)

### Out of Scope

- What the spec table and the status chart list, Blocked, where an In Progress or Unproven spec
  stands, and the timeline. These are SPEC-tooling-002.
- Lines of code, test counts, or any number read from a project's own code or data.
- Numbers over time beyond the heatmap and SPEC-tooling-002's timeline: the page shows the state
  when it was read.

---

## Functional Requirements

### FR-001: One command writes the stats page, and only reads

#### Description:

**What happens.** An operator runs one command from the repo root:
`python3 scripts/stats/build_stats.py --out <dir>`. It runs `sh scripts/spec-lint.sh docs/specs`
first. When the lint passes, it reads the spec files' frontmatter and `git`, and writes `index.html`
and `stats.json`, the same numbers, into the output folder. When the lint fails, it prints the
lint's output, writes nothing, and exits 1.

**Why.** A page made once by hand goes stale within days, and a number with no source can be wrong
without anyone seeing it. A page rebuilt by a command, saying when and where each number came from,
can be trusted or rerun. The page reads `main` and trusts it, and the lint is what keeps `main`
honest, so the page never shows a tree the lint refuses.

**Rules.**

- The page is one self-contained file. It loads nothing from another host, runs no script, and sets
  its colours for both a light and a dark colour scheme.
- The page's sections are in this order:
  1. The opening: a short introduction, with the commit heatmap beside it (FR-003).
  2. The headline numbers (FR-002).
  3. Specs: one box per system (FR-002), then the status chart, the spec table and the timeline
     (SPEC-tooling-002).
  4. Not built (FR-002).
  5. The glossary: what each of the seven statuses means.
- Every section names its source and the time it was read. The page prints the time it was read and
  the commit it was read from.
- The command reads the frontmatter through `scripts/frontmatter.awk`, the reader the lint uses. It
  runs no program but `git`, `sh scripts/spec-lint.sh` and `awk`.
- It writes only into the output folder, and writes nothing into a spec, the index or a branch.
- It makes no network request, needs nothing beyond Python 3's standard library, and reads no
  environment variable for a secret.
- No absolute path appears in anything it prints or writes. An unexpected failure is reported by
  its type alone.
- The command stops, writes nothing and exits 1, naming the reason, when it is not run from the
  repo root, when the checkout has no commits, when the checkout is a shallow clone, when
  `scripts/spec-lint.sh` or `scripts/frontmatter.awk` is missing, and when the lint fails.
- With no spec files, the command still writes the page, which says there are no specs yet.

#### Acceptance Criteria:

- [ ] Run against a test repo, the command writes `index.html` and `stats.json` to the output
      folder, exits 0, and the page's sections are in the order the rules give.
- [ ] Every section of the page names its source and the time it was read, and the page prints its
      read time and commit.
- [ ] A test repo holding a spec the lint refuses stops the command with exit 1 and the lint's
      output, and no page or JSON file is written.
- [ ] Run outside the repo root, in a repo with no commits, in a shallow clone, and with
      `scripts/spec-lint.sh` missing, the command stops with exit 1 and writes nothing.
- [ ] A run changes no file outside the output folder.
- [ ] Run from a repo under a known absolute path, that path appears nowhere in the command's
      output, the page or the JSON file.
- [ ] The page holds no `<script>` and requests nothing from any host, and it sets its colours for
      both a light and a dark colour scheme.
- [ ] A test repo with no spec files still gets a page, and the command exits 0.

### FR-002: The repo numbers

#### Description:

**What happens.** The page shows three headline numbers read from the checkout: commits, specs, and
specs Completed. Each system has a box saying how many of its specs are Completed out of all its
specs, as "1/3 Completed", and is marked built when it has a Completed spec. The Not built section
lists each system that has specs and none Completed, as "specs only".

**Why.** These are the numbers that tell someone how far the repo has come, at a glance, before
they read a single spec.

**Rules.**

- A spec's status is its frontmatter `spec_status`, the one authority (SPEC-tooling-000 FR-001).
- A spec's system is the one its id names. The systems on the page are the systems the spec ids
  name, so a project that adds a system to its closed list gets its box with its first spec.
- Commits count every commit the checkout's history holds.
- Only a Completed spec makes its system's box built; an In Progress or Unproven spec does not.

#### Acceptance Criteria:

- [ ] A test repo built with a known number of commits and specs shows exactly those numbers, and
      the number of specs whose `spec_status` is Completed.
- [ ] Each box shows its system's Completed specs out of all its specs, as "1/1 Completed".
- [ ] A system with a Completed spec is marked built, and one whose furthest spec is In Progress or
      Unproven is not.
- [ ] Every system with specs and none Completed is in the Not built section as "specs only", and a
      system whose specs are all Completed is not.
- [ ] Two systems named only by spec ids each get a box, with no list of systems in the command.

### FR-003: The commit heatmap

#### Description:

**What happens.** The commits chart is a calendar, as on GitHub: one cell per day from the first
commit to the day the command is run, weeks as columns starting on Sunday, and a darker shade for
more commits. Hovering a cell shows the date and the number of commits.

**Why.** A calendar shows at a glance when work happened and how much, which a total cannot.

**Rules.**

- A commit's day is its author date, in the author's own time zone, and the chart says so.
- A day with no commits has a cell in the lightest shade, and its hover says 0 commits.
- There are five shades, the lightest for no commits.
- Every cell is in the page as it loads, with its hover text; no script draws the chart.

#### Acceptance Criteria:

- [ ] For a test repo with commits on three days across two weeks, the chart has one cell for every
      day from the first commit to the day the command is run, and the three days' hovers show
      their counts.
- [ ] A day with no commits has a cell in the lightest shade, whose hover says 0 commits.
- [ ] A day with more commits is never lighter than a day with fewer, and the chart uses five
      shades.
- [ ] A commit whose author date and commit date fall on different days is counted on its author
      date.

### FR-004: The page is a public GitHub Pages site

#### Description:

**What happens.** `.github/workflows/stats-pages.yml` runs on every push to `main` and by hand. It
checks out the whole history, fetches the pushed branches, runs the command into the runner's temp
folder, and uploads the page. A second job deploys it to GitHub Pages, and runs only when the
repository variable `STATS_PAGES` reads `on`. `.github/workflows/stats-test.yml` runs the tests in
`tests/stats/` on every PR and push to `main` that touches the command, its tests, the reader, the
lint or either workflow.

**Why.** The repo numbers are rebuilt on every merge, so they are never older than `main`. A new
project has not turned Pages on yet; building the page anyway shows a lint failure or a broken
command in the workflow, and deploying nothing keeps `main` green until the repo turns it on.

**Rules.**

- The site is public.
- Until `STATS_PAGES` reads `on`, the workflow builds the page and deploys nothing.
- The workflow checks out the whole history, so the commit count, the heatmap and the timeline are
  the repo's, not a shallow clone's.
- The workflow's checkout keeps no credentials on disk, and the build job asks for read access to
  the contents only.
- The page and the JSON file are never committed to a branch that holds the repo's source.
- A repo without GitHub Actions publishes the same page by hand: it runs the command, then pushes
  the output folder alone, with an empty `.nojekyll`, as the only content of a `gh-pages` branch,
  and points Pages at that branch.

#### Acceptance Criteria:

- [ ] The Pages workflow checks out with `fetch-depth: 0`, builds the page with
      `python3 scripts/stats/build_stats.py`, and its deploy job carries
      `if: vars.STATS_PAGES == 'on'`.
- [ ] The stats test workflow runs `python3 -m unittest discover -s tests/stats` on pull requests.
- [ ] The Pages workflow's header comment names the hand route: the command's output folder alone,
      with `.nojekyll`, pushed as a `gh-pages` branch.
- [ ] The workflow's build steps, run by hand on a clean full clone, produce the page and exit 0.
- [ ] `sh scripts/spec-lint.sh` and the tests in `tests/stats/` pass, and the command, run on the
      build branch rebased onto `main`, exits 0 and writes the page.

---

## Data Model

```python
# scripts/stats/build_stats.py — stats.json
Stats = {
    "read_at": str,          # ISO 8601, UTC
    "commit": str,           # short sha of HEAD
    "repo": {
        "source": str,       # "spec frontmatter in docs/specs, ... and git history"
        "read_at": str,
        "commits": int,
        "spec_count": int,
        "completed_count": int,
        "specs": list[Spec],                     # SPEC-tooling-002
        "systems": list[str],                    # from the ids
        "status_counts": dict[str, dict[str, int]],
        "completed_counts": dict[str, [int, int]],   # [Completed, all]
        "timeline": dict | None,                 # SPEC-tooling-002
        "heatmap": {"first_day": str, "last_day": str, "days": dict[str, int]},
    },
}
```

## API / Interface Contract

```
python3 scripts/stats/build_stats.py --out <dir>     # from the repo root
```

- Exit 0: `index.html` and `stats.json` written to `<dir>`.
- Exit 1: stopped, with the reason on stderr, and nothing written.

## Configuration / Environment

- `STATS_PAGES`, a repository variable: `on` turns the deploy on. Nothing else is read.

## File & Folder Structure

```
scripts/stats/build_stats.py          the command
tests/stats/test_build_stats.py       its tests (unittest)
.github/workflows/stats-pages.yml     builds the page and deploys it when STATS_PAGES is on
.github/workflows/stats-test.yml      runs tests/stats/
```

## Implementation Phases

### Phase 1: The command and the repo numbers

- Tests first, then the command's skeleton, the lint run and the stops, the page's sections in
  order, and the read-only and no-absolute-path guards (FR-001).
- The headline numbers, the boxes, Not built and the heatmap (FR-002, FR-003).

### Phase 2: Pages and the run

- The two workflows (FR-004).
- Add this spec's Evidence section, every line `not yet`, then set Unproven by a status merge.
- Rebase onto `main`, run the gates and the command as this spec's real run, and record it in the
  Evidence section.

## Evidence

- **Command:** `python3 -m unittest discover -s tests/stats && python3 scripts/stats/build_stats.py --out <dir> && sh scripts/publish-showcase.sh fork`, then the page fetched from https://alexbgurvi.ch/spec-driven-development-template/
- **Rebased onto:** 2348df4
- **Code:** 8d72bb9
- **Started:** 2026-11-30 22:12 UTC
- **Finished:** 2026-11-30 22:13 UTC
- **Result:** passed: 37 tests OK; the page written (6 specs, 66 commits, commit 8d72bb9); published to gh-pages and served with status 200, naming commit 8d72bb9
