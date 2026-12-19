#!/usr/bin/env bash
# Install the site's packages from package-lock.json into .deps.nosync/ (iCloud does not sync *.nosync folders) and
# link node_modules to them. Run from site/. Same lock, same versions as `npm ci`; install scripts stay off (.npmrc).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .deps.nosync
cp package.json package-lock.json .npmrc .deps.nosync/
(cd .deps.nosync && npm ci --no-audit --no-fund)
[[ -L node_modules || ! -e node_modules ]] || { echo "install: node_modules is a real folder; move it first" >&2; exit 1; }
ln -sfn .deps.nosync/node_modules node_modules
echo "install: $(ls .deps.nosync/node_modules | wc -l | tr -d ' ') top-level packages; node_modules -> .deps.nosync/node_modules"
