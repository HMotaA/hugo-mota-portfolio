# BUILD-LOG: the Full-scope plan (HANDOFF v2, Portafolio-Ideas branch `plans/guatemala-full`)

One entry per task: what was done, the commit, the checks and any failure with its root cause and prevention rule.
The plan files themselves (PLAN, BUILD-ORDER, EVALS, SITE) arrive with T-000 (M0); Hugo asked on 15 Dec 2026 to start
with P3 at the gap map and do M0 after P3.

## Start check (HANDOFF §0), 2026-12-15

| Item | Result |
|---|---|
| 1. One session at a time | No coder run (`opencode run` absent; only the `opencode serve` service, up since 14 Dec). Tree clean. The Consultant portfolio session may share the loaded Qwen for a rubric calibration (Hugo, 15 Dec): the model is shared, not waited for |
| 2. Study branch | `feat/guatemala-emigration` at `38e5b71`, equal to `origin`; 80 commits past `884ef51`. Done tasks marked below |
| 3. Part 3 | Steps 3.2–3.6 have results (below). P3 starts at plan step 10, the gap map (T-P307) |
| 4. Studio | `../../../studio` on `main` (4c2448c, PRs #12–#14 merged); `skills/ds-audit/scripts/interval_check.py` present |
| 5. Skills linked | All 13 present after linking `goldfish-review` (the only missing link), with the loop of studio `skills/README.md` |
| 6. Gate baseline (T-001) | `gate.sh`: all 14 gates passed, stamped `38e5b71`; pytest 289 tests in 332 s |

## Tasks already done on `feat/guatemala-emigration` (checked against their acceptance lines)

| Task | Done by | Acceptance check |
|---|---|---|
| T-001 | this check | 14 of 14 gates pass |
| T-P301 (step 3.2, 2018 audit) | B-021, B-022; `reports/data_quality_part4.json`, `tests/test_data_contract_2018.py` | Counts and aggregates only. **F1 outside figure still a flag** on both cards (`docs/ds-audit-part3-households.md`, `docs/ds-audit-part4.md`): no outside figure found |
| T-P302 (step 3.3, rebuild) | `src/rebuild.py`, `src/person_years.py` | Done for Parts 3 and 4 |
| T-P303 (household-types rule) | B-023 commit `b68d92d` (rule before fit) | Rule committed before the fit |
| T-P304 (step 3.4, LCA) | B-023, B-024; `src/lca.py`, `src/household_types*.py` | Card rows filled (`docs/ds-audit-part3-households.md`) |
| T-P305 (step 3.5, cross-tabs) | B-025 `src/emigrant_tables.py` | Cross-tabs done with their own suppression. **Open:** the municipal remittance-receiving share from `PCH15` (site chapter 7); `PCH15` is used so far only per household type (D-32, B-042) |
| T-P306 (step 3.6, look-alikes) | B-026, B-027 | Done |
| T-P309, Part 3 half | `docs/results-part3-households.md`, `docs/ds-audit-part3-households.md` | `claim_check` and `interval_check` pass in `.gates` |
| M7 build tasks (Part 4) | B-028 to B-047, `docs/ds-audit-part4.md` | Done; M7 keeps only what feeds the site and cards |

**Still open in P3:** T-P307 gap map; T-P305a `src/suppress.py` (suppression exists in three modules, `emigrant_tables`,
`lookalikes` and `part4_tables`, but not as one module checked across every published table); the remittance share
(T-P305); T-P308 spatial stability refits and the full-covariance check; T-P309 gap-map section and card; T-P310 PR.

## P3

### T-P307: gap map (B-048)

- **Rule first:** `docs/rule-gap-map.md`, committed (73354c1) before `reports/gap_map.csv` existed; pushed with the result, because a gate run on a commit whose tests have no code yet cannot pass. It reuses model
  (c)'s committed out-of-sample predictions (no new fit) and fixes the flag, the 90% level and a 95% sensitivity.
- **Sizing for T-P308 (measured, not guessed):** one spatial sensitivity fit (`src/spatial.R sens`, 266 municipalities,
  Delaunay graph) took 135 s and 1.5 GB on one thread.
- **Result:** B-048 accepted on the first attempt (see `briefs/LOG.md`). 33 of 331 flagged at 90% (15 more, 18 less),
  24 at 95%; recomputed in R by a second path (same counts; gaps equal to 1e-14). Section in
  `docs/results-part3-municipios.md`; `interval_check` reads its 4 gap intervals (a planted wrong digit fails).
- **Caught on the way:** `interval_check` did not see intervals written "−5.55 points (−19.92 to −1.28)" or wrapped
  across a line: they were silently skipped, and the check still passed on the other 4. Rewritten as
  "−5.55 (−19.92 to −1.28) points" on one line, now read. Proposed lesson for the retrospective: interval_check could
  count numbers followed by a bracketed pair it did not read.
