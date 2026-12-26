# Code audit

Project: guatemala-emigration
Commit: 7d3a565ff473f510fccdd5d9a38e121493963a7a
Date: 2026-12-26

Written by code-audit's `run_audit.py`. Read the manual checklist against the code, tick each item, write the
findings, then run `run_audit.py --verify`: it sets the result to PASS only when every check below passes or is
accepted with a reason, every item is ticked, and the commit is still the one audited.

Result: PASS - 11 checks pass, 7 accepted; manual checklist ticked

## Automated checks

| # | Check | Command | Result | Detail |
|---|---|---|---|---|
| 1 | pyproject settings | `(settings read from pyproject.toml)` | PASS | rule groups, mypy strict, branch coverage set |
| 2 | ruff format | `ruff format --check .` | ACCEPTED | accepted (see Accepted findings); exit 1: 168 files would be reformatted, 164 files already formatted |
| 3 | ruff check | `ruff check .` | ACCEPTED | accepted (see Accepted findings); exit 1: [*] 134 fixable with the `--fix` option (560 hidden fixes can be enabled with the `--unsafe-fixes` option). |
| 4 | mypy | `mypy src` | PASS | Success: no issues found in 81 source files |
| 5 | tests and coverage | `python -m pytest tests -q --cov=src --cov-branch --cov-report=term-missing --cov-fail-under=85` | PASS | 1865 passed, 20 warnings in 420.40s (0:07:00) |
| 6 | bandit | `bandit -r src -q -ll` | ACCEPTED | accepted (see Accepted findings); exit 1: Files skipped (0): |
| 7 | pip-audit | `pip-audit -r requirements.txt` | ACCEPTED | accepted (see Accepted findings); exit 1: pillow 12.3.0  CVE-2026-137940 |
| 8 | complexity | `radon cc src -s -n C` | PASS | no D or worse; 23 at grade C (each needs a reason under Manual findings) |
| 9 | maintainability | `radon mi src -s` | PASS | reported, not a gate: 0 module(s) below grade A |
| 10 | md fences | `python3 md_fence_check.py .claude/skills/agent-eval/SKILL.md .claude/skills/blind-read/SKILL.md .claude/skills/extrac...` | PASS | PASS  0 problem(s) in 246 file(s) |
| 11 | repo hazards | `python3 repo_hazards.py` | ACCEPTED | accepted (see Accepted findings); exit 1: fail  5 hazard(s) |
| 12 | sql hazards | `python3 sql_hazards.py src/__init__.py src/agent_check.py src/agent_docs.py src/agent_live.py src/agent_loop.py src/a...` | ACCEPTED | accepted (see Accepted findings); exit 1: fail  src/agent_questions.py:81: `split` is about sampling but takes the first rows (LIMIT, head, a [:n] slice or nsmallest) and never samples: use USING S... |
| 13 | workflows | `python3 workflow_check.py` | ACCEPTED | accepted (see Accepted findings); exit 1: fail  .github/workflows/customer-behavior-lab.yml:23: `actions/checkout@v5` is not pinned to a full commit SHA |
| 14 | site typecheck | `npm --prefix site run typecheck` | PASS | > tsc -p tsconfig.json |
| 15 | site lint | `npm --prefix site run lint` | PASS | > eslint . |
| 16 | site test | `npm --prefix site run test` | PASS | learn more: https://vitest.dev/guide/improving-performance#test-environments |
| 17 | site build | `npm --prefix site run build` | PASS | postbuild: 404.html, _headers |
| 18 | site npm audit | `npm --prefix site audit --audit-level=high` | PASS | found 0 vulnerabilities |

Rows-SHA256: 520d77d61c300a23c4abbb2f39b717c3c9909c18e13acecac8ebba53bdcda7e7 (written by run_audit.py; `--verify` fails a row edited by hand)

## Accepted findings

A failing check is accepted only with `run_audit.py --accept "bandit=why it is accepted"` (the check name, then the reason), which writes it here.

