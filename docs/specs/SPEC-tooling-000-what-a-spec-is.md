---
type: Spec
id: SPEC-tooling-000
title: "What a spec is"
description: "What a spec is, the seven statuses it moves through, what its file holds and who owns each rule, for every session that writes, builds or reads a spec."
spec_status: Completed
depends_on: []
---

## Overview

A spec is how work enters a repo run this way. It names one system, and it moves through a fixed
list of statuses: from a number set aside for it, through writing and building, to Completed once a
real run has proved it. The spec keeps the record of that run. This spec says what a spec is, what
each status means, how a spec moves from one to the next, and what a spec file holds.

The process the repo works by is written out in `docs/process/`, one file per part, condensed in
`CLAUDE.md`, and held in place by tools: `spec-lint`, `docs-lint`, the PR queue and the stats page.
Each rule and each tool belongs to a spec, and the spec is where it is decided. `docs/process/` is
the method written out in full, and each part names the spec that owns it. `CLAUDE.md` is the part
every session loads. When they disagree, a Completed owning spec wins. A ruling the SDD Operator
makes about how we work goes into the spec that owns it, not only into a session's notes. The SDD
Operator is whoever holds the decisions that spec-driven development (SDD) leaves to its owner, a
person or an agent; every other decision an agent makes on its own.

This spec owns `spec-lint`, its test and its fixtures, the spec template and the delivery-doc
template, and every tool, template and part of `docs/process/` that no other tooling spec names.

## Scope

### In Scope

- NEW FEATURE: A spec is an id of the form `SPEC-<system>-NNN`, with a system from a closed list,
  and its file, which holds frontmatter and a fixed set of sections (FR-001)
- DECISION: Two systems that need each other make four specs, two in each: the spec in each that
  needs nothing from the other, built first, then the spec in one system that needs the other, then
  the spec in the other that needs it (FR-001)
- DECISION: A system is built once it has a Completed spec (FR-001)
- NEW FEATURE: Seven statuses, each with one meaning, and the lifecycle a spec moves through
  (FR-002)
- DECISION: Planned means a number is reserved. A Planned spec is a stub file that holds only its
  frontmatter (FR-002)
- DECISION: Ready means the spec is done and the SDD Operator has called it ready. The commit that
  sets Ready is the one that merges (FR-002)
- DECISION: Draft lives only on the spec branch that writes the spec, so `main` never holds a Draft
  (FR-002)
- DECISION: Blocked is never written. It is worked out from `depends_on` by whatever reads the
  specs, and a spec unblocks the specs that depend on it only once it is Completed (FR-002)
- DECISION: A spec's real run happens on its build branch, after that branch is rebased onto
  `main`, and the branch merges only if the run passes (FR-002)
- DECISION: Unproven means a spec's build is done and reviewed, and it waits on its real run, or
  that run is underway (FR-002)
- DECISION: A real run works only from what its command has landed: the first starts with nothing
  landed, and a later run carries on from what earlier real runs of the same command landed (FR-002)
- NEW FEATURE: Each spec file holds an Evidence section, written on its build branch, that records
  its run (FR-003)
- NEW FEATURE: `main` reads a spec's In Progress or Unproven status from a status merge, a commit
  that changes only `spec_status`, `branch` and the regenerated index (FR-003)
- DECISION: A spec has one dependency key, `depends_on`, which means "builds on" (FR-003)
- DECISION: No spec judges whether a passed run still holds once `main` has moved. The SDD Operator
  decides, from the count of merges (FR-002)
- DECISION: Every tool belongs to a spec. A table says which spec owns each tool and each part of
  `docs/process/`, and SPEC-tooling-000 owns whatever no other tooling spec names (FR-004)
- DECISION: The decisions SDD leaves to its owner belong to a role, the SDD Operator, a person or
  an agent; an agent makes every other decision on its own (FR-004)
- DECISION: `docs/process/` and `CLAUDE.md` are written by hand, not generated from the specs. A
  Completed owning spec wins over `docs/process/`, which wins over `CLAUDE.md` (FR-004)
- DECISION: An acceptance criterion is met at the spec's Completed merge unless it opens with
  `(Ready merge)`, met when the spec reaches `main` as Ready (FR-001, FR-005)
- DECISION: `docs-lint` and its test are their own spec, SPEC-tooling-004. How agents work side by
  side, with the PR queue as one of its rules, is SPEC-tooling-005. What an evidence session does
  is SPEC-tooling-003 (FR-004)
