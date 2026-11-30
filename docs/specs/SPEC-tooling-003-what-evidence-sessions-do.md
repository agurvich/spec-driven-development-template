---
type: Spec
id: SPEC-tooling-003
title: "What evidence sessions do"
description: "What an evidence session does, the doc it writes and how a spec uses it, for every session that gathers facts before a spec is written."
spec_status: Completed
depends_on: [SPEC-tooling-000]
---

## Overview

An evidence session finds out what a spec needs to know before the spec is written. What it learns
is the evidence that informs the spec; the spec's own Evidence section is a separate record, of its
real run (SPEC-tooling-000 FR-003).

An evidence session takes a question a spec will have to answer and finds out what is true: from
the data, from a source it opens for the first time, from the repo, from a tool it tries. It writes
what it found in one doc in `docs/evidence/`, in a fixed set of sections, so the session that writes
the spec finds the conclusion, the facts behind it, and what is still open in the same place every
time. The spec decides, and cites the doc. A ruling is a decision the SDD Operator makes while the
session runs; anything else the session concludes is its recommendation.

## Scope

### In Scope

- NEW FEATURE: The kinds of work an evidence session does, and how each fact it reports is backed
  and labelled (FR-001)
- NEW FEATURE: An evidence doc template, and one index row for each doc (FR-002)
- DECISION: The evidence describes, the spec decides, and the spec cites the evidence from its own
  tree (FR-003)
- DECISION: This spec owns `authoring-a-spec.md`'s *What an evidence session does*,
  `docs/templates/evidence-template.md` and `docs/evidence/INDEX.md` (FR-001, FR-002)

### Out of Scope

- Moving a ruling made in an evidence session into the spec it shapes. The session that writes that
  spec does this when it writes it.
- The spec's own Evidence section, the record of its real run. That is SPEC-tooling-000.
- Any project's own evidence docs and what they found.

---

## Functional Requirements

### FR-001: What an evidence session does

#### Description:

**What happens.** An evidence session starts from a question a spec will have to answer, and does
whichever of these the question needs:

- **A first look at a source.** For a source the repo has not read before, it makes the first
  requests to its API or opens its first files, and works out what one record holds. It then
  compares what came back with the data model the specs on `main` define: which fields match one
  the model already has, which have none yet, and which disagree with one.
- **Measuring the data we hold**, at full scale, before a rule depends on the answer. Before a spec
  designs on top of a table, it compares what the table keeps with what its source delivers, and
  asks what a consumer will read from it.
- **Listing what exists**: tables, files, specs and rules, and where each one lives. A rule found in
  existing code is listed as a fact about the code.
- **A spike**: trying a tool, a library or a host on a small case, and recording what it did, how
  long it took and what it cost.
- **Reading a source's own code and documents**, and checking what we assume about the source
  against them.
- **Planning a family of specs**: which specs a system needs, in what order, and what each one
  would hold.

Every fact the doc reports carries one label:

| Label | What it means |
|---|---|
| Measured | Someone ran it. The query or script is in `docs/evidence/queries/` with its output, or the one-line command is quoted beside the number. |
| Read | Found in the repo, or in a source's own document or page, cited by file and line or by address. |
| Reasoned | Worked out from other facts. |
| Estimate | A number nobody has observed, with what it was estimated from. |
| From memory | Recalled by the session, with nothing run or read behind it. |

The SDD Operator's words are quoted as said, with the date and the place they were said.

**Why.** Most rework on a spec comes from a rule written against data nobody looked at, or a source
nobody had opened. A label tells the session writing the spec how far each fact can be leaned on.

**Rules.**

- A measurement taken on part of the data says which part, and why, beside its number.
- Requests to a source are counted against that source's own limit, and the doc says how many it
  used. Each request and what came back, with keys and signatures left out, is kept in
  `docs/evidence/queries/<doc name>/`.
- Everything the session keeps lives under `docs/evidence/`, apart from a file a spec on `main`
  names as kept by an evidence session.
- What a doc cites, a reader can open: a file on `main`, a public page, or a quote kept in the doc.

#### Acceptance Criteria:

- [ ] `docs/process/authoring-a-spec.md` → *What an evidence session does*, which opens by naming
      SPEC-tooling-003, states the kinds of work an evidence session does, the five labels and what
      each means, and this FR's rules.
- [ ] `docs/process/ownership.md`'s table of owners names SPEC-tooling-003 for that part, for
      `docs/templates/evidence-template.md` and for `docs/evidence/INDEX.md`.

### FR-002: The evidence doc

#### Description:

**What happens.** Each question is one doc, `docs/evidence/<name>.md`, written from
`docs/templates/evidence-template.md`. The doc holds, in this order:

