# Authoring a spec

*Owner: SPEC-tooling-000; What an evidence session does, at the end, SPEC-tooling-003.*

Specs are written from `docs/templates/spec-template.md`. Its frontmatter is the spec's one home for
its id, title, one-sentence description, status and dependencies — the keys and the subset they are
written in: `knowledge-layout.md` → *Frontmatter*.

**Before writing a rule about data, an evidence session measures it**, and the spec cites what it
found: *What an evidence session does*, at the end of this part.

**What a spec is** (SPEC-tooling-000 FR-001). A spec is an id of the form `SPEC-<system>-NNN`: the
system written out in lower case, then a three-digit number counted from 001 within that system
(`SPEC-tooling-002`). A system's number 000 is the spec that defines the rest of that system, and
comes before every other in it: SPEC-tooling-000 defines specs. The id belongs to exactly one system,
from this closed list:

| System | What it builds |
|---|---|
| `tooling` | the repo's own process: the rules a spec moves by, and the tools that hold them or show them |

A project adds a row per system it builds — a layer, a surface, a service, each with what it builds
and what it never touches — and the same name to `SYSTEMS` at the top of `scripts/spec-lint.sh`. The
list is the SDD Operator's call. A spec is its file `docs/specs/SPEC-<system>-NNN-<name>.md`;
`ls docs/specs/SPEC-tooling-*` is what tooling holds. A system is built once it has a Completed spec. A tooling spec either constrains the process (a rule, a lint, a hook, a
template), or provides a tool that shows its state, or both; every other system's specs constrain
code.

**What a spec file holds**, in this order:

