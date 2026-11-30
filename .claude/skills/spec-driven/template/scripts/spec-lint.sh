#!/bin/sh
# spec-lint.sh — structural linter for spec files.
#
# FAIL (exit 1):
#   - a spec's frontmatter breaks the subset or a rule below, OR
#   - a spec is missing a required top-level section, OR
#   - a spec contains a banned "Open Questions" / "Checkpoint" header
#     (these are resolved during authoring or in-session, never parked in the spec).
# ERROR (exit 2): the shared frontmatter reader (`frontmatter.awk`, beside this script) is missing,
#   failed, or returned no verdict for a file — the frontmatter checks cannot run, and a check that
#   cannot run must not read as one that passed. Also a run stopped by a signal (HUP, INT, PIPE or
#   TERM), which printed nothing it can stand by.
# WARN (exit 0): soft issues — unfilled template placeholders, FRs with no acceptance
#   criteria, and a spec carrying more FRs than one buildable slice should (see
#   FR_CEILING below). The ceiling is a warn, not a fail: an indivisible spec can
#   legitimately sit above it, and that call belongs to the reviewer, not the lint.
#
# The frontmatter is the ONE home of a spec's id, title, status and dependencies
# (docs/process/knowledge-layout.md); `docs/specs/index.yaml` is generated from it. Checked here,
# because this linter owns the per-spec structure and its population is exactly the spec set — so
# the checks that look across specs (a dependency resolves, an arc order is unambiguous) are checks
# within that population — and because this is the linter CI runs, so a dangling dependency or an
# ambiguous arc cannot merge when the local gate is skipped:
#   F1  the reader refused a line (each printed with its line and the rule it broke)
#   F2  a required key missing or empty: type, id, title, description, spec_status, depends_on
#   F3  type is not Spec
#   F4  id is not SPEC-<system>-NNN (a system from SYSTEMS, three digits), or not the filename's prefix
#   F5  spec_status is not Planned, Ready, In Progress, Unproven or Completed — Draft and Blocked
#       each fail with a message of their own (Draft never reaches main; Blocked is never written)
#   F6  depends_on is not a flow list, names a non-id, names no spec in the directory, or itself
#   F7  arc without arc_order or the reverse; arc not a slug; arc_order not a positive integer
#   F8  two specs in one arc with the same arc_order (the build order is ambiguous)
#   F9  a depends_on naming a spec LATER in the same arc (the order contradicts the dependency)
#   F10 two files carry one id (compared on system and number, from the filename)
#   F13 a depends_on entry listed twice, or a dependency cycle (a spec built after itself)
#   F14 an In Progress or Unproven spec with no `branch` (or one that is not one value)
#   F15 a `branch` on a spec at any other status
#   F16 a Planned spec with a body: a Planned spec is a frontmatter-only stub
# The body (skipped for a Planned stub, which has none; fences and HTML comments skipped):
#   F11 a bold header line (**Status:** and kin) in the body: a second copy of the frontmatter
#   F12 a `# ` title line in the body: the title's one home is the frontmatter `title`
#   F17 a code fence left open
#   F18 a bullet directly under `### In Scope` that does not open with NEW FEATURE:, FEATURE
#       ENHANCEMENT:, REMOVAL: or DECISION:, with nothing between the tag and its colon
#   F19 an acceptance criterion opening with a bracketed or parenthesised merge tag other than
#       (Ready merge)
#   F20 a spec id named in the body that is malformed or names no spec file in the directory
#       (Planned stubs count; a glob such as SPEC-*.md and the placeholder SPEC-XXX are skipped)
# The Evidence section (docs/process/spec-lifecycle.md, The real run):
#   F21 `## Evidence` is not the last `##` section
#   F22 it does not hold exactly its six lines (Command, Rebased onto, Code, Started, Finished,
#       Result), in order, and nothing else but blanks
#   F23 a second `## Evidence` heading
#   F24 Command, Rebased onto, Code and Started are not all `not yet` or all filled in
#   F25 Started or Finished is neither `not yet` nor `YYYY-MM-DD HH:MM UTC`
#   F26 a Completed spec's Evidence still reads `not yet` somewhere
#   F27 a Completed spec's Result does not begin `passed:`
#   F28 a Completed spec has no Evidence section (every spec records its real run). An Unproven
#       spec on `main` has none yet: its status merge carries only spec_status, `branch` and the
#       index, and the section arrives with the Completed merge. Where one has a section, F21–F25
#       hold it.
# The structure, and the run itself:
#   F29 a required top-level section is missing (## Overview, ## Scope, ## Functional
#       Requirements, ## Implementation Phases)
#   F30 a heading at any level names Open Questions or Checkpoint
#   F31 the spec directory given is not a directory, so nothing was linted
#
# Every FAIL line ends its first line with its check's number, as `[F<n>]`, so a failure, its
# fixture in tests/spec-lint/ and this list name the same check. WARNs and ERRORs carry none.
#
# Usage: scripts/spec-lint.sh [spec-dir]     (default: docs/specs)
# POSIX sh — no bashisms; runs anywhere /bin/sh exists.
#
# `scripts/spec-lint-test.sh` is the fixture corpus that proves each check still fires, and
# stays silent where it should. Running this over docs/specs/ proves the specs pass and nothing
# about whether any check works. A change here — or to the reader — runs the corpus; CI runs it
# before the lint.

