---
type: Spec
id: SPEC-tooling-002
title: "The stats page shows every status"
description: "The stats page shows every spec in its status, Blocked worked out, where each run stands and each spec's history, for anyone deciding what to look at next."
spec_status: Completed
depends_on: [SPEC-tooling-000, SPEC-tooling-001]
---

## Overview

The stats page (SPEC-tooling-001) lists every spec and charts each system's specs by status.
SPEC-tooling-000 defines seven statuses, the Evidence section and the `branch` key; this spec is how
the page shows them. Every spec is one row in the page's table and one piece of its system's bar. A
Ready spec whose `depends_on` names a spec that is not Completed shows as Blocked, worked out each
time the command runs and never written. An In Progress spec names its branch, and an Unproven spec
says where its real run stands, read from the Evidence section on its branch, and how far `main` has
moved since that run began. A timeline shows each spec's history on `main`: one track per spec, a
coloured stretch for each status it has held, and a closing mark where it became Completed.

## Scope

### In Scope

- NEW FEATURE: A Ready spec is shown as Blocked while any spec in its `depends_on` is not
  Completed, worked out each time the stats command runs (FR-001)
- DECISION: Blocked is never written. The stats command works it out and writes nothing back into
  the specs, the index or a branch (FR-001)
- DECISION: Every spec is its own row in the page's table and its own piece of its system's bar, a
  Planned stub included (FR-002)
- NEW FEATURE: The page shows where each In Progress and Unproven spec stands: its branch, its run's
  state, and how many merges `main` has gained since the run began (FR-003)
- FEATURE ENHANCEMENT: The command stops where `spec-lint` fails, and its JSON file carries every
  spec's shown status (FR-004)
- NEW FEATURE: A timeline of every spec's statuses on `main`, read from `main`'s history (FR-005)
- DECISION: A spec's track ends where it became Completed, at a closing mark; Completed takes up no
  stretch of its own (FR-005)
- DECISION: The timeline's legend lists the statuses in the order SPEC-tooling-000 FR-002 gives
  them (FR-005)

### Out of Scope

- What each status means, the Evidence section's lines, the status merge and the `spec-lint`
  checks. These are SPEC-tooling-000.
- Judging whether a passed run still holds once `main` has moved. The SDD Operator decides that;
  this spec only counts the merges.
- Anything the timeline could learn only from a branch not yet merged or from a session
  transcript, such as when a run started outside an Evidence section.

---

## Functional Requirements

### FR-001: Blocked is worked out

#### Description:

**What happens.** When the stats command reads the specs, it shows a Ready spec as Blocked if any
spec in its `depends_on` is not Completed, and lists those specs, in `depends_on` order, as what it
waits on: "Blocked: waits on SPEC-tooling-004, SPEC-tooling-005". A Ready spec whose `depends_on`
specs are all Completed, or whose `depends_on` is `[]`, shows as Ready.

**Why.** A written Blocked goes stale the moment the spec it waits on finishes, and someone has to
remember to flip it. Worked out from `depends_on` each time, it is right whenever the command runs,
and a spec unblocks itself the day the last spec it depends on is Completed.

**Rules.**

- `depends_on` is read from the spec's frontmatter, the one authority.
- A spec in `depends_on` that is Planned, Ready, In Progress or Unproven is not Completed, and
  blocks.
- Only a Ready spec is ever shown as Blocked. Planned, In Progress, Unproven and Completed show as
  they are written.
- Nothing is written back into a spec, the index or a branch.

#### Acceptance Criteria:

- [ ] A Ready spec whose `depends_on` lists one Completed spec and one Unproven spec shows as
      "Blocked: waits on" the Unproven one only.
- [ ] A Ready spec whose `depends_on` names a Planned spec shows as Blocked, waiting on it.
- [ ] A Ready spec whose `depends_on` specs are all Completed shows as Ready, and so does one whose
      `depends_on` is `[]`.
- [ ] An In Progress spec whose `depends_on` names a spec that is not Completed shows as In
      Progress, not Blocked.
- [ ] After the stats command runs, no spec file, no index and no branch in the checkout has
      changed.

### FR-002: Every spec is one row and one piece of a bar

#### Description:

**What happens.** Each spec file is one spec, a Planned stub included. The page's spec table lists
every spec with its id, system, title and shown status. The status chart has one bar per system, as
long as its spec count, stacked from the base as Completed, Unproven, In Progress, Ready, Blocked,
then Planned, and its legend lists those six in that order. The headline count, labelled "specs",
counts every spec, and each system's box counts its Completed specs against all its specs.

**Why.** Planned is a status like any other, and the stubs that hold it are the system's plan.
Counting them in the chart shows how much of each system is planned against how much is built, and
putting them in the one table lets a reader see every spec in one place.

