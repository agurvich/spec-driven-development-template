# Ownership: the SDD Operator, owning specs, and which document wins

*Owner: SPEC-tooling-000.*

**The SDD Operator.** Spec-driven development (SDD) leaves some decisions to its owner. The SDD
Operator is whoever holds them, a person or an agent. An agent waits for the SDD Operator on these
decisions:

- calling a spec ready, and whether and where a spec is split;
- the project's list of systems;
- the go-ahead to start a build, and which build starts while another waits;
- reopening a Completed spec;
- whether a run is repeated after `main` moved;
- clearing what a real run landed;
- a product-changing or ambiguous call, and any decision on what a spec says;
- every ruling about how we work.

An agent decides everything else on its own.

The SDD Operator is told only its decisions, and what it asked for once it is done. Each decision
goes to it in plain words, one at a time, with the options and a recommendation, asked with the
question tool (`session-rhythm.md`); every number in it is read off the output that produced it,
never recalled. A miss is not answered with a new rule, lint or process unless
the SDD Operator asks for one; a review finding in code is a different case (`reviewer-contract.md`).

**Who owns each rule.** Every tool, template and part of `docs/process/` belongs to one spec. This
table says which.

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
part that another spec owns. A new tool lands only with the spec that owns it: a Planned spec may hold
a row for a tool it will build before that tool exists, and the tool itself lands only with that
spec's build. A tooling spec takes over a piece of SPEC-tooling-000's share by naming it in its own
Scope, and its merge moves the row. A project adds rows for its own tools the same way.

**Which document wins.** The owning spec states a rule. `docs/process/` writes the rule out as the
method a session follows. `CLAUDE.md` holds the part of it every session loads. When two of them
disagree, a Completed owning spec wins, then `docs/process/`, then `CLAUDE.md`. The session that
finds the disagreement fixes the lower one in the same session. Until the owning spec is Completed,
`docs/process/` stands, and the spec's superseded markers say what changes when it is built.

**Where a ruling goes.** A ruling the SDD Operator makes about how we work goes into the spec that
owns it, as an edit merged with the SDD Operator's word. In the same merge it goes into
`docs/process/` and `CLAUDE.md`, where they carry it. A note or a memory may point at the ruling, but
is never its only home: memory belongs to one machine and one project folder, and the next session,
the next project and the next orchestrator never see it. The same holds for any fact learned in
chat that a later session needs: it goes into the repo's docs. A ruling recorded in a Completed spec
is an edit in place: the spec stays Completed and keeps its Evidence section. A ruling that changes
what the spec's lint, hook or command checks or shows needs code, and the SDD Operator reopens the
spec for it.

**One source of method across projects.** This repo's `docs/process/` is a copy of the method,
taken from the `spec-driven` skill when the repo was scaffolded. The skill's source repository (the
template, or the fork a team runs) is the one source of the method for every project that uses it.
A ruling about method, not about this project, goes to that source as a PR, as well as into this
repo. Each project's orchestrator, at session start, compares this repo's generic parts with the
source's `template/` and brings over what changed, by a normal PR here (SKILL.md, *Run as
orchestrator*). A part owned by a spec that ships with the skill is generic; `operational-traps.md`,
`ground-rules.md`, the system list in `authoring-a-spec.md` and the owning-spec rows a project adds
are its own.