- NEW FEATURE: `spec-lint` holds specs to the rules FR-005 numbers F1 to F31, and its test holds a
  failing and a silent case for each (FR-005)

### Out of Scope

- What the stats page shows for each status: working out Blocked, and where an Unproven spec's run
  stands. That is SPEC-tooling-002.
- What `docs-lint` checks, and how it is tested. That is SPEC-tooling-004.
- What an evidence session does to inform spec writing. That is SPEC-tooling-003.
- How several sessions work at once: who merges, the PR queue and the session brief. That is
  SPEC-tooling-005.
- A history of when each spec changed status, beyond what `git log` holds.
- The systems a project adds to the closed list, and their specs.

---

## Functional Requirements

### FR-001: A spec, its system and its sections

#### Description:

**What happens.** A spec is an id of the form `SPEC-<system>-NNN`: the system written out in lower
case, then a three-digit number counted from 001 within that system. A system's number 000 is the
spec that defines the rest of that system, and comes before every other in it: SPEC-tooling-000,
this spec, defines specs. The id belongs to exactly one system, from a closed list:

| System | What it builds |
|---|---|
| `tooling` | the repo's own process: the rules a spec moves by, and the tools that hold them or show them |

A project adds a row per system it builds, with what it builds and what it never touches, and the
same name to `SYSTEMS` at the top of `scripts/spec-lint.sh`. The list is the SDD Operator's call.

A spec is its file, `docs/specs/SPEC-<system>-NNN-<name>.md`, written from
`docs/templates/spec-template.md`. It holds, in this order:

- its frontmatter: `type`, `id`, `title`, `description`, `spec_status` and `depends_on`, and
  `branch` while it is In Progress or Unproven (FR-003). A Planned spec holds nothing else;
- `## Overview`: what the thing is for and what it holds;
- `## Scope`, with `### In Scope`, each bullet opening with exactly one of `NEW FEATURE:`,
  `FEATURE ENHANCEMENT:`, `REMOVAL:` or `DECISION:`, and `### Out of Scope`;
- `## Functional Requirements`, each FR described as What happens, Why and Rules, with its
  acceptance criteria. A criterion is met at the spec's Completed merge, unless it opens with
  `(Ready merge)`: then it is met at the merge that brings the spec to `main` as Ready;
- `## Implementation Phases`;
- `## Evidence`, last, once its build has begun (FR-003).

Between Functional Requirements and Implementation Phases a spec may hold optional implementation
details, where they help the builder: a Data Model, an Interface Contract, a Configuration section
and a File & Folder Structure. It never holds an Open Questions or a Checkpoint section.

`docs/specs/index.yaml` lists every spec, generated from the frontmatter by
`sh scripts/gen-index.sh` and never edited by hand.

A system is built once it has a Completed spec.

A requirement that spans two systems is a spec in each. When the two systems need each other, it is
four specs, two in each system, each with its own number. In systems A and B:

| Spec | What it holds | depends_on |
|---|---|---|
| `SPEC-<A>-<X>` | what system A needs, and nothing from system B | nothing in system B |
| `SPEC-<B>-<Y>` | what system B needs, and nothing from system A | nothing in system A |
| `SPEC-<A>-<X+1>` | what system A needs from system B | `SPEC-<A>-<X>` and `SPEC-<B>-<Y>` |
| `SPEC-<B>-<Y+1>` | what system B needs from system A | `SPEC-<B>-<Y>`, and `SPEC-<A>-<X>`, `SPEC-<A>-<X+1>` or both |

`SPEC-<A>-<X>` and `SPEC-<B>-<Y>` are built first, in either order or side by side;
`SPEC-<A>-<X+1>` next, and `SPEC-<B>-<Y+1>` last.

**Why.** Every other rule is about specs: the lint checks them, the stats page lists them, a session
builds them. Saying once what a spec is, and which system it belongs to, lets every reader count the
same thing. One system per spec keeps each spec about one thing. Two systems that need each other
would otherwise make two specs that each wait for the other, and neither could be built first.

**Rules.**

- One id is one spec. A spec file's name opens with its id, and its `id` key repeats it. Two files
  never carry the same id.
- The frontmatter is the one home of a spec's id, title, status and dependencies. The body holds no
  bold header line and no `# ` title line.
- A spec names another spec anywhere in its text by its full id. Every id it names is a spec file;
  a Planned stub counts.