**Rules.**

- A spec takes its status and title from its frontmatter.
- An Unproven or In Progress spec does not make its system built; only a Completed one does.
- A system with specs but none Completed is "specs only", including one whose specs are all Planned.

#### Acceptance Criteria:

- [ ] Given three specs and two Planned stubs, the table lists five specs, the two stubs shown as
      Planned with their titles.
- [ ] The chart's counts for each system and status match the specs, stacked from the base as
      Completed, Unproven, In Progress, Ready, Blocked, then Planned, and the legend shows those
      six in that order.
- [ ] A Ready spec that depends on two In Progress specs is counted in the Blocked part of its
      system's bar.
- [ ] The headline "specs" count and each system's box count Planned specs, as "1/3 Completed" for
      a system with one Completed spec, one Ready spec and one Planned stub.

### FR-003: Where each In Progress and Unproven spec stands

#### Description:

**What happens.** An In Progress spec's status names its branch, as "In Progress on
build-tooling-004". An Unproven spec's says where its run stands, read from the Evidence section on
the branch its `branch` key names:

- "Unproven: run not started on build-x";
- "Unproven: run underway on build-x since 2026-11-14";
- "Unproven: run passed on build-x on 2026-11-15, waiting to merge";
- "Unproven: run failed on build-x on 2026-11-15";
- "Unproven: run not readable on build-x: <reason>".

When the run has started and `main` has gained merges since the commit in its Rebased onto line, the
status adds how many after a semicolon, as "Unproven: run underway on build-x since 2026-11-14; main
has moved 4 merges since", and "1 merge" for one.

**Why.** An In Progress or Unproven spec's code and run are on its branch, not on `main`, so the
frontmatter on `main` says only which branch to look at; the run's state is read from there. A run's
evidence can expire once `main` moves, so the page says by how many merges. The published page sees
only branches that have been pushed; the command run in a local checkout sees local ones too.

**Rules.**

- The command reads the spec file on the branch without switching to it, and uses the pushed branch,
  `origin/<branch>`, when there is no local one. An example inside a code block or a comment is never
  read as the spec's Evidence section.
- The run state comes from the Evidence lines (SPEC-tooling-000 FR-003): all six `not yet` is not
  started; Command, Rebased onto, Code and Started filled in with Finished and Result `not yet` is
  underway; all six filled in with Result `passed:` or `failed:` is passed or failed. Any other
  combination, or a date not in the form `2026-11-14 09:12 UTC`, is "not readable".
- Nothing on a branch stops the command, since no lint guards a branch. The status reads "run not
  readable" with one of the reasons in the Data Model, and the command exits 0.
- "main has moved" counts the merges on HEAD's first-parent line since the Rebased onto commit. A
  Rebased onto commit that is not on that line is "not readable". The count is left off when it is
  zero, and when the run has not started.

#### Acceptance Criteria:

- [ ] An In Progress spec appears as "In Progress on" its branch.
- [ ] For an Unproven spec, the table shows "run not started", "run underway … since", "run passed …
      waiting to merge" and "run failed" as its branch's Evidence section moves through each state,
      and each is counted in the Unproven part of its system's bar.
- [ ] A fenced `## Evidence` example above the branch's real Evidence section is not read.
- [ ] The same spec reads its branch from `origin/<branch>` when no local branch has that name.
- [ ] A missing branch, a branch with no spec file, and a spec file with no Evidence section each
      show "run not readable" with its reason, and the command exits 0.
- [ ] A Result of `maybe`, a Started of `not yet` beside a Result of `passed:`, a date in another
      form, and a Rebased onto commit that is not on `main`'s first-parent line each show "run not
      readable" with its reason, and the command exits 0.
- [ ] When `main` gains two merges after the Rebased onto commit, the status adds "; main has moved
      2 merges since"; with one it reads "1 merge", and with none it adds nothing.

### FR-004: The command stops where the lint would, and says what it showed

#### Description:

**What happens.** The command runs `sh scripts/spec-lint.sh docs/specs` before it reads anything
else. When the lint fails, the command prints the lint's output, writes no page or JSON file, and
exits 1. The page's JSON file carries each spec's shown status, what a Blocked spec waits on, an In
Progress or Unproven spec's branch, and an Unproven spec's run state, its reason when not readable,
and its merges since Rebased onto.

**Why.** The page reads `main` and trusts it, and `spec-lint` keeps `main` honest. A command that
met a tree the lint refuses would be reading something that should not be on `main`, so it says so
and shows nothing. Running the lint itself, rather than a copy of its checks, means the page and the
lint never disagree about what passes.

**Rules.**

