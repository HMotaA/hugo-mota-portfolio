#!/bin/bash
# M1 T-102 (judge-written): the working layout in data/work (a link to ~/gtm-work/m1-work, outside iCloud): copies
# the method's scripts, compiles its Vision OCR tool, renders the pages at scale 2.2 (all) and 4.4 (municipal), runs
# Vision OCR with the method's own tilings (t2, t3, merged tm) and the method's combine step (muni_raw.json).
# Resumable: a render or .tsv that exists is skipped.
# Takes run/heavy.lock (docs/runbooks/mac.md) and waits until at least MIN_FREE_GB of memory is free.
# usage: bash scripts/m1_ocr_pages.sh [workers]
set -euo pipefail
cd "$(dirname "$0")/.."
WORKERS="${1:-6}"
MIN_FREE_GB=10
W=data/work
LOCK="$PWD/run/heavy.lock"  # absolute: the script cds into data/work before its exit trap runs
PY=/opt/anaconda3/bin/python3

free_gb() {
  vm_stat | awk '/page size/{ps=$8} /Pages free/{f=$3} /Pages inactive/{i=$3} /Pages speculative/{s=$3}
                 END{printf "%d", (f+i+s)*ps/1e9}'
}

mkdir -p run
if [ -e "$LOCK" ] && kill -0 "$(sed -n 2p "$LOCK")" 2>/dev/null; then
  echo "refused: $LOCK is held by $(sed -n 1p "$LOCK") (pid $(sed -n 2p "$LOCK"))"; exit 2
fi
until [ "$(free_gb)" -ge "$MIN_FREE_GB" ]; do echo "waiting: $(free_gb) GB free, need $MIN_FREE_GB"; sleep 60; done
printf 'm1_ocr_pages\n%s\n' "$$" > "$LOCK"
trap 'rm -f "$LOCK"' EXIT

# Municipal pages: for each table, the 7 pages after its department page (method/muni.py PAGES and run()).
PAGES=$($PY - <<'EOF'
starts = [67, 75, 83, 91, 99, 107, 115, 123, 131, 139, 147, 155, 163, 171, 179, 187, 195, 203, 211, 219, 227, 235, 243]
print(" ".join(f"{p:03d}" for s in starts for p in range(s + 1, s + 8)))
EOF
)
start=$(date +%s)
echo "start $(date -u +%FT%TZ) pages $(echo $PAGES | wc -w) workers $WORKERS free ${MIN_FREE_GB}+GB"
PDF=$($PY -c "import yaml; print(yaml.safe_load(open('config/paths.yaml'))['pdf_2002']['path'])")
cp extraction/method/*.py extraction/method/*.swift "$W"/
cd "$W"
mkdir -p mh/png mh/png44 mh/t2 mh/t3 mh/tm
[ -x ocr ] || swiftc -O -o ocr ocr.swift
[ "$(ls mh/png | wc -l | tr -d ' ')" -ge 278 ] || $PY render.py "$PDF" mh/png
todo44=""
for p in $PAGES; do [ -s "mh/png44/p$p.png" ] || todo44="$todo44 $((10#$p))"; done
[ -z "$todo44" ] || echo $todo44 | tr ' ' '\n' | xargs -P "$WORKERS" -n 21 $PY render_hi.py "$PDF" mh/png44
for tiling in t2 t3; do
  todo=""
  for p in $PAGES; do [ -s "mh/$tiling/p$p.tsv" ] || todo="$todo mh/png/p$p.png"; done
  n=$(echo $todo | wc -w | tr -d ' ')
  echo "$tiling: $n page(s) to read"
  [ "$n" -eq 0 ] || echo $todo | tr ' ' '\n' | xargs -P "$WORKERS" -n 4 $PY "tile${tiling#t}.py"
done
$PY merge_tiles.py
$PY combine.py > combine.log
echo "end $(date -u +%FT%TZ) seconds $(( $(date +%s) - start )) t2 $(ls mh/t2 | wc -l | tr -d ' ') t3 $(ls mh/t3 | wc -l | tr -d ' ') tm $(ls mh/tm | wc -l | tr -d ' ')"
