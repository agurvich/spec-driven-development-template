#!/bin/sh
# build-showcase.sh — builds this repository's own stats page, with the example specs in it.
#
# Maintenance for THIS template repo only, like the mirror scripts: a derived project deletes it,
# with examples/ and scripts/publish-showcase.sh, which pushes the page to gh-pages. The scaffold's stats page reads
# docs/specs/, which here holds only the tooling specs the scaffold ships. The examples in
# examples/specs/ show what the page looks like for a project at several stages, and must never
# ship in the scaffold, so they live outside it, and this script puts them in for the build only:
#
#   1. clone this repository into a scratch directory (the clone keeps the whole history and
#      every branch, as remote branches);
#   2. copy examples/specs/ into docs/specs/ and examples/spec-delivery/ into docs/spec-delivery/,
#      add the example systems to SYSTEMS in the clone's scripts/spec-lint.sh, and commit;
#   3. for each examples/branches/<branch>/, make <branch> in the clone from that commit, with
#      those spec files over docs/specs/ and SHOWCASE_MAIN replaced by the commit's short sha, so
#      an Unproven example's run is read from its branch the way a real one is;
#   4. run scripts/stats/build_stats.py in the clone, writing to OUT, then put the source's own
#      HEAD in place of the scratch commit's sha in what it wrote, so the page names a commit a
#      reader can open (the scratch commit is this one plus the examples).
#
# The working tree is never changed. Usage: sh scripts/build-showcase.sh OUT
# POSIX sh; needs git and python3, as the stats page does.

set -eu

[ $# -eq 1 ] || { echo "usage: sh scripts/build-showcase.sh OUT" >&2; exit 2; }
case $1 in /*) OUT=$1 ;; *) OUT="$(pwd)/$1" ;; esac
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
EXAMPLE_SYSTEMS="shop web"

SCRATCH=$(mktemp -d "${TMPDIR:-/tmp}/showcase.XXXXXX")
C="$SCRATCH/repo"
status=0
(
  set -eu
  git clone --quiet --no-hardlinks "$ROOT" "$C"
  cd "$C"
  # The clone's own branches are the source's remote branches too, so a pushed branch an
  # Unproven tooling spec names is read the same way here as in the source.
  git -C "$ROOT" for-each-ref --format='%(refname)' refs/remotes/origin | while IFS= read -r ref; do
    name=${ref#refs/remotes/origin/}
    [ "$name" = HEAD ] || git fetch --quiet "$ROOT" "+$ref:refs/remotes/origin/$name"
  done
  cp "$ROOT"/examples/specs/*.md docs/specs/
  cp "$ROOT"/examples/spec-delivery/*.md docs/spec-delivery/
  grep -q '^SYSTEMS="tooling"$' scripts/spec-lint.sh || {
    echo "build-showcase: scripts/spec-lint.sh has no line SYSTEMS=\"tooling\" to extend" >&2
    exit 1
  }
  sed "s/^SYSTEMS=\"tooling\"\$/SYSTEMS=\"tooling $EXAMPLE_SYSTEMS\"/" scripts/spec-lint.sh > scripts/spec-lint.sh.new
  mv scripts/spec-lint.sh.new scripts/spec-lint.sh
  git add -A
  git -c user.name=showcase -c user.email=showcase@example.invalid commit --quiet -m "showcase: the example specs"
  main=$(git rev-parse --short HEAD)
  # The commit, not a branch name: a CI checkout is a detached HEAD, where a name reads "HEAD".
  here=$(git rev-parse HEAD)
  (cd "$ROOT/examples/branches" && find . -name '*.md' -type f) | while IFS= read -r f; do
    branch=$(dirname "${f#./}")
    git checkout --quiet "$branch" 2>/dev/null || git checkout --quiet -b "$branch" "$here"
    sed "s/SHOWCASE_MAIN/$main/g" "$ROOT/examples/branches/${f#./}" > "docs/specs/$(basename "$f")"
    git add -A
    git -c user.name=showcase -c user.email=showcase@example.invalid commit --quiet -m "showcase: $branch"
    git checkout --quiet --detach "$here"
  done
  python3 scripts/stats/build_stats.py --out "$OUT"
  src=$(git -C "$ROOT" rev-parse --short HEAD)
  for f in "$OUT/index.html" "$OUT/stats.json"; do
    sed "s/$main/$src/g" "$f" > "$f.new" && mv "$f.new" "$f"
  done
  if grep -q "$main" "$OUT/index.html" "$OUT/stats.json"; then
    echo "build-showcase: the scratch sha $main is still in the page" >&2
    exit 1
  fi
) || status=$?
rm -rf "$SCRATCH"
exit "$status"
