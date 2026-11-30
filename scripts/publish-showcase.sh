#!/bin/sh
# publish-showcase.sh — builds this repository's own stats page with the example specs in it
# (scripts/build-showcase.sh), and pushes it to the gh-pages branch of REMOTE, which GitHub Pages
# serves. No GitHub Actions minutes are used: the page is built here and pushed as static files.
#
# Maintenance for THIS template repo only; a derived project deletes it, with examples/ and
# scripts/build-showcase.sh. A derived project publishes its own page with the scaffold's
# .github/workflows/stats-pages.yml, or the same way as this script: build with
# `python3 scripts/stats/build_stats.py --out <dir>`, then push <dir> to a gh-pages branch.
#
# Usage: sh scripts/publish-showcase.sh REMOTE     (the remote is named every time, never assumed)
# Run it from the commit you mean to publish; the page names that commit. Pages must be set to
# serve the gh-pages branch from its root.

set -eu

[ $# -eq 1 ] || { echo "usage: sh scripts/publish-showcase.sh REMOTE" >&2; exit 2; }
REMOTE=$1
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
git -C "$ROOT" remote get-url "$REMOTE" > /dev/null || { echo "publish-showcase: no remote named $REMOTE" >&2; exit 2; }

SCRATCH=$(mktemp -d "${TMPDIR:-/tmp}/publish-showcase.XXXXXX")
status=0
(
  set -eu
  sh "$ROOT/scripts/build-showcase.sh" "$SCRATCH/site"
  : > "$SCRATCH/site/.nojekyll"
  head=$(git -C "$ROOT" rev-parse --short HEAD)
  P="$SCRATCH/pages"
  git init --quiet "$P"
  cp -R "$SCRATCH/site/." "$P/"
  git -C "$P" add -A
  git -C "$P" -c user.name=showcase -c user.email=showcase@example.invalid \
    commit --quiet -m "The stats page, built from $head by scripts/publish-showcase.sh"
  # One commit, replacing whatever gh-pages held: the page is a build output with no history
  # worth keeping, and the source commit it names is the record.
  git -C "$P" push --quiet --force "$(git -C "$ROOT" remote get-url "$REMOTE")" HEAD:refs/heads/gh-pages
  echo "publish-showcase: pushed the page built from $head to $REMOTE gh-pages"
) || status=$?
rm -rf "$SCRATCH"
exit "$status"