- The JSON file holds every spec in one list, `specs`, and the headline count is `spec_count`, the
  length of that list.
- A spec the lint passed whose frontmatter still does not read, or whose status the page cannot
  show, stops the command, naming the file.

#### Acceptance Criteria:

- [ ] A test repo holding a spec the real `spec-lint.sh` refuses stops the command with exit 1 and
      the lint's output, and writes no page or JSON file.
- [ ] The JSON file carries each spec's shown status, a Blocked spec's `waits_on`, an In Progress or
      Unproven spec's `branch`, and an Unproven spec's `run` with its state, reason and
      `main_moved`, with every spec in the one list.
- [ ] The command, run on the build branch rebased onto `main` with
      `python3 scripts/stats/build_stats.py --out <dir>`, exits 0, and its `spec_count` equals the
      number of spec files in `docs/specs/`.
- [ ] In that run, every Ready spec whose `depends_on` holds a spec that is not Completed shows as
      Blocked, and every Unproven spec shows where its run stands on its branch.

### FR-005: Each spec's history on a timeline

#### Description:

**What happens.** Below the spec table, a timeline gives each spec one track, grouped by system.
Along a date axis, a track has a coloured stretch for each status the spec has held, in the page's
status colours, and ends at a closing mark, a ✓ in the Completed colour, at the moment the spec
became Completed. A spec not yet Completed runs to the right edge, the commit the command runs on.
Hovering a stretch gives the spec, the status, its start and end in UTC, its days in that status
and the commit that set it, as "SPEC-tooling-004 In Progress, 2026-11-09 03:24 UTC to 2026-11-14
13:38 UTC: 5.4 days (set by 906304f)". An open stretch reads "since 2026-11-12 08:18 UTC: 2.3 days
so far", and the mark reads "SPEC-tooling-003 Completed, 2026-11-12 04:59 UTC (set by 516fba8)".

**Why.** The table says where each spec is; the timeline says how it got there and how long each
step took, which no single reading of `main` shows.

**Rules.**

- The command reads the first-parent history of the commit it runs on, the same line FR-003 counts
  merges on: the spec files' frontmatter at each first-parent commit, with `git` and the reader
  only. It writes nothing back, and reads no other branch and no transcript for the timeline. Run on
  a build branch, that branch's own commits are on the line.
- Only the state each first-parent commit leaves counts. A merge that brings In Progress and
  Completed for one spec shows Completed.
- A stretch shows the `spec_status` the spec's file held at that moment. A status outside the five
  `main` may hold, or a frontmatter the reader refuses, reads as the status before it, and as Ready
  where there is none before it.
- Blocked is worked out at each moment from the `depends_on` the spec held then and the status, at
  that moment, of each spec it names; a named spec with no file then is not Completed, so it blocks.
- Nothing read from history stops the command: the stops in FR-004 and SPEC-tooling-001 FR-001
  apply to the checkout as it stands.
- A merge's branch commits are those `git log --no-renames <merge>^1..<merge>^2` lists. Draft starts
  at the author date of the oldest of them that touches the spec's file, and ends at the merge that
  took the spec out of Planned, onto the line, or out of Completed. A spec whose spec branch has not
  merged has no Draft stretch; a Planned stub it holds still shows.
- A reopened spec's track is empty after its mark until its reopening Draft starts; then its
  statuses follow as before.
- A Draft never starts before the stretch it follows has begun, or before the ✓ it follows: one that
  would starts there instead. A stretch of no length is left out.
- Every stretch but Draft starts at its first-parent commit's committer date and carries that
  commit's seven-character sha; a Draft carries the author date and sha of the branch commit that
  started it. An open stretch's days run to the committer date of the commit the command runs on.
- The axis starts at the first first-parent commit that holds a spec file; a stretch that starts
  earlier is clipped to it.
- The legend lists the statuses in SPEC-tooling-000 FR-002's order, ending with the Completed mark.
  This is the order a spec meets them, which is not the chart's base-first stack (FR-002).
- Days are rounded half up to one decimal first: "under 0.1 days" below 0.1, one decimal below 10.0,
  and whole from 10.0.
- The JSON file carries each spec's stretches: status, start, end (none while open) and the commit
  that set it.

#### Acceptance Criteria:

- [ ] A spec that goes from a Planned stub through a spec branch to Ready, In Progress, Unproven and
      Completed shows Planned, Draft, Ready, In Progress and Unproven stretches, none overlapping,
      and a ✓ at its Completed merge, with nothing after the ✓.
- [ ] A spec whose spec branch has not merged shows only its Planned stretch, with no Draft.
- [ ] A merge that brings both In Progress and Completed for one spec shows the ✓ only.
- [ ] A run that fails shows as Unproven, then In Progress, then Unproven again, each at its own
      status merge.