- its **frontmatter** (`knowledge-layout.md` → *A spec's keys*) — a Planned spec holds nothing else;
- `## Overview`, `## Scope` (with `### In Scope` and `### Out of Scope`), `## Functional
  Requirements` and `## Implementation Phases`, as described below;
- `## Evidence`, last, once its build has begun (`spec-lifecycle.md` → *The real run*).

Between Functional Requirements and Implementation Phases a spec may hold optional implementation
details, where they help the builder: a Data Model, an Interface Contract, a Configuration section
and a File & Folder Structure. It never holds an Open Questions or a Checkpoint section.

**One dependency line.** `depends_on` lists the specs whose code this one needs: its build starts
only once each is Completed (`spec-lifecycle.md`). Any spec may name another in prose, by its full
id, and every id it names is a spec — a Planned stub counts. A spec that uses another spec's run says
so in its prose. A one-way dependency between systems is fine and is the common case: one system
reads what another writes.

**Numbers live in the Evidence section.** The Evidence section is the one place a spec holds measured
numbers, and only those of its own run. Every other measurement goes in `docs/evidence/`.

What makes each section *buildable*:

- **Overview** — what the thing is for and what it holds, in plain narrative. Understandable cold. No
  evidence or measurements, no rejected approach, and no inventory stated as a limit.
- **Scope: In / Out** — explicitly list what's *excluded*, especially anything a reader would
  reasonably assume is included. **Every In Scope bullet opens with its kind**, one of four tags:
  `NEW FEATURE:` (behaviour that did not exist), `FEATURE ENHANCEMENT:` (an existing behaviour
  extended), `REMOVAL:` (something taken out), `DECISION:` (a choice the spec settles, with no new
  behaviour of its own). The tags let a reader see what kind of change a spec is before reading any
  FR; a bullet that fits none of them is usually two bullets.
- **Functional Requirements** — one FR per discrete, testable behavior, with binary pass/fail
  **Acceptance Criteria** covering happy path, error path, and edges. Sequential IDs so a prompt can
  say "implement FR-001 through FR-003 only." Each FR's description is **What happens / Why /
  Rules**, written from the outside: observable behaviour, never function names, query constructs or
  library internals, which belong in Data Model and File structure. An FR states the system as true,
  never as a change from what exists. Acceptance criteria state the FR's promise in the active voice;
  a worked single-value example belongs only where the rule itself is the hard part. A criterion is
  met at the spec's Completed merge, unless it opens with `(Ready merge)`: then it is met at the merge
  that brings the spec to `main` as Ready.
- **Two systems that need each other make four specs, two per system.** A requirement that spans two
  systems is a spec in each. When the two need each other, it is four specs, each with its own
  number. In systems A and B:

  | Spec | What it holds | depends_on |
  |---|---|---|
  | `SPEC-<A>-<X>` | what system A needs, and nothing from system B | nothing in system B |
  | `SPEC-<B>-<Y>` | what system B needs, and nothing from system A | nothing in system A |
  | `SPEC-<A>-<X+1>` | what system A needs from system B | `SPEC-<A>-<X>` and `SPEC-<B>-<Y>` |
  | `SPEC-<B>-<Y+1>` | what system B needs from system A | `SPEC-<B>-<Y>`, and `SPEC-<A>-<X>`, `SPEC-<A>-<X+1>` or both |

  `SPEC-<A>-<X>` and `SPEC-<B>-<Y>` are built first, in either order or side by side;
  `SPEC-<A>-<X+1>` next, and `SPEC-<B>-<Y+1>` last. The first two name nothing in the other system,
  even in prose, and `SPEC-<A>-<X+1>` never depends on `SPEC-<B>-<Y+1>`, so the four never wait on
  each other in a loop. `spec-lint.sh` fails a cycle in `depends_on`; the spec review checks that
  the first two really need nothing from the other system (`reviewer-contract.md`).
- **Words.** One word, one meaning across the spec: a word doing two jobs is replaced by what
  happens. Plain words over jargon; the test is whether the SDD Operator would understand the
  sentence months later without the conversation that produced it.
- **Size: aim for 3–6 FRs, and propose a split above 8.** A spec is one coherent slice of behavior,
  not a feature's whole surface, and a spec past eight is not a big spec — it is a spec that should
  have been two. (Measured once, on the 216 specs this method was built on: the median carried 6 FRs
  and four in five carried 8 or fewer. A dated observation, not a standing claim about any
  corpus — the rule below forbids a standing rule resting on a number that rots.) The 3–6 aim
  sits at or below that median deliberately: it is where the method is going, not a description
  of where it already is. Growing one spec is the wrong repair;
  the right one is a second spec beside it, with the pair's build order recorded as an **arc** —
  `arc` and `arc_order` in both specs' frontmatter (`spec-lifecycle.md`). Splitting keeps paying off past the first cut — a three-spec arc reads better than
  one fourteen-FR spec, and each piece earns its own reviewed plan, its own review gate and its own
  delivery doc. Cut along a seam the system already has — a layer, a surface, a switchover, the
  point where something inert goes live — never at "FR-009, because that is where the count ran
  out." **The count is a warning, never a target**: never merge FRs to stay under it, and the SDD
  Operator decides whether and where to split. **The second spec restarts at FR-001**: IDs are
  spec-local, which is why a dependency cites them as "SPEC-tooling-003 FR-002" and never as a
  number on its own. On the first specs in a repo, where
  there is no system yet to find a seam in, the seam is the user-visible step: what has to exist
  before the next thing can be tried at all.
- **The ceiling is a warn, not a fail.** A genuinely indivisible spec can sit above 8, and the lint
  warns rather than blocking so that it can. That case is made **out loud** — one line under
  *Scope → In Scope* saying why the FRs cannot be cut apart — and the reviewer tests it; the SDD
  Operator decides. "It is all one feature" is the claim to be most skeptical of, because it is what
  every over-scoped spec says about itself.
- **Data Model / Interface Contract** — language-native types, not prose. Explicit shapes produce
  better-typed output. Note the target path.
- **Implementation Phases** — each phase is one session's worth of work and maps to a discrete,
  reviewable unit. Phases are the input to the implementation plan generated at build time (`session-rhythm.md`); don't
  bake per-phase checkpoints into the spec. Every spec ends with a phase that runs its real run
  (`spec-lifecycle.md` → *The real run*), and a spec that provides a command names, in an acceptance
  criterion, that command run end to end the way it is run for real.
- **No Open Questions.** Resolve every decision while authoring — a spec isn't called ready with
  unanswered questions. Issues that only surface during the build are handled in-session (`session-rhythm.md`), not
  parked in the spec. A sentence that *promises* a decision is an Open Question in declarative
  clothes (`reviewer-contract.md`).
- **Cite the SDD Operator's answer only from the repo.** Before a spec relies on its answer, record
  it in `docs/decisions/` (`knowledge-layout.md` → *The decision register*) and cite that file, or
  record it in the spec where it is relied on. Never cite a chat, a numbered answer from a
  conversation (such as "answer 7") or a path outside the repo: those disappear with the session, and
  a later builder can no longer check the spec against its authority.
- **Then the reviewer gate** (`reviewer-contract.md`). A freshly-authored spec goes to a
  fresh-context reviewer before the SDD Operator calls it ready, and its findings are fixed or
  flagged. The review runs **before the SDD Operator reads the draft**, so its time goes to
  decisions, not to what a reviewer would have caught; and any finding that changes the design is put
  to it first. The commonest thing this catches is not a wrong requirement — it is an acceptance
  criterion that cannot fail, and an Out of Scope bullet that an FR quietly needs.
- **Then a voice pass.** After the reviewer gate and before the SDD Operator reads the draft, a
  second fresh-context reviewer reads the spec for tone and style only, in the SDD Operator's voice.
  It is not a correctness gate: correctness was settled by the review above. Every edit it offers is
  applied before the draft reaches the SDD Operator. It learns from a corpus of the SDD Operator's
  own writing rather than from the rules alone: its hand rewrites of agent drafts, as diffs; specs it
  reviewed line by line; specs it shaped in conversation; then this part. **The most recently
  approved spec is the strongest evidence, and where the corpus disagrees with itself the later spec
  wins**: each spec is written with everything the earlier ones taught, so an older habit the SDD
  Operator has since refined is not its voice any more. Each finding quotes the text verbatim, cites
  the corpus evidence it rests on (a file and line, or a diff hunk), and offers a rewrite, ordered by
  how much the SDD Operator would mind it. The corpus itself is each project's own.
- **The SDD Operator edits specs directly.** Check the working tree before every commit, and commit
  its edits separately from yours, so neither is mistaken for the other — and so its diffs stay
  isolatable and join the voice corpus.
- **Each spec teaches the next.** When the SDD Operator calls a spec ready, diff what the agent
  proposed against what was kept, and distil any new pattern into this part, where it is method
  rather than taste, and into the voice corpus.

`scripts/spec-lint.sh` holds specs to these rules in CI: the frontmatter (`knowledge-layout.md` →
*Frontmatter* lists those checks), the required sections, no "Open Questions" / "Checkpoint"
heading, no open code fence, the In Scope tags, the `(Ready merge)` tag, every id named in the body
resolving to a spec, and the Evidence section's shape; and it **warns** on unfilled placeholders, a
spec with FRs but no acceptance criteria anywhere in it, and a spec carrying more than 8 FRs. Its
checks are SPEC-tooling-000 FR-005, one rule each, numbered F1 and up so a failure, the fixtures in
`tests/spec-lint/` that assert it and that list name the same check; `scripts/spec-lint-test.sh` runs the fixtures.
What the lint cannot read — a vacuous acceptance criterion, one FR missing criteria while its
neighbours have them, two FRs that cannot both hold, a decision promised in a declarative sentence,
two specs that name each other in prose — is what the reviewer gate is for.

## What an evidence session does

*Owner: SPEC-tooling-003.*

An evidence session finds out what a spec needs to know before the spec is written, and writes it
in one doc in `docs/evidence/`. Most rework on a spec comes from a rule written against data nobody
looked at, or a source nobody had opened. The spec's own Evidence section is a separate record, of
its real run.

**The work.** A session starts from a question a spec will have to answer, and does whichever of
these the question needs:

- **A first look at a source.** For a source the repo has not read before, it makes the first
  requests to its API or opens its first files, and works out what one record holds. It compares
  what came back with the data model the specs on `main` define: which fields match one the model
  already has, which have none yet, and which disagree with one.
- **Measuring the data we hold**, at full scale, before a rule depends on the answer; what one row
  *is* (an action, a report, a repeat) is the usual surprise. Before a spec designs on top of a
  table, it compares what the table keeps with what its source delivers, and asks what a consumer
  will read from it.
- **Listing what exists**: tables, files, specs and rules, and where each one lives. A rule found in
  existing code is listed as a fact about the code. It is not a decision: the spec re-decides it with
  the SDD Operator or drops it.
- **A spike**: trying a tool, a library or a host on a small case, and recording what it did, how
  long it took and what it cost.
- **Reading a source's own code and documents**, and checking what we assume about the source
  against them.
- **Planning a family of specs**: which specs a system needs, in what order, and what each one would
  hold.

**Labels.** Every fact the doc reports carries one:

| Label | What it means |
|---|---|
| Measured | Someone ran it. The query or script is in `docs/evidence/queries/` with its output, or the one-line command is quoted beside the number. |
| Read | Found in the repo, or in a source's own document or page, cited by file and line or by address. |
| Reasoned | Worked out from other facts. |
| Estimate | A number nobody has observed, with what it was estimated from. |
| From memory | Recalled by the session, with nothing run or read behind it. |

The SDD Operator's words are quoted as said, with the date and the place they were said.

- A measurement taken on part of the data says which part, and why, beside its number.
- Requests to a source are counted against that source's own limit, and the doc says how many it
  used. Each request and what came back, with keys and signatures left out, is kept in
  `docs/evidence/queries/<doc name>/`.
- Everything the session keeps lives under `docs/evidence/`, apart from a file a spec on `main` names
  as kept by an evidence session.
- What a doc cites, a reader can open: a file on `main`, a public page, or a quote kept in the doc.

**The doc.** Each question is one doc, `docs/evidence/<name>.md`, written from
`docs/templates/evidence-template.md`. It holds its header, then *Why we looked*, *Conclusion*, the
facts under headings of their own, *The SDD Operator's rulings*, *Unsettled* (each point with its
owner and decision, `completion-ritual.md` → *Anti-regrowth & doc hygiene*) and *What this
informed*. When a later measurement or doc replaces an earlier one, the later one names the earlier,
with both dates. `docs/evidence/INDEX.md` holds one row for each doc, and its Informed cell repeats
the doc's *What this informed*.

**The evidence describes; the spec decides.** A doc describes what is, and the options for answering
its question, with what each would cost. The session may recommend one of them, and a table or
requirement it drafts is one of the options. A **ruling** is a decision the SDD Operator makes while
the session runs. Anything else the session concludes is its **recommendation**. The spec decides
each table, column, rule and name, and cites the doc that informed it by its path. A doc that reads
as a definition is reworded by the next session that reads it: its conclusion becomes a
recommendation, its drafted tables become options, and its rulings stay quoted.

**From evidence to spec.** The spec cites evidence from its own tree. When a separate evidence
session gathers it, that session's branch goes through the diff review every diff gets
(`reviewer-contract.md`), and merges to `main`. The spec branch is then rebased onto `main`. When the
session writing the spec gathers it itself, the doc travels on the spec branch, and the spec's
reviewer reads it.
