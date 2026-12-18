# Rule: the reading desk and its explanations (Guatemala emigration, M3 T-301)

This rule was committed before results. Every field below is required; amendments go at the end, never in this text.
Paths in this file are from the project folder unless they start with `projects/`. It follows EVALS section 3 and
`config/router.yaml`, and reuses M1's column sets, readings and scorer (`docs/prereg-extraction.md`, rule commit
6e399ed, with its Amendments 1 to 4).

**What changed from the plan, before any M3 result, and why.** Two committed facts leave the desk with nothing to
route:
- The M2 network missed its R1 bar (`docs/results-reader.md`, rule commit 68cabbb), and that rule says R1 decides
  "whether the network reads at all" in M3. So the desk has no network and no confidence threshold; the grid in
  `config/router.yaml` is not used.
- Under M1's Amendment 4, a reader whose decoy gate failed in a set has no counting readings there. Vision OCR failed
  the gate in both column sets (`results/extraction/run_result.json`: 155 of 194 and 153 of 181 decoys right), so its
  readings there are no readings.

The only counting readers are Qwen and Claude. A cell's value needs two agreeing readings, so Claude must read every
cell, and the desk is M1's vote with its column check by construction. The planned test of a saving or of more
columns is therefore not testable, and it is dropped, not run. A new acceptance design (for example Qwen with the
column sum, or a new rule for the network) would change EVALS section 3's acceptance rule and is left to Hugo
(`docs/plans/BUILD-LOG.md`, M3). What stays: the router as a replay engine, checked against M1 (D2), and the
explanations of disagreements for the site (D3).

**Plan:** projects/guatemala-emigration/docs/plans/EVALS.md section 3, with `config/router.yaml` and
`docs/plans/BUILD-ORDER.md` M3 (T-301 to T-306).

**Data:** M1's column sets `data/eval/columns_test.jsonl` (120 columns, 1,941 cells) and
`data/eval/columns_validation.jsonl` (120 columns). Readings are replayed from files already recorded, never made
again: M1's Vision OCR, Qwen and Claude readings as counted under its Amendment 4 (`scripts/m1_score.counting_reads`;
a masked reading is no reading). The printed column totals (`printed_check`) are the only check the router uses. The
published values in `data/cells/index.jsonl` are read only by the scorer, never by the router or the explainer.

**Hypotheses:**
- D2 (correctness check, exact): on both column sets, the router's accepted columns and accepted values are
  identical to those of M1's vote with its column check (76 of 120 test columns). Any difference is a bug.
- D3 (one-sided, point bars, EVALS section 3): of the sampled explanations, at least 80% name a cause the blind judge
  agrees is visible, or say "unclear" where the judge also finds none; and 0 state a number that is not one of the
  readers' answers for that cell.

**Candidates:**
- The router (T-302): readers in the order Vision OCR, Qwen, Claude (`config/router.yaml` order without the
  network); each reader reads only the cells of a column with no agreed value yet. Baseline: M1's vote with its
  column check.
- The explainer (T-303): `qwen/qwen4-35b-a3b` with vision, prompt `config/desk_explain_prompt.txt`, given one crop
  and the readers' answers; one call per disagreement, run under `recorded-ai-run`.

**Scorecard:**
- The router, per column: for each reader in order, the reader reads the cells with no agreed value; a cell's agreed
  value is a value given by two or more of the readings made so far. When every cell has an agreed value, the column
  is accepted if exactly one combination of agreed values sums to the printed total (`scan-to-verified-table`
  section 3.2, exact search), and is doubtful otherwise. After the last reader, a column with a cell still lacking
  an agreed value is doubtful.
- Identity (decides D2): the set of accepted columns and every accepted value, compared with M1's, on each set.
- Reported, not tested: accepted columns and cells by set and by the step that accepted them; cells of accepted
  columns whose value differs from the published value, by step; cells each reader read; cost per 1,000 cells from
  M1's recorded rates (Vision OCR 4.4 s, Qwen 1,483.4 s, Claude 81.9 session minutes).
- The readers' answers of a cell are its counting readings from the readers the router sent it to. A disagreement is
  a column-set cell whose readers' answers hold two or more different parsable values.
- The explainer's prompt is `config/desk_explain_prompt.txt` with `{readings}` filled by the cell's parsable
  readers' answers, in the order Vision OCR, Qwen, Claude, joined by ", ". Its answer must be JSON with exactly
  `cause` (one of `config/router.yaml` explainer causes) and `note` (one sentence). An answer that fails this schema
  counts as cause "unclear" with an empty note, and is counted. Records in `data/eval/desk/explanations.jsonl`:
  `{"rule_commit", "cell_id", "answer"}`, where `answer` is the parsed JSON, or the raw text when it does not parse.
