#!/usr/bin/env bash
# Dry-runs one brief with the studio's dry_run_brief.py and, only when it exits 0, writes the stamp that
# run_coder.sh requires. Usage: bash scripts/dry_run.sh <brief-file>
# DRY_RUN_SCRIPT overrides the checker's path (tests only); paths may contain spaces.
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "usage: bash scripts/dry_run.sh <brief-file>" >&2
  exit 2
fi
BRIEF="$1"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO"
# shellcheck source=dry_run_stamp.sh
source scripts/dry_run_stamp.sh

if [[ -n "$(git status --porcelain)" ]]; then
  echo "Commit the brief and its tests first: a stamp names a commit." >&2
  exit 4
fi

KEY="$(stamp_key "$BRIEF")"
CHECKER="${DRY_RUN_SCRIPT:-$REPO/../../../studio/skills/coder-brief/scripts/dry_run_brief.py}"
set +e
python3 "$CHECKER" "$BRIEF"
STATUS=$?
set -e
if [[ "$STATUS" -ne 0 ]]; then
  echo "dry run exit $STATUS: no stamp written" >&2
  exit "$STATUS"
fi
mkdir -p "$DRY_RUN_STAMPS"
printf 'brief %s\ncommit %s\ndate %s\n' "$BRIEF" "$(git rev-parse HEAD)" "$(date -u +%FT%TZ)" > "$DRY_RUN_STAMPS/$KEY"
echo "dry run exit 0: stamp $KEY"
