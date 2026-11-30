# The session rhythm

*Owner: SPEC-tooling-000.* The operating loop, start to finish; it loads with `CLAUDE.md` at launch.
When it and `CLAUDE.md` disagree, `ownership.md` → *Which document wins* says which stands; fix the
other in the same session (two hand-synced copies of one procedure is how staleness bugs happen).

**A spec build runs in its own session, never a subagent** — a session the SDD Operator can open,
watch and message while it works, in its own worktree. A build meets product-shaped questions
mid-flight; a subagent's work is invisible until it returns, so subagents take bounded work that
returns one answer (`agent-roles.md`).

**Start of session**
1. Read CLAUDE.md, then the **current** spec in full. Don't infer scope from a prior conversation —
   read the spec file as it exists now.
2. Skim `component-inventory.md` for reuse; pull only the `architecture.md` section / dependency
   delivery-doc you actually need.
3. Confirm CI is green on `main`. Investigate failures before building.
4. **Branch from fresh `main`** — `git fetch origin` first, then branch off `origin/main` and not
   off your local `main`: a fetch never moves the local branch, so branching off it exits 0 from
   wherever you last pulled. In a multi-agent run, cut your **own worktree** off `origin/main`,
   never the shared checkout and never a peer's branch (`several-agents.md`). Then set In Progress
   on `main` by a **status merge**, never in the build branch's first commit
   (`spec-lifecycle.md` → *The status merge*) — that is what makes "exactly one spec in flight"
   legible to the next session.
5. **Generate and validate a plan before writing code.** Turn the spec's Implementation Phases into a
   concrete implementation plan, then validate it against the spec — every FR + acceptance criterion is
   covered, reuse from `component-inventory.md` is used, and nothing out of scope crept in. The plan —
   not per-phase checkpoints baked into the spec — is what gates the work.
6. **Put the plan through the reviewer gate before the first line of code** (`reviewer-contract.md`).
   A plan is reviewed for the same reason a PR is: the author cannot see what they assumed.
7. **Put the PR grouping through the same gate**, before the first push. Group consecutive phases
   into as few PRs as the dependencies allow — a phase is a unit of work, not a unit of PR, and the
   useful boundaries are inert-vs-live, either side of a switchover, a deletion following its last
   caller, and infrastructure that must apply before what depends on it.

**These two reviews are the only ones that gate the START of the build**, and once the plan and the
grouping have each been answered, the build runs to completion without checking in. The SDD
Operator confirmed the work when it gave the go-ahead; a per-phase check-in re-asks a question
already answered. This does **not** retire the diff review — that one gates the push, at the other
end of the build, and it is blocking too (`reviewer-contract.md`). Four reviews stand between a spec
going In Progress and its PR merging: one on the plan, one on the PR grouping, and two on the diff —
all four before the first push.

**During the build — one spec, in phases**
- Every file-changing task is done on its **own branch** and opened as a **PR** — automatically, without
  waiting to be asked. Never commit to `main` directly. Every session ends in a commit or a revert;
  nothing is left half-landed in the working tree.
- **Tests before code.** A criterion lands with the test that shows it, and with a red-proof twin
  where the assertion could silently stop biting.
- **The diff reviews run BEFORE the push, not before the merge — and there are two of them.** Commit
  locally, run the gates, send the diff to **two** fresh-context reviewers in **different frames**,
  fix or explicitly reject every finding — *then* push and open the PR. Pushing first and reviewing
  after inverts the gate: the fixes arrive as follow-up commits, and the review reads as commentary
  on something that has already happened. **Green CI is not a review** — it cannot see a test that
  passes against the bug it claims to catch, a lock taken in the wrong order, or an acceptance
  criterion ticked with no evidence.
- Before pushing, run the project's **formatter, linter, typecheck and unit tests** locally and get
  them green. **`sh scripts/docs-lint.sh` is in that set and nothing in CI runs it** — plus
  `sh scripts/docs-lint-test.sh` or `sh scripts/spec-lint-test.sh` whenever that linter, the shared
  frontmatter reader or the index generator changed, and `sh scripts/pr-queue-test.sh` or
  `sh scripts/pr-queue/install-test.sh` whenever the queue, its hook or its installer changed.
- **The gates a document names are a floor, not the set — before every push, also run locally
  whatever CI will run on the branch.** Read `.github/workflows/` for the jobs that will actually
  run — including after a rebase, when a job can newly go red on work that was green before `main`
  moved. Run a heavy suite once, on the final head.