- Of the four, `SPEC-<A>-<X>` and `SPEC-<B>-<Y>` name nothing in the other system, even in prose.
  `SPEC-<A>-<X+1>` never depends on `SPEC-<B>-<Y+1>`, so the four never wait on each other in a
  loop.
- A tooling spec either constrains the process (a rule, a lint, a hook, a template), or provides a
  tool that shows its state, or both. Every other system's specs constrain code.

#### Acceptance Criteria:

- [ ] `docs/process/authoring-a-spec.md` states the id form, the closed list of systems with
      `tooling` and the sentence saying a project adds its own, what a tooling spec is, and the
      sections a spec file holds, in the order above.
- [ ] `docs/process/authoring-a-spec.md` states the four-spec split for two systems that need each
      other: what each of the four holds, what each depends on, and the order they are built in.
- [ ] `docs/process/knowledge-layout.md` → *A spec's keys* lists `type`, `id`, `title`,
      `description`, `spec_status`, `depends_on`, `branch`, `arc` and `arc_order`, and says a
      Planned spec is a stub holding only its frontmatter.
- [ ] The spec template holds the frontmatter keys and every section listed above, in that order,
      with the four In Scope tags, the What happens, Why and Rules headings in its FR, and the
      sentence saying a criterion is met at the Completed merge unless it opens with
      `(Ready merge)`.
- [ ] `SYSTEMS` in `scripts/spec-lint.sh` reads `tooling`.

### FR-002: Seven statuses, one lifecycle

#### Description:

**What happens.** A spec moves through these statuses, in this order:

| Status | What it means | Recorded on `main` | Recorded on its own branch |
|---|---|---|---|
| Planned* | A number is reserved. The spec is a stub file holding only its frontmatter. | The stub, from the merge that reserves the number | No branch yet |
| Draft | The spec is being written and reviewed on its spec branch. | Not recorded: `main` says Planned, or has no file | `spec_status: Draft`, on the spec branch |
| Blocked | A Ready spec whose `depends_on` names a spec not yet Completed. | Not recorded: `main` says Ready, and whatever reads it works out Blocked | Not recorded |
| Ready* | The spec is done and the SDD Operator has called it ready. | `spec_status: Ready`, from the merge of its spec branch | Set on the spec branch for that merge |
| In Progress* | A session is building it on its build branch. | `spec_status` and `branch`, from a status merge | Taken from `main` when the build branch rebases |
| Unproven* | Its build is done and reviewed; its real run is waiting to start or underway on its build branch. | `spec_status` and `branch`, from a status merge | Taken from `main` when the build branch rebases |
| Completed* | Its run passed, and its build branch merged with that evidence and its delivery doc. | `spec_status: Completed`, from the merge of its build branch | Set on the build branch for that merge, which also removes `branch` |

\* The status reaches `main` by a merge.

Every spec has a real run: the run its acceptance criteria name, and where they name none, its
gates. For a spec that provides a command, it is that command run the way it is run for real, in the
invocations the spec promises and no more. For a tooling spec it is its gates, and the command it
provides where it provides one.

**Why.** A reserved number and a reviewed spec waiting for its build are different things: a session
may build one and not the other. A spec being built and a spec whose build is finished and only
waits on its run are different too, and a reader deciding what to look at next needs to tell them
apart. Running on the build branch before the merge means `main` holds only code that has passed its
own run, and a spec's evidence and the code it proves arrive together.

**Rules.**

- On `main`, a spec is in exactly one of these five states, and any other fails `spec-lint`
  (FR-005):

  | The spec is | Its file on `main` |
  |---|---|
  | Planned | frontmatter only, `spec_status: Planned`, no `branch` |
  | Ready | `spec_status: Ready`, no `branch` |
  | In Progress | `spec_status: In Progress`, with `branch` naming its build branch |
  | Unproven | `spec_status: Unproven`, with `branch`; its Evidence section and delivery doc are on the build branch |
  | Completed | `spec_status: Completed`, no `branch`, and an Evidence section whose Result begins `passed:` |

- A spec is born Draft on its spec branch. It goes to a fresh-context reviewer, then a voice pass,
  whose every edit is applied, then to the SDD Operator. When the SDD Operator calls it ready, the
  session sets Ready and regenerates the index, and that is the state that merges. A Planned spec's
  body arrives in that same merge, with the spec's superseded markers on earlier specs and every
  edit its `(Ready merge)` criteria name. Its other criteria are met at its Completed merge; a
  status merge meets none.