set -eu

SPEC_DIR="${1:-docs/specs}"
# The reader is resolved beside this script, not from the working directory: this may be run
# from anywhere with a directory argument.
READER="$(cd "$(dirname "$0")" && pwd)/frontmatter.awk"
# Scratch, under $TMPDIR rather than a hardcoded /tmp, and removed on every exit path rather
# than only after a clean pass.
SCRATCH="${TMPDIR:-/tmp}/spec-lint.$$"
MISSING="$SCRATCH.missing"
REC="$SCRATCH.rec"
ONE="$SCRATCH.one"
FMF="$SCRATCH.fm"
KNOWN="$SCRATCH.known"
# A signal EXITS, and the EXIT trap then cleans up: a handler that only cleaned up let the shell
# resume after it with its scratch gone. HUP and PIPE are trapped too, because dash runs no EXIT
# trap when a signal kills it. `scripts/signal-test.sh` (template repo only) holds every script to this.
trap 'rm -f "$MISSING" "$REC" "$ONE" "$ONE.err" "$FMF" "$KNOWN"' EXIT
trap 'exit 2' HUP INT PIPE TERM

# Above this many FRs, a spec has usually stopped being one buildable slice and
# wants splitting into two specs recorded as an arc (docs/process/authoring-a-spec.md).
FR_CEILING=8
# The closed list of this project's systems: a spec id is SPEC-<system>-NNN with <system> from
# this list (docs/process/authoring-a-spec.md). A project extends it here, in the same change that
# adds the first spec of a new system. Deliberately no environment override: a list a caller can
# widen is a list CI can be told to ignore.
SYSTEMS="tooling"
SYSTEM_ALT=$(printf '%s' "$SYSTEMS" | tr ' ' '|')
FORM="SPEC-<system>-NNN (system one of: $SYSTEMS; three digits)"
fail=0
warn=0

# Required top-level sections every spec must have (exact "## " headings).
required_sections="## Overview
## Scope
## Functional Requirements
## Implementation Phases"

# Headings (any level) that must NOT appear.
banned_headers="Open Questions|Checkpoint"

# A spec directory that does not exist is not an empty one. The empty case is a fresh repo with
# nothing to check yet; the missing case is a renamed or mis-typed directory, and a lint that
# reports "nothing to check" over it goes green in CI for the same reason a vanished corpus
# would — so it fails, loudly, and the runner has a case for it.
if [ ! -d "$SPEC_DIR" ]; then
  echo "FAIL  $SPEC_DIR is not a directory, so nothing was linted. Pass the spec directory, or create it. [F31]"
  exit 1
fi
specs=$(find "$SPEC_DIR" -maxdepth 1 -type f -name 'SPEC-*.md' 2>/dev/null | LC_ALL=C sort || true)

# Split the list on newlines only — an unquoted expansion on default IFS turns a
# spec filename containing a space into two nonexistent paths and four bogus FAILs.
IFS='
'

