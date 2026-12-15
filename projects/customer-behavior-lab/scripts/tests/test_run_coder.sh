#!/usr/bin/env bash
# Tests run_coder.sh's model check (process fix, 2026-12-15): before a coder run, it warns when the model is already
# generating for another job (B-075 ran at 4.7 tokens/s on a shared model and hit the time limit) and when the model
# is not loaded (LM Studio would load it just in time, on a Mac whose memory other jobs share).
# Never calls the real LM Studio or OpenCode: both are stubs (LMS and OPENCODE), and the run happens in a scratch repo.
# Usage: bash scripts/tests/test_run_coder.sh   (prints "N passed"; exit 1 on any failure)
set -uo pipefail

HERE="$(cd "$(dirname "$0")/.." && pwd)"
if ! grep -q 'OPENCODE:-' "$HERE/run_coder.sh"; then
  # Without the OPENCODE override the real coder would run; stop before anything is called.
  echo "FAIL: run_coder.sh does not take OPENCODE from the environment; no case was run"
  echo "0 passed, 1 failed"
  exit 1
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/repo/scripts" "$TMP/bin" "$TMP/logs"
cp "$HERE/run_coder.sh" "$HERE/lms_guard.sh" "$TMP/repo/scripts/"
printf '# Brief B-999: a stub\n' > "$TMP/repo/B-999-stub.md"
git -C "$TMP/repo" init -q
git -C "$TMP/repo" -c user.email=t@t -c user.name=t add -A
git -C "$TMP/repo" -c user.email=t@t -c user.name=t commit -qm stub

# The stub `lms ps --json`: one loaded model, $STUB_MODEL with status $STUB_STATUS ("none" = nothing loaded).
cat > "$TMP/bin/lms" <<'EOF'
#!/usr/bin/env bash
if [[ "${STUB_STATUS}" == "none" ]]; then echo "[]"; exit 0; fi
printf '[{"identifier": "%s", "modelKey": "%s", "status": "%s", "parallel": 4}]\n' "$STUB_MODEL" "$STUB_MODEL" "$STUB_STATUS"
EOF
# The stub coder records that it ran; the stub launchctl says ReelSaver's job is not running.
printf '#!/usr/bin/env bash\necho "{}"\ntouch "%s/ran"\n' "$TMP" > "$TMP/bin/opencode"
printf '#!/usr/bin/env bash\nexit 0\n' > "$TMP/bin/launchctl"
chmod +x "$TMP/bin/"*

passed=0
failed=0
check() {   # check <name> <condition result 0/1>
  if [[ "$2" == 0 ]]; then passed=$((passed + 1)); echo "ok    $1"; else failed=$((failed + 1)); echo "FAIL  $1"; fi
}

run() {     # run <stub model> <stub status> [model arg]; sets OUT (stderr + stdout) and CODE
  rm -f "$TMP/ran"
  OUT="$(cd "$TMP/repo" && STUB_MODEL="$1" STUB_STATUS="$2" LMS="$TMP/bin/lms" OPENCODE="$TMP/bin/opencode" \
    PATH="$TMP/bin:$PATH" bash scripts/run_coder.sh B-999-stub.md "$TMP/logs" ${3:+"$3"} 2>&1)"
  CODE=$?
}

# 1. The model is generating for another job: warn, name it, and still run.
run qwen/qwen4-35b-a3b generating lmstudio/qwen/qwen4-35b-a3b
check "busy model: warns" "$(grep -q 'WARNING: qwen/qwen4-35b-a3b is already generating for another job' <<<"$OUT"; echo $?)"
check "busy model: says the time is not comparable" "$(grep -q 'not comparable' <<<"$OUT"; echo $?)"
check "busy model: the run still happens (a warning, not a refusal)" "$([[ $CODE == 0 && -f $TMP/ran ]]; echo $?)"

# 2. The model is loaded and idle: no warning.
run qwen/qwen4-35b-a3b idle lmstudio/qwen/qwen4-35b-a3b
check "idle model: no warning" "$( ! grep -q 'WARNING' <<<"$OUT"; echo $?)"
check "idle model: the run happens" "$([[ $CODE == 0 && -f $TMP/ran ]]; echo $?)"

# 3. Nothing is loaded: warn that LM Studio may load it just in time.
run qwen/qwen4-35b-a3b none lmstudio/qwen/qwen4-35b-a3b
check "unloaded model: warns" "$(grep -q 'WARNING: qwen/qwen4-35b-a3b is not loaded' <<<"$OUT"; echo $?)"

# 4. Another model is generating, ours is not loaded: the warning names ours, not the busy one.
run qwen/qwen4-35b-a3b generating
check "default model: checks qwen/qwen3.6-35b-a3b, which is not loaded" \
  "$(grep -q 'WARNING: qwen/qwen3.6-35b-a3b is not loaded' <<<"$OUT"; echo $?)"
check "default model: no busy warning for a model it is not using" "$( ! grep -q 'already generating' <<<"$OUT"; echo $?)"

# 5. A model id that only contains ours as a prefix is a different model.
run qwen/qwen4-35b-a3b-mlx generating lmstudio/qwen/qwen4-35b-a3b
check "a longer id is another model: not loaded, not busy" \
  "$(grep -q 'is not loaded' <<<"$OUT" && ! grep -q 'already generating' <<<"$OUT"; echo $?)"

echo "$passed passed, $failed failed"
[[ $failed == 0 ]]
