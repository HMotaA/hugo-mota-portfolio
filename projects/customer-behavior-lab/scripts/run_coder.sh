#!/usr/bin/env bash
# Runs the local coder (OpenCode + LM Studio) on one brief. Usage:
#   scripts/run_coder.sh <brief-file> <log-dir> [model]
# Refuses to start while ReelSaver is working; never loads or unloads models.
set -euo pipefail

BRIEF="$1"
LOG_DIR="$2"
MODEL="${3:-lmstudio/qwen/qwen3.6-35b-a3b}"
OPENCODE="${OPENCODE:-opencode}"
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

# Warn when the model is shared or not loaded (B-075 ran at 4.7 tokens/s on a model another job was using).
MODEL_ID="${MODEL#lmstudio/}"
case "$(model_status "$MODEL_ID")" in
  generating)
    echo "WARNING: $MODEL_ID is already generating for another job; this run shares it, so it will be slower and its time is not comparable." >&2 ;;
  not-loaded)
    echo "WARNING: $MODEL_ID is not loaded; LM Studio may load it just in time. Check free memory first." >&2 ;;
esac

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
  "$OPENCODE" run --standalone --auto --archived --format json -m "$MODEL" --title "$NAME" "$PROMPT" \
  > "$LOG_DIR/$NAME.jsonl" 2> "$LOG_DIR/$NAME.err"
STATUS=$?
set -e
echo "exit $STATUS in $(( $(date +%s) - START ))s"
if reelsaver_busy; then
  echo "WARNING: ReelSaver ran during this coder run; its time is not comparable." >&2
fi
git status --short
exit "$STATUS"
