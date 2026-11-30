# Completed Spec — SPEC-tooling-002: The stats page shows every status

## What was completed?

This fork's version delivers, in `scripts/stats/build_stats.py`:

- Every spec file, a Planned stub included, as one row of the spec table and one piece of a
  six-part status chart (Completed, Unproven, In Progress, Ready, Blocked, Planned, base first).
- Blocked worked out on every run from `depends_on`, as "Blocked: waits on …", and never written.
- An In Progress spec named with its branch. An Unproven spec's run state (not started, underway,
  passed, failed, or not readable with one of five reasons) read from the Evidence section on its
  branch, local or `origin/`, with the merges `main` has gained since Rebased onto.
- A timeline below the table: one track per spec, a stretch per status on HEAD's first-parent line,
  Draft dated from its spec branch's commits, a ✓ where it became Completed, hovers with dates, days
  and the commit.
- The command stops where `spec-lint` fails, by running it. The JSON carries each spec's shown
  status, `waits_on`, `branch`, `run` and `history`.
- Tests in `tests/stats/test_build_stats.py`.

### Deliberate deviations

- The command runs `spec-lint` rather than copying its checks, so the page and the lint cannot
  disagree about what passes.
- A shallow clone stops the command: its first-parent line is cut short, so the timeline would be
  wrong without saying so.
- "main has moved" counts HEAD's first-parent line: run on a build branch, it does not see merges
  that reached `main` after the branch was last rebased.

## What changed from earlier specs?

SPEC-tooling-001's spec table and status chart list every status this spec shows.

## Verification

The real run is this spec's gates and the stats command on the build branch rebased onto `main`, as
FR-004 gives it. Its record is the spec's Evidence section.
