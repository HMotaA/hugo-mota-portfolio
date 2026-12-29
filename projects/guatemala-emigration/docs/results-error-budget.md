# Results: the error budget of the 2002 report (M4)

Rule: `docs/prereg-error-budget.md`, committed and pushed before any draw (rule commit 5d6375d, content SHA-256
af3bb18211c713245a76c67359bf5b0bd41a6837c5eb8d8e5a5cec28ef846044), no amendments. Draws by `src/budget_draws.py`
(B-067), refits by `src/budget_run.py` (B-068), scored by `scripts/m4_score.py`. Run on 2026-12-19 (UTC).
Confirmatory results: `reports/budget/claims.csv` and `results/budget/run_result.json`. Descriptive: the draw-0
refit in `reports/budget/refits/0/`.

## Verdict

**Pass: every claim held in 200 of 200 draws, and no draw changed a model input.** That is the outcome the rule
expected before any draw, and the reason is structural, not a sign of robustness to every kind of error: each column
of the report must still meet its printed department total, so only misreads that cancel inside one column can be
drawn, and none of the 28 columns where readers recorded such a combination is a column any model reads.

| Check | Rule | Result |
|---|---|---|
| B1, every column meets its printed total in every draw | 0 columns off | **pass**: 0 columns off in 200 draws |
| B0, draws that move a filled cell (expected 39.1 under the weights) | 22 to 58 of 200 draws move a filled cell (99.9% binomial range) | **pass**: 40 of 200 |
| Columns kept at their published values after 1,000 tries | reported | 0 in every draw |
| Rebuild with the same seed | equal manifests | **pass**: the two manifests are byte-identical |
| Draw 0 refit reproduces the published results | equal to 6 decimals | **pass** (`check_refit0`) |
| Draws that change a model input (refitted) | reported | 0 of 200 |

## The claims

| Claim | Held in | Published estimate (2.5% to 97.5% over the 200 draws) | Downgraded |
|---|---|---|---|
| Part 2, distance to the Mexican border (negative) | 200 of 200 | −0.517306 (−0.517306 to −0.517306) | no |
| Part 2, urban share (negative) | 200 of 200 | −0.292876 (−0.292876 to −0.292876) | no |
| Part 2, earlier emigration 1992–2002 (positive) | 200 of 200 | +0.716737 (+0.716737 to +0.716737) | no |
| Part 2, education (positive) | 200 of 200 | +0.226094 (+0.226094 to +0.226094) | no |
| Part 1, no model beats baseline (b): best gain, model (e) linear | 200 of 200 | 0.315554 (0.315554 to 0.315554) | n/a |

The ranges have zero width because no draw changed an input, so every draw is scored on the published fit.

The line each finding now carries (in `docs/results-part2.md` and `docs/results-prediction.md`): "Reading error: 0
of 200 draws changed a model input, and the claim held in 200 of 200. Not covered: table 16, the department totals,
single misreads (the column totals rule them out) and readings not on record."

## What this budget does not cover

- **Table 16**, the 1992–2002 department rate, is the only input of baseline (b) and of the "earlier emigration"
  claim, and it was itself read from the scan (Zacapa's "23" was 2.3, `data/ine2002/README.md`). It is not a cell of
  the index and is not drawn.
- **The printed department totals** that pin every column are readings from the same report.
- **Single misreads.** A column must meet its printed total exactly, so one misread alone can never be drawn. This
  matters for the model inputs: 82 cells in 50 model-input columns (63 cells in development departments) have a
  recorded alternative, and each is ruled out only because it would break its column's printed total, that is, only
  by trusting the printed totals.
- **Readings not in the three record sets the rule names** (`docs/prereg-error-budget.md`, Data): the left-out
  doubtful-cell rounds, the tilt-pass Vision reads, the manual reads, the readings on record for the empty cells and
  the first extraction's page-reader variants (not on record), and any misread no reader wrote down,
  including several in one column that cancel. The rule's cold review added the left-out sets and found 38 movable
  columns, still none a model input. M1's compensating-error check (`docs/results-extraction.md` section 3) is the
  estimate of the unrecorded risk.

So the result says: of the alternatives on record, only those that keep every column at its printed total can be
drawn, and none of those touches a model input. It does not say the scan has no undetected error, and it trusts the
printed totals.

## Fit warnings in the draw-0 refit

The draw-0 refit kept every fitter's stderr (`reports/budget/refits/r_stderr.log`, 219 R calls;
`reports/budget/refits/python_stderr.log`), and `fit_warnings.py` checks both against
`reports/budget/disclosed_warnings.json` in the gates. Each warning and its reason:

- **New, R "NaNs produced":** 4 of Part 2's 200 department-subset refits (subsets 23, 191, 193 and 197, counted from 0) log NaNs in mgcv's deviance residuals; refitted one per process, every estimate, standard error and variance term of all 200 fits is finite, and draw 0 reproduces the published sign-agreement shares to 6 decimals.
  Evidence: `reports/budget/subset_check.json`, written by `scripts/m4_subset_check.py` (one row per subset, its
  departments left out, its warning flag and its finiteness). The draw-0 log alone cannot name the subsets, because
  Part 2 runs them on 8 threads. These are the published fits, so the published Part 2 run would have logged this
  too, but its stderr was not kept; the 2026-12-09 audit had rerun only 20 of the 200 subset refits with stderr
  kept and found no warning. Disclosed also in `docs/results-part2.md` and on the old card's C1 row. The same
  warning appeared in Part 4's refits and is disclosed there.
- Model (e), the Gaussian process, put some input length scales at their 1,000 upper bound: its automatic input weighting switched those inputs off, as already disclosed in docs/results-prediction.md.
- Model (e) put one input length scale at its 0.01 lower bound in one fit: a very short scale on a department-level input acts as a group label, as already disclosed in docs/results-prediction.md.
- Model (e) put its noise level at the 1e-6 lower bound: near-interpolation, which makes its intervals too narrow, as already disclosed in docs/results-prediction.md.

## Reproduce

```bash
.venv/bin/python scripts/m4_inventory.py
.venv/bin/python -m src.budget_draws data/cells/index.jsonl data/budget/candidates.jsonl data/ine2002 data/budget/draws
.venv/bin/python -m src.budget_run 5d6375d data/budget/draws reports/budget/refits
.venv/bin/python scripts/m4_score.py 5d6375d
```

The draws and candidates are written under `data/budget/` (not in git); the refits take about 26 minutes on the
Mac Studio, almost all of it the draw-0 refit.

## Correction to the published values (2026-12-25, after results)

Fifteen cells were wrong in the published data (`docs/data-decisions.md` D-41). They are the kind this budget describes:
misreads that cancel inside one column. The columns' sums could not show them; the rows' sums did. None is a model input,
so the verdict and the claims stand. The draws keep the values they were made from; rebuilding them today would give
different files.

**Six more (2026-12-26, D-44),** in two columns of C2 that no row sum covers. None is a model input, so the verdict and the claims
stand here too.