- Explanations (decide D3): `N` = 50 disagreements drawn with seed 20261215 from the sorted list, or all of them when
  there are fewer than 50 (the bars then read on that number). The blind judge follows `docs/prompts/desk-judge.md`
  in two passes: in pass A a fresh Claude Opus subagent writes its own cause for every drawn cell from the crop only,
  into `data/eval/judge/blind_causes.jsonl`, which is committed and pushed before pass B; in pass B it sees the
  explainer's cause and note and marks agree or not, into `data/eval/judge/explanations.jsonl`. The scorer checks
  that pass A was committed before pass B and that pass B repeats pass A's causes. Reported descriptively beside D3:
  the share of drawn cells where the judge's blind cause equals the explainer's cause. An invented value is a number in the note (digits, with optional
  thousands commas) that is not one of the cell's readers' answers; the scorer counts them, not the judge.

**Selection steps:**
1. Phase 1: one run of the router on both sets. D2 is read on this run, together with the reported figures, which
   are written to `results/desk/run_result.json` with D3 "pending", beside the list of disagreements. These files are
   committed and pushed before the explainer runs.
2. The explainer runs once over every disagreement, under `recorded-ai-run` with its run record
   `runs/desk-explain/run.json` (attempts and retries disclosed); its records are committed and pushed.
3. The blind judge runs once on the drawn cells: pass A committed and pushed, then pass B committed.
4. Phase 2: the analysis script runs again only to add D3. It refuses to write unless the phase-1 result is committed
   and unchanged, its D3 is still "pending", no phase-1 figure would change, the explainer's records and both judge
   files are committed and unchanged with exactly one commit each, the explainer's commit is before pass A's and pass
   A's before pass B's, pass A's commit is on the remote, and pass A records the hash of exactly the drawn cells'
   input list and of the judge protocol.
5. Phase 2's outputs are committed and pushed at once; that commit ends M3's scoring.
6. No setting is chosen from any result, and nothing is rerun after a result is seen.

**Pass thresholds:** D2: 0 differences on either set. D3: agreement at least 0.80 of the drawn cells and 0 invented
values.

```yaml
# bars: config/router.yaml explainer.bars
{agree_min: 0.80, invented_values_max: 0}
```

**Levels:** D2 is an exact identity with no sampling error. D3 uses point bars, read with their Wilson 95% interval
shown. No family-wise correction: D2 decides whether the router is right and D3 whether the site shows explanations;
each is reported whatever the other says.

**Sample size:** 50 explanations, as EVALS section 3 sets; at an observed 0.80 the Wilson lower bound is about 0.67,
so D3 is a point bar, read with its interval shown.

**Smallest effect:** D2 has no tolerance; D3's smallest effect is its bar (0.80 agreement, 0 invented values).

**Stopping rule:** one router run (phase 1), one explainer run over all disagreements, one blind judge run, and one
scoring run for D3 (phase 2); no rerun after any result is seen.

**Exclusions:** fixed before any run: cells with no crop (none in the column sets); readings that do not parse, and
missing or masked readings, count as no reading; the 4 truth corrections M1 left for Hugo are not applied (the
published values stand).

**Analysis script:** projects/guatemala-emigration/scripts/m3_score.py (committed with this rule and dry-run on
placeholder readings in `tests/test_m3_score.py`); the router is `src/desk_router.py` (T-302, local coder) and the
explainer `src/desk_explain.py` (T-303, local coder).

**Results:**
- docs/results-desk.md: confirmatory
- results/desk/run_result.json: confirmatory
- reports/desk/columns.csv: confirmatory
- reports/desk/explanations.csv: confirmatory
- data/eval/desk/disagreements.jsonl: descriptive
- data/eval/desk/explanations.jsonl: descriptive
- data/eval/judge/blind_causes.jsonl: descriptive
- data/eval/judge/explanations.jsonl: descriptive

Every file above cites the rule commit: the results doc in its text, JSON and CSV files in a `rule_commit` field or
column, and each JSON-lines record in a `rule_commit` field.

**Not governed:** none listed. `reports/`, `results/` and `data/eval/` are shared with earlier parts, whose files are
governed by the rules their results docs cite; this rule governs only the files listed above.

**Locked data:** none. The column sets' labels were read in M1 to score other readers; the router and the explainer
never read labels (`tests/test_desk_router.py` checks the router takes none).

**Success:** D2 passes: "the router replays M1's vote exactly". D3 passes: "N of the drawn explanations named a cause
the blind judge could see, with none inventing a value", and the site shows explanations.

**Failure:** a D2 miss stops M3 until the router is fixed through a fix brief, and the miss and the fix are logged; a
D3 miss means the site shows readings without explanations (EVALS section 3), reported with its numbers.

