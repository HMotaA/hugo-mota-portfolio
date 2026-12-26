# M3 results: the reading desk (router and explanations)

Rule: `docs/prereg-desk.md`, rule commit 35f8a27 (content SHA-256
d3bb08db1fec76c835f849ff254e383bf82ce9e90be7cfb42b383c16c703b485), with Amendment 1 (explainer token cap, during the
run), Amendment 2 (scorer path fix, during the run) and Amendment 3 (after results: the first explainer run scored
under the rule as first written). Phase 1 outputs: commit d192b18; phase 2 outputs: commit c1a83f1. Figures come
from `results/desk/run_result.json`, `reports/desk/columns.csv`, `reports/desk/explanations.csv`,
`reports/desk/intervals.csv` (written by hand from `run_result.json`; the scorer does not write it),
`runs/desk-explain/run.json` (seconds, tokens), `runs/desk-explain/attempt1/run.json` (the first run) and
`results/desk/d3_attempt1.json` (written by `scripts/m3_attempt1.py`, computed after). The `D3` verdict inside
`run_result.json` is the descriptive reading after Amendment 1; the confirmatory D3 verdict (miss) is the one in
`d3_attempt1.json`, and code must read that one. The rule's
content SHA-256 is printed by `rule_check.py docs/prereg-desk.md`.

## Verdicts

- **D2 pass.** The router replays M1's vote exactly on both column sets: 0 columns differ on columns_test (120
  columns, 1,941 cells) and 0 on columns_validation (120 columns, 1,809 cells).
- **D3 miss.** Hugo's decision on 2026-12-18, after results: the reading under the rule as first written is the
  confirmatory result, and the run after Amendment 1 is descriptive.
  - *Rule as first written* (Amendment 3): the explainer's one allowed run returned 4 empty answers, which the
    Scorecard counts as "unclear". The blind judge saw a cause on all 4 cells, so 0 of 4 agree (0% (95% CI 0% to
    49%), Wilson): a miss.
  - *After Amendment 1* (token cap raised, run once more): 4 of 4 drawn explanations named a cause the judge
    could see in its second pass, which was not blind (100% (95% CI 51% to 100%),
    Wilson, against the 80% bar), and 0 invented a value (bar: 0). The blind first pass had named the same cause on 3 of 4.
  - The rerun was chosen after the empty answers were seen and while a miss was foreseeable (Amendment 3), so the
    second reading is not a clean pre-registered pass. With 4 cells and one cause for all of them, neither reading
    shows how well the explainer tells causes apart.
  - The rule's Success line ends "and the site shows explanations"; its Failure line says the site shows readings
    without explanations. D3 is a miss, so the site shows no explanations. It shows each reader's error rate, not
    single readings (checked 2026-12-25).

## What the desk is, after M1 and M2