- ruff format: 168 files outside the standard (167 on the last audit; the new one is a one-off check) (Hugo's option A, 2026-12-16). scripts/quality_ratchet.py, a gate and a CI step, fails if one more appears in src, tests or scripts; nothing guards the one-off checks and saved method scripts
- ruff check: src has none. 360 findings in tests and scripts predate the standard (Hugo's option A, 2026-12-16), and the ratchet fails if any count grows. The rest are in one-off checks and saved method scripts kept as they ran; nothing guards those
- bandit: 12 B608: f-string SQL that inserts only module constants, fixed column lists, table names checked by a pattern and paths from config/paths.yaml, never user or model text; the assistant's SQL goes through a locked engine, tested with the validator bypassed (tests/test_agent_tools.py)
- pip-audit: Pillow 12.3.0; version 13.0.0 keeps every crop's pixels but changes its file hash, so the update waits for Hugo (BUILD-LOG, PR E)
- repo hazards: 5 here: Desk.tsx beside desk.css and three pairs like it have different extensions, so no import can take one for the other; .manifest-row > th is written twice on purpose, a border rule and a load animation with different properties. The other 2 are an audit file of the Customer Behavior Lab
- sql hazards: 2 false alarms read by hand: agent_questions.split cuts a seeded permutation, and site_findings.types takes the largest gaps, not a sample
- workflows: this project's workflow and the secret scan pass; the 11 problems are in the Customer Behavior Lab's workflow, held because pushing it uploads a preview site (docs/checks/shared-ci)

## Manual checklist (the Part 1 rules no tool checks)

- [x] Structure: one module, one job; no module-level state that changes; side effects only at the edges
- [x] Every function radon grades C has a reason, written under Manual findings
- [x] Names say what a thing is, with units; comments explain why, not what
- [x] Errors: inputs validated at boundaries; each message names the bad field and value; contract violations fail loudly
- [x] Configuration: tunable numbers in config or parameter files; paths from one place; no absolute user paths
- [x] Reports are JSON with plain types (`json.dumps(..., allow_nan=False)` works)
- [x] Results record what made them: parameter hash, seeds, data hash
- [x] Tests assert values on inputs shaped like real data; every public function is called by a test; slow tests marked
- [x] Each bug found has a test that failed before its fix
- [x] ML: encoders, scalers and imputers fitted inside pipelines on training folds; no path reads locked data except the guarded final evaluation
- [x] SQL from a user or a model is locked at the engine and tested with templates/test_sql_sandbox.py (or the project builds no such SQL)
- [x] Public repo: secret scanning, push protection and code scanning (CodeQL default setup) on in the repository settings; LICENSE present; no personal data
- [x] README says what, how to run, what is real and what is synthetic; CHANGELOG updated
- [x] TypeScript: no `as` casts that hide undefined, seeded randomness, colours only from tokens.ts (or the project has no site)

## Manual findings

One line per finding: `- file:line - rule - why it matters - fix`. Write `- none` when there are none.

- src/reader_data.py:85 - complexity (radon C 15) - load_cells: it applies each clause that keeps a cell out of training (page split, box, value, status, evaluation pages) - move the page guard into its own function
- src/eval_sets.py:325 - complexity (radon C 19) - draw_sets: it draws the four sets in the fixed order of the random streams, one comprehension per set - build the sets dictionary in a helper
- src/eval_sets.py:183 - complexity (radon C 12) - page_split: the branches are comprehensions over the three page groups of the rule - none needed: 11 lines with no nested loop
- src/spatial_stability.py:40 - complexity (radon C 11) - stability: it applies each clause of the pre-registered stability rule to every term - move the per-term rule into a helper that returns one row
- src/budget_draws.py:58 - complexity (radon C 18) - draw_column: it redraws a column until its printed total is met, with a separate path for empty cells and for the last try - split the rejection loop from the share-out of the rest
- src/suppress.py:141 - complexity (radon C 12) - check_rows: each cell can fail for a missing base or for a low count, and missing values are skipped - one helper per kind of failure
- src/suppress.py:73 - complexity (radon C 11) - feasible_ranges: it branches on shown and hidden cells while building the constraints - separate the matrix build from the solver
- src/agent_check.py:64 - complexity (radon C 18) - check: it checks the short answer and every claim against the numbers of the results they cite - one helper that returns the row of a claim
- src/agent_check.py:34 - complexity (radon C 14) - source_numbers: it returns the numbers of each JSON type, one branch per type - none needed: one return per type
- src/agent_questions.py:41 - complexity (radon C 15) - problems: it lists each way a question set can be malformed, one branch per rule - one rule table instead of branches
- src/reader_train.py:198 - complexity (radon C 11) - main: it reads the sets, the optional last argument and the split before one training run - move the reading of the sets into a helper
- src/eval_compensating.py:20 - complexity (radon C 17) - plant: it has one branch per kind of planted reading error - one small function per kind
- src/eval_compensating.py:57 - complexity (radon C 16) - rate: it redraws a pair until both errors can be planted, with a limit on tries - move the draw of one planted value into a helper
- src/eval_extraction.py:108 - complexity (radon C 14) - digit_change: it tests one slip after another in the documented order - none needed: split from error_type on 2026-12-26
- src/eval_extraction.py:78 - complexity (radon C 11) - page_bootstrap: it groups pages by stratum, then resamples them, with an optional statistic - separate the grouping from the resampling
- src/eval_extraction.py:124 - complexity (radon C 11) - error_type: it returns one label per kind of error, in the documented order - none needed: it was grade D and was split on 2026-12-26
- src/eval_agent.py:112 - complexity (radon C 18) - metrics: it computes seven metrics, each with its own filter - none needed: one line per metric
- src/eval_agent.py:78 - complexity (radon C 16) - score_one: it builds one row with twelve fields, several of them conditional - separate the text scan from the row
- src/part2.py:62 - complexity (radon C 11) - model_specs: it walks each theme with its parents and adds the two direct models - move the direct models into their own helper
- src/seed_check.py:79 - errors (arguments not counted) - this command line and sensitivity.py take a variable number of arguments and still stop with an error that names none of them - check the count per mode and print the usage line
- src/geo_match.py:120 - errors (messages without the value) - several older messages name the problem and not the row; the five that a new input is most likely to reach now name it - add the first bad key to the others when they are next changed, never a hidden count
- src/part4_bakeoff.py:91 - reproducibility (no input hash in the report) - a report file alone does not show which inputs made it; the link lives in the results docs, and since B-135 in inputs.json beside the saved parts - copy the hashes into each summary when it is next rebuilt
- src/eval_svm_baseline.py:69 - tests (public function never called) - main runs only from the command line on the cropped cells, which are not in the repository, so a change there passes the tests unseen - add a test with a few drawn crops
- src/agent_live.py:180 - complexity (radon C 17) - evidence: it gives the numbers one tool call offers as evidence, with a branch per tool and per kind of cell - split the document tool from the table tools
- src/agent_live.py:207 - complexity (radon C 15) - matches: it tries the units a source column can be written in, then compares with rounding and sign - move the choice of units into a helper
- src/agent_tools.py:168 - complexity (radon C 13) - query_aggregates: it refuses a query at each stage, before, during and after it runs - move the size-capped reading of rows into a helper
- src/agent_tools.py:87 - complexity (radon C 13) - sources: it walks the syntax tree and keeps the WITH names that are in scope at each level - none needed: split from grade D on 2026-12-26, what is left is the walk
- scripts/unchecked_score.py:150 - errors (arguments not counted) - this script and unchecked_sheets.py stop with an index error, not a usage line, when an argument is missing - count the arguments as the other command lines do

## Output

The end of each command's output, for the record.

### pyproject settings

```text
rule groups, mypy strict, branch coverage set
```

### ruff format

```text
Would reformat: tests/test_household_types_run.py
Would reformat: tests/test_knn_graph.py
Would reformat: tests/test_lca.py
Would reformat: tests/test_lookalikes.py
Would reformat: tests/test_lookalikes_run.py
Would reformat: tests/test_mde.py
Would reformat: tests/test_opencode_rules.py
Would reformat: tests/test_part2.py
Would reformat: tests/test_part4_bakeoff.py
Would reformat: tests/test_part4_coef.py
Would reformat: tests/test_part4_data.py
Would reformat: tests/test_part4_final.py
Would reformat: tests/test_part4_folds.py
Would reformat: tests/test_part4_glm.py
Would reformat: tests/test_part4_locked.py
Would reformat: tests/test_part4_ml.py
Would reformat: tests/test_part4_outputs.py
Would reformat: tests/test_part4_robust.py
Would reformat: tests/test_part4_score.py
Would reformat: tests/test_part4_tables.py
Would reformat: tests/test_person_years.py
Would reformat: tests/test_predict_base.py
Would reformat: tests/test_predict_glmm.py
Would reformat: tests/test_predict_ml.py
Would reformat: tests/test_predict_ml_posthoc.py
Would reformat: tests/test_rebuild.py
Would reformat: tests/test_remittances.py
Would reformat: tests/test_residual_checks.py
Would reformat: tests/test_rlog.py
Would reformat: tests/test_seed_check.py
Would reformat: tests/test_spatial.py
Would reformat: tests/test_spatial_refits.py
Would reformat: tests/test_spatial_stability.py
Would reformat: tests/test_step9.py
Would reformat: tests/test_summaries.py
Would reformat: tests/test_target2018.py
Would reformat: tests/test_themes.py
Would reformat: tests/test_types_muni.py
Would reformat: tests/test_vision_reader.py
168 files would be reformatted, 164 files already formatted
```

### ruff check

```text
   |
help: Break down assertion into multiple parts

PT018 Assertion should be broken down into multiple parts
   --> tests/test_vision_reader.py:126:5
    |
124 |     recs = [json.loads(x) for x in log.read_text().splitlines()]
125 |     assert [r["key"] for r in recs] == ["c0", "c1", "c2", "c3"]
126 |     assert recs[1]["raw"] == "I think it is 5" and recs[1]["value"] is None
    |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
127 |     for r in recs:
128 |         assert set(r) == {"key", "png_sha256", "model", "prompt_sha256", "raw", "value"}
    |
help: Break down assertion into multiple parts

PT018 Assertion should be broken down into multiple parts
   --> tests/test_vision_reader.py:129:9
    |
127 |     for r in recs:
128 |         assert set(r) == {"key", "png_sha256", "model", "prompt_sha256", "raw", "value"}
129 |         assert len(r["png_sha256"]) == 64 and r["model"] == "qwen/qwen4-35b-a3b"
    |         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
130 |
131 |     # second run: nothing is asked again, results come from the log, one new key is asked once
    |
help: Break down assertion into multiple parts

PT018 Assertion should be broken down into multiple parts
   --> tests/test_vision_reader.py:136:5
    |
134 |     out2 = vr.read_cells(items, log, asker=fake)
135 |     assert len(calls) == before + 1
136 |     assert out2["c1"] is None and out2["c0"] == 1234 and "c4" in out2
    |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
137 |     assert len(log.read_text().splitlines()) == 5
    |
help: Break down assertion into multiple parts

Found 2024 errors.
[*] 134 fixable with the `--fix` option (560 hidden fixes can be enabled with the `--unsafe-fixes` option).
```

### mypy

```text
Success: no issues found in 81 source files
```

### tests and coverage

```text
src/gmm_full_check.py           64      1      8      1    97%   91
src/household_assets.py         55      1      6      1    97%   94
src/household_types_run.py      81      1     10      1    98%   114
src/knn_graph.py                36      1      6      1    95%   49
src/log_stats.py                47      1     14      1    97%   81
src/lookalikes_run.py           90      1      8      1    98%   131
src/mde.py                      51      1      6      1    96%   77
src/part2.py                    87      1     14      1    98%   128
src/part4_addback.py            63      1     10      1    97%   92
src/part4_bakeoff.py            75      1     16      1    98%   100
src/part4_locked.py             40      1      4      1    95%   61
src/part4_outputs.py            72      1     12      1    98%   102
src/part4_robust.py             90      1     28      1    98%   133
src/person_years.py             60      1      6      1    97%   107
src/predict_ml_posthoc.py       79      3     14      2    95%   86-87, 104
src/publish_aggregates.py       55      1     16      1    97%   75
src/reader_data.py             109      1     42      2    98%   71->73, 150
src/reader_train.py            148      1     38      1    99%   250
src/rebuild.py                  49      1      4      1    96%   122
src/remittances.py              69      1      8      1    97%   104
src/residual_checks.py          58      1      6      1    97%   83
src/seed_check.py               85      3     14      2    95%   89-90, 115
src/sensitivity.py              72      1     16      1    98%   136
src/site_export.py             101      1     16      1    98%   193
src/site_findings.py            74      1     10      1    98%   188
src/spatial.py                  66      1      6      1    97%   90
src/spatial_refits.py           65      1     20      1    98%   88
src/spatial_stability.py        69      1     18      1    98%   98
src/step9.py                    79     19     10      2    76%   93-111, 115
src/summaries.py                38      1     10      1    96%   57
src/suppress.py                120      3     52      3    97%   50, 93, 179
src/target2018.py               60      1      6      1    97%   117
src/types_muni.py               68      1      8      1    97%   93
src/validate_contracts.py       49      1     14      1    97%   73
------------------------------------------------------------------------
TOTAL                         5330    131   1198     65    97%

28 files skipped due to complete coverage.
Required test coverage of 85% reached. Total coverage: 96.94%
1865 passed, 20 warnings in 420.40s (0:07:00)
```

### bandit

```text
>> Issue: [B608:hardcoded_sql_expressions] Possible SQL injection vector through string-based query construction.
   Severity: Medium   Confidence: Medium
   CWE: CWE-89 (https://cwe.mitre.org/data/definitions/89.html)
   More Info: https://bandit.readthedocs.io/en/1.9.4/plugins/b608_hardcoded_sql_expressions.html
   Location: src/rebuild.py:94:20
93	    """Household counts by every COLUMNS key: version '2008' (rebuilt) and '2018' (members as recorded, no rebuild)."""
94	    con.execute(f"""CREATE OR REPLACE TABLE now AS SELECT {KEY}, count(*) size, count(*) FILTER (WHERE age < 10) kids,
95	        count(*) FILTER (WHERE age >= 60) old FROM p GROUP BY ALL""")  # noqa: S608 - module constants only
96	    keys = "muni_2002, dep, area, ident, size_b, kids_b, old_b, school, any08, upper, unlisted"

--------------------------------------------------
>> Issue: [B608:hardcoded_sql_expressions] Possible SQL injection vector through string-based query construction.
   Severity: Medium   Confidence: Low
   CWE: CWE-89 (https://cwe.mitre.org/data/definitions/89.html)
   More Info: https://bandit.readthedocs.io/en/1.9.4/plugins/b608_hardcoded_sql_expressions.html
   Location: src/rebuild.py:97:12
96	    keys = "muni_2002, dep, area, ident, size_b, kids_b, old_b, school, any08, upper, unlisted"
97	    q = f"""SELECT '{{v}}' version, {keys}, count(*) hogares FROM (SELECT ht.*, {BANDS} FROM ht
98	        LEFT JOIN (SELECT {KEY}, size, kids, old FROM {{src}}) s USING (mun, viv, hog)) GROUP BY ALL"""  # noqa: S608 - module constants only
99	    old = q.replace("{v}", "2008").replace("{src}", f"hy WHERE t = {FIRST}")

--------------------------------------------------

Code scanned:
	Total lines of code: 7166
	Total lines skipped (#nosec): 0
	Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 0

Run metrics:
	Total issues (by severity):
		Undefined: 0
		Low: 2
		Medium: 12
		High: 0
	Total issues (by confidence):
		Undefined: 0
		Low: 1
		Medium: 11
		High: 2
Files skipped (0):
```

### pip-audit

```text
pillow 12.3.0  PYSEC-2026-4339     13.0.0
pillow 12.3.0  PYSEC-2026-4340     13.0.0
pillow 12.3.0  PYSEC-2026-4343     13.0.0
pillow 12.3.0  PYSEC-2026-4334     13.0.0
pillow 12.3.0  PYSEC-2026-4337     13.0.0
pillow 12.3.0  PYSEC-2026-4341     13.0.0
pillow 12.3.0  PYSEC-2026-4330     13.0.0
pillow 12.3.0  PYSEC-2026-4338     13.0.0
pillow 12.3.0  PYSEC-2026-4335     13.0.0
pillow 12.3.0  PYSEC-2026-4336     13.0.0
pillow 12.3.0  PYSEC-2026-4331     13.0.0
pillow 12.3.0  PYSEC-2026-4332     13.0.0
pillow 12.3.0  PYSEC-2026-4329     13.0.0
pillow 12.3.0  PYSEC-2026-4333     13.0.0
pillow 12.3.0  PYSEC-2026-4342     13.0.0
pillow 12.3.0  PYSEC-2026-4363     13.0.0
pillow 12.3.0  CVE-2026-112895     13.0.0
pillow 12.3.0  CVE-2026-112400     13.0.0
pillow 12.3.0  CVE-2026-112897     13.0.0
pillow 12.3.0  CVE-2026-112395     13.0.0
pillow 12.3.0  CVE-2026-112404     13.0.0
pillow 12.3.0  CVE-2026-112899     13.0.0
pillow 12.3.0  CVE-2026-112900     13.0.0
pillow 12.3.0  CVE-2026-112893     13.0.0
pillow 12.3.0  CVE-2026-112891     13.0.0
pillow 12.3.0  CVE-2026-112390     13.0.0
pillow 12.3.0  CVE-2026-112401     13.0.0
pillow 12.3.0  CVE-2026-112391     13.0.0
pillow 12.3.0  CVE-2026-112894     13.0.0
pillow 12.3.0  CVE-2026-112406     13.0.0
pillow 12.3.0  CVE-2026-112399     13.0.0
pillow 12.3.0  CVE-2026-112892     13.0.0
pillow 12.3.0  CVE-2026-112393     13.0.0
pillow 12.3.0  CVE-2026-96638      13.0.0
pillow 12.3.0  CVE-2026-96640      13.0.0
pillow 12.3.0  CVE-2026-96778      13.0.0
pillow 12.3.0  GHSA-78g4-xqwv-q3g8 13.0.0
pillow 12.3.0  CVE-2026-128067     13.0.0
pillow 12.3.0  CVE-2026-128066     13.0.0
pillow 12.3.0  CVE-2026-137940
```

### complexity

```text
src/reader_data.py
    F 85:0 load_cells - C (15)
src/eval_sets.py
    F 325:0 draw_sets - C (19)
    F 183:0 page_split - C (12)
src/spatial_stability.py
    F 40:0 stability - C (11)
src/agent_live.py
    F 180:0 evidence - C (17)
    F 207:0 matches - C (15)
src/budget_draws.py
    F 58:0 draw_column - C (18)
src/suppress.py
    F 141:0 check_rows - C (12)
    F 73:0 feasible_ranges - C (11)
src/agent_check.py
    F 64:0 check - C (18)
    F 34:0 source_numbers - C (14)
src/agent_questions.py
    F 41:0 problems - C (15)
src/reader_train.py
    F 198:0 main - C (11)
src/eval_compensating.py
    F 20:0 plant - C (17)
    F 57:0 rate - C (16)
src/eval_extraction.py
    F 108:0 digit_change - C (14)
    F 78:0 page_bootstrap - C (11)
    F 124:0 error_type - C (11)
src/eval_agent.py
    F 112:0 metrics - C (18)
    F 78:0 score_one - C (16)
src/part2.py
    F 62:0 model_specs - C (11)
src/agent_tools.py
    F 87:0 sources - C (13)
    F 168:0 query_aggregates - C (13)
```

### maintainability

```text
src/spatial.py - A (48.59)
src/sensitivity.py - A (40.50)
src/geo2018.py - A (36.21)
src/agent_docs.py - A (37.67)
src/part4_score.py - A (57.66)
src/predict_base.py - A (45.95)
src/budget_draws.py - A (42.41)
src/suppress.py - A (44.49)
src/dataset.py - A (55.40)
src/part4_addback.py - A (42.21)
src/agent_check.py - A (57.30)
src/emigrant_tables.py - A (61.88)
src/desk_explain.py - A (82.73)
src/predict_glmm.py - A (60.62)
src/cli.py - A (75.29)
src/agent_questions.py - A (46.72)
src/remittances.py - A (43.38)
src/household_assets.py - A (63.69)
src/desk_router.py - A (65.30)
src/row_reader.py - A (49.80)
src/household_types_run.py - A (44.69)
src/part4_data.py - A (80.25)
src/lookalikes_run.py - A (50.21)
src/reader_train.py - A (36.06)
src/household_types.py - A (50.03)
src/eval_compensating.py - A (52.28)
src/cells.py - A (49.99)
src/validate_contracts.py - A (63.28)
src/blind_sheets.py - A (49.35)
src/summaries.py - A (67.25)
src/eval_extraction.py - A (47.25)
src/eval_agent.py - A (42.69)
src/compare.py - A (44.81)
src/part2.py - A (38.81)
src/rebuild.py - A (65.94)
src/part4_locked.py - A (69.95)
src/agent_tools.py - A (40.03)
src/reader_model.py - A (58.24)
src/person_years.py - A (64.03)
src/gmm_types.py - A (47.62)
```

### md fences

```text
PASS  0 problem(s) in 246 file(s)
```

### repo hazards

```text
name clash (case)  site/src/desk/Desk.tsx  site/src/desk/desk.css
name clash (case)  site/src/findings/Findings.tsx  site/src/findings/findings.css
name clash (case)  site/src/limits/Limits.tsx  site/src/limits/limits.css
name clash (case)  site/src/manifest/Manifest.tsx  site/src/manifest/manifest.css
css repeat  .manifest-row > th  site/src/manifest/manifest.css:34  site/src/manifest/manifest.css:44
FAIL  5 hazard(s)
```

### sql hazards

```text
FAIL  src/agent_questions.py:81: `split` is about sampling but takes the first rows (LIMIT, head, a [:n] slice or nsmallest) and never samples: use USING SAMPLE reservoir(n ROWS) REPEATABLE (seed) on a filtered subquery, or .sample(n, random_state=seed)
FAIL  src/site_findings.py:93: `types` is about sampling but takes the first rows (LIMIT, head, a [:n] slice or nsmallest) and never samples: use USING SAMPLE reservoir(n ROWS) REPEATABLE (seed) on a filtered subquery, or .sample(n, random_state=seed)
FAIL  2 hazard(s) in 81 file(s)
```

### workflows

```text
FAIL  .github/workflows/customer-behavior-lab.yml:23: `actions/checkout@v5` is not pinned to a full commit SHA
FAIL  .github/workflows/customer-behavior-lab.yml:23: actions/checkout without `persist-credentials: false`
FAIL  .github/workflows/customer-behavior-lab.yml:24: `actions/setup-python@v6` is not pinned to a full commit SHA
FAIL  .github/workflows/customer-behavior-lab.yml:62: `actions/checkout@v5` is not pinned to a full commit SHA
FAIL  .github/workflows/customer-behavior-lab.yml:62: actions/checkout without `persist-credentials: false`
FAIL  .github/workflows/customer-behavior-lab.yml:63: `actions/setup-node@v5` is not pinned to a full commit SHA
FAIL  .github/workflows/customer-behavior-lab.yml:107: `actions/checkout@v5` is not pinned to a full commit SHA
FAIL  .github/workflows/customer-behavior-lab.yml:107: actions/checkout without `persist-credentials: false`
FAIL  .github/workflows/customer-behavior-lab.yml:108: `actions/setup-node@v5` is not pinned to a full commit SHA
FAIL  .github/workflows/customer-behavior-lab.yml:118: `cloudflare/wrangler-action@v4.1.3` is not pinned to a full commit SHA
FAIL  .github/workflows/customer-behavior-lab.yml:30: `pip install` without --require-hashes (install from a hashed lock)
FAIL  11 problem(s) in 3 workflow file(s)
```

### site typecheck

```text

> guatemala-emigration-site@0.0.0 typecheck
> tsc -p tsconfig.json

```

### site lint

```text

> guatemala-emigration-site@0.0.0 lint
> eslint .

```

### site test

```text

> guatemala-emigration-site@0.0.0 test
> vitest run


 RUN  v5.1.1 /private/tmp/claude-501/s/326453045172/scratchpad/g/wt/projects/guatemala-emigration/site

Not implemented: Window's scrollBy() method
Not implemented: Window's scrollBy() method
Not implemented: Window's scrollBy() method

 Test Files  33 passed (33)
      Tests  226 passed (226)
   Start at  07:43:29
   Duration  1.93s (environment 64%, tests 19%, import 11%, transform 6%)

Environment  jsdom was created 33 times · 15.89s total, 64% of tracked time
             create it once per worker with pool: 'vmThreads' (keeps per-file isolation) or isolate: false (shares it across files)
             learn more: https://vitest.dev/guide/improving-performance#test-environments

```

### site build

```text

> guatemala-emigration-site@0.0.0 build
> vite build && node scripts/postbuild.mjs

vite v8.3.8 building client environment for production...
transforming...
✓ 60 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                       0.64 kB │ gzip:  0.36 kB
dist/.vite/manifest.json                              0.78 kB │ gzip:  0.27 kB
dist/assets/ibm-plex-mono-500-latin-CqTMNBTd.woff2   10.05 kB
dist/assets/epilogue-latin-fY6PYDfg.woff2            35.68 kB
dist/assets/inter-latin-mqLzvy-Z.woff2               48.26 kB
dist/assets/index-qElZqBVq.css                       16.47 kB │ gzip:  4.08 kB
dist/assets/index-BCUNqTrG.js                       288.67 kB │ gzip: 90.97 kB

✓ built in 108ms
postbuild: 404.html, _headers
```

### site npm audit

```text
found 0 vulnerabilities
```