- **Its header**: the question, the date, the `main` commit, the data or sources it read, who asked,
  and the labels it uses.
- **`## Why we looked`**: what the question is for, and the spec or decision waiting on it.
- **`## Conclusion`**: the answer, leading with any fact that changes a design.
- **The facts**, under headings of their own, each with its label.
- **`## The SDD Operator's rulings`**: each one quoted, with its date, where it was said, and the
  spec it shapes, or "None.".
- **`## Unsettled`**: each point the evidence leaves open, with an owner and the decision that will
  settle it (`completion-ritual.md` → *Anti-regrowth & doc hygiene*), or "Nothing.".
- **`## What this informed`**: each spec and FR, or each ruling, the doc informed, filled in as each
  one lands, or "Nothing yet; input to" and what the doc is for.

When a later measurement or doc replaces an earlier one, the later one names the earlier, with both
dates.

`docs/evidence/INDEX.md` holds one row for each doc: Entry, Question and Informed. Informed repeats
the doc's *What this informed*.

**Why.** The session writing a spec reads a doc in the same order every time: why it exists, what it
concluded, the facts behind it, and what is still open and who owns it. The index lets a reader find
the doc for a question, and see which spec each doc fed.

**Rules.**

- An owner in *Unsettled* is a spec id with a file in `docs/specs/`, a Planned stub included, or the
  SDD Operator, never a session.
- A doc's numbers are true of the data it names on the date it gives, and are never updated in
  place: a re-measurement is a new section or doc.

#### Acceptance Criteria:

- [ ] `docs/templates/evidence-template.md` names SPEC-tooling-003 as its owner and holds the header,
      with the five labels, and the six sections above, in that order.
- [ ] `docs/evidence/INDEX.md` names SPEC-tooling-003 as its owner, points to *What an evidence
      session does* and the template, and holds a table headed Entry, Question and Informed, with one
      row for each `.md` file directly in `docs/evidence/` other than `INDEX.md`.
- [ ] `docs/process/authoring-a-spec.md` → *What an evidence session does* names the doc's sections
      in the order above and says the index's Informed cell repeats the doc's *What this informed*.

### FR-003: From evidence to spec

#### Description:

**What happens.** An evidence doc describes what is, and the options for answering a question, with
what each would cost. The session may recommend one of them, and a table or requirement it drafts is
one of the options. The spec decides each table, column, rule and name, and cites the evidence doc
that informed it by its path.

The spec cites evidence from its own tree. When a separate evidence session gathers it, that
session's branch goes through the diff review every diff gets (`reviewer-contract.md`), and merges to
`main`; the spec branch is then rebased onto `main`. When the session writing the spec gathers it
itself, the doc travels on the spec branch and is read by the spec's reviewer.

**Why.** The spec is where a decision is reviewed and called ready, so the system is defined in one
place. The evidence is why each decision is a good one, and it stays readable from `main` long after
the session that gathered it is archived.

**Rules.**

- A doc that reads as a definition is reworded by the next session that reads it: its conclusion
  becomes a recommendation, its drafted tables become options, and its rulings stay quoted.

#### Acceptance Criteria:

- [ ] `docs/process/authoring-a-spec.md` → *What an evidence session does* states that the evidence
      describes and the spec decides, the difference between a ruling and a recommendation, and the
      order in which a separate evidence branch merges and the spec branch rebases.
- [ ] `sh scripts/spec-lint.sh` and `sh scripts/docs-lint.sh` pass on the build branch rebased onto
      `main`.

---

## File & Folder Structure

```
docs/process/authoring-a-spec.md       What an evidence session does, at the end of the part
docs/process/ownership.md              this spec's row in the table of owners
docs/templates/evidence-template.md    the header, the labels, six sections
docs/evidence/INDEX.md                 the intro, and a row for every doc
docs/evidence/queries/                 the queries and requests behind Measured numbers
```

## Implementation Phases

### Phase 1: The rules and the template

- Write *What an evidence session does* at the end of `authoring-a-spec.md`, and add this spec's
  row to the table of owners.
- Write `docs/templates/evidence-template.md` and the intro of `docs/evidence/INDEX.md`.

### Phase 2: The run

- Add this spec's Evidence section, every line `not yet`, then set Unproven by a status merge.
- Rebase onto `main`, run the gates as this spec's real run, and record it in the Evidence section.

## Evidence

- **Command:** `sh scripts/spec-lint.sh docs/specs && sh scripts/docs-lint.sh`
- **Rebased onto:** 2348df4
- **Code:** 8d72bb9
- **Started:** 2026-11-30 22:12 UTC
- **Finished:** 2026-11-30 22:12 UTC
- **Result:** passed: spec-lint 0 file(s) failed, 0 warning(s); docs-lint ok
