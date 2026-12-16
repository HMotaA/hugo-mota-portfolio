# Code audit

Project: guatemala-emigration
Commit: 0be92d6bf7fae0cf03fdf0a242d2979cb229627e
Date: 2026-12-16

Written by code-audit's `run_audit.py`. Read the manual checklist against the code, tick each item, write the
findings, then run `run_audit.py --verify`: it sets the result to PASS only when every check below passes or is
accepted with a reason, every item is ticked, and the commit is still the one audited.

Result: PASS - 8 checks pass, 5 accepted; manual checklist ticked

## Automated checks

| # | Check | Command | Result | Detail |
|---|---|---|---|---|
| 1 | pyproject settings | `(settings read from pyproject.toml)` | PASS | rule groups, mypy strict, branch coverage set |
| 2 | ruff format | `ruff format --check .` | ACCEPTED | accepted (see Accepted findings); exit 1: 103 files would be reformatted, 15 files already formatted |
| 3 | ruff check | `ruff check .` | ACCEPTED | accepted (see Accepted findings); exit 1: [*] 25 fixable with the `--fix` option (330 hidden fixes can be enabled with the `--unsafe-fixes` option). |
| 4 | mypy | `mypy src` | ACCEPTED | accepted (see Accepted findings); exit 1: Found 88 errors in 36 files (checked 48 source files) |
| 5 | tests and coverage | `python -m pytest tests -q --cov=src --cov-branch --cov-report=term-missing --cov-fail-under=85` | PASS | 436 passed, 22 warnings in 368.35s (0:06:08) |
| 6 | bandit | `bandit -r src -q -ll` | ACCEPTED | accepted (see Accepted findings); exit 1: Files skipped (0): |
| 7 | pip-audit | `pip-audit -r requirements.txt` | PASS | No known vulnerabilities found |
| 8 | complexity | `radon cc src -s -n C` | PASS | no D or worse; 4 at grade C (each needs a reason under Manual findings) |
| 9 | maintainability | `radon mi src -s` | PASS | reported, not a gate: 0 module(s) below grade A |
| 10 | md fences | `python3 md_fence_check.py .claude/skills/agent-eval/SKILL.md .claude/skills/blind-read/SKILL.md .claude/skills/extrac...` | PASS | PASS  0 problem(s) in 111 file(s) |
| 11 | repo hazards | `python3 repo_hazards.py` | PASS | PASS  0 hazard(s) |
| 12 | sql hazards | `python3 sql_hazards.py src/__init__.py src/compare.py src/dagchecks.py src/dataset.py src/emigrant_tables.py src/gap_...` | PASS | PASS  0 hazard(s) in 48 file(s) |
| 13 | workflows | `python3 workflow_check.py` | ACCEPTED | accepted (see Accepted findings); exit 1: fail  .github/workflows/customer-behavior-lab.yml:23: `actions/checkout@v5` is not pinned to a full commit SHA |

Rows-SHA256: b8636702ddc3ef81eeaecc0cffb9095ad7d264f6d9d7c845b45010477852e971 (written by run_audit.py; `--verify` fails a row edited by hand)

## Accepted findings

A failing check is accepted only with `run_audit.py --accept "bandit=why it is accepted"` (the check name, then the reason), which writes it here.