- [ ] A Ready spec that depends on a spec Completed later shows Blocked up to that spec's ✓, and
      Ready after it.
- [ ] A status written on a build branch takes effect at the merge that brought it to the line, and
      a change that never reached the line is not shown.
- [ ] The legend lists the statuses in the order of SPEC-tooling-000 FR-002's table.
- [ ] Each stretch's hover gives its status, dates, days and commit; an open stretch reads "so far";
      the ✓'s hover has no day count.
- [ ] A stretch of one hour reads "under 0.1 days", one of 4.26 days "4.3 days", one of 9.96 days
      "10 days", and one of 12.4 days "12 days".
- [ ] A reopened spec's track is empty from its ✓ to its reopening Draft.
- [ ] The JSON file carries every spec's stretches, and after the command runs no file, no index and
      no branch has changed.

---

## Data Model

```
# scripts/stats/build_stats.py
WRITTEN = ("Planned", "Ready", "In Progress", "Unproven", "Completed")   # what main may hold
SHOWN = ("Completed", "Unproven", "In Progress", "Ready", "Blocked", "Planned")  # the chart, base first
LIFECYCLE = ("Planned", "Draft", "Blocked", "Ready", "In Progress", "Unproven", "Completed")  # legend
# a branch's spec file is read from <branch>, then origin/<branch>;
#   Evidence is read outside fenced blocks and HTML comments
RUN_REASONS = (                   # why an Unproven spec's run is "not readable"
  "branch not found",             # neither <branch> nor origin/<branch>
  "no spec file on the branch",
  "no Evidence section",
  "Evidence lines do not fit a run state",          # incl. a date in another form
  "rebased onto a commit not in main's history",    # not on HEAD's first-parent line, or unresolved
)

Spec {
  id: "SPEC-<system>-NNN"
  system: str
  title: str
  status: one of SHOWN            # Blocked worked out, never read from a file
  written: str                    # the spec_status in the file
  depends_on: list[str]
  waits_on: list[str]             # Blocked only: depends_on specs not Completed, in order
  branch: str | None              # In Progress and Unproven only
  run: Run | None                 # Unproven only, read from the branch
  history: list[Stretch]          # oldest first
}

Run {
  state: "not started" | "underway" | "passed" | "failed" | "not readable"
  reason: one of RUN_REASONS | None   # "not readable" only
  started: datetime | None
  finished: datetime | None
  main_moved: int | None          # merges on HEAD's first-parent line after Rebased onto
}

Stretch {
  status: one of SHOWN or "Draft" # Completed is a mark: start only, no end
  start: datetime                 # first-parent commit's committer date, UTC; Draft: author date
  end: datetime | None            # None while open
  commit: str                     # 7-character sha; Draft: the branch commit that started it
}
```

---

## File & Folder Structure

```
scripts/stats/build_stats.py           every spec, Blocked and run state worked out, the lint run,
                                       the timeline
tests/stats/test_build_stats.py        tests for FR-001 to FR-005, building test repos with
                                       branches, merges and origin/ refs
```

## Implementation Phases

### Phase 1: Blocked and every spec

- Tests first for FR-001 and FR-002, each with a red-proof twin where an assertion could stop biting
  (a Blocked that is never worked out, a Planned stub left out of the chart).
- Then every spec in one list, Blocked worked out, the six-part chart.

### Phase 2: Branches and runs

- Tests first for FR-003, building branches, merges and `origin/` refs in the test repo, with a
  red-proof twin for a moved `main` that is never counted.
- Then the branch read, the run state and the merge count.

### Phase 3: The timeline

- Tests first for FR-005, building a `main` with first-parent merges in the test repo, with a
  red-proof twin for a status change dated by its branch commit instead of its merge.
- Then the history read and the timeline.

### Phase 4: The stops and the run

- Tests first for FR-004's stop and JSON, then the lint run.
- Add this spec's Evidence section, every line `not yet`, then set Unproven by a status merge.
- Rebase onto `main`, run the gates, the tests in `tests/stats/` and the stats command above as this
  spec's real run, and record it in its Evidence section.

## Evidence

- **Command:** `python3 -m unittest discover -s tests/stats && sh scripts/publish-showcase.sh fork`, then the page fetched from https://alexbgurvi.ch/spec-driven-development-template/
- **Rebased onto:** 2348df4
- **Code:** 8d72bb9
- **Started:** 2026-11-30 22:12 UTC
- **Finished:** 2026-11-30 22:13 UTC
- **Result:** passed: 37 tests OK; the published page served with status 200, 12 specs at Completed, Unproven, In Progress, Ready, Blocked (worked out) and Planned, and an Unproven run read as underway from its branch