if [ -z "$specs" ]; then
  echo "spec-lint: no SPEC-*.md files in $SPEC_DIR (nothing to check)."
  exit 0
fi

if [ ! -f "$READER" ]; then
  echo "ERROR  the frontmatter reader $READER is missing. spec-lint.sh and frontmatter.awk ship together."
  exit 2
fi

# ── pass 1: every spec through the reader ──────────────────────────────────────
# Two guards, and neither alone is enough: the reader exit status, and exactly one F record
# per file. A reader that dies on a syntax error prints nothing, and every check below would
# then iterate over nothing and pass.
: > "$REC"
for f in $specs; do
  if ! LC_ALL=C awk -f "$READER" "$f" > "$ONE" 2> "$ONE.err"; then
    echo "ERROR  the frontmatter reader failed on $f: $(head -1 "$ONE.err")"
    echo "       Its frontmatter checks cannot run, and a check that cannot run is not a pass."
    exit 2
  fi
  n=$(awk -F'\t' '$2 == "F"' "$ONE" | wc -l | tr -d '[:space:]')
  if [ "$n" != 1 ]; then
    echo "ERROR  the frontmatter reader returned $n verdict records for $f, not one. A reader that"
    echo "       prints nothing makes every frontmatter check pass over nothing."
    exit 2
  fi
  cat "$ONE" >> "$REC"
done

