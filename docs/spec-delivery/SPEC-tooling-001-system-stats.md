# Completed Spec — SPEC-tooling-001: System stats page

## What was completed?

This fork's version delivers a stats page that reads only the checkout:

- `scripts/stats/build_stats.py --out <dir>` writes `index.html` and `stats.json`, with Python 3's
  standard library alone. It runs `spec-lint` first and writes nothing when the lint fails.
- The page: an opening with the commit heatmap (author dates, five shades, no script), three
  headline numbers (commits, specs, specs Completed), one box per system named by the spec ids,
  Not built, and a glossary of the seven statuses. Every section names its source and read time.
- It stops, writing nothing, outside the repo root, with no commits, on a shallow clone, and when
  the lint or the reader is missing. No absolute path reaches its output.
- `.github/workflows/stats-pages.yml` builds the page on every push to `main` from the whole
  history and deploys it to GitHub Pages only when the repository variable `STATS_PAGES` reads
  `on`. `.github/workflows/stats-test.yml` runs `tests/stats/`.

### Deliberate deviations

- No lines-of-code or test counts, and no list of code folders: the page reads only the specs and
  `git`, so it works in any project. A box is marked built when its system has a Completed spec.

## What changed from earlier specs?

Nothing SPEC-tooling-000 delivered was edited.

## Verification

The real run is this spec's gates and the command, run on the build branch rebased onto `main`:
`spec-lint.sh`, `python3 -m unittest discover -s tests/stats` and
`python3 scripts/stats/build_stats.py --out <dir>`. Its record is the spec's Evidence section.
