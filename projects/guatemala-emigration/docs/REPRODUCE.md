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
| `docs/prereg-*.md`, `docs/rule-*.md`, `docs/design-part*.md` | The rules, each committed before its result, except where a file's own disclosure or amendment says otherwise (for example `rule-full-cov.md` and `rule-row-totals.md`); [departures from the rules](checks/rules-audit/README.md) |
| `docs/results-*.md`, `docs/ds-audit-*.md` | The results, and the audit cards with the evidence for each check |
| [`docs/data-decisions.md`](data-decisions.md) | Every data decision with the number behind it |
| [`data/ine2002/`](../data/ine2002/) | The 2002 report's annex tables, extracted from a scan and checked against its own printed totals |
| [`data/crosswalk/`](../data/crosswalk/) | The 2018 → 2002 municipality crosswalk |
| `reports/` | The aggregate tables every number comes from |
| [`CHANGELOG.md`](../CHANGELOG.md) | Every change, newest first |

## Run it

From the project folder, with the `.venv` of [step 1 below](#reproduce) (the study itself ran on a Mac):

- `make help` lists every target. `make test` runs the tests; `make lint` runs ruff and the code-audit ratchet, and needs `mypy`, from
  `requirements-extra.lock`.
- `bash ../../../studio/skills/judge-review/scripts/gate.sh` runs every check in `.gates` before a push
  (the script is in a private repository, so this one does not work from a clone).
- `scripts/fit_gate.py`, one of those checks, would have stopped Part 4's lost department effect ([how](../CHANGELOG.md)).
- `make paths` finds the raw files on the study's Mac and stops if one is missing. Without the 2002 scan, copy `config/paths.example.yaml` to
  `config/paths.yaml` instead and write the folder of INE's 2018 files after `dir:`. Each results doc names the code that produced its numbers.
- **The site** (Node 24 or later): `cd site && npm ci && npm run check` checks types and style, runs the tests and builds it into `site/dist/`.
  `npm run e2e` tests the built site in a browser; `npx playwright install chromium` fetches that browser once.

Without R or the 2018 microdata (Linux CI, for example), the tests that need them skip and say why. In a clean clone with R and
the packages of both lock files, on 2026-12-28, 2,383 tests passed and 23 skipped: 12 need the 2018 files, 10 the crops of the scan and 1 the
file with the test departments. With `requirements.txt` alone, the tests of the reader network skip too.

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

## Each report and its command

Run on 2026-12-28 and 29 in a clean clone, on the study's Mac, with the pinned packages, R 4.4.2 and `mgcv` 1.9.1. `python` is `.venv/bin/python`, `D` is
`data/derived/dataset_dev.csv`, `G` is `data/derived/geo_2002.csv`, `T` is `config/themes.json` and `OUT` is a folder outside the repository.
Most commands start 6 to 18 processes; the number is `WORKERS` at the top of the module, and the results do not depend on it.

| Report | Command | What came back |
|---|---|---|
| `data/derived/dataset_dev.csv` | `python -m src.dataset data/ine2002/censo2002_municipios_formato_largo.csv data/crosswalk/filas_2002_a_codigo.csv data/ine2002/cuadro_16_hogares_con_emigrante_1992_2002_departamentos.csv data/derived/target_2018_dev.csv config/test_departments.json OUT/dataset_dev.csv` | the same bytes |
| `data/derived/vecinos_knn5_dev.csv` | `python -m src.knn_graph G D OUT/vecinos_knn5_dev.csv` | the same bytes |
| `reports/dag_checks.csv` | `python -m src.dagchecks D G T config/dag_implications.json OUT/dag_checks.csv` | the same bytes |
| `reports/espacial/` | `python -m src.spatial D G T data/derived/vecinos_2002.csv src/spatial.R OUT` | the same bytes |
| `reports/espacial_knn5/` | `python -m src.spatial D G T data/derived/vecinos_knn5_dev.csv src/spatial.R OUT` | the same bytes |
| `reports/residuos/` | `python -m src.residual_checks D G T data/derived/vecinos_2002.csv src/spatial.R OUT` | the same bytes, after `scripts/mask_municipal.py` for `efectos.csv` |
| `reports/part2_models.csv`, `reports/prediccion/puntajes.csv`, `comparacion.csv` | `python -m scripts.reproduce 2` | PASS, in 83 minutes with 2 processes on a busy Mac |
| The other files of `reports/prediccion/` | `python -m src.compare D G T src/glmm_pred.R data/derived/vecinos_2002.csv OUT`, then `python -m src.summaries OUT` and `python -m src.mde OUT/predicciones.csv OUT/mde.json` | the same bytes, after `scripts/mask_municipal.py`. From the published predictions the last two refuse, because counts are hidden there |
| `reports/prediccion/posthoc_d_mae*` | `python -m src.predict_ml_posthoc D G T PRED/predicciones.csv OUT`, with `PRED` the folder that `src.compare` wrote | the same bytes, after `scripts/mask_municipal.py` |
| `reports/semillas/gp_predicciones.csv`, `gp_puntajes.csv` | `python -m src.seed_check gp D G T OUT` | the same bytes, after `scripts/mask_municipal.py` |
| `reports/sensibilidad/`, `reports/espacial_estabilidad/` | `src.sensitivity`, `src.spatial_refits` with `src.spatial_stability`; the arguments are in each `main` | not repeated in this run |
| `reports/tipos_municipios/razon.csv`, `razon.json` | `python scripts/type_ratio.py` (writes in place) | the same bytes |
| `reports/extraction/`, `results/extraction/` | `python scripts/m1_score.py OUT`; `python scripts/m1_compensating.py` (writes in place) | two wrong readings fewer for each reader, because the answer key was corrected twice later ([why](checks/m1-rescore/README.md)) |
| `reports/budget/claims.csv`, `results/budget/` | the four commands of [results-error-budget.md](results-error-budget.md#reproduce), without the refits | the same verdicts; 37 draws move a cell, not 40 (corrected key), and the best gain is 0.32, to two decimals |
| `results/desk/d3_attempt1.json` | `python scripts/m3_attempt1.py` | the same bytes; `scripts/m3_score.py` refuses to score a second time, on purpose |
| `results/agent/dev-*.json` | `python -m src.eval_agent agent/questions_dev.jsonl results/agent/dev-0/answers.jsonl OUT/dev-0.json OUT/dev-0.md` | 1 or 2 exact numbers fewer of 40, and in one run 1 right source fewer, because these scores are of the current files ([details](checks/agent-rescore/README.md)) |

**Not possible from a clone:**

- `reports/gap_map.csv`, `reports/prueba/` and the other files of `reports/tipos_municipios/` need the file with the test departments.
- `reports/tipos_hogares/`, `parecidos/`, `emigrantes/`, `remesas/`, `probabilidades*/`, `robustez/` and `part4_*` need INE's 2018 files.
- `results/reader/` needs the crops of the scan and PyTorch. `scripts/m2_score.py` stops on the first missing crop after it has written three files, so
  give it an output folder: `python scripts/m2_score.py models/reader OUT`.
- `results/agent/sealed.json` needs answers that are not published.

**Hidden counts.** The published prediction tables leave out the counts of small municipalities, and a run from `D` writes them again. Don't publish `OUT` as it is:
run `python scripts/mask_municipal.py` after copying a table into `reports/`.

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
