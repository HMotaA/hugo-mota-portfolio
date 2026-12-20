#!/usr/bin/env bash
# Install the site's packages from package-lock.json outside iCloud and link site/node_modules to them, the way the
# project's .venv links to ~/gtm-work/venv-guatemala. ~/Documents syncs to iCloud, which replaced an in-tree
# node_modules (and a *.nosync folder) with placeholders (2026-12-19). Same lock, same versions as `npm ci`; install
# scripts stay off (.npmrc). Run from anywhere. GTM_SITE_DEPS overrides the folder.
set -euo pipefail
cd "$(dirname "$0")/.."
DEPS="${GTM_SITE_DEPS:-$HOME/gtm-work/site-deps}"
mkdir -p "$DEPS"
cp package.json package-lock.json .npmrc "$DEPS"/
(cd "$DEPS" && npm ci --no-audit --no-fund)
[[ -L node_modules || ! -e node_modules ]] || { echo "install: node_modules is a real folder; move it to the Trash first" >&2; exit 1; }
ln -sfn "$DEPS/node_modules" node_modules
echo "install: $(ls "$DEPS/node_modules" | wc -l | tr -d ' ') top-level packages; node_modules -> $DEPS/node_modules"
