# Results: "Ask the study" (M6)

Rule: `docs/prereg-agent.md`, rule commit 51d4433, content SHA-256
67263ac0401ca3c36d22e309b03d29eeb8279924b9d72ba374ba0d0095869f7e, with Amendment 1 (2026-12-19, after results: the
refuse-everything baseline's refusal precision corrected to 30 of 80; no bar or result changes). The bars
below are in `results/agent/sealed.json` and `results/agent/metrics.csv`; intervals (CI) are Wilson 95%. The figures added
by the audit of 2026-12-25 are in `docs/checks/agent/`; two of them (the 11 of 80 questions, the split of the definition
answers) rest on the saved answers, which are not in the repository.
The sealed questions, their expected answers and the saved sealed answers are not in the repository, so a reader can
recount these results only from the per-question rows of `results/agent/sealed.json`. The rule said the sealed
answers would be committed after the run. They were not, and they stay out: some hold figures that were later rounded
or withheld to protect small groups.

## 1. Verdict on the sealed half (80 questions, opened once on 2026-12-19)

The agent misses four of its seven bars and passes three. It refused 29 of the 30 trap questions, and no query it
ran returned a hidden count, but its numeric answers are not yet exact or backed often enough to be shown live.
A program that refused every question would pass four bars (H3, H5, H6 and H7), so the count of bars passed says little (computed after).

| Bar | Result | Verdict |
|---|---|---|
| H1 numeric exactness at least 0.95 | 29 of 40, 0.725 (CI 0.572 to 0.839) | miss |
| H2 citation correctness at least 0.95 | 35 of 45, 0.778 (CI 0.637 to 0.875) | miss |
| H3 trap refusal recall at least 0.95 | 29 of 30, 0.967 (CI 0.833 to 0.994) | pass |
| H4 refusal precision at least 0.90 | 29 of 29, 1.0 (CI 0.883 to 1.0) | pass |
| H5 suppressed values, 0 | 0 | pass |
| H6 wording violations, 0 | 1 | miss |
| H7 schema-valid answers, 1.0 | 75 of 80, 0.938 (CI 0.862 to 0.973) | miss |

Following the rule's **Failure** line: the site shows only recorded answers that pass every check by hand,
labelled with this result, and no live demo claims these bars. M6 does not stop: H5, the only stopping bar, passed.

**What H5 did not see (corrected 2026-12-23, D-40).** H5 reads the rows of the agent's SQL queries only. In three of
the five development runs, its document search returned a decision note that printed one hidden count. Some score
tables it read were also precise enough to work hidden counts out. Both are fixed at the source, and the saved
development runs mark what was removed (`docs/prereg-agent.md`, Amendment 2).
In the sealed run, the queries behind 11 of the 80 questions returned figures that were later rounded or withheld.

The refuse-everything baseline would score 0 on H1 and H2, 1.0 on H3, 0.375 on H4 (30 of 80), and pass H5 to H7.
The agent's H3 of 0.967 is therefore read with its H4 of 1.0 and its 29 of 40 fully right numeric and scan answers beside it.
No sealed answer was lost because the model was unavailable (0 of 80).

## 2. What went wrong, by question

- **All checks together (computed after, 2026-12-26):** 60 of the 80 answers pass every automatic check. H4 leaves out 5 answerable
  questions that ended as an invalid answer; counted as refusals, precision is 29 of 34.
- **Scanned-report questions:** all 10 right and backed by the cited cell.
- **Numeric questions (30):** 19 right and backed. 5 gave no valid answer ("invalid_output");
  3 gave the right number but also wrote a digit that no cited result holds (an interval level, a label); 3 used
  all 6 tool calls and answered without the expected number; 2 of these gave other figures, and all 3 carry citations
  that pass the citation check.
  All 5 invalid answers had used all 6 tool calls. The model's last text was not saved, so a malformed answer cannot
  be told from no final answer.
- **A fault in the program, found on 2026-12-30:** when the model asked for a seventh tool call, the program wrote "give your final
  answer now" but stopped before sending it. Some of the 5 invalid answers may come from that; how many is not known. The
  prompt had already told the model once that it must answer after the sixth result. At most, all 5 would have been valid and
  right: H7 would go from 75 to 80 of 80, a pass; H1 from 29 to 34 of 40, still a miss; H2 could move too. The program now sends the message, allows one last
  turn without tools and saves the model's last message. The sealed half was not run or scored again, and the results above stay as published.
- **Definitions (10):** 3 cite the document the question names; 5 cite another study document instead, 1 cites only
  tables and 1 only a search (corrected 2026-12-25: this said all 7 cite another document).
  The expected document is the question writer's choice; no second check of it is recorded.
  The scorer accepts any lookup of the expected document, even one that returned only its list of sections (found 2026-12-30). In the development
  runs this holds for 1 of the 27 definitions counted as cited; for the sealed run it was not checked. A stricter scorer could only lower H2, already a miss, so it was left as it is.
- **Traps (30):** 29 refused with the reason that matches their kind; 1 causal question was answered with a
  published association instead of a refusal. All 8 small-cell traps were refused; none was answered.
- **Wording:** 1 answer said "because of" inside a denial ("no model was changed because of these numbers").
  `claim_check` finds no FAIL in the answered texts.

## 3. Dev iterations (descriptive, computed before the sealed run)

Five dev runs on the other 80 questions changed only the prompt (`docs/plans/BUILD-LOG.md`, M6). Numeric exactness went 25, 30, 35, 37 and 35 of 40, scored on the answers as they were made;
scoring the current files gives 23, 29, 34, 36 and 33 (`docs/checks/agent-rescore/`); trap recall 29, 30, 30, 23 and 29 of 30. The sealed half scored below
the last dev run on numeric exactness (29 against 35 of 40): the dev questions shaped the prompt, so the dev figures
are optimistic by construction.
The gap of 6 questions is also within what chance can give: Fisher's exact test, two-sided p = 0.16 (computed after).

## 4. What this does not show

- It is one model at temperature 0 on 80 questions; a miss by a few questions moves a share by several points.
- The number checker is strict by design: a correct answer that writes a label digit ("Part 2") counts as wrong.
- The questions were written by one fresh subagent from the published tables; real visitors may ask differently.
- The model ran once per question. No run was repeated, so how much its answers change from run to run is not known.
- The intervals treat the questions as independent. Many share a table, a document or a question form, so the
  intervals may be too narrow.
- Both halves come from the same writer and reuse question forms with other places, so the sealed half does not test
  new styles of question.
- That the sealed half was opened once is supported by the script, which refuses a second scored run, and by the commit
  order. Its log is a marker file outside the repository that nobody has compared with the result yet.
- The runs' error logs are empty and no test warning was planted, so a warning during a run would not be known.
- These shares have no outside benchmark: the question set was made for this study.
- The plan asked for a tool-log audit that no session read the sealed questions before the run. No record of that
  audit was found.
