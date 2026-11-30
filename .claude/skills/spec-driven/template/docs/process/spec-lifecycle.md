# The spec lifecycle

*Owner: SPEC-tooling-000.*

A spec moves through seven statuses, in this order (SPEC-tooling-000 FR-002). A spec's `spec_status`
in its own frontmatter is the one authority; `docs/specs/index.yaml` is generated from it
(`knowledge-layout.md`), so a status change is one edit and a regeneration, never two edits kept in
step by hand.

| Status | What it means | Recorded on `main` | Recorded on its own branch |
|---|---|---|---|
| Planned* | A number is reserved. The spec has a stub file holding only its frontmatter. Most Planned specs have findings in `docs/evidence/` from an evidence session, but not all. | The stub, from the merge that reserves the number | No branch yet |
| Draft | The spec is being written and reviewed on its spec branch, the branch that writes it. | Not recorded: `main` still says Planned, or has no file, while the spec branch is open | `spec_status: Draft`, on the spec branch |
| Blocked | A Ready spec whose `depends_on` names a spec not yet Completed. | Not recorded: `main` says Ready, and whatever reads it works out Blocked from `depends_on` | Not recorded |
| Ready* | The spec is done and the SDD Operator has called it ready. | `spec_status: Ready`, from a status merge: the merge of its spec branch, which also brings the spec's body | Set on the spec branch for the merge that brings the spec to `main` |
| In Progress* | A session is building it on its build branch. | `spec_status` and `branch`, from a status merge of its own, on a status branch | Taken from `main` when the build branch rebases |
| Unproven* | Its build is done and reviewed. Its build branch is rebased onto `main`, and its real run is waiting to start or underway there. | `spec_status` and `branch`, from a status merge of its own, on a status branch | Taken from `main` when the build branch rebases |
| Completed* | Its run passed, and its build branch merged with that evidence and its delivery doc. | `spec_status: Completed`, from a status merge: the merge of its build branch, which also brings its code, Evidence section and delivery doc | Set on the build branch for that merge, which also removes `branch` |

\* The status reaches `main` by a merge. Draft and Blocked are never written on `main`, and
`spec-lint` fails a Draft anywhere: a session drafting a spec sees its own Draft fail the lint
locally, which is expected, and the Ready it sets before the merge is what passes.

- **Draft.** A spec is born Draft on its spec branch. It goes to a fresh-context reviewer
  (`reviewer-contract.md`), then a voice pass (`authoring-a-spec.md`), then the SDD Operator, in
  that order. A spec still holding an unresolved question is not ready (`authoring-a-spec.md`).
  When the SDD Operator calls it ready, the session sets Ready and regenerates the index, and that is
  the state that merges. A Planned spec's body arrives in that same merge, with the spec's superseded
  markers on earlier specs and every edit its `(Ready merge)` criteria name. Its other criteria are
  met at its Completed merge, and a status merge meets none.
- **Ready, and starting.** A spec can start only once every spec in its `depends_on` is Completed;
  until then it is Blocked. Ready does not start a build: starting one takes the SDD Operator's
  go-ahead, and which build starts while another waits is the SDD Operator's call. Being told to
  build an arc is that go-ahead for each of its specs, and the session told orchestrates them
  (`several-agents.md`). Specs are often written well ahead of their build, and a Ready spec sitting
  in the repo is not a signal to start it.
- **In Progress.** When a build starts, the session sets In Progress on `main` by a status merge
  (below). Only an In Progress spec counts as being built, and exactly one is in flight at a time.
  The exception is a deliberate **multi-agent run**, where several sessions build different specs at
  once (an arc run whose independent specs build in parallel is one); what stays serial there is the
  *remote*, not the work (`several-agents.md`). Running several by accident — two sessions that each
  think they are alone — is the thing this rule exists to prevent.
- **Unproven.** When the build's diff reviews have passed, the session sets Unproven on `main` by
  another status merge, rebases its build branch onto `main`, and starts the spec's real run (below)
  on the build branch. An Unproven spec is waiting on its run, not being built, so the next spec may
  start while one is Unproven. The reviewed diff already holds the delivery doc and every completion
  edit (`completion-ritual.md`), so the commits after the run change only the Evidence section's run
  lines and the status.
- **Completed.** When the run passes, the build branch merges into `main`, and that merge sets
  Completed and carries the Evidence section and the delivery doc. A spec's code never merges before
  its real run has passed. When the run fails, the session sets In Progress again by a status merge,
  fixes the code on the branch, puts its diff back through review, sets Unproven, rebases onto
  `main`, and starts the run again.
- **A run that passed while `main` moved.** A session whose run passed while `main` moved tells the
  SDD Operator how many merges `main` has gained since the commit in its Evidence section's Rebased
  onto before it requests the merge, and the SDD Operator decides whether the run is repeated.
- **Reopening.** A Completed spec changes status only when the SDD Operator reopens it. A reopened
  spec goes back to Draft on a spec branch, keeps its Evidence section until its next Completed
  merge replaces it, and comes back through the same gates.

