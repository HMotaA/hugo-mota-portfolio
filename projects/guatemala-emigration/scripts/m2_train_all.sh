#!/bin/bash
# M2 T-204 to T-206 (judge-written): the five pre-registered training runs, the readings and the score.
# Refuses unless docs/prereg-reader.md passes rule_check with --require-pushed (rules before outcomes).
# Takes run/heavy.lock (docs/runbooks/mac.md). Resumable: a run with a card.json, or readings with a preds.jsonl, is
# skipped. Runs 1-3 train at once on the Apple GPU (about 1.2 GB each); then the repeat and the no-A1 run; the SVM
# baseline fits on the CPU beside them. stderr of every step goes to models/reader/logs/ for fit_warnings.py.
# usage: bash scripts/m2_train_all.sh [device]
set -euo pipefail
cd "$(dirname "$0")/.."
DEVICE="${1:-mps}"
PY=.venv/bin/python
OUT=models/reader
LOCK="$PWD/run/heavy.lock"

python3 ../../../studio/skills/pre-registration/scripts/rule_check.py docs/prereg-reader.md --require-pushed
mkdir -p run "$OUT/logs"
if [ -e "$LOCK" ] && kill -0 "$(sed -n 2p "$LOCK")" 2>/dev/null; then
  echo "refused: $LOCK is held by $(sed -n 1p "$LOCK") (pid $(sed -n 2p "$LOCK"))"; exit 2
fi
printf 'm2_train_all\n%s\n' "$$" > "$LOCK"
trap 'rm -f "$LOCK"' EXIT

train() {  # name seed [drop_a1]
  if [ -s "$OUT/$1/card.json" ]; then echo "skip $1 (trained)"; return 0; fi
  "$PY" -m src.reader_train config/reader.yaml "$2" "$OUT/$1" "$DEVICE" ${3:-} \
    > "$OUT/logs/$1.out" 2> "$OUT/logs/$1.err"
  echo "trained $1: $(cat "$OUT/logs/$1.out")"
}

wait_all() {  # waits for every pid, then fails if any failed (a plain `wait a b c` returns only the last status)
  local pid failed=0
  for pid in "$@"; do wait "$pid" || failed=1; done
  if [ "$failed" -ne 0 ]; then echo "a training run failed: see $OUT/logs/" >&2; return 1; fi
}

echo "start $(date -u +%FT%TZ) device $DEVICE"
if [ ! -s "$OUT/svm/preds.jsonl" ]; then
  "$PY" -m src.eval_svm_baseline "$OUT/svm" > "$OUT/logs/svm.out" 2> "$OUT/logs/svm.err" &
  SVM=$!
fi
train seed1 1 & P1=$!
train seed2 2 & P2=$!
train seed3 3 & P3=$!
wait_all "$P1" "$P2" "$P3"
train seed1_repeat 1 & P4=$!
train seed1_noa1 1 drop_a1 & P5=$!
wait_all "$P4" "$P5"
for run in seed1 seed2 seed3 seed1_repeat seed1_noa1; do
  if [ -s "$OUT/$run/preds.jsonl" ]; then echo "skip $run (read)"; continue; fi
  "$PY" scripts/m2_predict.py "$OUT/$run" "$DEVICE" 2> "$OUT/logs/$run.predict.err"
done
if [ -n "${SVM:-}" ]; then wait "$SVM"; fi
echo "svm: $(cat "$OUT/svm/card.json" | tr -d '\n ')"
"$PY" scripts/m2_score.py 2> "$OUT/logs/score.err"
echo "end $(date -u +%FT%TZ)"