- ruff format: 96 files in src, tests and scripts predate the standard (baseline adopted 2026-12-16 (Hugo: option A)); config/quality_baseline.json lists them and scripts/quality_ratchet.py (a gate and a CI step) fails if one more appears; the other 7 are one-off judge checks under docs/checks. Formatted by coder briefs alongside M1
- ruff check: 452 findings in src, tests and scripts predate the standard (baseline adopted 2026-12-16 (Hugo: option A)), counted per file and rule in config/quality_baseline.json; the ratchet fails if any count grows. 266 are PT018 in tests, 32 T201 one-line CLI prints. docs/checks (31) are one-off judge checks. Fixed by coder briefs alongside M1
- mypy: 88 strict-mode errors in 36 modules predate the standard (baseline adopted 2026-12-16 (Hugo: option A)), counted per file and code in config/quality_baseline.json; the ratchet fails if any grows. The call-arg and arg-type errors in part4_robust.py and part4_bakeoff.py were read by hand: annotation mismatches, not wrong values. Typed by coder briefs alongside M1
- bandit: 10 B608 in rebuild.py, person_years.py and household_assets.py: f-string SQL that inserts only paths from config/paths.yaml and module constants, never user or model text; the project builds no SQL from user or model text yet (M6 will, under the sandbox test). Paths to become bound parameters in a coder brief
- workflows: this project's workflow passes; the remaining failures are customer-behavior-lab.yml (another project, edited only in its own PR) and two repository-wide items (a gitleaks step, Dependabot) that change every project's CI, left for Hugo; GitHub secret scanning and push protection are on

## Manual checklist (the Part 1 rules no tool checks)

- [x] Structure: one module, one job; no module-level state that changes; side effects only at the edges. Evidence: no module-level mutable state or `global` in src (grep); file writes and prints sit in each module's `main`; the one-line CLI prints are counted under T201 in the baseline
- [x] Every function radon grades C has a reason, written under Manual findings. Evidence: 4 C functions, 4 reasons below; none at D
- [x] Names say what a thing is, with units; comments explain why, not what. Evidence: each module was read in its judge-review (briefs/LOG.md, B-001 to B-055); units in names where they exist (`km`, `_pct`); no finding today
- [x] Errors: inputs validated at boundaries; each message names the bad field and value; contract violations fail loudly. Evidence: 16 modules raise ValueError on contract breaks; 15 CLIs unpack argv without a usage message (finding below)
- [x] Configuration: tunable numbers in config or parameter files; paths from one place; no absolute user paths. Evidence: no absolute or `~` path in src (grep); raw paths come from config/paths.yaml; numeric constants in code are pre-registered values copied from docs/rule-*.md and pinned by tests, not tunables
- [x] Reports are JSON with plain types (`json.dumps(..., allow_nan=False)` works). Evidence: the committed JSON reports hold no NaN or infinity (checked by parsing); 7 writers do not pass allow_nan=False (findings below)
- [x] Results record what made them: parameter hash, seeds, data hash. Evidence: seeds from docs/rule-seeds.md and each rule's commit are in the results docs; data hashes in SHA256SUMS; report files carry no parameter or data hash (finding below)
- [x] Tests assert values on inputs shaped like real data; every public function is called by a test; slow tests marked. Evidence: coverage 95% with branches; 4 public functions never called by a test and 2 unmarked tests over 30 s (findings below)
- [x] Each bug found has a test that failed before its fix. Evidence: briefs/LOG.md and BUILD-LOG record a planted or failing test before every fix (e.g. test_power_at_observed_is_strict, B-055)
- [x] ML: encoders, scalers and imputers fitted inside pipelines on training folds; no path reads locked data except the guarded final evaluation. Evidence: ds-audit B2 and A3 in docs/ds-audit-parts1-3.md (pass), docs/ds-audit-part3-households.md (pass) and docs/ds-audit-part4.md (flag, disclosed there)
- [x] SQL from a user or a model is locked at the engine and tested with templates/test_sql_sandbox.py (or the project builds no such SQL). Evidence: the project builds no SQL from user or model text yet; M6's agent will, with the sandbox test
- [x] Public repo: secret scanning, push protection and code scanning (CodeQL default setup) on in the repository settings; LICENSE present; no personal data. Evidence: GitHub API: secret scanning and push protection enabled, CodeQL default setup configured; LICENSE at the repository root; no 2018 record in git (sealed/ is git-ignored)
- [x] README says what, how to run, what is real and what is synthetic; CHANGELOG updated. Evidence: README sections "Run it" and "What is real and what is synthetic"; CHANGELOG entry 2026-12-16
- [x] TypeScript: no `as` casts that hide undefined, seeded randomness, colours only from tokens.ts (or the project has no site). Evidence: no site yet (M8)

