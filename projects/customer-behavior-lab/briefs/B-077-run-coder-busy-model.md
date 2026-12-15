# Brief B-077 (failed 2026-12-15, F-021: these files are the judge's; see LOG.md): run_coder.sh warns about a busy or unloaded model (exact-code brief; process fix, 2026-12-15)

## Goal
B-075 ran at 4.7 tokens a second because another job was already using the same model, and it hit the 900 s limit.
Before a run, `scripts/run_coder.sh` must now warn when its model is already generating for another job, and when the
model is not loaded at all (LM Studio would load it just in time, on a Mac whose memory other jobs share). It warns;
it never refuses, loads or unloads anything. `OPENCODE` lets the test use a stub coder.

Apply exactly the diff below. `scripts/tests/test_run_coder.sh` must pass. **Do not edit any test.**

## Files to read (only these)
- `scripts/run_coder.sh` and `scripts/lms_guard.sh`, only to apply the edits. **Do not open any other file.** Don't `cd`.
- Do not read `docs/`, `briefs/`, `site/`, `spike/`, `reports/` or `scripts/tests/`: everything you need is in this brief.

## Apply exactly this diff; change nothing else
```diff
diff --git a/scripts/lms_guard.sh b/scripts/lms_guard.sh
index e5fd4ba..11c3b8e 100755
--- a/scripts/lms_guard.sh
+++ b/scripts/lms_guard.sh
@@ -14,6 +14,13 @@ loaded_identifiers() {
   "$LMS" ps --json | python3 -c 'import json, sys; [print(m["identifier"]) for m in json.load(sys.stdin)]'
 }
 
+# Prints the status of the loaded model whose identifier is exactly $1 ("generating", "idle", ...), or "not-loaded".
+model_status() {
+  "$LMS" ps --json | python3 -c 'import json, sys
+found = [m for m in json.load(sys.stdin) if m["identifier"] == sys.argv[1]]
+print(found[0].get("status", "unknown") if found else "not-loaded")' "$1"
+}
+
 # Succeeds (exit 0) when ReelSaver has a model loaded or its job is running.
 reelsaver_busy() {
   if loaded_identifiers | grep -q "^${REELSAVER_PREFIX}"; then
diff --git a/scripts/run_coder.sh b/scripts/run_coder.sh
index 38d3ba8..594847c 100755
--- a/scripts/run_coder.sh
+++ b/scripts/run_coder.sh
@@ -7,6 +7,7 @@ set -euo pipefail
 BRIEF="$1"
 LOG_DIR="$2"
 MODEL="${3:-lmstudio/qwen/qwen3.6-35b-a3b}"
+OPENCODE="${OPENCODE:-opencode}"
 TIME_LIMIT_SECONDS=900
 
 REPO="$(cd "$(dirname "$0")/.." && pwd)"
@@ -20,6 +21,15 @@ if [[ -n "$(git status --porcelain)" ]]; then
   exit 4
 fi
 
+# Warn when the model is shared or not loaded (B-075 ran at 4.7 tokens/s on a model another job was using).
+MODEL_ID="${MODEL#lmstudio/}"
+case "$(model_status "$MODEL_ID")" in
+  generating)
+    echo "WARNING: $MODEL_ID is already generating for another job; this run shares it, so it will be slower and its time is not comparable." >&2 ;;
+  not-loaded)
+    echo "WARNING: $MODEL_ID is not loaded; LM Studio may load it just in time. Check free memory first." >&2 ;;
+esac
+
 NAME="$(basename "$BRIEF" .md)"
 mkdir -p "$LOG_DIR"
 export PATH="/opt/homebrew/bin:$PATH"
@@ -32,7 +42,7 @@ set +e
 # OpenCode takes its project folder from $PWD, so set it explicitly (failure F-001).
 # macOS has no `timeout`; perl's alarm gives the same time limit.
 PWD="$REPO" perl -e "alarm $TIME_LIMIT_SECONDS; exec @ARGV" \
-  opencode run --standalone --auto --archived --format json -m "$MODEL" --title "$NAME" "$PROMPT" \
+  "$OPENCODE" run --standalone --auto --archived --format json -m "$MODEL" --title "$NAME" "$PROMPT" \
   > "$LOG_DIR/$NAME.jsonl" 2> "$LOG_DIR/$NAME.err"
 STATUS=$?
 set -e
```

## Rules
- Only these lines of these two files; small targeted edits (never rewrite a file). Keep the files executable.
- Never run `scripts/run_coder.sh` yourself, and never run `lms` or `opencode`: the test runs them as stubs.
- Every file ends with a newline.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `bash scripts/tests/test_run_coder.sh`
