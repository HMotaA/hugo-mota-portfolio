# Dry-run stamps (sourced by run_coder.sh and dry_run.sh). A stamp records that a brief passed
# dry_run_brief.py at a given commit; run_coder.sh refuses a brief with no stamp for the current HEAD and the
# brief's current bytes (B-092, 2026-12-19: a coder run started after a failed dry run).
# Stamps live outside the repo, so writing one never dirties the tree the coder runs in.

DRY_RUN_STAMPS="${DRY_RUN_STAMPS:-$HOME/gtm-work/dry-run-stamps}"

# The stamp's name: the HEAD commit and the brief's SHA-256. Exit 2 when the brief can't be read.
stamp_key() {
  if [[ ! -f "$1" || ! -r "$1" ]]; then
    echo "No such brief: $1" >&2
    return 2
  fi
  local head brief_sha
  head="$(git rev-parse HEAD)"
  brief_sha="$(shasum -a 256 "$1" | cut -d' ' -f1)"
  echo "${head}-${brief_sha}"
}

# Exit 5 unless the brief passed a dry run at this commit with these exact bytes.
require_dry_run() {
  local key
  key="$(stamp_key "$1")" || exit 2
  if [[ ! -f "$DRY_RUN_STAMPS/$key" ]]; then
    echo "No passing dry run for $1 at $(git rev-parse --short HEAD) with its current text." >&2
    echo "Run: bash scripts/dry_run.sh $1  (it must exit 0), then start the coder." >&2
    exit 5
  fi
}