## Manual findings

One line per finding: `- file:line - rule - why it matters - fix`. Write `- none` when there are none.

- src/part4_robust.py:72 - complexity (radon C 13) - main dispatches three modes (extendido, b, sensibilidad), each with its own inputs and loop, so it must branch on the mode - split into one function per mode called from main
- src/spatial_stability.py:38 - complexity (radon C 11) - stability applies each clause of the pre-registered stability rule (sign, interval, refits that failed, the Part 2 mark) per term - move the per-term rule into a helper that returns one row
- src/suppress.py:44 - complexity (radon C 11) - feasible_ranges builds the constraint matrix, branching on shown and hidden cells, and solves one bound pair per hidden cell - separate the matrix build from the solve
- src/part2.py:59 - complexity (radon C 11) - model_specs walks each theme with its parents and adds the two direct models, each comprehension adding branches - move the direct models into their own helper
- src/mde.py:67 - errors (argv not validated) - `pred_csv, out_json = argv` fails with an unpacking error that names no argument; the same pattern is in 14 more CLIs (compare, emigrant_tables, gap_map, gmm_full_check, household_types_run, lookalikes_run, part4_bakeoff, part4_locked, part4_outputs, part4_robust, predict_ml_posthoc, remittances, spatial_refits, types_muni) - check the count and print the usage line, one brief for all
- src/part4_bakeoff.py:89 - reports JSON allow_nan - a NaN score would be written as invalid JSON with no error; the same in gmm_full_check.py:79, step9.py:108, mde.py:69, part4_locked.py:55, part4_outputs.py:92, spatial_stability.py:89 - pass allow_nan=False in each writer
- src/part4_bakeoff.py:89 - reproducibility (no parameter or data hash in the report) - a report file alone cannot show which inputs and settings made it; today that link lives in the results docs and SHA256SUMS - add the input hashes and the rule commit to each summary JSON as reports are next rebuilt
- src/compare.py:27 - tests (public function never called) - run_fold and main (compare.py:80) run only from the CLI, so a change there passes the tests unseen; the same for part2.py:109 main and spatial.py:63 main - add a small synthetic end-to-end test for each
- tests/test_r_calls.py:1 - tests (slow tests not marked) - test_model_c_logs takes 99 s and tests/test_residual_checks.py test_re_table_real_r 53 s, so the quick suite takes about 6 minutes - mark both slow and keep them in the gate only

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
Would reformat: tests/test_suppress.py
Would reformat: tests/test_target2018.py
Would reformat: tests/test_themes.py
Would reformat: tests/test_types_muni.py
103 files would be reformatted, 15 files already formatted
```

### ruff check

```text
82 |     cuotas = pd.read_csv(out / "cuotas.csv")
83 |     dev = cuotas[cuotas["muestra"] == "desarrollo"]
   |
help: Break down assertion into multiple parts

PLC0415 `import` should be at the top-level of a file
  --> tests/test_types_muni.py:89:5
   |
