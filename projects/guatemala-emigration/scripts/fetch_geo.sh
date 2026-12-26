#!/usr/bin/env bash
# Fetch the municipal boundaries (T-801) and check them against the recorded hash.
# Source and licence: data/geo/LICENSES.md. The file is not committed; it is rebuilt by this script.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
out="$here/data/geo/geoBoundaries-GTM-ADM2.geojson"
url="https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/GTM/ADM2/geoBoundaries-GTM-ADM2.geojson"
want="8350055c1f78aad5371e67335bcf896af0bec78d70bfcd45520467e19222c224"
if [ ! -f "$out" ]; then
  tmp="$(mktemp)"
  trap 'rm -f "$tmp"' EXIT
  curl -sSfL -o "$tmp" "$url"
  got="$(shasum -a 256 "$tmp" | cut -d' ' -f1)"
  if [ "$got" != "$want" ]; then # a wrong download never reaches $out, so the next run fetches it again
    echo "fetch_geo: hash mismatch for the download of $url (got $got); nothing was kept" >&2
    exit 1
  fi
  mv "$tmp" "$out"
fi
got="$(shasum -a 256 "$out" | cut -d' ' -f1)"
if [ "$got" != "$want" ]; then
  echo "fetch_geo: hash mismatch for $out (got $got)" >&2
  exit 1
fi
echo "fetch_geo: OK $out"
