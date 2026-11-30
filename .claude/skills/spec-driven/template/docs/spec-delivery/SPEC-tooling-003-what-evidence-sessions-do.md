# Completed Spec — SPEC-tooling-003: What evidence sessions do

## What was completed?

This fork's version delivers the rules and the form for evidence sessions:

- `docs/process/authoring-a-spec.md` ends with *What an evidence session does* (owner
  SPEC-tooling-003): the six kinds of work, the five labels, the rules on partial measurements,
  request counts and where kept files live, the doc's sections, ruling versus recommendation, and
  the order in which an evidence branch merges and a spec branch rebases.
- `docs/templates/evidence-template.md`: the header (Question, Date, `main` commit, Read, Asked by,
  Labels used), the label syntax, and the six sections, with "None." and "Nothing." for an empty
  rulings or *Unsettled* section.
- `docs/evidence/INDEX.md`: its intro and the table headed Entry, Question and Informed, empty in a
  new project.
- `docs/process/ownership.md` names this spec for all three.

### Deliberate deviations

- The rulings section is always present, reading "None." when a doc has no ruling, so every doc
  holds the same six sections.

## What changed from earlier specs?

SPEC-tooling-000's share of `authoring-a-spec.md` loses *What an evidence session does* to this
spec, which names it in its Scope.

## Verification

The real run is this spec's gates on the build branch rebased onto `main`: `spec-lint.sh` and
`docs-lint.sh`. Its record is the spec's Evidence section.