- A spec can start only once every spec in its `depends_on` is Completed. Until then it is Blocked,
  and the stats page shows it so (SPEC-tooling-002).
- Ready does not start a build. Starting one takes the SDD Operator's go-ahead, and which build
  starts while another waits is the SDD Operator's call.
- When a build starts, the session sets In Progress on `main` by a status merge (FR-003). Only an
  In Progress spec counts as being built. An Unproven spec is waiting on its run, so the next spec
  may start while one is Unproven.
- A real run proves what the command does on its own, so it works only from what the command itself
  has landed. A spec's first real run starts with nothing landed. A later run carries on from what
  earlier real runs of the same command landed, and that counts as a real run; what they landed is
  kept, not cleared to start over. Anything else on disk proves nothing. A loop written by hand
  around the command does not count.
- When the build's diff reviews have passed, the session sets Unproven on `main` by a status merge,
  rebases its build branch onto `main`, and starts the spec's real run on the build branch. The
  reviewed diff already holds the delivery doc and every completion edit, so the commits after the
  run change only the Evidence section's run lines and the status.
- When the run passes, the build branch merges into `main`, and that merge sets Completed and
  carries the Evidence section and the delivery doc.
- When the run fails, the session sets In Progress again by a status merge, fixes the code on the
  branch, and puts its diff back through review; it then sets Unproven, rebases onto `main`, and
  starts the run again.
- A session whose run passed while `main` moved tells the SDD Operator how many merges `main` has
  gained since the commit in Rebased onto before it requests the merge, and the SDD Operator decides
  whether the run is repeated.
- A Completed spec changes status only when the SDD Operator reopens it. A reopened spec goes back
  to Draft on a spec branch, keeps its Evidence section until its next Completed merge replaces it,
  and comes back through the same gates.
- A merge that changes only spec or doc text gets the local `spec-lint` and `docs-lint` before it
  merges, and no CI watch after it.

#### Acceptance Criteria:

- [ ] `docs/process/spec-lifecycle.md` lists the seven statuses with the meanings and places in the
      table above, and says a spec can start only once every spec in its `depends_on` is Completed,
      that starting a build takes the SDD Operator's go-ahead, and that an Unproven spec is waiting
      on its run, not being built, so the next spec may start.
- [ ] `docs/process/spec-lifecycle.md` → *The real run* says what a real run is for a spec that
      provides a command and for a tooling spec, that the first starts with nothing landed, that a
      later run of the same command keeping what earlier runs landed is a real run, that the run
      happens on the build branch after it is rebased onto `main`, and that the branch merges only
      once the run has passed.
- [ ] `docs/process/spec-lifecycle.md` says what a session does when the run fails, states the rule
      for a run that passed while `main` moved, says a Draft goes to a fresh-context reviewer, then a
      voice pass, then the SDD Operator, in that order, and says a reopened spec goes back to Draft
      keeping its Evidence section until its next Completed merge.
- [ ] No line of `docs/process/`, `CLAUDE.md` or the spec template says a spec's code may merge
      before its real run, and every "Draft" in them means a spec on its spec branch.
- [ ] The spec template's frontmatter comment names Draft, Ready, In Progress, Unproven and
      Completed, and says Blocked is never written.
- [ ] `docs/process/completion-ritual.md` step 1 says every spec is set Completed in the commit that
      records a passed run.

### FR-003: Each spec carries its own evidence

#### Description:

**What happens.** A spec's build gives its file an Evidence section, its last `##` section:

```
## Evidence

- **Command:** `sh scripts/spec-lint.sh && sh scripts/spec-lint-test.sh`
- **Rebased onto:** 4f2c9e1 (the `main` commit the build branch sat on when the run began)
- **Code:** 8a71d03 (the build branch commit the run ran)
- **Started:** 2026-11-14 09:12 UTC
- **Finished:** 2026-11-14 09:13 UTC
- **Result:** passed: 0 files failed, 0 warnings; 140 cases passed
```

The build branch adds the section, every line reading `not yet`, before the session sets Unproven.
When the run starts, the session fills in Command, Rebased onto, Code and Started, leaves Finished
and Result `not yet`, and commits that on its own. When the run ends, it fills in Finished and
Result, and commits those with the run's numbers. Result reads `not yet`, or begins `passed:` or
`failed:` followed by the numbers that decide it.