**Dropped or kept from EVALS section 3 and BUILD-ORDER M3, with the reason:**
- Threshold grid and its choice on validation (T-305): dropped, no network.
- Coverage at each escalation step, error, seconds and Claude minutes per 1,000 cells: kept as reported figures.
- Replays for 2 pages (T-305): kept as site data, governed by M8's schemas, not by this rule.
- The desk on the 8 open columns (T-306): dropped; with the same two counting readers it can close nothing M1 left
  open.

**Definitions:** SHA-256 values are of the files' bytes as committed: `config/desk_explain_prompt.txt`
694b6141cc9a9718b4a7536376a22b35f9d8085349558e240e01afdd58d9444f; `docs/prompts/desk-judge.md`
634dabd041058781cf1e822ef2105af035a1ef324a7d91623b2447b7035a9fcd. Pages are 1-based PDF page numbers. A column's key
is `cuadro|departamento|variable` from the column-set file.

## Amendment 1 — 2026-12-18, during the run

**What happened.** The explainer's first run (selection step 2) returned an empty answer for all 4 disagreements:
each call used its full 300-token cap (300 tokens out, finish at the cap) on the model's hidden reasoning before
writing any answer. The 300 was copied from M1's reader runner without measuring this prompt. Measured afterwards on
10 crops outside both column sets (drawn with seed 20261218 from the s44 crops of `data/eval/read_list.jsonl`, with a
placeholder pair of readings and a 6,000-token cap), the replies took 1,063 to 4,163 tokens (median 2,363), all
ending normally with a schema-valid answer. The first run's records are kept in `runs/desk-explain/attempt1/`.
**Change.** The explainer's `max_tokens` becomes 10,000 (about 2.4 times the longest measured reply), set in
`src/desk_explain.py` through a fix brief. Everything else stays: prompt, model, temperature 0, seed 1, the 4
disagreements and their order. The explainer runs once more over all 4, and that second run is the one scored; its
run record says attempt 2.
**Disclosed.** No D3 outcome was seen: the blind judge had not run, and the empty answers say nothing about causes.
The new cap is set from replies on cells outside the rule's data, not from the disagreements, so it is not fitted to
any result.

## Amendment 2 — 2026-12-18, during the run

**What happened.** The first phase-2 run of `scripts/m3_score.py`, after judge pass B was committed, stopped with an
error before writing anything: it read the phase-1 result with `git show HEAD:results/desk/run_result.json`, a path
git reads from the repository's top, while the project sits two folders below it. The scorer's git test used a
scratch repository whose top was the project folder, so it could not see this.
**Change.** The scorer reads committed files with `git show HEAD:./` followed by the file path (relative to the project folder), through a
new helper `committed_text`, with a test whose scratch repository has the project two levels down. A planted return to
the old form fails that test. Nothing else in the scorer, the bars or the data changes; phase 2 runs once after this
amendment is committed.
**Disclosed.** Pass A and pass B outputs had been committed and read by the orchestrator (4 of 4 marked agree, all
four explanations schema-valid as written in `data/eval/desk/explanations.jsonl`) before this change. The change is a
path fix that cannot alter any score: the error happened before any D3 number was computed.

## Amendment 3 — 2026-12-18, after results

**What happened.** The cold audit of the results doc found that Amendment 1's disclosure was incomplete. The Scorecard
says an answer that fails the schema counts as cause "unclear" with an empty note, and the Stopping rule allows one
explainer run. Under the rule as first written, attempt 1 was a valid run whose 4 empty answers score as 4 "unclear".
Blind judge pass A, committed later, named a visible cause (not "unclear") on all 4 cells, so by the agreement rule
("agree" when the cause is visible, or when both say unclear) attempt 1 scores 0 of 4: a D3 miss.
**Change.** No rule changes. The results doc reports both readings side by side: D3 under the rule as first written
(attempt 1: 0 of 4, miss) and under Amendment 1 (attempt 2: 4 of 4, pass on the bars), and leaves to Hugo which one
the site uses. Amendment 1 stands as written; this amendment corrects only its "Disclosed" line, which should have
said that attempt 1 was scoreable and would probably have missed.
**Disclosed.** Written after the D3 results and after the cold audit. When Amendment 1 was made, the explainer's empty
answers had been seen, pass A had not run, and the schema clause was overlooked: the author read the empty answers as
a broken run, not as a result. A rerun chosen while a miss was foreseeable is the kind of change pre-registration
guards against, so neither reading is hidden.
**Re-scored.** All candidates re-scored: both explainer attempts (the only candidate, run twice), against the same pass-A causes: attempt 1, 0 of 4 agree (all "unclear"
against 4 visible causes); attempt 2, 4 of 4 agree (pass B). Both are in `docs/results-desk.md`.
