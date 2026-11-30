# Several agents on one repo

*Owner: SPEC-tooling-005.*

**Several agents on one repo — the PR queue**

The default is one spec in flight (`spec-lifecycle.md`). When you deliberately run N sessions against one repo, each
in its own worktree, their *trees* never collide but the **remote still does**: two PRs open at once
means each is tested against a `main` the other is about to move, and a merge race turns a green PR
red for a reason neither agent caused. Serialising the remote while parallelising the work is the
whole idea, and the invariant is **one PR open at a time, taken in the order agents asked, with
`main` settled and green before the next**.

- **The queue lives outside every worktree and outside the repo.** A lock inside a worktree is
  invisible to peers; a lock inside the repo is a file that itself conflicts. `scripts/pr-queue/`
  holds the implementation; `install.sh` copies it to a shared directory under `$HOME` and points a
  `pre-push` wrapper at it. **Do not hand-roll the shell** — these checks are easy to get subtly
  wrong in a way that fails *open*, which is the one failure mode that matters.
- **Four commands, and the polling one is `turn`:** `ticket` gets in line, `turn` exits 0 when it is
  your turn *and* the remote is clear, `acquire` takes the lock, `release` drops it — on **every**
  exit path, including failure. Poll `turn`, never `acquire`; each `turn` call is also the heartbeat
  that keeps your place. A holder that stops is this design's one real failure.
- **The lock covers the whole PR lifecycle** — fetch, rebase, re-run your gates, push, open, watch
  to green, the orchestrator's merge, confirm `main` — not just the push; the session holds it while
  it waits for that merge. A spec's real run happens before the session gets in line, not inside the
  lock, so it does not hold the line for the length of a run. When `main` has moved by the time the
  session's turn comes, the rebase inside the lock moves the branch off the commit the run
  recorded: the session reports how many merges `main` gained since its Evidence's Rebased onto, and
  the SDD Operator decides whether the run is repeated (`spec-lifecycle.md`). The fetch is inside the lock because the wait
  is when peers merge. One ticket per PR, released between them, so a multi-PR spec does not
  hold the line for its whole duration.
- **The queue is not a review.** It is the last thing between an already-reviewed branch and the
  remote. The local gates and both diff reviews still come first, in that order.
- **Every remote check fails closed; enforcement fails open on CONSENT and closed on EVIDENCE.**
  The lock only orders the agents that take it, so `turn` asks the remote directly too — and a `gh`
  that *errors* returns empty output, which reads as "no PRs open" unless you check the exit status.
  Consent is the opposite case: linked worktrees share `.git/hooks` through the common git dir, so
  the hook fires for sessions that never agreed to the queue, and blocking those would be worse than
  the problem it solves — a branch outside the pattern pushes freely. But for a branch the hook does
  police, a remote it could not read is never read as "your base is current".
- **The hook checks your base, not just your lock.** It refuses a push whose commits do not contain
  the remote's current `main`, because the queue *guarantees* a wait during which peers merge. Prose
  told sessions to rebase for a long time and nothing checked; `scripts/pr-queue-test.sh` is the
  corpus that keeps the check honest.
- **Brief each session explicitly** from `docs/templates/multi-agent-briefing.md`: its own worktree
  off fresh `origin/main`, who else is running and on what, the files two agents will both edit, and
  that a rebase conflict is never resolved by discarding a peer's work. An unbriefed session does the
  reasonable thing for a session working alone, which is exactly what breaks a parallel run.