A status merge is a merge to `main` that sets a spec's status. Ready's is the merge of the spec
branch, and Completed's is the merge of the build branch. While a spec's code is on its build
branch, `main` reads its In Progress or Unproven status from a status merge of its own: a commit
that changes only the spec's `spec_status`, a `branch` key naming the build branch by its short
name, and the regenerated `docs/specs/index.yaml`. The session makes it on a status branch, cut from
`main` for that one merge, once when the build starts (In Progress), each time a run is about to
start (Unproven), and after a failed run (In Progress again). The build branch never edits those
keys itself; it takes them by rebasing onto `main`. The merge that sets Completed is the exception:
it sets Completed and removes `branch`.

A spec has one dependency key, `depends_on`: the specs whose code it needs, which it builds on. Its
build starts only once each is Completed.

**Why.** A spec's evidence belongs with the spec, and nobody else's run can stand in for it: the
reader of a Completed spec finds what proved it in the spec itself. The status merge is the one way
`main` can see work that has not merged yet; naming the build branch lets a reader find the run's
progress there.

**Rules.**

- The Evidence section holds those six lines, in that order, and no other non-blank line.
- Command, Rebased onto, Code and Started are filled in together: all four read `not yet`, or none
  does. Started and Finished read a UTC date and time, as `2026-11-14 09:12 UTC`, or `not yet`.
- An example inside a code block or a comment, like the one above, is never read as a spec's own
  Evidence section. A spec file has at most one `## Evidence` heading outside code blocks and
  comments.
- A spec whose real run is its gates names them in Command, and Result gives their outcome.
- The Evidence section is the one place a spec holds measured numbers, and only those of its own
  run. Every other measurement goes in `docs/evidence/`.
- Every Completed spec has an Evidence section. An Unproven spec's Evidence is on its build branch
  until the Completed merge brings it; the copy on `main` need not hold one.
- A spec names another spec's run only in its prose.

#### Acceptance Criteria:

- [ ] `docs/process/spec-lifecycle.md` → *The real run* describes the Evidence section, its six
      lines, the three commits that fill it, and how Started, Finished and Result read.
- [ ] The spec template carries the Evidence section last, each line reading `not yet`, inside an
      HTML comment the build branch removes, so a spec drafted from the template has no Evidence
      section until its build.
- [ ] `docs/process/authoring-a-spec.md` says the Evidence section is the one place a spec holds
      measured numbers, and only its own run's, and states the one dependency key, `depends_on`.
- [ ] `docs/process/spec-lifecycle.md` → *The status merge* says what a status merge changes, the
      status branch it travels on, when a session makes one, that the build branch takes those keys
      by rebase, and that the Completed merge removes `branch`.

### FR-004: Every rule and every tool has an owning spec

#### Description:

**What happens.** `docs/process/ownership.md` holds a table of owners: each tool, template and part
of `docs/process/`, and the spec that owns it.

| What | Owning spec |
|---|---|
| `scripts/spec-lint.sh`, `scripts/spec-lint-test.sh`, `tests/spec-lint/` and their CI workflow | SPEC-tooling-000 |
| `docs/templates/spec-template.md` and `docs/templates/spec-completion-template.md` | SPEC-tooling-000 |
| `scripts/stats/`, `tests/stats/` and their workflows | SPEC-tooling-001, SPEC-tooling-002 |
| `authoring-a-spec.md`'s *What an evidence session does*, `docs/templates/evidence-template.md` and `docs/evidence/INDEX.md` | SPEC-tooling-003 |
| `scripts/docs-lint.sh`, `scripts/docs-lint-test.sh`, `tests/docs-lint/`, and `completion-ritual.md`'s *Anti-regrowth & doc hygiene* | SPEC-tooling-004 |
| `scripts/pr-queue/`, `scripts/pr-queue-test.sh`, `docs/templates/multi-agent-briefing.md` and `several-agents.md` | SPEC-tooling-005 |
| every other tool, template and part of `docs/process/` | SPEC-tooling-000 |

Each part of `docs/process/` names its owning spec in its first lines, and so does each piece of a
part that another spec owns. The owning spec states a rule; `docs/process/` writes it out as the
method a session follows; `CLAUDE.md` holds the part every session loads. When two of them
disagree, a Completed owning spec wins, then `docs/process/`, then `CLAUDE.md`, and the session that
finds the disagreement fixes the lower one in the same session. Until the owning spec is Completed,
`docs/process/` stands, and the spec's superseded markers say what changes when it is built.

