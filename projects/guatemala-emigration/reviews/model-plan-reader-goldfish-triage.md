# Triage of goldfish round 1 on docs/model-plan-reader.md (2026-12-18)

| Quote | Closed | Why |
|---|---|---|
| The approach (a small CRNN with CTC, bars R1 to R5) is Hugo's approved plan of 2026-12-15 | yes | fixed: the Status line now names the approved files and what they fix; the bars are copied into the plan |
| R1 missed (error above 1.0% or upper bound above 1.5%) means it is not used as a reader | yes | fixed: a bar table R1 to R5 with rules and consequences sits under the Status line |
| The representative set holds only verified cells, so it leans toward cells the page OCR already read | yes | rejected in part: unverified cells have no truth, so they cannot be scored; the hard set (209 cells with Hugo's reads) is that sample, and a descriptive error on cells where Qwen and Claude disagreed is added |
| the 4.4-scale crop holds the whole number (verified for the cells M1 readers read, not for every cell: edge cuts are part of the augmentation) | yes | fixed: edge-digit drops are a separate error type, and an edge-cut robustness row (ink in the outer 2 columns) is added |
| the plan forbids model downloads; a large model also cannot be checked for memorised test pages | yes | fixed: the primary row says the network is trained from scratch from the run's seed and its weights go to models/reader/ |

## Round 2 (2026-12-18)

| Quote | Closed | Why |
|---|---|---|
| the plan forbids model downloads; a large model also cannot be checked for memorised test pages | yes | CRNN with CTC is the standard minimal sequence reader for printed digit strings; the SVM digit reader is the simpler baseline beside it |
| The representative set holds only verified cells, so it leans toward cells the page OCR already read; the use in M3 is mostly cells it could not. | yes | rejected: unverified cells have no truth; the hard set (Hugo's reads) is that sample and is shown beside every number |
| A sum can hide two errors that cancel; M1 measured that at 0.53% (0.41 to 0.69) of representative cells. | yes | fixed: misses where the network agrees with Qwen and Claude against the label are listed apart; labels never change after scoring |
| The plan must partition the work into logical, incremental phases. (quote not in the document) | yes | rejected: implementation phases live in docs/plans/BUILD-ORDER.md M2 (T-201 to T-208) |
| Target Scope & File Boundary: Explicit list of exact repository-relative file paths (quote not in the document) | yes | rejected: files per task are listed in BUILD-ORDER M2 |
| Actionable Steps: Precise logic changes, data transformations, and API updates for each file. (quote not in the document) | yes | rejected: each brief (B-059 onward) carries the exact functions |
| Test Plan: Specific test cases (happy path and edge cases) that must be implemented. (quote not in the document) | yes | rejected: acceptance tests are committed with each brief |

## Round 3 (2026-12-18, the plan as committed; no plan change after this round)

| Quote | Problem | Status | Evidence |
|---|---|---|---|
| the network is not used as a reader in M3 | M3 not defined | not real | docs/model-plan-reader.md section 1 says "M3's reading desk decides whether the network is one of its readers", and the Terms paragraph defines routing |
| the network stays usable if R1 passes | "usable" not defined | not real | usable means M3 may include it as a reader; in the bar table of docs/model-plan-reader.md only R1's "If missed" column removes it |
| the representative set holds only verified cells, so it leans toward cells the page OCR already read | no metric on unverified cells | not real | unverified cells have no truth to score; the 209-cell hard set in data/eval/hard_set.jsonl, with Hugo's reads, is that sample and is shown beside every number |
| the hard set (209 cells, 99 from page 89 screenshots) is the other bound | screenshot transfer mixed with scan accuracy | not real | docs/model-plan-reader.md Metrics reports the hard set "stratified by page 89", and section 1 says page-89 results "measure transfer to a different image source" |
| The plan must partition the work into logical, incremental phases. | no phases | not real | the phases are tasks T-201 to T-208 in docs/plans/BUILD-ORDER.md section M2; a model plan states the method, not the build steps |
| Target Scope & File Boundary: Explicit list of exact repository-relative file paths | no file list | not real | the files of each task are listed in the Files column of docs/plans/BUILD-ORDER.md section M2, for example src/reader_data.py for T-202 |
| Test Plan: Specific test cases (happy path and edge cases) that must be implemented. | no test plan | not real | acceptance tests ship with each brief, for example tests/test_reader_data.py with 40 cases for brief B-059 |
