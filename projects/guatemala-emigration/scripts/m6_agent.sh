#!/bin/bash
# M6 T-607 and T-608 (judge-written): one dev iteration of "Ask the study", or the one-time sealed run.
# Refuses unless docs/prereg-agent.md passes rule_check with --require-pushed (rules before outcomes). Takes
# run/heavy.lock (docs/runbooks/mac.md); refuses while ReelSaver is busy. Rebuilds agent/aggregates.duckdb from the
# allow-listed tables first. The loop is resumable: answered questions are skipped.
# usage: bash scripts/m6_agent.sh dev <iteration 0-4> | sealed
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
LOCK="$PWD/run/heavy.lock"
SEALED="$HOME/gtm-private/eval-agent/sealed.jsonl"
MARKER="$HOME/gtm-private/.opened-agent-sealed"
SEALED_SHA=08baa6191b0eef37d89d7142fb4c3516b51502ee9c3a6ef0291decd0ffd12314
MODE="${1:?usage: m6_agent.sh dev N | sealed}"

python3 ../../../studio/skills/pre-registration/scripts/rule_check.py docs/prereg-agent.md --require-pushed
RULE=$(git log --format=%h --diff-filter=A -- docs/prereg-agent.md | tail -1)
if ! git diff --quiet HEAD -- config/agent.yaml config/agent_prompt.yaml src/; then
  echo "refused: config/agent*.yaml or src/ differ from the last commit"; exit 2
fi
source scripts/lms_guard.sh
require_reelsaver_idle
mkdir -p run results/agent
if [ -e "$LOCK" ] && kill -0 "$(sed -n 2p "$LOCK")" 2>/dev/null; then
  echo "refused: $LOCK is held by $(sed -n 1p "$LOCK") (pid $(sed -n 2p "$LOCK"))"; exit 2
fi
printf 'm6_agent %s\n%s\n' "$MODE" "$$" > "$LOCK"
trap 'rm -f "$LOCK"' EXIT

"$PY" -m src.publish_aggregates config/agent.yaml agent/aggregates.duckdb > /dev/null
case "$MODE" in
  dev)
    N="${2:?iteration}"
    [[ "$N" =~ ^[0-4]$ ]] || { echo "refused: at most 5 dev iterations (0 to 4)"; exit 2; }
    QUESTIONS=agent/questions_dev.jsonl
    NAME="dev-$N"
    ;;
  sealed)
    # A run that stopped before scoring may resume (the loop skips answered questions); a scored run never reruns.
    if [ -e "$MARKER" ] && [ "$(wc -l < "$MARKER")" -ge 2 ]; then
      echo "refused: the sealed half was opened and scored ($(head -1 "$MARKER"))"; exit 2
    fi
    [ "$(shasum -a 256 "$SEALED" | cut -c1-64)" = "$SEALED_SHA" ] || { echo "refused: sealed file hash differs"; exit 2; }
    QUESTIONS="$SEALED"
    NAME=sealed
    [ -e "$MARKER" ] || date -u +%FT%TZ > "$MARKER"
    ;;
  *) echo "usage: m6_agent.sh dev N | sealed"; exit 2 ;;
esac
OUT=results/agent/$NAME
mkdir -p "$OUT"
AS_OF=$(cat "$OUT/as_of" 2>/dev/null || date +%F)
echo "$AS_OF" > "$OUT/as_of"
{
  echo "{\"rule_commit\": \"$RULE\", \"mode\": \"$NAME\", \"started\": \"$(date -u +%FT%TZ)\","
  echo " \"questions_sha256\": \"$(shasum -a 256 "$QUESTIONS" | cut -c1-64)\","
  echo " \"prompt_sha256\": \"$(shasum -a 256 config/agent_prompt.yaml | cut -c1-64)\","
  echo " \"config_sha256\": \"$(shasum -a 256 config/agent.yaml | cut -c1-64)\", \"commit\": \"$(git rev-parse --short HEAD)\"}"
} > "$OUT/run.json"
"$PY" -m src.agent_loop "$QUESTIONS" "$OUT/answers.jsonl" --as-of "$AS_OF" 2> "$OUT/loop.err"
"$PY" -m src.eval_agent "$QUESTIONS" "$OUT/answers.jsonl" "results/agent/$NAME.json" "$OUT/answered.md"
echo "$RULE" > "results/agent/$NAME.json.rule"
if [ "$MODE" = sealed ]; then
  shasum -a 256 "results/agent/$NAME.json" | cut -c1-64 >> "$MARKER"
fi
echo "done $NAME $(date -u +%FT%TZ)"