**Why.** A rule with no owner changes by whoever edits the file last, and a tool with no owner has
no statement of what it is meant to check. One owner for each gives every rule one place where it is
decided and one place to look when two copies disagree. The documents stay written by hand because
most disagreements are between a document and what was said or done, which generating a document
does not fix.

**Rules.**

- A new tool lands only with the spec that owns it. A Planned spec may hold a row for a tool it will
  build before that tool exists; the tool itself lands only with that spec's build.
- A tooling spec takes over a piece of SPEC-tooling-000's share by naming it in its own Scope; its
  merge moves the row. A project adds rows for its own tools the same way.
- The SDD Operator holds these decisions, and an agent waits for them: calling a spec ready; the
  go-ahead to start a build, and which build starts while another waits; reopening a Completed
  spec; whether a run is repeated after `main` moved; clearing what a real run landed; a
  product-changing or ambiguous call, and any decision on what a spec says; and every ruling about
  how we work. An agent decides everything else on its own.
- The SDD Operator is told only its decisions, and what it asked for once it is done. A miss is not
  answered with a new rule, lint or process unless the SDD Operator asks for one.
- A ruling the SDD Operator makes about how we work goes into its owning spec, as an edit merged
  with its word, and into `docs/process/` and `CLAUDE.md` where they carry it, in the same merge. A
  note or a memory may point at the ruling, but is never its only home.
- A ruling recorded in a Completed spec is an edit in place: the spec stays Completed and keeps its
  Evidence section. A ruling that changes what the spec's lint, hook or command checks or shows
  needs code, and the SDD Operator reopens the spec for it.

#### Acceptance Criteria:

- [ ] `docs/process/ownership.md` holds the table of owners above, and every part of
      `docs/process/` other than its router, and each piece of one named in the table, names its
      owning spec in its first lines.
- [ ] `docs/process/ownership.md` states once the order in which a Completed owning spec,
      `docs/process/` and `CLAUDE.md` win, and that `docs/process/` stands until the owning spec is
      Completed; no line of `docs/process/` or `CLAUDE.md` says `CLAUDE.md` wins over
      `docs/process/`.
- [ ] `docs/process/ownership.md` names the SDD Operator, says it may be a person or an agent, and
      lists the decisions it holds, as in the rules above.
- [ ] `docs/process/ownership.md` says where a ruling about how we work goes, and that one recorded
      in a Completed spec is an edit in place unless it needs code.
- [ ] `docs/process/ownership.md` says a new tool lands only with the spec that owns it, and that a
      tooling spec takes over a row by naming it in its own Scope, its merge moving the row.
- [ ] `docs/specs/` holds a file for each of SPEC-tooling-000 to SPEC-tooling-005.
- [ ] The delivery doc lists every file under `scripts/`, `docs/templates/` and
      `.github/workflows/`, each beside the row of the table it falls under.

### FR-005: spec-lint holds specs to these rules

#### Description:

**What happens.** `scripts/spec-lint.sh` reads every spec file in `docs/specs/` and fails, exiting
1, on each of the checks below. They are numbered so a failure, its fixture and this list name the
same thing, and the lint's header comment lists them by these numbers.

The frontmatter. It fails when:

- F1 the frontmatter reader refused a line;
- F2 a required key is missing or empty: `type`, `id`, `title`, `description`, `spec_status` or
  `depends_on`;
- F3 `type` is not `Spec`;
- F4 `id` is not `SPEC-<system>-NNN` with a system from `SYSTEMS`, or is not the file name's
  prefix;
- F5 `spec_status` is not Planned, Ready, In Progress, Unproven or Completed; Draft and Blocked each
  fail with a message of their own;
- F6 `depends_on` is not a flow list, names a non-id, names no spec in the directory, or names the
  spec itself;
- F7 `arc` is given without `arc_order` or the reverse, `arc` is not a slug, or `arc_order` is not a
  positive integer;
- F8 two specs in one arc share an `arc_order`;
- F9 a `depends_on` names a spec later in the same arc;
- F10 two files carry one id;
- F13 a `depends_on` entry is listed twice, or the `depends_on` keys form a cycle;
- F14 an In Progress or Unproven spec has no `branch`, or one that is not one value;
- F15 a spec at any other status has a `branch`;
- F16 a Planned spec has a body.