# ── pass 2: the frontmatter checks, per spec and across the set ───────────────
# Output: one `<path><TAB><FAIL line>` per finding, in file order. Cross-spec lookups resolve
# from FILENAMES, not from frontmatter, so one broken neighbour does not cascade into a FAIL on
# every spec that depends on it. A file whose frontmatter the reader refused gets its refusals
# and nothing else: what the other checks would say about a frontmatter that was not read is noise.
awk -v alt="$SYSTEM_ALT" -v form="$FORM" -v known="$KNOWN" '
  BEGIN {
    FS = "\t"; split("type id title description spec_status", req, " ")
    idre = "^SPEC-(" alt ")-[0-9][0-9][0-9]$"
    printf "" > known
  }
  $2 == "E" { ne[$1]++; e[$1, ne[$1]] = $3 "\t" $4; next }
  $2 == "K" { kind[$1, $3] = "K"; kv[$1, $3] = $4; next }
  $2 == "L" { kind[$1, $3] = "L"; nl[$1, $3] = $4; next }
  $2 == "I" { ni[$1, $3]++; li[$1, $3, ni[$1, $3]] = $4; next }
  $2 == "F" {
    nf++; file[nf] = $1; verdict[$1] = $3
    b = $1; sub(/.*\//, "", b)
    # The prefix is SPEC-<system>-NNN followed by `-` or `.md`: SPEC-tooling-0012-x.md has none.
    pre[$1] = ""
    if (match(b, "^SPEC-(" alt ")-[0-9][0-9][0-9]") && substr(b, RLENGTH + 1) ~ /^(-|\.md$)/)
      pre[$1] = substr(b, 1, RLENGTH)
    if (pre[$1] != "") {
      # Three digits and a closed system list make the prefix string the (system, number) pair,
      # so two files with one prefix are two files carrying one id (F10).
      if (!(pre[$1] in npre)) print pre[$1] > known
      npre[pre[$1]]++; ppath[pre[$1], npre[pre[$1]]] = $1
    }
    next
  }
  function out(f, n, msg) { printf "%s\tFAIL  %s: %s [F%d]\n", f, f, msg, n }
  function scalar(f, k) { return (kind[f, k] == "K") ? kv[f, k] : "" }
  END {
    for (i = 1; i <= nf; i++) {
      f = file[i]
      if (verdict[f] == "err") {
        for (j = 1; j <= ne[f]; j++) {
          split(e[f, j], p, "\t")
          printf "%s\tFAIL  %s:%s: frontmatter: %s [F1]\n", f, f, p[1], p[2]
        }
        printf "%s\t      The frontmatter subset: docs/process/knowledge-layout.md (Frontmatter). If this spec predates\n", f
        printf "%s\t      frontmatter, see the same part, Migrating. No other frontmatter check ran on this file.\n", f
        continue
      }
      # F10 — one id per file, from the filename (so it holds whatever the frontmatter says).
      if (pre[f] != "" && npre[pre[f]] > 1)
        for (j = 1; j <= npre[pre[f]]; j++) if (ppath[pre[f], j] != f)
          out(f, 10, "its id " pre[f] " is carried by " ppath[pre[f], j] " too. Two files cannot carry one id: renumber one.")
      # F2 — required keys.
      for (j = 1; j in req; j++) {
        k = req[j]
        if (kind[f, k] == "L") out(f, 2, "frontmatter `" k "` is a list; it takes one value.")
        else if (scalar(f, k) == "") out(f, 2, "frontmatter has no `" k "`, or it is empty. A spec carries type, id, title, description, spec_status and depends_on.")
      }
      if (kind[f, "depends_on"] == "") out(f, 2, "frontmatter has no `depends_on`. Write `depends_on: []` when it depends on nothing.")
      # F3
      if (scalar(f, "type") != "" && scalar(f, "type") != "Spec") out(f, 3, "type is \"" scalar(f, "type") "\", not \"Spec\".")
      # F4
      id = scalar(f, "id")
      if (pre[f] == "") out(f, 4, "the filename has no " form " prefix, so its id cannot be checked against it.")
      if (id != "") {
        if (id !~ idre) out(f, 4, "id \"" id "\" is not " form ".")
        else if (pre[f] != "" && id != pre[f]) out(f, 4, "id \"" id "\" is not the filename prefix " pre[f] ". The id and the filename name one spec.")
      }
      # F5
      s = scalar(f, "spec_status")
      if (s == "Draft")
        out(f, 5, "spec_status is Draft, which never reaches main: a Draft lives only on the spec branch that writes it, and setting Ready is the SDD Operator\047s call (docs/process/spec-lifecycle.md).")
      else if (s == "Blocked")
        out(f, 5, "spec_status is Blocked, which is worked out from depends_on and never written. Write the status the spec is in.")
      else if (s != "" && s != "Planned" && s != "Ready" && s != "In Progress" && s != "Unproven" && s != "Completed")
        out(f, 5, "spec_status \"" s "\" is not one of Planned, Ready, In Progress, Unproven, Completed.")
      # F14 / F15 — `branch` exactly while In Progress or Unproven (spec-lifecycle.md, The status merge).
      if (s == "In Progress" || s == "Unproven") {
        if (kind[f, "branch"] == "L") out(f, 14, "frontmatter `branch` is a list; it takes one value, the build branch\047s short name.")
        else if (scalar(f, "branch") == "") out(f, 14, "spec_status is " s " but there is no `branch` naming its build branch. The status merge sets the two together.")
      } else if (s != "" && kind[f, "branch"] != "")
        out(f, 15, "has a `branch`, which only an In Progress or Unproven spec carries (spec_status is " s "). The Completed merge removes it.")
      # F6
      if (kind[f, "depends_on"] == "K") out(f, 6, "depends_on is not a flow list. Write `depends_on: [SPEC-tooling-001, SPEC-tooling-002]`, or `[]`.")
      else for (j = 1; j <= ni[f, "depends_on"]; j++) {
        d = li[f, "depends_on", j]
        if ((f, d) in listed) { out(f, 13, "depends_on lists " d " twice."); continue }
        listed[f, d] = 1
        if (d !~ idre) out(f, 6, "depends_on names \"" d "\", which is not " form ".")
        else if (d == pre[f]) out(f, 6, "depends_on names " d ", which is this spec.")
        else if (!(d in npre)) out(f, 6, "depends_on names " d ", but no " d "-*.md is in the spec directory.")
      }
      # F7
      a = kind[f, "arc"]; o = kind[f, "arc_order"]
      if (a == "L") out(f, 7, "frontmatter `arc` is a list; it takes one value.")
      if (o == "L") out(f, 7, "frontmatter `arc_order` is a list; it takes one value.")
      if (a == "K" && o != "K") out(f, 7, "arc \"" kv[f, "arc"] "\" has no arc_order. The two go together: arc names the arc, arc_order the place in it.")
      if (o == "K" && a != "K") out(f, 7, "arc_order has no arc. The two go together: arc names the arc, arc_order the place in it.")
      if (a == "K" && kv[f, "arc"] !~ /^[a-z0-9][a-z0-9-]*$/) out(f, 7, "arc \"" kv[f, "arc"] "\" is not a slug (lowercase letters, digits and hyphens).")
      if (o == "K" && kv[f, "arc_order"] !~ /^[1-9][0-9]*$/) out(f, 7, "arc_order \"" kv[f, "arc_order"] "\" is not a positive integer.")
      if (a == "K" && o == "K" && kv[f, "arc_order"] ~ /^[1-9][0-9]*$/) {
        arc[f] = kv[f, "arc"]; ord[f] = kv[f, "arc_order"] + 0
        nslot[arc[f], ord[f]]++; slot[arc[f], ord[f], nslot[arc[f], ord[f]]] = f
      }
    }
    # F13 — a dependency cycle: a walk from this spec through depends_on (resolved by filename)
    # that comes back to it. Depending on itself directly is F6; this is the longer loop.
    for (i = 1; i <= nf; i++) {
      f = file[i]
      if (verdict[f] != "ok") continue
      split("", seen); sp = 0; cyc = 0
      for (j = 1; j <= ni[f, "depends_on"]; j++) { d = li[f, "depends_on", j]
        for (m = 1; m <= npre[d]; m++) if (ppath[d, m] != f) stack[++sp] = ppath[d, m] }
      while (sp > 0) {
        g = stack[sp--]
        if (g == f) { cyc = 1; break }
        if ((g in seen) || verdict[g] != "ok") continue
        seen[g] = 1
        for (j = 1; j <= ni[g, "depends_on"]; j++) { d = li[g, "depends_on", j]
          for (m = 1; m <= npre[d]; m++) stack[++sp] = ppath[d, m] }
      }
      if (cyc) out(f, 13, "depends_on leads back to this spec — a dependency cycle, so no build order exists. Break the cycle.")
    }
    # F8 and F9 need every file read first.
    for (i = 1; i <= nf; i++) {
      f = file[i]
      if (!(f in arc)) continue
      n = nslot[arc[f], ord[f]]
      if (n > 1) for (j = 1; j <= n; j++) if (slot[arc[f], ord[f], j] != f)
        out(f, 8, "arc \"" arc[f] "\" has arc_order " ord[f] " here and in " slot[arc[f], ord[f], j] ". The build order is ambiguous: give each spec its own place.")
      for (j = 1; j <= ni[f, "depends_on"]; j++) {
        d = li[f, "depends_on", j]
        for (m = 1; m <= npre[d]; m++) {
          g = ppath[d, m]
          if ((g in arc) && arc[g] == arc[f] && ord[g] > ord[f])
            out(f, 9, "depends_on names " d ", which comes later in arc \"" arc[f] "\" (arc_order " ord[g] " after " ord[f] "). The authored order contradicts the dependency.")
        }
      }
    }
  }
' "$REC" > "$FMF"

# ── pass 3: per spec, the frontmatter findings and the body checks ────────────
for f in $specs; do
  file_fail=0

  # --- frontmatter (pass 2) ---
  if F="$f" awk -F'\t' '$1 == ENVIRON["F"] { found = 1; sub(/^[^\t]*\t/, ""); print } END { exit !found }' "$FMF"; then
    file_fail=1
  fi

  # The status the reader read, or "" when the frontmatter was refused: a check that turns on the
  # status runs only on a status that was read.
  st=$(F="$f" awk -F'\t' '$1 == ENVIRON["F"] && $2 == "F" { v = $3 } $1 == ENVIRON["F"] && $2 == "K" && $3 == "spec_status" { s = $4 } END { if (v == "ok") print s }' "$REC")
  body=$(F="$f" awk -F'\t' '$1 == ENVIRON["F"] && $2 == "B" { print $3 }' "$REC")

  # --- F16: a Planned spec is a frontmatter-only stub (docs/process/knowledge-layout.md, A spec's
  # keys). Its body arrives with the merge that sets Ready, so every body check, the required
  # sections and the WARNs skip it; the frontmatter checks above still apply.
  if [ "$st" = Planned ]; then
    if awk -v start="${body:-1}" -v file="$f" '
      FNR < start { next }
      { line = $0; sub(/\r$/, "", line) }
      line !~ /^[[:space:]]*$/ {
        printf "FAIL  %s: line %d: the spec is Planned, so it is a frontmatter-only stub, but it has a body. [F16]\n", file, FNR
        printf "      A Planned spec has no body: the body arrives with the merge that sets Ready. Delete it, or set the status\n"
        printf "      it is in.\n"
        found = 1; exit
      }
      END { exit !found }
    ' "$f"; then
      file_fail=1
    fi
    [ "$file_fail" -eq 0 ] && echo "ok    $f" || fail=$((fail + 1))
    continue
  fi

  # --- F17 to F28: the ported body checks, outside fenced blocks and HTML comments (a comment
  # may span lines, and text either side of a one-line comment is still read). Scanned from the
  # first body line, so the frontmatter `id` and `depends_on` (F4, F6) are not read twice.
  if awk -v start="${body:-1}" -v file="$f" -v status="$st" -v known="$KNOWN" \
        -v alt="$SYSTEM_ALT" -v form="$FORM" '
    BEGIN {
      while ((getline l < known) > 0) k[l] = 1
      idre = "^SPEC-(" alt ")-[0-9][0-9][0-9]$"
      slug = "^SPEC-(" alt ")-[0-9][0-9][0-9]-[A-Za-z0-9._-]+$"
      split("Command|Rebased onto|Code|Started|Finished|Result", label, "|")
      stamp = "^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9] [0-9][0-9]:[0-9][0-9] UTC$"
    }
    function out(n, ln, msg) { printf "FAIL  %s: line %d: %s [F%d]\n", file, ln, msg, n; found = 1 }
    FNR < start { next }
    { line = $0; sub(/\r$/, "", line) }
    # A fenced line inside the Evidence section is a line the section must not hold (F22).
    !in_comment && in_fence {
      if (in_ev) { ev_n++; ev[ev_n] = line; ev_line[ev_n] = FNR }
      if (line ~ /^[ \t]*(```|~~~)/) in_fence = 0
      next
    }
    !in_comment && line ~ /^[ \t]*(```|~~~)/ {
      if (in_ev) { ev_n++; ev[ev_n] = line; ev_line[ev_n] = FNR }
      in_fence = 1; fence_at = FNR; next
    }
    {
      vis = ""; s = line
      while (s != "") {
        if (in_comment) {
          i = index(s, "-->"); if (!i) { s = ""; break }
          s = substr(s, i + 3); in_comment = 0
        } else {
          i = index(s, "<!--"); if (!i) { vis = vis s; s = ""; break }
          vis = vis substr(s, 1, i - 1); s = substr(s, i + 4); in_comment = 1
        }
      }
    }
    vis ~ /^#+[ \t]/ {
      in_scope = (vis ~ /^### In Scope[ \t]*$/)
      if (vis ~ /^## /) {
        if (vis ~ /^## Evidence[ \t]*$/) {
          ev_count++
          if (ev_count == 2) { out(23, FNR, "a second ## Evidence heading; the first is at line " ev_at ". A spec records one real run."); in_ev = 0 }
          if (ev_count == 1) { ev_at = FNR; in_ev = 1 }
        } else if (in_ev) {
          t = vis; sub(/^## /, "", t)
          out(21, FNR, "## " t " follows the Evidence section, which is the last ## section."); in_ev = 0
        }
      }
    }
    in_ev && vis !~ /^## / && vis !~ /^[ \t]*$/ { ev_n++; ev[ev_n] = vis; ev_line[ev_n] = FNR }
    in_scope && vis ~ /^[-*+][ \t]/ {
      if (vis !~ /^[-*+][ \t]+(NEW FEATURE|FEATURE ENHANCEMENT|REMOVAL|DECISION):/)
        out(18, FNR, "an In Scope bullet opens with none of NEW FEATURE:, FEATURE ENHANCEMENT:, REMOVAL: or DECISION:, with nothing between the tag and its colon.")
    }
    # F19 — a criterion opening with a merge tag, in parentheses or brackets.
    vis ~ /^[ \t]*[-*] \[[ xX]\] [(\[]/ {
      t = vis; sub(/^[ \t]*[-*] \[[ xX]\] /, "", t); o = substr(t, 1, 1); c = (o == "(") ? ")" : "]"
      t = substr(t, 2); i = index(t, c)
      if (i) {
        t = substr(t, 1, i - 1)
        if (tolower(t) ~ / merge$/ && t != "Ready merge")
          out(19, FNR, "the criterion opens with " o t c "; the one merge a criterion may name is (Ready merge).")
      }
    }
    # F20 — every spec id named in the body resolves to a spec file in the directory.
    {
      rest = vis
      while (match(rest, /SPEC-[A-Za-z0-9-]*/)) {
        before = (RSTART > 1) ? substr(rest, RSTART - 1, 1) : ""
        tok = substr(rest, RSTART, RLENGTH)
        after = substr(rest, RSTART + RLENGTH, 3)
        rest = substr(rest, RSTART + RLENGTH)
        if (before ~ /[A-Za-z0-9-]/) continue
        if (tok == "SPEC-" || tok == "SPEC-XXX") continue
        if (tok ~ /-$/ && substr(after, 1, 1) == "*") continue
        if (after == ".md" && tok ~ slug) { n = split(tok, p, "-"); tok = p[1] "-" p[2] "-" p[3] }
        if (tok !~ idre) { out(20, FNR, "names " tok ", which is not " form "."); continue }
        if (!(tok in k)) out(20, FNR, "names " tok ", but no " tok "-*.md is in the spec directory.")
      }
    }
    END {
      if (in_fence) out(17, fence_at, "the code fence opened here never closes, so what follows it goes unchecked.")
      if (ev_count >= 1) {
        good = (ev_n == 6)
        for (i = 1; good && i <= 6; i++) {
          pre = "- **" label[i] ":**"
          if (index(ev[i], pre) != 1) good = 0
          else { v[i] = substr(ev[i], length(pre) + 1); gsub(/^[ \t]+|[ \t]+$/, "", v[i]) }
        }
        if (!good)
          out(22, ev_at, "the Evidence section holds " ev_n " line(s); it holds exactly Command, Rebased onto, Code, Started, Finished and Result, as - **Label:** value, in that order, and nothing else.")
        else {
          c = 0; for (i = 1; i <= 4; i++) if (v[i] == "not yet") c++
          if (c > 0 && c < 4)
            out(24, ev_line[1], "Command, Rebased onto, Code and Started are filled in together; " c " of the 4 read not yet.")
          for (i = 4; i <= 5; i++)
            if (v[i] != "not yet" && v[i] !~ stamp)
              out(25, ev_line[i], label[i] " reads \"" v[i] "\", which is neither a UTC date and time, as 2026-11-14 09:12 UTC, nor not yet.")
          if (status == "Completed") {
            for (i = 1; i <= 6; i++)
              if (v[i] == "not yet") { out(26, ev_line[i], "the spec is Completed, but " label[i] " still reads not yet."); break }
            if (v[6] !~ /^passed:/)
              out(27, ev_line[6], "the spec is Completed, but its Result does not begin passed:")
          }
        }
      } else if (status == "Completed") {
        printf "FAIL  %s: the spec is %s but has no ## Evidence section. [F28]\n", file, status
        printf "      Every spec records its real run there (docs/process/spec-lifecycle.md, The real run).\n"
        found = 1
      }
      exit !found
    }
  ' "$f"; then
    file_fail=1
  fi

  # --- F11 / F12: a bold header line, or a `# ` title line, in the body is a second copy of the
  # frontmatter. Outside fenced blocks and HTML comments, so a spec that quotes the old header form
  # in an example is not told to delete its example. Scanned from the first body line; a file with
  # no frontmatter is scanned whole, since that is exactly the file still carrying its header.
  if awk -v start="${body:-1}" -v file="$f" '
    FNR < start { next }
    { line = $0; sub(/\r$/, "", line) }
    in_comment { if (line ~ /-->/) in_comment = 0; next }
    in_fence   { if (line ~ /^[[:space:]]*(```|~~~)/) in_fence = 0; next }
    line ~ /^[[:space:]]*(```|~~~)/ { in_fence = 1; next }
    { gsub(/<!--[^>]*-->/, "", line) }
    line ~ /<!--/ { in_comment = 1; next }
    line ~ /^\*\*(ID|Status|Last Updated|Depends On):\*\*/ {
      printf "FAIL  %s: line %d is a bold header line (%s) — if this spec predates frontmatter, see docs/process/knowledge-layout.md, Migrating. [F11]\n", file, FNR, substr(line, 1, 40)
      printf "      Its field lives in the frontmatter now; delete the line.\n"
      found = 1
    }
    line ~ /^# / {
      printf "FAIL  %s: line %d is a `# ` title line (%s) — if this spec predates frontmatter, see docs/process/knowledge-layout.md, Migrating. [F12]\n", file, FNR, substr(line, 1, 40)
      printf "      The title has one home, the frontmatter `title`; delete the line.\n"
      found = 1
    }
    END { exit !found }
  ' "$f"; then
    file_fail=1
  fi

  # --- required sections ---
  echo "$required_sections" | while IFS= read -r sec; do
    [ -n "$sec" ] || continue
    grep -qiE "^${sec}([[:space:]]|\$)" "$f" || echo "MISSING|$sec"
  done > "$MISSING"
  if [ -s "$MISSING" ]; then
    while IFS='|' read -r _ sec; do
      echo "FAIL  $f: missing required section '$sec' [F29]"
    done < "$MISSING"
    file_fail=1
  fi
  rm -f "$MISSING"

  # --- banned headers (any heading level) ---
  if grep -qiE "^#{1,6}[[:space:]].*(${banned_headers})" "$f"; then
    echo "FAIL  $f: contains banned header(s) — resolve in spec/session, don't park them: [F30]"
    grep -inE "^#{1,6}[[:space:]].*(${banned_headers})" "$f" | head -3 | sed 's/^/        line /'
    file_fail=1
  fi

  # --- WARN: unfilled template placeholders ---
  if grep -qE '\[Feature Name\]|\[Requirement Name\]|SPEC-XXX' "$f"; then
    echo "WARN  $f: unfilled template placeholder(s) (e.g. [Feature Name], [Requirement Name], SPEC-XXX)"
    warn=$((warn + 1))
  fi

  # --- WARN: FRs present but no acceptance criteria ---
  if grep -qE '^### FR-' "$f" && ! grep -qiE 'Acceptance Criteria' "$f"; then
    echo "WARN  $f: has FR-* requirements but no 'Acceptance Criteria'"
    warn=$((warn + 1))
  fi

  # --- WARN: more FRs than one spec should carry ---
  # Level-3 headings only (what the spec template emits, and what the check
  # above already uses), outside fenced blocks and HTML comments, counted as
  # distinct IDs. Without the skips, a spec that quotes FR headings in an
  # example — or comments some out while splitting — is told to split on
  # requirements it does not have. A comment is closed before a fence is
  # opened, so a ``` inside a comment cannot swallow the rest of the file;
  # ~~~ counts as a fence; and a one-line <!-- … --> is stripped rather than
  # skipped, so a heading with a trailing note still counts.
  fr_count=$(awk '
    { line = $0 }
    in_comment { if (line ~ /-->/) in_comment = 0; next }
    in_fence   { if (line ~ /^[[:space:]]*(```|~~~)/) in_fence = 0; next }
    line ~ /^[[:space:]]*(```|~~~)/ { in_fence = 1; next }
    { gsub(/<!--[^>]*-->/, "", line) }
    line ~ /<!--/ { in_comment = 1; next }
    match(line, /^### FR-[0-9]+/) { print substr(line, RSTART + 4, RLENGTH - 4) }
  ' "$f" | sort -u | wc -l | tr -d '[:space:]')
  if [ "${fr_count:-0}" -gt "$FR_CEILING" ]; then
    echo "WARN  $f: $fr_count FRs (over the $FR_CEILING ceiling) — split into two specs and record them as an arc"
    warn=$((warn + 1))
  fi

  [ "$file_fail" -eq 0 ] && echo "ok    $f" || fail=$((fail + 1))
done

echo "----"
echo "spec-lint: $fail file(s) failed, $warn warning(s)."
[ "$fail" -eq 0 ] || exit 1
