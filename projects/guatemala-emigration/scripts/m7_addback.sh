#!/usr/bin/env bash
# M7 T-710: Part 4 household size without the add-back (docs/rule-part4-addback.md). Aggregates only.
# Takes run/heavy.lock (docs/runbooks/mac.md). Writes reports/robustez/sin_reagregar_*; work files in sealed/part4/.
set -euo pipefail
cd "$(dirname "$0")/.."
LOCK="$PWD/run/heavy.lock"
RAW="$(python3 -c "import yaml;print(yaml.safe_load(open('config/paths.yaml'))['microdata_2018']['dir'])")"
WORK=sealed/part4/sin_reagregar
mkdir -p run "$WORK"
if [ -e "$LOCK" ] && kill -0 "$(sed -n 2p "$LOCK")" 2>/dev/null; then
  echo "refused: $LOCK is held by $(sed -n 1p "$LOCK") (pid $(sed -n 2p "$LOCK"))"; exit 2
fi
if [ -n "$(git status --porcelain -- src config)" ]; then echo "refused: src or config has uncommitted changes"; exit 2; fi
printf 'm7_addback\n%s\n' "$$" > "$LOCK"
trap 'rm -f "$LOCK"' EXIT
.venv/bin/python -m src.part4_addback "$RAW" data/crosswalk/crosswalk_2018_to_2002.csv data/derived/dataset_dev.csv \
  data/derived/geo_2002.csv config/themes.json config/test_departments.json reports/probabilidades/resumen.json \
  reports/probabilidades/coeficientes.csv "$WORK" reports/robustez