The body, outside code blocks and HTML comments, and skipped for a Planned stub. It fails when:

- F11 a bold header line, such as `**Status:**`, is in the body;
- F12 a `# ` title line is in the body;
- F17 a code fence is left open;
- F18 a bullet directly under `### In Scope` does not open with `NEW FEATURE:`,
  `FEATURE ENHANCEMENT:`, `REMOVAL:` or `DECISION:`, with nothing between the tag and its colon;
- F19 an acceptance criterion opens with a bracketed or parenthesised merge tag other than
  `(Ready merge)`;
- F20 a spec id named in the body is malformed or names no spec file in the directory.

The Evidence section. It fails when:

- F21 `## Evidence` is not the last `##` section;
- F22 it does not hold exactly its six lines, in order, and nothing else but blanks;
- F23 a spec has a second `## Evidence` heading;
- F24 Command, Rebased onto, Code and Started are not all `not yet` or all filled in;
- F25 Started or Finished is neither `not yet` nor `YYYY-MM-DD HH:MM UTC`;
- F26 a Completed spec's Evidence still reads `not yet` somewhere;
- F27 a Completed spec's Result does not begin `passed:`;
- F28 a Completed spec has no Evidence section.

What any spec, and the run itself, must hold. It fails when:

- F29 a spec lacks `## Overview`, `## Scope`, `## Functional Requirements` or
  `## Implementation Phases`;
- F30 a heading names Open Questions or Checkpoint;
- F31 the directory it is given is not a directory, so nothing was linted.

Each failure names its check as `[F<n>]`, the file, the line where there is one, and the rule it broke. The lint also
warns, exiting 0, on an unfilled template placeholder, on a spec with FRs and no acceptance
criteria anywhere in it, and on a spec with more than 8 FRs. It exits 2 when the frontmatter reader
is missing, fails or returns no verdict for a file, and when a signal stops it.

**Why.** Everything that reads the specs on `main` trusts what it finds there. CI runs the lint on
every PR that touches the specs, so a Draft that slipped through, or a spec whose keys disagree with
its status, stops at the PR that brought it.

**Rules.**

- The lint makes no check other than F1 to F31 and the three warnings.
- The lint reads the frontmatter through `scripts/frontmatter.awk`, the one reader `docs-lint` and
  `gen-index.sh` also use.
- `spec-lint` never works out Blocked, so a Ready spec that depends on an unfinished one passes, and
  it never reads a branch, so a `branch` naming a branch that does not exist passes.
- A session drafting a spec sees its own Draft fail the lint locally. That is expected: the failure
  clears when the SDD Operator calls the spec ready and the session sets Ready.
- What the lint cannot read, it leaves to the spec review: an acceptance criterion that cannot fail,
  one FR missing criteria while its neighbours have them, a decision promised in a declarative
  sentence, two specs that name each other in prose, and, of four such specs, whether the first two
  really need nothing from the other system.
- `scripts/spec-lint-test.sh` parses the lint with `sh -n`, then runs the cases in
  `tests/spec-lint/` against it. Each case asserts the failure or warning text, or the lint's
  silence. `docs-lint` and its test neither run nor hold any of them.

#### Acceptance Criteria:

- [ ] The header comment of `scripts/spec-lint.sh` lists F1 to F31, each by its number, with the
      rule this FR gives it, and no other numbered check.
- [ ] `tests/spec-lint/` holds, for each of F1 to F31, a case that fails with that check's text and
      its `[F<n>]`, and a case on which it stays silent.
- [ ] A spec at Draft fails with the message saying Draft never reaches `main`, and a spec at
      Blocked fails with the message saying Blocked is worked out, never written.
- [ ] An Unproven spec with no `branch` fails, and so does a Ready spec with one.
- [ ] A fenced `## Evidence` example above a spec's own Evidence section passes silently.
- [ ] `docs/process/authoring-a-spec.md` names this FR as the list of spec-lint's checks and lists
      none of them itself.
- [ ] `scripts/docs-lint-test.sh` neither runs nor parses `spec-lint.sh`.
- [ ] `.github/workflows/spec-lint.yml` runs `spec-lint-test.sh` and then `spec-lint.sh` on a PR
      that touches `docs/specs/`, the spec template, the lint, the reader, its test, its cases or the
      workflow, and on a push to `main` that touches them.
- [ ] `sh scripts/spec-lint-test.sh` passes, and `sh scripts/spec-lint.sh` passes on the branch's
      own `docs/specs/`.