**The status merge.** A status merge is a merge to `main` that sets a spec's status
(SPEC-tooling-000 FR-003). Ready's is the merge of the spec branch, and Completed's is the merge of
the build branch. While a spec's code is on its build branch, `main` reads its In Progress or
Unproven status from a status merge of its own: a commit that changes only the spec's `spec_status`,
a `branch` key naming the build branch by its short name, and the regenerated index. The session
makes it on a **status branch**, cut from `main` for that one merge, once when the build starts (In
Progress), each time a run is about to start (Unproven), and after a failed run (In Progress again),
and it lands like any doc change (`session-rhythm.md` → *Landing the spec*). The build branch never
edits those keys itself; it takes them by rebasing onto `main`. The merge that sets Completed is the
exception: it sets Completed and removes `branch`.

**The real run.** Every spec has a real run, and it happens before the merge (SPEC-tooling-000
FR-002). The real run is the run a spec's acceptance criteria name, and where they name none, its
gates. For a spec that provides a command, it is that command run the way it is run for real, in the
invocations the spec promises (a cost the spec review has already questioned, `reviewer-contract.md`)
and no more; a loop written by hand around the command does not count. For a tooling spec it is its
gates, and the command it provides where it provides one. Review and the gates check a spec against
itself; only the real run checks it against the world. The run is written into the spec's acceptance
criteria and its last phase (`authoring-a-spec.md`), so the build cannot finish without it.

- **What a run may start from.** A real run proves what the command does on its own, so it works
  only from what the command itself has landed. A spec's first real run starts with nothing landed.
  A later run carries on from what earlier real runs of the same command landed, and that counts as
  a real run; what they landed is kept, not cleared to start over (clearing it is the SDD Operator's
  call, `ownership.md`). Anything else on disk proves nothing.
- **Where it runs.** On the build branch, after the session has set Unproven and rebased the branch
  onto `main`. The branch merges only once the run has passed, and that merge sets Completed.
- **The Evidence section** records the run, in the spec file, as its last `##` section:

  ```
  ## Evidence

  - **Command:** `sh scripts/spec-lint.sh && sh scripts/spec-lint-test.sh`
  - **Rebased onto:** 4f2c9e1 (the `main` commit the build branch sat on when the run began)
  - **Code:** 8a71d03 (the build branch commit the run ran)
  - **Started:** 2026-11-14 09:12 UTC
  - **Finished:** 2026-11-14 09:13 UTC
  - **Result:** passed: 0 files failed, 0 warnings; 140 cases passed
  ```

  It holds those six lines, in that order, and nothing else. Three commits write it: the build branch
  adds it with every line `not yet`, before the session sets Unproven; when the run starts, the
  session fills in Command, Rebased onto, Code and Started, leaves Finished and Result `not yet`, and
  commits that on its own; when the run ends, it fills in Finished and Result and commits those with
  the run's numbers. Started and Finished read a UTC date and time, as `2026-11-14 09:12 UTC`. Result
  reads `not yet`, or begins `passed:` or `failed:` followed by the numbers that decide it. A spec
  whose real run is its gates names them in Command. `spec-lint` holds the section to this shape.

**Scheduling.** `depends_on` gates the start: a build begins only once every spec it lists is
Completed, never on a peer's branch. A session working alone takes specs in arc order; in a
deliberate multi-agent run `depends_on` decides what may start, and the arc order gives way to it.
Neither starts a spec: that takes the SDD Operator's go-ahead. Nothing wakes a Blocked spec by itself,
so when a spec is Completed, the session that completed it looks in `docs/specs/index.yaml` for the
specs that depend on it and tells the SDD Operator which are now unblocked.

**Arcs.** Related specs can be grouped into *arcs* with an explicit **build order**, written in each
spec's frontmatter: `arc: <slug>` names the arc and `arc_order: <n>` the spec's place in it, and the
generated `docs/specs/index.yaml` lists every arc in that order. Grouping is a choice; recording the
order of a **size split** (`authoring-a-spec.md`) is not — a spec cut for size always joins an arc.
Build in that order, except that independent specs may build at once (`several-agents.md`); arcs
can have non-obvious dependencies. `spec-lint.sh` fails an ambiguous order
(two specs in one place) and a spec that depends on one later in its own arc, since the order would
then contradict the dependency. Inserting a spec mid-arc renumbers the ones after it — rare, since a
size split appends. If an arc needs *narrative*, it goes in a `docs/specs/ARCS.md` with **one `##`
heading per arc** and a TOC at the top, so a session can load only the arc it's in — narrative only,
never the order and never a status, which have their one home in the frontmatter. The heading names
the **arc**, never its status: status rots the day the next spec lands (`completion-ritual.md`). An arc
is also what an over-scoped spec *becomes*: a spec that runs past the size ceiling in
`authoring-a-spec.md` is cured by a second spec beside it in one arc, rather than by a longer spec.
