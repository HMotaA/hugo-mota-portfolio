# Review, run and reproduce the study

The study and its findings are in the [README](../README.md). Paths in this page start at the project folder.

## Review it in 5 minutes

1. **The prediction answer** and what the design could detect:
   [results-prediction.md](results-prediction.md), "Answer" and the last section.
2. **The audit card** that turned several first readings into flags and fixes:
   [ds-audit-parts1-3.md](ds-audit-parts1-3.md) (also [Part 3 households](ds-audit-part3-households.md)
   and [Part 4](ds-audit-part4.md)).
3. **A rule written before its result,** then the result: [rule-step9.md](rule-step9.md), then "Step 9" in
   the prediction results.
4. **The build log:** [briefs/LOG.md](../briefs/LOG.md), every coding brief a local model was given, whether its first
   run was accepted, and the root cause of each failure.

## What is here

| Path | What |
|---|---|
| [`docs/plan-emigration-drivers.md`](plan-emigration-drivers.md) | The approved plan: four parts, the models and the rules that pick between them |
| `docs/prereg-*.md`, `docs/rule-*.md`, `docs/design-part*.md` | The rules, each committed before its result |
| `docs/results-*.md`, `docs/ds-audit-*.md` | The results, and the audit cards with the evidence for each check |
| [`docs/data-decisions.md`](data-decisions.md) | Every data decision with the number behind it |
| [`data/ine2002/`](../data/ine2002/) | The 2002 report's annex tables, extracted from a scan and checked against its own printed totals |
| [`data/crosswalk/`](../data/crosswalk/) | The 2018 → 2002 municipality crosswalk |
| `reports/` | The aggregate tables every number comes from |
| [`CHANGELOG.md`](../CHANGELOG.md) | Every change, newest first |

## Run it

From the project folder, on a Mac with the study's Python (`/opt/anaconda3`) and the project's `.venv`:

- `make help` lists every target. `make test` runs the tests; `make lint` runs ruff and the code-audit ratchet, and needs `mypy`, from
  `requirements-extra.lock`.
- `bash ../../../studio/skills/judge-review/scripts/gate.sh` runs every check in `.gates` before a push
  (the script is in a private repository, so this one does not work from a clone).
- `scripts/fit_gate.py`, one of those checks, would have stopped Part 4's lost department effect ([how](../CHANGELOG.md)).
- `make paths` finds the raw files on this Mac. Each results doc names the code that produced its numbers.

Without R or the 2018 microdata (Linux CI, for example), the tests that need them skip and say why.

## Reproduce

From a clone, in the project folder, with Python 3.14 (and R with `mgcv` for step 2; the study used R 4.4.2 with `mgcv` 1.9.1):

1. `python3.14 -m venv .venv && .venv/bin/pip install --require-hashes --no-deps -r requirements.txt` installs the
   packages the study ran on.
2. `.venv/bin/python -m scripts.reproduce` refits the models of Part 2 and the prediction step from
   `data/derived/dataset_dev.csv` in about 30 minutes, and compares them with the published tables. It prints PASS or
   every difference. It runs up to 9 processes at once; `.venv/bin/python -m scripts.reproduce 3` limits it to 3 and takes longer.
   The Gaussian process may differ by up to 0.02, because its fit depends on the linear algebra library.
3. `.venv/bin/python -m src.site_export . <an existing folder>`, then `.venv/bin/python -m src.site_findings . <the same folder>`,
   rebuild the site's six data files; they should equal `site/public/data/`.
4. `.venv/bin/python -m src.suppress config/suppression_families.json . audit.json` checks that no published table lets
   a hidden count be worked out. `audit.json` should equal `reports/suppression_audit.json`.
5. The checks in `docs/checks/` mostly have their commands in the first lines of each script or in their page. Many write over the
   committed tables, so `git diff` shows what did not come back. Those of `fit-audit`, `interval-coverage`, `bias-analysis` and
   `urban-shape` also need `numba` (the study used 0.65.1), which `requirements.txt` does not list.

## The 2018 files from INE

INE offers the public microdata of the 2018 census at <https://censo2018.ine.gob.gt/descarga> (read on 2026-12-26). They are needed for Part 3's
household tables, Part 4, the checks on Part 4 and on municipal history, and to rebuild step 2's input.

| File | SHA-256 of the copy this study used | Same as INE's published hash |
|---|---|---|
| `MIGRACION_BDP.csv` | `b864f7c65c38735aa75bb30c37366fcb7889a1a86cbad1378572911e48f2c88a` | yes |
| `HOGAR_BDP.csv` | `acefbcc15c8b859eded4b8bc0101bde5c6c513a4dcdd57dcfab325dcc84ceef2` | no; INE's is `ef418687bf3997f43f5f876af0a8a0c95409b5360abaa9a1c0dae83563f6b5c2` |
| `PERSONA - BDP.csv` | `c202561e82a5931bd4ffc6b1320659f313990b0311b4843b9ca7943d95a2c4df` | no; INE's is `da9c7b33f96cb695ac51df914f1c3988b38f1053e0de1ad91515ceb4bfae483e` |
| `VIVIENDA_BDP.csv` (dwellings: a type check and the earth-floor indicator) | `235f0e8f1d3f95c06553a38c2c5c1ad67b5565b2f3fe97bafbe2898235f0005f` | no; INE's is `9c9bd9b17043a1c79bdf487fc6c53ecac6eec63c42bdf1d14b161a49a7b92422` |

A fresh download may therefore differ from the study's copy. The household and person files were checked against INE's published
tables, the dwelling file was not ([data card](data-card.md)). Hashes: `reports/data_quality.json` and `reports/data_quality_part4.json`.

The readings of the 2002 scan also need its page images, `pypdfium2` (not in `requirements.txt` either) and the models on the study's Mac.