The desk was meant to read each cell with the cheapest reader first and pass doubtful cells up the chain. Two earlier
results changed what it can be (the rule's "What changed from the plan"):
- The network did not reach its error bar in M2 (R1 miss), so it is not a reader here.
- Vision OCR failed its decoy gate in both column sets in M1 (Amendment 4), so its readings do not count there.

With those two out, the desk is M1's vote by construction, and D2 checks that the code really does that. The design
question this leaves for Hugo (keep M3 as is, Qwen alone with the column sum, or a new rule for the network as a
voter) is in `docs/plans/BUILD-LOG.md`, with option 1 recommended.

## Router figures (reported, no bar)

| Set | Columns accepted | Cells accepted | Accepted cells wrong | Step that accepted |
|---|---|---|---|---|
| columns_test | 76 of 120 | 1,139 of 1,941 | 2 | all at the Claude step |
| columns_validation | 80 of 120 | 1,142 of 1,809 | 0 | all at the Claude step |

Every column needed the Claude step, because with Vision masked a column has at most one counting reading (Qwen's)
before Claude reads it, and acceptance needs two agreeing readings. So every cell was sent to all three readers, and the
cost per 1,000 cells equals M1's: 1,487.8 machine seconds and 81.9 Claude session minutes.

Acceptance was uneven: no column of the department of Guatemala was accepted on either set (0 of 4 and 0 of 5;
computed after). The published value of 202 of the 2,281 accepted cells came partly from a Qwen reading, so the count
of wrong cells is not fully independent of the desk (computed after).

## Explanations (D3)

The router found 4 cells where readers gave different parsable answers; the rule draws 50 or all if fewer, so all 4
were explained.

| Cell | Readers (Qwen, Claude) | Explainer cause | Blind judge cause (pass A) | Agree (pass B) |
|---|---|---|---|---|
| A11, Quiché, row 1 | 7, 9 | faint_ink | broken_stroke | yes |
| A4, Sololá, row 10 | 1, 7 | faint_ink | faint_ink | yes |
| A8, Quiché, row 11 | 7, 9 | faint_ink | faint_ink | yes |
| C2, Chimaltenango, row 14 | 1, 7 | faint_ink | faint_ink | yes |

Descriptive, no bar: the explainer and the blind judge named the same cause on 3 of 4 cells. On A11 the judge named
a broken stroke and, in pass B, marked the explainer's faint ink as also visible. The explainer named faint_ink for
all 4 cells; an explainer that always answered faint_ink would have scored the same here. Pass B (a second
subagent) saw pass A's cause beside the explainer's; its agree on A11, where the two causes differ, may be anchored
on the explainer's answer. With that one mark as no, agreement would be 3 of 4 (75%), under the 80% bar (computed after).
No person checked the judge's causes, so the judge's agreement with people is not known.

## How it ran

- **Router:** `src/desk_router.py`, brief B-064, written by the local Qwen, byte-identical to the hidden reference.
  A property test on 3,000 random columns checks it against M1's vote.
- **Explainer:** `src/desk_explain.py` (briefs B-065 and B-066), Qwen 4 35B-A3B in LM Studio, temperature 0, seed 1,
  run record `runs/desk-explain/run.json`. 4 calls, 63.3 s in all, 519 to 1,303 tokens out. This run used one
  seed and was not repeated, so how much its answers vary is not known. Its warnings and error output were not saved,
  so a warning during the run would not be known.
- **Judge:** two fresh Claude Opus subagents. Pass A saw only the 4 crops and was committed and pushed before pass B.
  Pass B saw each crop with pass A's cause and the explainer's answer. The exact texts given to both passes, and their
  replies, are in `data/eval/judge/prompts_given.md`.

## Limits and disclosures

- **4 explanations.** The rerun met the bar, but 4 cells cannot show a rate. The lower end of the interval (51%) is below
  the bar.
- **Page replays:** the replays for 2 pages that the rule kept as site data have not been built (checked 2026-12-25).
- **Amendment 1:** the first explainer run gave 4 empty answers. That the 300-token cap was spent on hidden reasoning
  is inferred from 300 tokens out and an empty reply on every call; the finish reason was not recorded. It
  is kept in `runs/desk-explain/attempt1/`. The cap became 10,000, set from 10 crops outside the rule's data (replies
  of 1,063 to 4,163 tokens, median 2,363; the measurement was run inline and kept only as these numbers in the
  amendment, not as a file). The run was repeated once. Amendment 1 said no D3 outcome existed; that was incomplete,
  since the rule scores empty answers as "unclear" (see Amendment 3 and the D3 verdict above).
- **Amendment 2:** the first phase-2 run stopped before scoring on a git path error. The fix was committed, with a
  test, before phase 2 ran again. The phase-2 outputs were written at commit 876629f. After they were written (and the
  D3 result seen), that commit was amended locally, before any push, into d9d8fd6, because `rule_check.py` read the
  text `<path>` in the amendment as a leftover template placeholder. The whole difference
  (`git diff 876629f d9d8fd6`) is one line of `docs/prereg-desk.md`: "with `git show HEAD:./<path>` (relative" became
  "with `git show HEAD:./` followed by the file path (relative". No script, test or data file differs. 876629f is
  not on any branch and will be removed from the Mac's local git objects in time, so the diff itself is kept in
  `runs/desk-explain/amend-876629f-to-d9d8fd6.diff`.
- **Judge wording (protocol deviation):** both passes got the 9 causes in short definitions written for the judge, not
  the exact wording in `config/desk_explain_prompt.txt` that the protocol names; the cause names were the same. The
  `prompt_sha256` in `blind_causes.jsonl` is the protocol file's hash, not the text given; `inputs_sha256` was
  computed by the orchestrator from the input lines it sent.
- **Short ids:** pass A and pass B each answered with each cell's first token (A11, A4, A8, C2), in the order given. Each token
  belongs to exactly one drawn cell, and the orchestrator wrote the full ids.
- **Same family:** the judge is Claude, and Claude is also one of the readers. The judge never saw any reader's
  answer in pass A.
- **Accepted wrong cells:** 2 accepted cells in columns_test are wrong against M1's key. Both came through M1's vote
  unchanged, since the desk equals that vote. **Note, 2026-12-25:** both are A5, Retalhuleu, rows 2 and 4, where the
  published value was wrong and the desk was right (`docs/data-decisions.md` D-41). The score stays as published.
- **Router property test:** `tests/test_desk_router.py`, 3,000 random columns against M1's `column_accepted` and
  `vote3`.
