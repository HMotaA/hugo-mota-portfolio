#!/usr/bin/env bash
# Runs the local coder (OpenCode + LM Studio) on one brief. Usage:
#   scripts/run_coder.sh <brief-file> <log-dir> [model]
# Refuses to start while ReelSaver is working; never loads or unloads models.
# Refuses a brief that has not passed `bash scripts/dry_run.sh <brief>` at this commit (scripts/dry_run_stamp.sh).
set -euo pipefail

if [[ $# -lt 2 || $# -gt 3 ]]; then
  echo "usage: scripts/run_coder.sh <brief-file> <log-dir> [model]" >&2
  exit 2
fi
BRIEF="$1"
LOG_DIR="$2"
MODEL="${3:-lmstudio/qwen/qwen4-35b-a3b}"
TIME_LIMIT_SECONDS=900

REPO="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO"
# shellcheck source=lms_guard.sh
source scripts/lms_guard.sh
require_reelsaver_idle

if [[ -n "$(git status --porcelain)" ]]; then
  echo "Commit or stash changes first: the repo must not change during a coder run." >&2
  exit 4
fi

# shellcheck source=dry_run_stamp.sh
source scripts/dry_run_stamp.sh
require_dry_run "$BRIEF"

NAME="$(basename "$BRIEF" .md)"
mkdir -p "$LOG_DIR"
export PATH="/opt/homebrew/bin:$PATH"
PROMPT="You are working in the repository in the current directory. Complete the brief below exactly. When finished, reply with a one-line summary.

$(cat "$BRIEF")"

START="$(date +%s)"
set +e
# OpenCode takes its project folder from $PWD, so set it explicitly (failure F-001).
# macOS has no `timeout`; perl's alarm gives the same time limit.
PWD="$REPO" perl -e "alarm $TIME_LIMIT_SECONDS; exec @ARGV" \
  opencode run --standalone --auto --archived --format json -m "$MODEL" --title "$NAME" "$PROMPT" \
  > "$LOG_DIR/$NAME.jsonl" 2> "$LOG_DIR/$NAME.err"
STATUS=$?
set -e
echo "exit $STATUS in $(( $(date +%s) - START ))s"
if reelsaver_busy; then
  echo "WARNING: ReelSaver ran during this coder run; its time is not comparable." >&2
fi
git status --short
exit "$STATUS"
