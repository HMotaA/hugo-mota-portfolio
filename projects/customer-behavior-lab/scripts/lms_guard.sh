#!/usr/bin/env bash
# Shared LM Studio guards for the bake-off and coder runs. Source this file; do not run it.
#
# ReelSaver (a separate tool on this Mac) loads its own models under the "reelsaver-" prefix.
# The studio must never unload them, and must not start a timed run while ReelSaver is working,
# because both would share the GPU and the timings would be wrong.

LMS="${LMS:-$HOME/.lmstudio/bin/lms}"
REELSAVER_PREFIX="reelsaver-"
REELSAVER_JOB="com.hugo.reelsaver"

# Prints the identifiers of all loaded models, one per line.
loaded_identifiers() {
  "$LMS" ps --json | python3 -c 'import json, sys; [print(m["identifier"]) for m in json.load(sys.stdin)]'
}

# Prints the status of the loaded model whose identifier is exactly $1 ("generating", "idle", ...), or "not-loaded".
model_status() {
  "$LMS" ps --json | python3 -c 'import json, sys
found = [m for m in json.load(sys.stdin) if m["identifier"] == sys.argv[1]]
print(found[0].get("status", "unknown") if found else "not-loaded")' "$1"
}

# Succeeds (exit 0) when ReelSaver has a model loaded or its job is running.
reelsaver_busy() {
  if loaded_identifiers | grep -q "^${REELSAVER_PREFIX}"; then
    return 0
  fi
  # launchctl prints "PID  status  label"; the PID is "-" when the job is not running.
  local pid
  pid="$(launchctl list 2>/dev/null | awk -v job="$REELSAVER_JOB" '$3 == job {print $1}')"
  [[ -n "$pid" && "$pid" != "-" ]]
}

# Exits with an error if ReelSaver is busy.
require_reelsaver_idle() {
  if reelsaver_busy; then
    echo "ReelSaver is working (a ${REELSAVER_PREFIX} model is loaded or its job is running)." >&2
    echo "Wait until it finishes, then try again. Nothing was unloaded." >&2
    exit 3
  fi
}

# Unloads every loaded model EXCEPT ReelSaver's. Never uses "unload --all".
unload_studio_models() {
  local ident
  while IFS= read -r ident; do
    [[ -z "$ident" || "$ident" == "${REELSAVER_PREFIX}"* ]] && continue
    "$LMS" unload "$ident" >/dev/null
  done < <(loaded_identifiers)
}
