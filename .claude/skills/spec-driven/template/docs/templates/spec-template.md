---
type: Spec
id: SPEC-XXX
title: "[Feature Name]"
description: "[Feature Name] in one sentence: what it delivers, and for whom."
spec_status: Draft
depends_on: []
---

<!--
  The frontmatter above is the ONE home of this spec's id, title, status and dependencies —
  never restate them in the body. id is SPEC-<system>-NNN (a system from the project's closed
  list, three digits) and equals the filename prefix. spec_status is Draft while the spec is
  written on its spec branch (spec-lint fails Draft, which is expected there), and Ready once
  the SDD Operator calls it ready; then In Progress, Unproven and Completed, each by a status
  merge. depends_on lists the specs this one builds on, e.g. [SPEC-tooling-003], or [] for
  none: its build starts only once each is Completed. While the spec is In Progress or
  Unproven, a status merge adds branch: <build branch>, and the Completed merge removes it. A
  spec in an arc adds two keys, arc: <slug> and arc_order: <n>. The subset and its rules:
  docs/process/knowledge-layout.md (Frontmatter); the statuses: docs/process/spec-lifecycle.md.
  After any change to it, run sh scripts/gen-index.sh.
-->

## Overview

One paragraph. What this feature does and why it exists. Focus on user/business intent —
no implementation detail here. Someone unfamiliar with the codebase should understand
the purpose after reading this section alone.

## Scope

### In Scope

- NEW FEATURE: behaviour that did not exist before
- FEATURE ENHANCEMENT: an existing behaviour extended
- REMOVAL: something this spec takes out
- DECISION: a choice this spec settles, with no new behaviour of its own

<!-- Every bullet opens with exactly one of these four tags (docs/process/authoring-a-spec.md). -->

### Out of Scope

- Explicit exclusions — things that are related but intentionally deferred
- Call out anything an implementer might reasonably assume is included but isn't

---

## Functional Requirements

<!--
  One FR per discrete behavior. Keep them granular enough that each one
  maps to a single unit of testable work. Use sequential IDs so you can
  reference them in prompts: "implement FR-001 through FR-003 only."

  Size: aim for 3-6 FRs. Past 8, propose a split into a second spec and
  record the pair as an arc (arc and arc_order in both specs' frontmatter) - don't
  grow this one. The second spec restarts at FR-001; IDs are spec-local.

  spec-lint WARNS above 8 rather than failing, because a genuinely
  indivisible spec may sit above the line. If yours does, say so in one
  line under Scope > In Scope; the count is a warning, and the SDD Operator
  decides whether and where to split.

  Each FR's description is What happens / Why / Rules, from the outside, never
  as a change from what exists. A criterion is met at the spec's Completed
  merge, unless it opens with (Ready merge): then it is met at the merge that
  brings the spec to main as Ready.
-->

### FR-001: [Requirement Name]

#### Description:

**What happens.** What the system does, from the outside.

**Why.** Why it exists.

**Rules.**

- The rules that decide each case.

#### Acceptance Criteria:

- [ ] Testable condition written from the user/caller's perspective
- [ ] Each criterion is a binary pass/fail — no ambiguous language
- [ ] Cover the happy path, error path, and any edge cases
- [ ] (Ready merge) A criterion met at the merge that brings the spec to main as Ready, not at its
      Completed merge; delete this line if none is

### FR-002: [Requirement Name]

#### Description:

What the system must do.

#### Acceptance Criteria:

- [ ] Testable condition written from the user/caller's perspective
- [ ] Each criterion is a binary pass/fail — no ambiguous language
- [ ] Cover the happy path, error path, and any edge cases

<!-- Add more FRs as needed -->

---

## Data Model

<!--
  Use language-native types or pseudocode — not prose. Explicit shapes
  produce much better-typed output. Note the target path for the final types.
-->

```
// path/to/types
ExampleItem {
  id: string
  // ...
}
```

---

## API / Interface Contract

<!--
  For functions, classes, hooks, or component props — show the signature and
  a concrete usage example. Skip this section if FR acceptance criteria
  already cover it fully.
-->

```
functionName(param: Type, optionalParam?: Type) -> Result<ReturnType>

// Example call
result = functionName("value")
```

## Configuration / Environment

<!--
  List any new config keys, env vars, or settings this spec introduces.
  Delete this section if none.
-->

## File & Folder Structure

<!--
  Show the exact paths that should exist after this spec is complete, so the
  implementer knows where things go without guessing.
-->

```
src/
└── [feature]/
    ├── ...
    └── ...
```

## Implementation Phases

<!--
  Break work into phases that map to discrete, reviewable units. Each phase
  should be completable in one session. Do NOT write per-phase checkpoints
  here — when this spec is picked up for build, the implementing session
  generates an implementation plan and validates it against this spec before
  writing code (see docs/process/session-rhythm.md). The phases below are the input to
  that plan. Every spec ends with a phase that runs its real run
  (docs/process/spec-lifecycle.md, The real run).
-->

### Phase 1: [Name — e.g. "Data layer and types"]

- Task 1
- Task 2
- Task 3

### Phase 2: [Name — e.g. "Behavior and state"]

- Task 1
- Task 2

<!--
  The build branch removes this comment and the comment markers around the
  section below, every line reading not yet, before the session sets Unproven
  (docs/process/spec-lifecycle.md, The real run). A spec drafted from this
  template has no Evidence section until its build.

## Evidence

- **Command:** not yet
- **Rebased onto:** not yet
- **Code:** not yet
- **Started:** not yet
- **Finished:** not yet
- **Result:** not yet
-->
