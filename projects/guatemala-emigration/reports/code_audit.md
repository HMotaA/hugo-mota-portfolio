# Code audit

Project: guatemala-emigration
Commit: 64ee211c5ec2572fcbd3bcad4555bd6f78a6de10
Date: 2026-12-26

Written by code-audit's `run_audit.py`. Read the manual checklist against the code, tick each item, write the
findings, then run `run_audit.py --verify`: it sets the result to PASS only when every check below passes or is
accepted with a reason, every item is ticked, and the commit is still the one audited.

Result: PASS - 11 checks pass, 7 accepted; manual checklist ticked

## Automated checks

| # | Check | Command | Result | Detail |
|---|---|---|---|---|
| 1 | pyproject settings | `(settings read from pyproject.toml)` | PASS | rule groups, mypy strict, branch coverage set |
| 2 | ruff format | `ruff format --check .` | ACCEPTED | accepted (see Accepted findings); exit 1: 167 files would be reformatted, 153 files already formatted |
| 3 | ruff check | `ruff check .` | ACCEPTED | accepted (see Accepted findings); exit 1: [*] 130 fixable with the `--fix` option (550 hidden fixes can be enabled with the `--unsafe-fixes` option). |
| 4 | mypy | `mypy src` | PASS | Success: no issues found in 79 source files |
| 5 | tests and coverage | `python -m pytest tests -q --cov=src --cov-branch --cov-report=term-missing --cov-fail-under=85` | PASS | 1606 passed, 20 warnings in 376.65s (0:06:16) |
| 6 | bandit | `bandit -r src -q -ll` | ACCEPTED | accepted (see Accepted findings); exit 1: Files skipped (0): |
| 7 | pip-audit | `pip-audit -r requirements.txt` | ACCEPTED | accepted (see Accepted findings); exit 1: pillow 12.3.0  CVE-2026-137940 |
| 8 | complexity | `radon cc src -s -n C` | PASS | no D or worse; 18 at grade C (each needs a reason under Manual findings) |
| 9 | maintainability | `radon mi src -s` | PASS | reported, not a gate: 0 module(s) below grade A |
| 10 | md fences | `python3 md_fence_check.py .claude/skills/agent-eval/SKILL.md .claude/skills/blind-read/SKILL.md .claude/skills/extrac...` | PASS | PASS  0 problem(s) in 244 file(s) |
| 11 | repo hazards | `python3 repo_hazards.py` | ACCEPTED | accepted (see Accepted findings); exit 1: fail  5 hazard(s) |
| 12 | sql hazards | `python3 sql_hazards.py src/__init__.py src/agent_check.py src/agent_docs.py src/agent_loop.py src/agent_questions.py ...` | ACCEPTED | accepted (see Accepted findings); exit 1: fail  src/agent_questions.py:81: `split` is about sampling but takes the first rows (LIMIT, head, a [:n] slice or nsmallest) and never samples: use USING S... |
| 13 | workflows | `python3 workflow_check.py` | ACCEPTED | accepted (see Accepted findings); exit 1: fail  .github/workflows/customer-behavior-lab.yml:23: `actions/checkout@v5` is not pinned to a full commit SHA |
| 14 | site typecheck | `npm --prefix site run typecheck` | PASS | > tsc -p tsconfig.json |
| 15 | site lint | `npm --prefix site run lint` | PASS | > eslint . |
| 16 | site test | `npm --prefix site run test` | PASS | at least ~311ms faster with isolate: false — reuses workers across files instead of one per file |
| 17 | site build | `npm --prefix site run build` | PASS | postbuild: 404.html, _headers |
| 18 | site npm audit | `npm --prefix site audit --audit-level=high` | PASS | found 0 vulnerabilities |

Rows-SHA256: d4f93d407d2dde562da2b9774aceb26dbb455771054ed0564bbcac9e1d106b32 (written by run_audit.py; `--verify` fails a row edited by hand)

## Accepted findings

A failing check is accepted only with `run_audit.py --accept "bandit=why it is accepted"` (the check name, then the reason), which writes it here.

