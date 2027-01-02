#!/usr/bin/env bash
# Linux test on this computer: a fresh clone of the last commit (committed files only), and the test jobs of each
# changed project's workflow, run by act in throwaway containers. Free; uses no GitHub minutes, and never uploads.
# Arm64, while GitHub's machines are x86_64. Jobs that need a key kept on GitHub are not run here, and are named.
# Usage: scripts/clean-test/run.sh [repo]   Exit 0 passed; 1 a job failed; 2 the test could not run.
set -uo pipefail

# Called from a git hook, git's own variables would point every command below at the real repository.
unset $(git rev-parse --local-env-vars 2>/dev/null)
die() { echo "clean-test: $*" >&2; exit 2; }
REPO="$(cd "${1:-.}" && git rev-parse --show-toplevel)" || die "not a git repository: ${1:-.}"
for tool in git docker act perl; do command -v "$tool" >/dev/null 2>&1 || die "$tool is not installed"; done
if ! docker info >/dev/null 2>&1; then
  command -v orb >/dev/null 2>&1 && orb start >/dev/null 2>&1
  docker info >/dev/null 2>&1 || die "the Docker engine is not running (open OrbStack)"
fi
ENGINE="${DOCKER_HOST:-$(docker context inspect --format '{{.Endpoints.docker.Host}}')}"
SHA="$(git -C "$REPO" rev-parse HEAD)" || die "no commit to test"
LOGS="$(git -C "$REPO" rev-parse --absolute-git-dir)/clean-test"

# workflow:job. Every job of every workflow is in one of these lists; a new one stops the test until it is listed.
GUATEMALA="guatemala-emigration.yml:checks guatemala-emigration-site.yml:site"
LAB="customer-behavior-lab.yml:gates customer-behavior-lab.yml:site"
# Never run here: they deploy or upload, or need a key kept on GitHub (gitleaks its token, sweep the studio's key).
NOT_HERE="customer-behavior-lab.yml:deploy customer-behavior-lab.yml:sweep guatemala-emigration-site.yml:upload"
NOT_HERE="$NOT_HERE secrets.yml:gitleaks"
changed="$(git -C "$REPO" -c core.quotePath=false diff --no-renames --name-only origin/main...HEAD 2>/dev/null)" || changed=""
jobs=""
grep -q '^projects/guatemala-emigration/' <<<"$changed" && jobs="$jobs $GUATEMALA"
grep -q '^projects/customer-behavior-lab/' <<<"$changed" && jobs="$jobs $LAB"
# Any other file changed, or nothing known did: test both projects.
if [[ -z "$jobs" ]] || grep -qvE '^projects/(guatemala-emigration|customer-behavior-lab)/' <<<"$changed"; then
  jobs="$GUATEMALA $LAB"
fi

# One run at a time on this computer: the image and the container names are shared.
# The system holds this lock while this run or its jobs live, and frees it however they end; the file stays, harmless.
LOCK="${XDG_CACHE_HOME:-$HOME/.cache}/portfolio-clean-test.flock"
mkdir -p "$(dirname "$LOCK")"
exec 9>>"$LOCK" && perl -e 'use Fcntl ":flock"; open F, ">&=9" or exit 1; flock(F, LOCK_EX | LOCK_NB) or exit 1' \
  || die "another run is going ($LOCK)"
TMP=""
pids=""
trap 'rm -rf "$TMP"' EXIT
trap '[[ -n "$pids" ]] && kill -TERM $pids 2>/dev/null; wait; die "interrupted"' INT TERM HUP
TMP="$(mktemp -d)" || die "no temp folder"
git init -q "$TMP/repo" && git -C "$TMP/repo" fetch -q "$REPO" "$SHA" \
  && git -C "$TMP/repo" checkout -q -B clean-test FETCH_HEAD || die "could not clone $REPO"
[[ "$(git -C "$TMP/repo" rev-parse HEAD)" == "$SHA" ]] || die "the clone is another commit"
url="$(git -C "$REPO" remote get-url origin 2>/dev/null | sed -E 's#^(https?://)[^/@]*@#\1#')"
[[ -n "$url" ]] && git -C "$TMP/repo" remote add origin "$url"
for wf in "$TMP"/repo/.github/workflows/*.y*ml; do
  for job in $(awk '/^jobs:/{on=1; next} /^[^ #]/{on=0} on && /^  [A-Za-z0-9_-]+:/{sub(/:.*/, ""); print $1}' "$wf"); do
    case " $GUATEMALA $LAB $NOT_HERE " in
      *" ${wf##*/}:$job "*) ;;
      *) die "${wf##*/} has a job this test does not know: $job (add it to a list in run.sh)" ;;
    esac
  done
done
mkdir -p "$LOGS" && rm -f "$LOGS"/*.log
docker build -q --platform linux/arm64 -t portfolio-clean-test "$TMP/repo/scripts/clean-test" >"$LOGS/image.log" 2>&1 \
  || { tail -n 20 "$LOGS/image.log" >&2; die "the image did not build"; }

# act shares one tool folder (the act-toolcache volume) between all its containers, so two Python jobs installed
# packages over each other (2027-01-01). AGENT_TOOLSDIRECTORY puts each job's Python inside its own container.
# env -i: nothing from this shell reaches act. No token, and no access to the Docker engine from inside.
run_job() {
  cd "$TMP/repo" && exec env -i PATH="$PATH" HOME="$TMP" DOCKER_HOST="$ENGINE" act pull_request -j "$2" \
    -W ".github/workflows/$1" -P ubuntu-latest=portfolio-clean-test --container-architecture linux/arm64 \
    --pull=false --container-daemon-socket - --use-gitignore=false --rm \
    --env AGENT_TOOLSDIRECTORY=/opt/job-tools \
    --action-cache-path "${XDG_CACHE_HOME:-$HOME/.cache}/portfolio-clean-test/$1-$2"
}
echo "clean-test: ${SHA:0:8} in Linux containers:$(printf ' %s' $jobs)"
echo "clean-test: not run here, only on GitHub:$(printf ' %s' $NOT_HERE)"
for j in $jobs; do
  ( run_job "${j%%:*}" "${j##*:}" ) >"$LOGS/${j/:/-}.log" 2>&1 &
  pids="$pids $!"
  # Node still goes to the shared folder: the next job starts when this one has set up its tools.
  log="$LOGS/${j/:/-}.log"
  until grep -q 'Success - Main actions/setup-' "$log" 2>/dev/null || ! kill -0 "$!" 2>/dev/null; do sleep 0.2; done
done
bad=0
set -- $jobs
for pid in $pids; do
  log="$LOGS/${1/:/-}.log"
  wait "$pid"; code=$?
  # act's exit code alone is not enough: a workflow that runs nothing also exits 0.
  if [[ $code -eq 0 ]] && grep -qE "/${1##*:} *\] .*Job succeeded" "$log" && ! grep -q 'Job failed' "$log"; then
    echo "clean-test: PASS $1"
  else
    bad=1; echo "clean-test: FAIL $1 (act exit $code); full log: $log" >&2; tail -n 25 "$log" >&2
  fi
  shift
done
exit "$bad"
