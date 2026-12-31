#!/usr/bin/env bash
# Pillow 12.3.0 to 13.0.0 (F28). RUN ONLY AFTER HUGO'S YES: it downloads and installs one package (stop S3).
# Plan: docs/plans/ready/pillow-13.md. Usage, from the project folder: bash scripts/pillow13.sh YES-FROM-HUGO WORK
# WORK holds mh/png and mh/png44 (the rendered pages) and crops/ (the crops as recorded). It stops at the first problem.
# The .venv is shared by every worktree, so no fit may be running.
set -euo pipefail
if [ "${1:-}" != "YES-FROM-HUGO" ] || [ ! -d "${2:-}/crops/s44" ]; then
  echo "usage: bash scripts/pillow13.sh YES-FROM-HUGO WORK (after Hugo's yes to the install)" >&2
  exit 2
fi
work=$2
new=$work/crops-pillow13
if [ -e "$new" ]; then
  echo "$new exists: look at it first" >&2
  exit 2
fi
mkdir "$new"

# 1. The new pin with its hashes, then the install into .venv only; Anaconda's own 12.3.0 stays for everything else.
echo "pillow==13.0.0" > "$new/pillow.in"
uv pip compile "$new/pillow.in" --generate-hashes --no-deps --no-header --python-version 3.14 -o "$new/pillow.txt"
uv pip install --python .venv/bin/python --require-hashes --no-deps -r "$new/pillow.txt"
.venv/bin/python -c 'import PIL; assert PIL.__version__ == "13.0.0", PIL.__version__'

# 2. Every crop cut again, outside the repository, with the committed code.
.venv/bin/python -m src.crops data/cells/index.jsonl "$work/mh/png" "$work/mh/png44" "$new/crops"
.venv/bin/python scripts/m1_read_list.py data/cells/index.jsonl data/eval "$new/crops" extraction/records "$new/read_list.jsonl"

# 3. The hash lists are rewritten only if all 148,898 images keep their pixels.
.venv/bin/python scripts/rehash_crops.py "$work/crops" "$new/crops" --write
cmp "$new/crops.sha256" data/cells/crops.sha256
cmp "$new/read_list.jsonl" data/eval/read_list.jsonl
echo "Next, by hand: the pin in requirements.in and requirements.txt (from $new/pillow.txt), the two amendments, the gate."
