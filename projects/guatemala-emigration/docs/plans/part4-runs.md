# Part 4: every run promised, and where its output is (T-703)

Built on 2026-12-19 by grepping `docs/plan-emigration-drivers.md` §6b, `docs/design-part4.md` and
`docs/prereg-part4.md` (and its amendments) for "sensitivity", "bounding", "robust", "extended", "imputation",
"locked", "timing", "hand check" and "check". Each hit is one row. "Done" means the output file exists in this branch.

| Run | Promised in | Output | Status |
|---|---|---|---|
| Timing run, one logistic fit with a municipality random intercept | design-part4 step 4 | CHANGELOG 2026-12-14 (39.4 s; the intercept stays) | done |
| Bake-off: logistic, gradient boosting, MLP ensemble of 5 seeds, 18 held-out departments | plan §6b; prereg §3-4 | `sealed/part4/bakeoff_out/comparacion.csv` (outside git); `docs/results-part4.md` §1 | done |
| Bounding run (a): year 9999 left out (the main run) | plan §3 and §6b; prereg §1 | `reports/probabilidades/` and `reports/probabilidades_prereg/` | done |
| Bounding run (b): year 9999 drawn from the municipality's years, 20 imputations | plan §6b; prereg §5 | `reports/robustez/b_cruce_1.csv` to `b_cruce_8.csv` | done |
| Sensitivity: without households where `PEI2` > `PEI2_E` | design-part4 §2; prereg §5 | `reports/robustez/sensibilidad_cruce_1.csv`, `sensibilidad_cruce_2.csv` | done |
| Extended model with adult schooling | design-part4 §6; prereg §5 | `reports/robustez/extendido_logistica_cruce_1.csv`, `_2.csv`, `_9.csv` | done |
| 200 refits for the intervals | prereg §4 and Amendment 1 | `docs/checks/part4/refit_spread.txt` | done |
| Hand check of three crossing-2 cells | prereg §6 | `docs/checks/part4_hand_check.py`; CHANGELOG 2026-12-14 | done |
| Locked departments, opened once | plan §6b; prereg §5 | `reports/part4_bloqueados/bloqueados.json`, `bloqueados_cruce_1.csv` | done |

**Not promised, and missing:** a run without the emigrants added back to their household's size. Part 3 showed that
its high-emigration household type depended on the add-back (7.2% with it, 3.95% without), and Part 4's size odds
ratio (7.34 for 5-6 members) has the same exposure. `docs/results-part4.md` says size "is reported but not read"
until such a run exists. It is added in M7 as T-710, a descriptive run computed after the results, with its reading
rule written in `docs/rule-part4-addback.md` before the run. **Done (2026-12-19):** `reports/robustez/sin_reagregar_*`;
the size odds ratios reverse without the add-back, so size stays reported but not read.