---

## Data Model

```
# scripts/spec-lint.sh
FR_CEILING=8          # above this many distinct FRs, a WARN
SYSTEMS="tooling"     # the closed list of systems; a project adds its own, space-separated
SYSTEM_ALT=...        # SYSTEMS joined with |, for the id pattern
FORM="SPEC-<system>-NNN (system one of: $SYSTEMS; three digits)"   # named in every id FAIL
# The statuses main may hold (Planned, Ready, In Progress, Unproven, Completed), the statuses that
#   need branch (In Progress, Unproven), the six Evidence lines in order (Command, Rebased onto,
#   Code, Started, Finished, Result), the one merge tag a criterion may open with ((Ready merge))
#   and the four In Scope tags are written inline in the checks that use them, not as settings.
# body ids are read outside fenced blocks and HTML comments; the template's placeholder id and a
#   glob name a shape, not a spec; a file name resolves through the id it opens with
# an Evidence line reads "- **<label>:** <value>"; the value is everything after the label
```

```
# a spec's frontmatter on main
---
type: Spec
id: SPEC-<system>-NNN
title: "<name>"
description: "<one sentence>"
spec_status: Planned | Ready | In Progress | Unproven | Completed
depends_on: [] | [SPEC-<system>-NNN, ...]
branch: <build branch>          # In Progress and Unproven only
arc: <slug>                     # optional, with arc_order
arc_order: <n>
---
```

---

## File & Folder Structure

```
docs/process/ownership.md              the table of owners, the order of authority, the SDD
                                       Operator and its decisions, where a ruling goes
docs/process/spec-lifecycle.md         the seven statuses, the status merge, the real run and
                                       the Evidence section
docs/process/authoring-a-spec.md       the id, the systems, the sections, the one dependency key,
                                       numbers in the Evidence section, spec-lint as FR-005
docs/process/knowledge-layout.md       the frontmatter and a spec's keys; the generated index
docs/templates/spec-template.md        the frontmatter, the sections, the Evidence section
docs/templates/spec-completion-template.md
scripts/spec-lint.sh                   F1 to F31 and the three warnings
scripts/spec-lint-test.sh              parses spec-lint with sh -n, then runs tests/spec-lint/
tests/spec-lint/*.case                 a failing and a silent case for each check
.github/workflows/spec-lint.yml        runs spec-lint-test.sh before spec-lint.sh
docs/specs/SPEC-tooling-00[0-5]-*.md   the tooling specs, 004 and 005 as Planned stubs
```

## Implementation Phases

### Phase 1: The rules in the documents

- Write the table of owners, the order of authority, the SDD Operator and the decisions it holds,
  and where a ruling goes into `docs/process/ownership.md`, and an owner line at the top of each
  part of `docs/process/` and each piece another spec owns.
- Write the id form, the systems, the sections and the one dependency key into
  `authoring-a-spec.md`; the lifecycle, the status merge, the real run and the Evidence section
  into `spec-lifecycle.md`; a spec's keys into `knowledge-layout.md`. Update the spec template.
- Reserve SPEC-tooling-004 and SPEC-tooling-005 as Planned stubs.

### Phase 2: The lint

- Cases first: a failing case per check in FR-005 asserting its text, and the silent cases.
- Then the checks in `spec-lint.sh`, its header comment listing F1 to F31, and the CI workflow
  running the cases before the lint.

### Phase 3: The run

- Add this spec's Evidence section, every line `not yet`, then set Unproven by a status merge.
- Rebase onto `main`, then run `spec-lint`, `spec-lint-test`, `docs-lint` and `docs-lint-test` as
  this spec's real run, and record it in the Evidence section. List every file under `scripts/`,
  `docs/templates/` and `.github/workflows/` with its owner in the delivery doc.

## Evidence

- **Command:** `sh scripts/spec-lint.sh docs/specs && sh scripts/spec-lint-test.sh && sh scripts/docs-lint.sh && sh scripts/docs-lint-test.sh`
- **Rebased onto:** 2348df4
- **Code:** 8d72bb9
- **Started:** 2026-11-30 22:10 UTC
- **Finished:** 2026-11-30 22:12 UTC
- **Result:** passed: spec-lint 0 file(s) failed, 0 warning(s); spec-lint-test 166 passed, 0 failed; docs-lint ok; docs-lint-test 266 passed, 0 failed
