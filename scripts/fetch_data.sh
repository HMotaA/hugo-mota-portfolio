#!/usr/bin/env bash
# Downloads the UCI Bank Marketing data (CC BY 4.0) into data/raw/ and checks it against the
# hashes recorded in the data audit. Fails if either file differs. Usage: scripts/fetch_data.sh
set -euo pipefail

URL="https://archive.ics.uci.edu/static/public/222/bank+marketing.zip"
ZIP_SHA256="e0bf5f5de5b846e2f18e9d90606637267d46dfa260e0f17bb12e605db5efbeb4"
CSV_SHA256="74adfc578bf77a7ff4bb1ba4a9f8709d9e3c6907342959c2c8416847e0afb4d8"

REPO="$(cd "$(dirname "$0")/.." && pwd)"
RAW="$REPO/data/raw"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$RAW"

curl -fsSL "$URL" -o "$WORK/bank-marketing.zip"
echo "$ZIP_SHA256  $WORK/bank-marketing.zip" | shasum -a 256 -c -
unzip -q "$WORK/bank-marketing.zip" bank-additional.zip -d "$WORK"
unzip -q -j "$WORK/bank-additional.zip" "bank-additional/bank-additional-full.csv" -d "$WORK"
echo "$CSV_SHA256  $WORK/bank-additional-full.csv" | shasum -a 256 -c -
mv "$WORK/bank-additional-full.csv" "$RAW/bank-additional-full.csv"
echo "data ready: $RAW/bank-additional-full.csv"