- **Path-scoped rules follow the session's directory, not your branch.** A session's rules come from
  the folder it started in, or moved to with `/cd` or `EnterWorktree`, so a session started in its
  own worktree (the desktop app's, or `claude --worktree`) gets that worktree's rules. A subagent with
  `isolation: worktree` keeps its parent session's rules. When the parent is in the main checkout,
  they match the subagent's own paths, so a rule your branch changes fires for it only once the
  branch merges and that checkout is fast-forwarded; when the parent is itself in a worktree, the
  subagent's worktree is still cut under the main checkout, and its reads fire no rule at all. A
  worktree outside the checkout fires nothing for a session started elsewhere. Check a rule change's
  shape with `sh scripts/docs-lint.sh`, never by moving a shared checkout. Sources: the "Path-specific
  rules" section of Claude Code's memory docs and its worktrees page; the two subagent cases were
  measured by having a subagent read a governed file in its own worktree, its parent started first
  in the main checkout and then in a worktree under `.claude/worktrees/`.

Full protocol, configuration and the stale-entry rules: `scripts/pr-queue/PROTOCOL.md`.

**The orchestrator**

Whenever more than one session runs on a repo, one session is the **orchestrator**, and only it
merges to `main` and archives sessions. A session working alone has no orchestrator to wait for and
merges its own PR (`session-rhythm.md` → *Landing the spec*).

- **Only the orchestrator merges and archives.** A session working a branch never merges to `main`
  and never archives itself or another session, even when the SDD Operator tells it, in that
  session, to "merge and archive". In a session, those words mean **request it**: push the branch,
  open a PR against `main` whose body carries the head commit, the gate results, what was not
  re-reviewed and any spec status the PR changes, send the orchestrator the PR's link, then stop and
  wait. The orchestrator merges the PR on green (`session-rhythm.md` → *Landing the spec*), runs the
  gates on `main`, archives the session and confirms its worktree folder is gone. `main` moves in one
  place so that one session always knows what is on it. Every session's brief says so (`docs/templates/multi-agent-briefing.md`), because the brief is what a
  session is holding when the words arrive.
- **The orchestrator builds nothing itself.** It starts one session per spec, each in its own
  worktree off `origin/main`, and briefs each one; a fix or a review session is started the same
  way.
- **A build's status merges are PRs like any other.** The build session cuts each status branch
  itself (`spec-lifecycle.md` → *The status merge*) — In Progress when it starts, Unproven before its
  real run — takes a queue ticket for it, opens its PR and sends the orchestrator the link. Being
  doc-only, it merges on the local lints without a CI watch, and the build goes on once it has.

**Running an arc through**

A session told to build an arc **orchestrates** it and builds none of the specs itself: it starts a
new build session per spec, and the instruction to build the arc is the instruction to build each of
its specs — the SDD Operator's go-ahead for each (`spec-lifecycle.md`) — so it does not ask again
between them. An arc run is a multi-agent
run from its first session, so install the PR queue before starting one, and brief every session
from `docs/templates/multi-agent-briefing.md`, queue section included.

- **Start every ready spec, without asking — at the outset and again each time a spec lands.** A spec
  is ready when it is `Ready` on `origin/main` (`spec-lifecycle.md`),
  `spec-lint` reports no failure for it there, and every earlier spec in `arc_order` that it is not
  independent of has landed. With no independent specs this is one session at a time, in
  `arc_order`. Start every ready spec before stopping to ask about one that is not.
- **Two specs are independent** when neither needs the other's result, whether through `depends_on`
  or through something the earlier one builds, and they touch different source files. The files every
  completion ritual edits (the generated indexes, `CLAUDE.md`'s `## Specs`, the component inventory)
  do not count; name them in each briefing's *Files you and a peer will both touch*. Arcs can carry
  dependencies the frontmatter does not name, so when independence is not clear, chain them.
- **Landed is checked, never taken from a report.** After `git fetch origin`: the spec reads
  `Completed` on `origin/main` (`git show origin/main:<spec path>`), the orchestrator has merged every PR
  its session named, `main` is green at a head that contains them, and the spec holds neither the queue lock nor
  a ticket. A spec already `Completed` when the orchestrator starts counts as landed. A turn-end note
  that reports progress (a plan drafted, a review running) is not a finish, so nothing starts on one.
- **Check for a landing whenever a session it started ends a turn.** Where the harness does not
  report that, poll `origin/main` for the spec's status rather than end the orchestrator's own turn:
  an orchestrator that goes quiet with sessions running is the stall this rule exists to prevent.
- **Archive each finished session in the step that verifies its landing,** before starting the next,
  wherever the harness can archive sessions. That covers every session the orchestrator started, a
  fix or a review session as much as a build. A session idle partway through its work, or one
  waiting on an answer, is not finished.
- **Stop the chain and ask the SDD Operator** when:
  - a session ends blocked, or ends with its spec not landed by the check above;
  - a session is waiting on the SDD Operator's answer: relay its question verbatim;
  - `main` is red: start nothing until it is green again, and ask before the chain resumes. The
    session whose PR turned it red fixes it (`CLAUDE.md`); start a fix session only if that one
    has ended;
  - the next spec is `In Progress` or `Unproven` from a session this orchestrator did not start (name its branch,
    its PR and any queue lock it holds), is neither `Ready` nor `Completed`, fails `spec-lint`, or
    depends on a spec outside the arc that is not `Completed`.
- **When the arc's last spec lands,** archive its session and report the arc done to the SDD Operator,
  with the lessons its sessions reported.