- ruff format: 167 files predate the standard (Hugo's option A, 2026-12-16): 40 in src, 53 in tests, 2 in scripts, and 72 one-off checks and saved method scripts. scripts/quality_ratchet.py, a gate and a CI step, fails if one more appears in src, tests or scripts; nothing guards the 72
- ruff check: src has none. 360 in tests and scripts predate the standard (Hugo's option A, 2026-12-16), and the ratchet fails if any count grows. 1,646 more are in one-off checks and saved method scripts kept as they ran; nothing guards those
- bandit: 12 B608: f-string SQL that inserts only module constants, fixed column lists, table names checked by a pattern and paths from config/paths.yaml, never user or model text; the assistant's SQL goes through a locked engine, tested with the validator bypassed (tests/test_agent_tools.py). 1 B310: the address is checked to be the local LM Studio endpoint before the call
- pip-audit: Pillow 12.3.0; the update to 13.0.0 is PR E's question, because it changes the bytes of the saved crops (not their pixels)
- repo hazards: 5 here: Desk.tsx beside desk.css and three pairs like it have different extensions, so no import can take one for the other; .manifest-row > th is written twice on purpose, a border rule and a load animation with different properties. The other 2 are an audit file of the Customer Behavior Lab
- sql hazards: 2 false alarms read by hand: agent_questions.split cuts a seeded permutation, and site_findings.types takes the largest gaps, not a sample
- workflows: this project's workflow passes; the rest is the Customer Behavior Lab's workflow and two repository-wide items, all in PR E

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

- src/reader_data.py:83 - complexity (radon C 15) - load_cells: it applies each clause that keeps a cell out of training (page split, box, value, status, evaluation pages) - move the page guard into its own function
- src/eval_sets.py:323 - complexity (radon C 19) - draw_sets: it draws the four sets in the fixed order of the random streams, one comprehension per set - build the sets dictionary in a helper
- src/eval_sets.py:181 - complexity (radon C 12) - page_split: the branches are comprehensions over the three page groups of the rule - none needed: 11 lines with no nested loop
- src/spatial_stability.py:40 - complexity (radon C 11) - stability: it applies each clause of the pre-registered stability rule to every term - move the per-term rule into a helper that returns one row
- src/budget_draws.py:57 - complexity (radon C 18) - draw_column: it redraws a column until its printed total is met, with a separate path for empty cells and for the last try - split the rejection loop from the share-out of the rest
- src/suppress.py:141 - complexity (radon C 12) - check_rows: each cell can fail for a missing base or for a low count, and missing values are skipped - one helper per kind of failure
- src/suppress.py:73 - complexity (radon C 11) - feasible_ranges: it branches on shown and hidden cells while building the constraints - separate the matrix build from the solver
- src/agent_check.py:64 - complexity (radon C 18) - check: it checks the short answer and every claim against the numbers of the results they cite - one helper that returns the row of a claim
- src/agent_check.py:34 - complexity (radon C 14) - source_numbers: it returns the numbers of each JSON type, one branch per type - none needed: one return per type
- src/agent_questions.py:41 - complexity (radon C 15) - problems: it lists each way a question set can be malformed, one branch per rule - one rule table instead of branches
- src/eval_compensating.py:20 - complexity (radon C 17) - plant: it has one branch per kind of planted reading error - one small function per kind
- src/eval_compensating.py:57 - complexity (radon C 16) - rate: it redraws a pair until both errors can be planted, with a limit on tries - move the draw of one planted value into a helper
- src/eval_extraction.py:108 - complexity (radon C 14) - digit_change: it tests one slip after another in the documented order - none needed: split from error_type on 2026-12-26
- src/eval_extraction.py:78 - complexity (radon C 11) - page_bootstrap: it groups pages by stratum, then resamples them, with an optional statistic - separate the grouping from the resampling
- src/eval_extraction.py:124 - complexity (radon C 11) - error_type: it returns one label per kind of error, in the documented order - none needed: it was grade D and was split on 2026-12-26
- src/eval_agent.py:112 - complexity (radon C 18) - metrics: it computes seven metrics, each with its own filter - none needed: one line per metric
- src/eval_agent.py:78 - complexity (radon C 16) - score_one: it builds one row with twelve fields, several of them conditional - separate the text scan from the row
- src/part2.py:61 - complexity (radon C 11) - model_specs: it walks each theme with its parents and adds the two direct models - move the direct models into their own helper
- src/compare.py:83 - errors (arguments not counted) - a wrong number of arguments stops with an unpacking error that names none of them; the same in 8 more command lines (emigrant_tables, household_types_run, lookalikes_run, mde, part4_bakeoff, part4_locked, predict_ml_posthoc, types_muni) - check the count and print the usage line, one brief for all
- src/dataset.py:25 - errors (messages without the value) - many messages name the problem and not the row, so a reader must rerun the step to find it - add the first bad key to the message, never a hidden count
- src/part4_bakeoff.py:91 - reports JSON allow_nan - only cells, eval_sets and site_export refuse a NaN; elsewhere it would be written as invalid JSON with no error. No committed report holds one (searched 2026-12-26) - pass allow_nan=False in each writer
- src/part4_bakeoff.py:91 - reproducibility (no input hash in the report) - a report file alone does not show which inputs made it; the link lives in the results docs, and since B-135 in inputs.json beside the saved parts - copy the hashes into each summary when it is next rebuilt
- src/compare.py:27 - tests (public function never called) - run_fold and main here, and main in part2, spatial and eval_svm_baseline, never run in the suite, so a change there passes the tests unseen; scripts/reproduce.py runs the same models through sensitivity.py - add a small synthetic test for each
- tests/test_r_calls.py:1 - tests (slow tests not marked) - test_model_c_logs takes 95 s and test_re_table_real_r 48 s, so the suite takes about 6 minutes - mark both slow and keep them in the gate
- src/agent_tools.py:32 - SQL lock (temporary disk space not capped) - a heavy query could fill the disk before the 10 s limit stops it; reads, writes, extensions and settings are refused by the engine and tested with the validator bypassed - set max_temp_directory_size and add the template's test for an https address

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
167 files would be reformatted, 153 files already formatted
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

Found 2006 errors.
[*] 130 fixable with the `--fix` option (550 hidden fixes can be enabled with the `--unsafe-fixes` option).
```

### mypy

```text
Success: no issues found in 79 source files
```

### tests and coverage

```text
src/gmm_full_check.py           64      1      8      1    97%   91
src/household_assets.py         53      1      6      1    97%   92
src/household_types_run.py      80      1     10      1    98%   113
src/knn_graph.py                34      1      6      1    95%   47
src/log_stats.py                47      1     14      1    97%   81
src/lookalikes_run.py           89      1      8      1    98%   128
src/mde.py                      50      1      6      1    96%   76
src/part2.py                    85     13     14      1    86%   111-122, 126
src/part4_addback.py            62      1     10      1    97%   91
src/part4_bakeoff.py            74      1     16      1    98%   97
src/part4_locked.py             40      1      4      1    95%   61
src/part4_outputs.py            72      1     12      1    98%   102
src/part4_robust.py             90      1     28      1    98%   133
src/person_years.py             58      1      6      1    97%   105
src/predict_ml_posthoc.py       78      3     14      2    95%   85-86, 103
src/publish_aggregates.py       55      1     16      1    97%   75
src/reader_data.py             107      1     42      2    98%   69->71, 147
src/reader_train.py            140      1     34      1    99%   239
src/rebuild.py                  47      1      4      1    96%   119
src/remittances.py              69      1      8      1    97%   104
src/residual_checks.py          56      1      6      1    97%   81
src/seed_check.py               85      3     14      2    95%   89-90, 115
src/sensitivity.py              72      1     16      1    98%   136
src/site_export.py              92      1     14      1    98%   190
src/site_findings.py            74      1     10      1    98%   188
src/spatial.py                  62     18      6      1    72%   65-82, 86
src/spatial_refits.py           65      1     20      1    98%   88
src/spatial_stability.py        68      1     18      1    98%   97
src/step9.py                    79     19     10      2    76%   93-111, 115
src/summaries.py                38      1     10      1    96%   57
src/suppress.py                120      3     52      3    97%   50, 93, 176
src/target2018.py               58      1      6      1    97%   114
src/types_muni.py               67      1      8      1    97%   90
src/validate_contracts.py       49      1     14      1    97%   73
------------------------------------------------------------------------
TOTAL                         5029    195   1114     69    96%

26 files skipped due to complete coverage.
Required test coverage of 85% reached. Total coverage: 95.64%
1606 passed, 20 warnings in 376.65s (0:06:16)
```

### bandit

```text
>> Issue: [B608:hardcoded_sql_expressions] Possible SQL injection vector through string-based query construction.
   Severity: Medium   Confidence: Medium
   CWE: CWE-89 (https://cwe.mitre.org/data/definitions/89.html)
   More Info: https://bandit.readthedocs.io/en/1.9.4/plugins/b608_hardcoded_sql_expressions.html
   Location: src/rebuild.py:92:20
91	    """Household counts by every COLUMNS key: version '2008' (rebuilt) and '2018' (members as recorded, no rebuild)."""
92	    con.execute(f"""CREATE OR REPLACE TABLE now AS SELECT {KEY}, count(*) size, count(*) FILTER (WHERE age < 10) kids,
93	        count(*) FILTER (WHERE age >= 60) old FROM p GROUP BY ALL""")  # noqa: S608 - module constants only
94	    keys = "muni_2002, dep, area, ident, size_b, kids_b, old_b, school, any08, upper, unlisted"

--------------------------------------------------
>> Issue: [B608:hardcoded_sql_expressions] Possible SQL injection vector through string-based query construction.
   Severity: Medium   Confidence: Low
   CWE: CWE-89 (https://cwe.mitre.org/data/definitions/89.html)
   More Info: https://bandit.readthedocs.io/en/1.9.4/plugins/b608_hardcoded_sql_expressions.html
   Location: src/rebuild.py:95:12
94	    keys = "muni_2002, dep, area, ident, size_b, kids_b, old_b, school, any08, upper, unlisted"
95	    q = f"""SELECT '{{v}}' version, {keys}, count(*) hogares FROM (SELECT ht.*, {BANDS} FROM ht
96	        LEFT JOIN (SELECT {KEY}, size, kids, old FROM {{src}}) s USING (mun, viv, hog)) GROUP BY ALL"""  # noqa: S608 - module constants only
97	    old = q.replace("{v}", "2008").replace("{src}", f"hy WHERE t = {FIRST}")

--------------------------------------------------

Code scanned:
	Total lines of code: 6735
	Total lines skipped (#nosec): 0
	Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 0

Run metrics:
	Total issues (by severity):
		Undefined: 0
		Low: 2
		Medium: 13
		High: 0
	Total issues (by confidence):
		Undefined: 0
		Low: 1
		Medium: 11
		High: 3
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
    F 83:0 load_cells - C (15)
src/eval_sets.py
    F 323:0 draw_sets - C (19)
    F 181:0 page_split - C (12)
src/spatial_stability.py
    F 40:0 stability - C (11)
src/budget_draws.py
    F 57:0 draw_column - C (18)
src/suppress.py
    F 141:0 check_rows - C (12)
    F 73:0 feasible_ranges - C (11)
src/agent_check.py
    F 64:0 check - C (18)
    F 34:0 source_numbers - C (14)
src/agent_questions.py
    F 41:0 problems - C (15)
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
    F 61:0 model_specs - C (11)
```

### maintainability

```text
src/gap_map.py - A (40.72)
src/spatial.py - A (49.77)
src/sensitivity.py - A (40.50)
src/geo2018.py - A (36.40)
src/agent_docs.py - A (37.67)
src/part4_score.py - A (57.66)
src/predict_base.py - A (45.95)
src/budget_draws.py - A (42.69)
src/suppress.py - A (43.45)
src/dataset.py - A (56.17)
src/part4_addback.py - A (42.34)
src/agent_check.py - A (57.30)
src/emigrant_tables.py - A (62.17)
src/desk_explain.py - A (82.73)
src/predict_glmm.py - A (60.62)
src/agent_questions.py - A (46.72)
src/remittances.py - A (43.38)
src/household_assets.py - A (64.22)
src/desk_router.py - A (65.30)
src/row_reader.py - A (49.80)
src/household_types_run.py - A (44.84)
src/part4_data.py - A (80.89)
src/lookalikes_run.py - A (50.52)
src/reader_train.py - A (37.45)
src/household_types.py - A (50.03)
src/eval_compensating.py - A (52.28)
src/cells.py - A (50.42)
src/validate_contracts.py - A (63.28)
src/blind_sheets.py - A (50.01)
src/summaries.py - A (67.25)
src/eval_extraction.py - A (47.25)
src/eval_agent.py - A (42.84)
src/compare.py - A (45.22)
src/part2.py - A (39.06)
src/rebuild.py - A (66.43)
src/part4_locked.py - A (69.95)
src/agent_tools.py - A (51.01)
src/reader_model.py - A (58.24)
src/person_years.py - A (64.52)
src/gmm_types.py - A (47.62)
```

### md fences

```text
PASS  0 problem(s) in 244 file(s)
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
FAIL  2 hazard(s) in 79 file(s)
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
FAIL  no secret-scanning step (gitleaks or trufflehog) that can fail the run in any workflow (`continue-on-error: true` and `|| true` do not count)
FAIL  no .github/dependabot.yml or renovate.json: nothing proposes updates to the pins
FAIL  13 problem(s) in 2 workflow file(s)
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


 RUN  v5.1.1 site


 Test Files  29 passed (29)
      Tests  207 passed (207)
   Start at  02:13:07
   Duration  1.36s (environment 70%, tests 16%, import 12%, transform 2%)

    Isolate  29 workers spawned · ~591ms startup each (spawn + environment, per file)
             at least ~311ms faster with isolate: false — reuses workers across files instead of one per file

```

### site build

```text

> guatemala-emigration-site@0.0.0 build
> vite build && node scripts/postbuild.mjs

vite v8.3.8 building client environment for production...
transforming...
✓ 56 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                       0.64 kB │ gzip:  0.36 kB
dist/.vite/manifest.json                              0.78 kB │ gzip:  0.27 kB
dist/assets/ibm-plex-mono-500-latin-CqTMNBTd.woff2   10.05 kB
dist/assets/epilogue-latin-fY6PYDfg.woff2            35.68 kB
dist/assets/inter-latin-mqLzvy-Z.woff2               48.26 kB
dist/assets/index-CENGxAA7.css                       15.52 kB │ gzip:  3.78 kB
dist/assets/index-Cg60kCAY.js                       282.16 kB │ gzip: 89.18 kB

✓ built in 91ms
postbuild: 404.html, _headers
```

### site npm audit

```text
found 0 vulnerabilities
```
