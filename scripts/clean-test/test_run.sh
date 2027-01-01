#!/usr/bin/env bash
# Stress test of run.sh with stub docker and act, so it needs no Docker engine.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
mkdir -p "$T/bin" "$T/repo/scripts/clean-test" "$T/repo/projects/guatemala-emigration" "$T/repo/projects/customer-behavior-lab"
cat >"$T/bin/docker" <<STUB
#!/usr/bin/env bash
case "\$1" in info) [[ ! -f "$T/engine-off" ]] ;; context) echo unix:///stub ;; *) : ;; esac
STUB
cat >"$T/bin/act" <<STUB
#!/usr/bin/env bash
echo "act \$*" >>"$T/calls"; ls projects/guatemala-emigration >>"$T/seen"
[[ -n "\${SECRET_PLANT:-}" ]] && echo leaked >>"$T/seen"
job="\$3"
case "\$(cat "$T/mode")" in
  ok) echo "[w/\$job ] x Job succeeded" ;; other) echo "[w/setup] x Job succeeded" ;; silent) : ;;
  bad) echo "[w/\$job] x Job failed"; exit 1 ;; slow) echo "Success - Main actions/setup-x"; echo "\$\$" >>"$T/acts"; exec sleep 30 ;;
esac
STUB
printf '#!/usr/bin/env bash\nexit 1\n' >"$T/bin/orb"; chmod +x "$T/bin/"*
g() { git -C "$T/repo" -c user.name=t -c user.email=t@example.com "$@"; }
export XDG_CACHE_HOME="$T/cache"
mkdir -p "$T/repo/.github/workflows"
wf() { printf 'on: push\njobs:\n' >"$T/repo/.github/workflows/$1"; shift; for j in "$@"; do printf '  %s:\n    runs-on: x\n' "$j"; done; }
wf guatemala-emigration.yml checks >>"$T/a"; cat "$T/a" >>"$T/repo/.github/workflows/guatemala-emigration.yml"
g init -q; touch "$T/repo/scripts/clean-test/Dockerfile" "$T/repo/projects/guatemala-emigration/a"
g add -A; g commit -qm one; g update-ref refs/remotes/origin/main HEAD
fails=0
check() { # name, expected exit, mode
  echo "$3" >"$T/mode"; : >"$T/calls"; : >"$T/seen"
  SECRET_PLANT=x PATH="$T/bin:$PATH" bash "$HERE/run.sh" "$T/repo" >"$T/out" 2>&1; local got=$?
  if [[ $got -eq $2 ]]; then echo "ok   $1"; else echo "FAIL $1: exit $got, expected $2"; cat "$T/out"; fails=1; fi
}
has() { if grep -q -- "$2" "$T/$1"; then echo "ok   $3"; else echo "FAIL $3"; fails=1; fi; }
hasnt() { if grep -q -- "$2" "$T/$1"; then echo "FAIL $3"; fails=1; else echo "ok   $3"; fi; }
touch "$T/repo/projects/guatemala-emigration/b"; g add -A; g commit -qm two
touch "$T/repo/projects/guatemala-emigration/only-on-this-mac"
check "passing jobs pass" 0 ok
has calls "guatemala-emigration.yml" "the changed project is tested"
hasnt calls "customer-behavior-lab" "the unchanged project is left out"
if grep -v "AGENT_TOOLSDIRECTORY=/opt/job-tools" "$T/calls" | grep -q .; then echo "FAIL a job shares its Python"; fails=1
else echo "ok   every job has its own Python"; fi
hasnt calls "-j upload" "nothing is uploaded"
has out "not run here.*customer-behavior-lab.yml:sweep" "what is not run is named"
hasnt seen "only-on-this-mac" "an uncommitted file does not reach the test"
hasnt seen "leaked" "nothing of this shell reaches the test"
check "a failing job fails" 1 bad
check "a job that runs nothing fails" 1 silent
touch "$T/repo/projects/customer-behavior-lab/c"; g add projects/customer-behavior-lab; g commit -qm three
check "both projects changed" 0 ok
has calls "customer-behavior-lab.yml" "the second project is tested too"
hasnt calls "-j deploy" "nothing is deployed"
check "another job's success is not a pass" 1 other
git -C "$T/repo" update-ref refs/remotes/origin/main HEAD
touch "$T/repo/projects/customer-behavior-lab/población.csv"; g add projects/customer-behavior-lab; g commit -qm four
check "a name with an accent" 0 ok
has calls "customer-behavior-lab.yml" "its project is tested"
hasnt calls "guatemala-emigration.yml" "and only that one"
g mv projects/customer-behavior-lab/c projects/guatemala-emigration/c; g commit -qm five
git -C "$T/repo" update-ref refs/remotes/origin/main HEAD~1
check "a file moved between projects" 0 ok
has calls "customer-behavior-lab.yml" "the project it left is tested"
has calls "guatemala-emigration.yml" "the project it reached is tested"
touch "$T/repo/README.md"; g add README.md; g commit -qm six; git -C "$T/repo" update-ref refs/remotes/origin/main HEAD~1
check "a file outside the projects" 0 ok
has calls "customer-behavior-lab.yml" "tests both projects"
before="$(git -C "$T/repo" symbolic-ref HEAD)"
export GIT_DIR="$T/repo/.git"; check "called from a git hook" 0 ok; unset GIT_DIR
[[ "$(git -C "$T/repo" symbolic-ref HEAD)" == "$before" ]] && echo "ok   the real branch did not move" || { echo "FAIL the real branch moved"; fails=1; }
mkdir -p "$T/cache/portfolio-clean-test.lock"; echo $$ >"$T/cache/portfolio-clean-test.lock/pid"
check "a second run at the same time is not a pass" 2 ok
echo 999999 >"$T/cache/portfolio-clean-test.lock/pid"; check "a lock left by a dead run" 0 ok
[[ -e "$T/cache/portfolio-clean-test.lock" ]] && { echo "FAIL the lock stays"; fails=1; } || echo "ok   the lock is gone"
echo slow >"$T/mode"; : >"$T/acts"; PATH="$T/bin:$PATH" bash "$HERE/run.sh" "$T/repo" >"$T/out" 2>&1 & run=$!
for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do [[ $(wc -l <"$T/acts") -ge 4 ]] && break; sleep 0.25; done
t0=$SECONDS; kill -TERM $run; wait $run; got=$?; took=$((SECONDS - t0)); left=0; for a in $(cat "$T/acts"); do kill -0 "$a" 2>/dev/null && left=1; done
[[ $got -eq 2 && $left -eq 0 && $took -lt 10 && -s "$T/acts" ]] && echo "ok   an interrupted run stops its jobs" || { echo "FAIL interrupted: exit $got, left $left, $took s"; fails=1; }
printf '  e2e:\n    runs-on: x\n' >>"$T/repo/.github/workflows/guatemala-emigration.yml"; g add .github; g commit -qm seven
check "a new job nobody listed is not a pass" 2 ok
touch "$T/engine-off"; check "no engine is not a pass" 2 ok
[[ $fails -eq 0 ]] && echo "test_run: PASS" || echo "test_run: FAIL"
exit $fails