- Work the **reviewed** plan's phases in order, **straight through to completion**. Summarize a phase
  in passing where it is worth saying, but do not end the turn on it — a summary that ends the turn
  *is* a request for approval, whatever its wording says, and so is a list of options written out in
  prose. Re-review the plan only if the phase changed it — a phase that revises the plan has produced
  a new artifact, and it goes through the gate as one; so does a plan whose spec was revised mid-build.
- **An acceptance criterion that cannot settle before the push does not pass the pre-push review —
  it is recorded as owed.** Name it in the PR body as owed, settle it on the green run, and do not
  merge until it is settled; if a spec has several, the PR grouping lands the job first.
- **Stop only for a question that genuinely needs an answer:** a product-changing or ambiguous call,
  a finding that changes scope, a phase discovering the plan was wrong. Reporting is not the same act
  as asking, and doing the first while intending the second is how the build stalls.
- Before writing code in a domain that has a rulebook (React, accessibility, …), route through
  `docs/best-practices/INDEX.md` and load only the relevant section(s). Apply the rules as you write;
  flag (don't silently break) any that conflict with existing code.
- Specs ship with **no Open Questions** (`authoring-a-spec.md`). An issue that emerges mid-build is
  triaged by *kind*, not parked — and the test for the kind is **what the wrong choice would cost**:
  a revert or a follow-up commit, decide; a product outcome the SDD Operator would have to live with,
  ask:
  - **Reversible / technical** (naming, file layout, which helper to reuse, an obvious bug fix): just
    decide in-session and keep moving. If it changes scope or contradicts the spec, **update the spec**
    rather than leaving the divergence implicit.
  - **Product-changing / ambiguous** (anything that alters behavior the SDD Operator would notice, or
    a call with no clearly-right answer): **stop and escalate to the SDD Operator.** Don't silently
    pick — ask with the **question tool** (`AskUserQuestion`), the options as selections and the
    recommended one first, and go on with the answer, recorded in the spec or a decision
    (`authoring-a-spec.md`); options written out in prose that end the turn are the same stop.
  - **The spec contradicting itself** (two FRs that cannot both hold): a spec defect, not a preference
    call, and the tie-break is evidence — implement **each** reading, run the suite, and record the
    verdict in the spec. One reading run to red settles nothing. `reviewer-contract.md` (*Adjudicating two FRs that cannot both hold*) carries the
    method, and the three outcomes that escalate instead of settling.

**Landing the spec — the real run, then the merge**
- **When the diff reviews have passed, the real run comes before the merge.** Set Unproven by a
  status merge, rebase the build branch onto `main`, run the spec's real run there and record it in
  its Evidence section, then push; the branch merges only once the run has passed, as Completed
  (`spec-lifecycle.md` → *The real run*). The completion edits are already in the reviewed diff
  (`completion-ritual.md`).
- **The instruction to build the spec is the authorization for everything in this section.** A
  session working alone pushes the reviewed branch, opens the PR, watches it and merges it on green;
  when more than one session runs, it pushes, opens the PR and sends the orchestrator the link, and
  only the orchestrator merges and archives (`several-agents.md` → *The orchestrator*). Neither stops
  to ask for these steps or stops after announcing them. What still stops the session is a
  product-changing call or a permission the harness refuses; say which, and ask with the question tool.
- **A branch reaches the remote already reviewed.** If a review round happens after a push anyway,
  its fixes are committed and reviewed locally before the next push.
- **Every PR is watched to completion** — never open a PR and walk away — and merges only on green,
  except a doc-only one, which merges on its local lints (below).
- **Key the watch on the current head sha, never a bare `gh pr checks --watch`** — it can exit clean
  against the **previous** commit's checks. `gh pr view <n> --json headRefOid,statusCheckRollup`
  returns the sha and the checks against it in one call.
- **`main` is always watched.** After a merge that changes code, confirm `main`'s build went green;
  a merge that changes only spec or doc text gets the local `spec-lint` and `docs-lint` before it
  merges and no CI watch after. Whoever merges does not rerun a heavy suite when the merged tree
  equals the tested head. If `main` fails, **diagnose immediately and fix it with a new PR** — a red
  `main` is the top priority and blocks starting the next spec.