87 | def test_main_standardises_and_numbers_test_rows(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
88 |     """Profiles are of development-standardised inputs; test rows get the same raw-to-type mapping as development."""
89 |     from src.step9 import test_frames
   |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
90 |     from src.themes import load_config
   |

PLC0415 `import` should be at the top-level of a file
  --> tests/test_types_muni.py:90:5
   |
88 |     """Profiles are of development-standardised inputs; test rows get the same raw-to-type mapping as development."""
89 |     from src.step9 import test_frames
90 |     from src.themes import load_config
   |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
91 |
92 |     monkeypatch.setattr(gt, "N_BOOT", 4)
   |

RUF059 Unpacked variable `xtr` is never used
   --> tests/test_types_muni.py:119:5
    |
117 |     k = json.loads((out / "resumen.json").read_text(encoding="utf-8"))["k"]
118 |     tr, te = test_frames(data, geo, load_config(ROOT / "config/themes.json"), {13, 17})
119 |     xtr, xte = pb.standardise(tr, te, tm.INPUTS)
    |     ^^^
120 |     model = [m for n, kk, ni, m in fitted if n == len(tr) and kk == k and ni == 2][-1]
121 |     asg = pd.read_csv(out / "asignacion.csv")
    |
help: Prefix it with an underscore or any other dummy variable pattern

Found 530 errors.
[*] 25 fixable with the `--fix` option (330 hidden fixes can be enabled with the `--unsafe-fixes` option).
```

### mypy

```text
src/compare.py:25: error: Missing type arguments for generic type "dict"  [type-arg]
src/part4_folds.py:69: error: Returning Any from function declared to return "ndarray[tuple[Any, ...], dtype[Any]]"  [no-any-return]
src/spatial_refits.py:73: error: Argument 1 to "load_config" has incompatible type "str"; expected "Path"  [arg-type]
src/residual_checks.py:28: error: Missing type arguments for generic type "dict"  [type-arg]
src/lookalikes_run.py:18: error: Missing type arguments for generic type "dict"  [type-arg]
src/step9.py:41: error: Missing type arguments for generic type "dict"  [type-arg]
src/step9.py:51: error: Missing type arguments for generic type "dict"  [type-arg]
src/step9.py:73: error: Missing type arguments for generic type "dict"  [type-arg]
src/predict_ml_posthoc.py:43: error: Missing type arguments for generic type "dict"  [type-arg]
src/predict_ml_posthoc.py:57: error: Missing type arguments for generic type "tuple"  [type-arg]
src/predict_ml_posthoc.py:57: error: Missing type arguments for generic type "dict"  [type-arg]
src/mde.py:53: error: Missing type arguments for generic type "dict"  [type-arg]
src/part4_final.py:41: error: Returning Any from function declared to return "ndarray[tuple[Any, ...], dtype[Any]]"  [no-any-return]
src/part4_bakeoff.py:46: error: Returning Any from function declared to return "ndarray[tuple[Any, ...], dtype[Any]]"  [no-any-return]
src/part4_bakeoff.py:77: error: Argument 2 to "winner" has incompatible type "dict[str, float]"; expected "dict[str, bool]"  [arg-type]
src/part4_outputs.py:33: error: Missing type arguments for generic type "dict"  [type-arg]
src/seed_check.py:42: error: Missing type arguments for generic type "tuple"  [type-arg]
src/seed_check.py:54: error: Missing type arguments for generic type "dict"  [type-arg]
src/gmm_full_check.py:46: error: Missing type arguments for generic type "dict"  [type-arg]
src/part4_robust.py:34: error: Too many arguments for "dev_frame"  [call-arg]
src/part4_robust.py:34: error: Argument 2 to "dev_frame" has incompatible type "*list[str]"; expected "list[str]"  [arg-type]
src/part4_robust.py:34: note: "list" is invariant -- see https://mypy.readthedocs.io/en/stable/common_issues.html#variance
src/part4_robust.py:34: note: Consider using "Sequence" instead, which is covariant
src/part4_robust.py:34: error: Argument 2 to "dev_frame" has incompatible type "*list[str]"; expected "bool"  [arg-type]
src/part4_robust.py:94: error: Too many arguments for "dev_frame"  [call-arg]
src/part4_robust.py:94: error: Argument 2 to "dev_frame" has incompatible type "*list[str]"; expected "list[str]"  [arg-type]
src/part4_robust.py:94: note: "list" is invariant -- see https://mypy.readthedocs.io/en/stable/common_issues.html#variance
src/part4_robust.py:94: note: Consider using "Sequence" instead, which is covariant
src/part4_robust.py:94: error: Argument 2 to "dev_frame" has incompatible type "*list[str]"; expected "bool"  [arg-type]
src/part4_robust.py:103: error: Too many arguments for "dev_frame"  [call-arg]
src/part4_robust.py:103: error: Argument 2 to "dev_frame" has incompatible type "*list[str]"; expected "list[str]"  [arg-type]
src/part4_robust.py:103: note: "list" is invariant -- see https://mypy.readthedocs.io/en/stable/common_issues.html#variance
src/part4_robust.py:103: note: Consider using "Sequence" instead, which is covariant
src/part4_robust.py:103: error: Argument 2 to "dev_frame" has incompatible type "*list[str]"; expected "bool"  [arg-type]
src/part4_robust.py:111: error: Too many arguments for "dev_frame"  [call-arg]
src/part4_robust.py:111: error: Argument 2 to "dev_frame" has incompatible type "*list[str]"; expected "list[str]"  [arg-type]
src/part4_robust.py:111: note: "list" is invariant -- see https://mypy.readthedocs.io/en/stable/common_issues.html#variance
src/part4_robust.py:111: note: Consider using "Sequence" instead, which is covariant
src/part4_robust.py:111: error: Argument 2 to "dev_frame" has incompatible type "*list[str]"; expected "bool"  [arg-type]
Found 88 errors in 36 files (checked 48 source files)
```

### tests and coverage

```text
Name                         Stmts   Miss Branch BrPart  Cover   Missing
------------------------------------------------------------------------
src/compare.py                  77     31      6      1    61%   27-39, 80-97, 101
src/dagchecks.py                80      1     12      1    98%   110
src/dataset.py                  46      2      8      2    93%   53, 74
src/emigrant_tables.py          52      1     14      1    97%   82
src/gap_map.py                  55      1     10      1    97%   80
src/geo2018.py                 105      1     16      1    98%   142
src/gmm_full_check.py           61      1      8      1    97%   87
src/household_assets.py         53      1      6      1    97%   92
src/household_types_run.py      79      1     10      1    98%   112
src/knn_graph.py                32      1      6      1    95%   45
src/lookalikes_run.py           88      1      8      1    98%   127
src/mde.py                      49      1      6      1    96%   75
src/part2.py                    83     13     14      1    86%   109-120, 124
src/part4_bakeoff.py            72      1     16      1    98%   95
src/part4_locked.py             40      1      4      1    95%   61
src/part4_outputs.py            68      1     12      1    98%   98
src/part4_robust.py             84      1     28      1    98%   121
src/person_years.py             57      1      6      1    97%   104
src/predict_ml_posthoc.py       77      3     14      2    95%   84-85, 102
src/rebuild.py                  44      1      2      1    96%   108
src/remittances.py              67      1      8      1    97%   102
src/residual_checks.py          55      1      6      1    97%   80
src/seed_check.py               84      3     14      2    95%   87-88, 113
src/spatial.py                  60     18      6      1    71%   63-80, 84
src/spatial_refits.py           60      1     18      1    97%   83
src/spatial_stability.py        66      1     18      1    98%   95
src/step9.py                    78     19     10      2    76%   92-110, 114
src/summaries.py                35      1      8      1    95%   50
src/suppress.py                 76      1     26      1    98%   104
src/target2018.py               58      1      6      1    97%   114
src/types_muni.py               67      1      8      1    97%   90
src/validate_contracts.py       49      1     14      1    97%   73
------------------------------------------------------------------------
TOTAL                         2688    114    460     36    95%

16 files skipped due to complete coverage.
Required test coverage of 85% reached. Total coverage: 95.24%
436 passed, 22 warnings in 368.35s (0:06:08)
```

### bandit

```text
>> Issue: [B608:hardcoded_sql_expressions] Possible SQL injection vector through string-based query construction.
   Severity: Medium   Confidence: Medium
   CWE: CWE-89 (https://cwe.mitre.org/data/definitions/89.html)
   More Info: https://bandit.readthedocs.io/en/1.9.4/plugins/b608_hardcoded_sql_expressions.html
   Location: src/rebuild.py:81:20
80	    """Household counts by every COLUMNS key: version '2008' (rebuilt) and '2018' (members as recorded, no rebuild)."""
81	    con.execute(f"""CREATE OR REPLACE TABLE now AS SELECT {KEY}, count(*) size, count(*) FILTER (WHERE age < 10) kids,
82	        count(*) FILTER (WHERE age >= 60) old FROM p GROUP BY ALL""")
83	    keys = "muni_2002, dep, area, ident, size_b, kids_b, old_b, school, any08, upper, unlisted"

--------------------------------------------------
>> Issue: [B608:hardcoded_sql_expressions] Possible SQL injection vector through string-based query construction.
   Severity: Medium   Confidence: Low
   CWE: CWE-89 (https://cwe.mitre.org/data/definitions/89.html)
   More Info: https://bandit.readthedocs.io/en/1.9.4/plugins/b608_hardcoded_sql_expressions.html
   Location: src/rebuild.py:84:12
83	    keys = "muni_2002, dep, area, ident, size_b, kids_b, old_b, school, any08, upper, unlisted"
84	    q = f"""SELECT '{{v}}' version, {keys}, count(*) hogares FROM (SELECT ht.*, {BANDS} FROM ht
85	        LEFT JOIN (SELECT {KEY}, size, kids, old FROM {{src}}) s USING (mun, viv, hog)) GROUP BY ALL"""
86	    old = q.replace("{v}", "2008").replace("{src}", f"hy WHERE t = {FIRST}")

--------------------------------------------------

Code scanned:
	Total lines of code: 3325
	Total lines skipped (#nosec): 0
	Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 0

Run metrics:
	Total issues (by severity):
		Undefined: 0
		Low: 2
		Medium: 10
		High: 0
	Total issues (by confidence):
		Undefined: 0
		Low: 1
		Medium: 9
		High: 2
Files skipped (0):
```

### pip-audit

```text
No known vulnerabilities found
```

### complexity

```text
src/part4_robust.py
    F 72:0 main - C (13)
src/spatial_stability.py
    F 38:0 stability - C (11)
src/suppress.py
    F 44:0 feasible_ranges - C (11)
src/part2.py
    F 59:0 model_specs - C (11)
```

### maintainability

```text
src/types_muni.py - A (40.63)
src/lookalikes.py - A (55.77)
src/part4_robust.py - A (51.28)
src/spatial_stability.py - A (36.18)
src/rlog.py - A (60.29)
src/part4_outputs.py - A (54.71)
src/part4_tables.py - A (64.22)
src/part4_folds.py - A (66.32)
src/part4_ml.py - A (73.47)
src/part4_bakeoff.py - A (52.27)
src/target2018.py - A (41.14)
src/predict_ml.py - A (37.20)
src/spatial_refits.py - A (40.44)
src/__init__.py - A (100.00)
src/seed_check.py - A (36.75)
src/part4_final.py - A (54.26)
src/predict_ml_posthoc.py - A (36.08)
src/gap_map.py - A (41.01)
src/spatial.py - A (39.69)
src/geo2018.py - A (31.00)
src/part4_score.py - A (58.80)
src/predict_base.py - A (46.57)
src/suppress.py - A (34.26)
src/dataset.py - A (47.96)
src/emigrant_tables.py - A (61.42)
src/predict_glmm.py - A (60.62)
src/remittances.py - A (36.99)
src/household_assets.py - A (61.05)
src/household_types_run.py - A (35.96)
src/part4_data.py - A (81.55)
src/lookalikes_run.py - A (49.75)
src/household_types.py - A (50.81)
src/validate_contracts.py - A (63.28)
src/summaries.py - A (48.06)
src/compare.py - A (43.04)
src/part2.py - A (33.26)
src/rebuild.py - A (48.08)
src/part4_locked.py - A (67.24)
src/person_years.py - A (63.28)
src/gmm_types.py - A (47.84)
```

### md fences

```text
PASS  0 problem(s) in 111 file(s)
```

### repo hazards

```text
PASS  0 hazard(s)
```

### sql hazards

```text
PASS  0 hazard(s) in 48 file(s)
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
