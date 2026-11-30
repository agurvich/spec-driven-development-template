# Completed Spec — SPEC-tooling-000: What a spec is

## What was completed?

This fork's version delivers the form a spec takes in a repo scaffolded from the `spec-driven`
skill:

- `docs/process/` writes the lifecycle out by hand, one part per file:
  - `ownership.md`: the SDD Operator and its decisions, the table of owners, which document wins,
    where a ruling goes. Every part names its owner in its first lines.
  - `spec-lifecycle.md`: the seven statuses, the status merge on a status branch, the real run on
    the rebased build branch, the Evidence section, reopening, arcs.
  - `authoring-a-spec.md`: the id and the closed list of systems (`tooling`, and a project adds
    its own), what a spec file holds, the In Scope tags, What happens / Why / Rules,
    `(Ready merge)`, the one dependency key `depends_on`, the four-spec split, numbers only in the
    Evidence section.
  - `knowledge-layout.md` → *A spec's keys*: the frontmatter, the Planned stub, `branch`, and the
    generated `docs/specs/index.yaml`.
- `docs/templates/spec-template.md`: the frontmatter, the sections in order, the four tags, What
  happens / Why / Rules, `(Ready merge)`, and the Evidence section inside an HTML comment.
- `scripts/spec-lint.sh`: checks F1 to F28 and three warnings, listed by number in its header.
- `scripts/spec-lint-test.sh` and `tests/spec-lint/`: a failing and a silent case for each check.
  `.github/workflows/spec-lint.yml` runs the cases before the lint.
- SPEC-tooling-004 and SPEC-tooling-005 reserved as Planned stubs.

### Deliberate deviations

- A failure line names its file, line and rule, but not its F-number; the number lives in the
  header comment, and the cases are named by what they test.

## Who owns each file

Every file under `scripts/`, `docs/templates/` and `.github/workflows/`, beside its row of the table
in `docs/process/ownership.md`.

| File | Owning spec (row) |
|---|---|
| `scripts/spec-lint.sh`, `scripts/spec-lint-test.sh`, `.github/workflows/spec-lint.yml` | SPEC-tooling-000 (spec-lint) |
| `docs/templates/spec-template.md`, `docs/templates/spec-completion-template.md` | SPEC-tooling-000 (templates) |
| `scripts/stats/build_stats.py`, `.github/workflows/stats-pages.yml`, `.github/workflows/stats-test.yml` | SPEC-tooling-001, SPEC-tooling-002 (stats) |
| `docs/templates/evidence-template.md` | SPEC-tooling-003 (evidence) |
| `scripts/docs-lint.sh`, `scripts/docs-lint-test.sh` | SPEC-tooling-004 (docs-lint) |
| `scripts/pr-queue/PROTOCOL.md`, `scripts/pr-queue/install.sh`, `scripts/pr-queue/install-test.sh`, `scripts/pr-queue/pre-push`, `scripts/pr-queue/queue.sh`, `scripts/pr-queue-test.sh`, `docs/templates/multi-agent-briefing.md` | SPEC-tooling-005 (agents side by side) |
| `scripts/frontmatter.awk`, `scripts/gen-index.sh`, `.github/workflows/ci.yml.example` | SPEC-tooling-000 (every other tool) |

## What changed from earlier specs?

Nothing; this is the first spec.

## Verification

The real run is this spec's gates on the build branch rebased onto `main`: `spec-lint.sh`,
`spec-lint-test.sh`, `docs-lint.sh` and `docs-lint-test.sh`. Its record is the spec's Evidence
section.
