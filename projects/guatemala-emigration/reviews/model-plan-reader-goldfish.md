# Goldfish review: model-plan-reader.md

Each lens read only this document and reader.yaml, EVALS.md, in a separate call with no history.

- **Date:** 2026-12-18T11:14:43
- **Reviewer:** `gemma-4-26b-a4b-it-qat-mlx` via openai `http://localhost:1234/v1`; config `/private/tmp/claude-501/s/326453045172/scratchpad/goldfish-gemma.json`
- **Cline models at run time:** {"plan": "gemini-4-hydrogen", "act": "qwen/qwen4-35b-a3b"}
- **Independence:** Reviewer family gemma (from the config), lab google
- **Independence:** Same lab as Cline's planner (google), allowed: This plan was written by Claude, not by Cline's Gemini planner; the reviewer's independence is from the author (Anthropic).
- **Independence:** Server reports the model loaded with a 32768-token context
- **Settings:** temperature 0.2, seed 7, samples 1, num_ctx 32768
- **Document sha256:** `2fe7626a8834`
- **Context file:** `reader.yaml` sha256 `79b5d2ff57c0`
- **Context file:** `EVALS.md` sha256 `7e904c426f2c`


| Lens | Persona | System sha256 | User sha256 | Tokens | Samples | Parser | Time |
|---|---|---|---|---|---|---|---|
| zoom-out | zoom_out.md | 9894ad213fb0 | c6e3ec9fe590 | ~11556 | 1 | json+markdown | 19 s |
| comprehension | comprehension.md | a9200fd998e5 | c6e3ec9fe590 | ~10508 | 1 | json+markdown | 123 s |
| design | design_critic.md | 0b84dc71017a | c6e3ec9fe590 | ~10808 | 1 | json+markdown | 22 s |
| readiness | implementation_readiness.md | 9e4df7edd4c1 | c6e3ec9fe590 | ~10835 | 1 | json+markdown | 21 s |
| data-claims | data_claims.md | 2a3a39d02c40 | c6e3ec9fe590 | ~10002 | 1 | json+markdown | 20 s |

## Findings, merged across lenses

| Severity | Quote | Lenses | Seen | Fix |
|---|---|---|---|---|
| major | the network is not used as a reader in M3 | comprehension | 1 of 1 | Define M3's role in the system architecture. |
| major | the network stays usable if R1 passes | comprehension | 1 of 1 | Define the functional state of a 'usable' network. |
| major | the representative set holds only verified cells, so it leans toward cells the page OCR already read | design | 1 of 1 | Include a specific performance metric for unverified cells in the representative set to ensure robustness where OCR fails. |
| major | the hard set (209 cells, 99 from page 89 screenshots) is the other bound | data-claims, design | 1 of 1 | Decouple the evaluation of screenshot-based transfer from general OCR robustness in the reporting and metrics. |
| major | The plan must partition the work into logical, incremental phases. (quote not in the document) | readiness | 1 of 1 | Divide the implementation into explicit, sequential phases. |
| major | Target Scope & File Boundary: Explicit list of exact repository-relative file paths (quote not in the document) | readiness | 1 of 1 | Include a comprehensive list of all files that will be created, modified, or deleted. |
| major | Test Plan: Specific test cases (happy path and edge cases) that must be implemented. (quote not in the document) | readiness | 1 of 1 | Define explicit happy path and edge case test scenarios within the plan. |
| minor | the plan forbids model downloads; a large model also cannot be checked for memorised test pages | zoom-out | 1 of 1 | Ensure the 'why not' section includes a brief justification for why the chosen CRNN + CTC is expected to succeed where transformers might fail (e.g., data constraints). |
| minor | The network against the SVM: paired page-bootstrap difference in error, reported with its interval; minimum meaningful gain 0.5 percentage point of cell error | zoom-out | 1 of 1 | Align the 'minimum meaningful gain' with a formal bar or clearly label it as an evaluation metric rather than a pass/fail bar. |
| minor | expected calibration error at most 0.02 (15 bins) | comprehension | 1 of 1 | Briefly explain the relationship between temperature scaling and calibration in this context. |
| minor | Vision OCR's | comprehension | 1 of 1 | Provide a brief definition of Vision OCR. |
| minor | M1's (`docs/prereg-extraction.md`, `data/eval/page_split.json`) | comprehension | 1 of 1 | Define M1 (e.g., 'Phase 1: Extraction'). |
| minor | every representative miss where the network agrees with both Qwen and Claude against the label is listed apart | design | 1 of 1 | Define whether agreement-errors on unverified cells impact the M3 routing threshold or are purely for diagnostic purposes. |
| minor | the representative set holds only verified cells... the use in M3 is mostly cells it could not (quote not in the document) | design | 1 of 1 | Include a validation set specifically composed of unverified cells to better simulate the M3 operational environment. |
| minor | The plan must leave zero design or architectural choices to the implementer. (quote not in the document) | readiness | 1 of 1 | Consolidate all actionable execution instructions and specific logic into this single document. |
| minor | R2: Hard-set exact ≥ 50% (quote not in the document) | data-claims | 1 of 1 | Explicitly state the base for the R2 metric (e.g., 'of the 209-cell hard set'). |

**Tally:** blockers 0, majors 7, minors 9 (16 unique by quote across lenses; 0 unconfirmed, seen in half the samples or fewer)

## Triage of confirmed majors (model-plan-reader-goldfish-triage.md)

| Quote | Closed | Why |
|---|---|---|
| the network is not used as a reader in M3 | no | no row in the triage file |
| the network stays usable if R1 passes | no | no row in the triage file |
| the representative set holds only verified cells, so it leans toward cells the page OCR already read | no | no row in the triage file |
| the hard set (209 cells, 99 from page 89 screenshots) is the other bound | no | no row in the triage file |
| The plan must partition the work into logical, incremental phases. | no | no row in the triage file |
| Target Scope & File Boundary: Explicit list of exact repository-relative file paths | no | no row in the triage file |
| Test Plan: Specific test cases (happy path and edge cases) that must be implemented. | no | no row in the triage file |

## Lens: zoom-out

## Findings

- **minor** "The plan forbids model downloads; a large model also cannot be checked for memorised test pages" - The "why not" section lists pretrained models as a rejected candidate due to policy/memorization, but does not explicitly address if the current CRNN approach is sufficient for the specific complexity of these report cells. - Ensure the "why not" section includes a brief justification for why the chosen CRNN + CTC is expected to succeed where transformers might fail (e.g., data constraints).
- **minor** "The network against the SVM: paired page-bootstrap difference in error, reported with its interval; minimum meaningful gain 0.5 percentage point of cell error" - The plan defines a "minimum meaningful gain" for the SVM comparison, but this threshold is not reflected in the formal "Bars" table (R1-R5). - Align the "minimum meaningful gain" with a formal bar or clearly label it as an evaluation metric rather than a pass/fail bar.

```json
[
  {
    "severity": "minor",
    "quote": "the plan forbids model downloads; a large model also cannot be checked for memorised test pages",
    "problem": "The 'why not' section lists pretrained models as a rejected candidate due to policy/memorization, but does not explicitly address if the current CRNN approach is sufficient for the specific complexity of these report cells.",
    "fix": "Ensure the 'why not' section includes a brief justification for why the chosen CRNN + CTC is expected to succeed where transformers might fail (e.g., data constraints)."
  },
  {
    "severity": "minor",
    "quote": "The network against the SVM: paired page-bootstrap difference in error, reported with its interval; minimum meaningful gain 0.5 percentage point of cell error",
    "problem": "The plan defines a 'minimum meaningful gain' for the SVM comparison, but this threshold is not reflected in the formal 'Bars' table (R1-R5).",
    "fix": "Align the 'minimum meaningful gain' with a formal bar or clearly label it as an evaluation metric rather than a pass/fail bar."
  }
]
```

## Lens: comprehension

## Retelling

The document outlines a technical plan for training and validating an M2 reader network designed to extract cell values from the 2002 INE report. The goal is to predict whether a neural network's reading (using a CRNN with CTC) matches the verified published values for specific cell crops. The plan defines success through five "bars" (performance metrics) related to error rates on representative and hard datasets, calibration, and comparative utility against existing readers like Vision OCR. The methodology involves a page-based split for training, validation, and testing to ensure no overlap between seen and unseen print/tilt conditions. Finally, the document specifies robustness tests and interpretation rules to ensure results are limited to this specific report rather than generalized claims.

I could not understand the following:
- The exact mechanism of "temperature scaling" for sequence probability.
- The specific implementation details of the "Wilson upper bound" calculation.
- How "M1" and "M3" are structurally integrated into the project beyond being referenced as stages.

## Findings

* **major** "the network is not used as a reader in M3" (R1) - The document defines the consequence of missing R1, but does not explain what "M3" is or how it uses the reader. The document should define M3's role in the system architecture.
* **major** "the network stays usable if R1 passes" (R2) - The document states the network remains usable, but does not define what "usable" means in a technical or operational context. Define the functional state of a "usable" network.
* **minor** "expected calibration error at most 0.02 (15 bins)" - The document assumes the reader understands how "temperature scaling" affects sequence probability for ECE calculation. Briefly explain the relationship between temperature scaling and calibration in this context.
* **minor** "Vision OCR's" - The document references Vision OCR as a baseline but does not define what this specific engine is or how it was implemented. Provide a brief definition of Vision OCR.
* **minor** "M1's (`docs/prereg-extraction.md`, `data/eval/page_split.json`)" - The document assumes the reader knows what "M1" represents in the project lifecycle. Define M1 (e.g., "Phase 1: Extraction").

```json
[
  {
    "severity": "major",
    "quote": "the network is not used as a reader in M3",
    "problem": "The document defines the consequence of missing R1, but does not explain what 'M3' is or how it uses the reader.",
    "fix": "Define M3's role in the system architecture."
  },
  {
    "severity": "major",
    "quote": "the network stays usable if R1 passes",
    "problem": "The document states the network remains usable, but does not define what 'usable' means in a technical or operational context.",
    "fix": "Define the functional state of a 'usable' network."
  },
  {
    "severity": "minor",
    "quote": "expected calibration error at most 0.02 (15 bins)",
    "problem": "The document assumes the reader understands how 'temperature scaling' affects sequence probability for ECE calculation.",
    "fix": "Briefly explain the relationship between temperature scaling and calibration in this context."
  },
  {
    "severity": "minor",
    "quote": "Vision OCR's",
    "problem": "The document references Vision OCR as a baseline but does not define what this specific engine is or how it was implemented.",
    "fix": "Provide a brief definition of Vision OCR."
  },
  {
    "severity": "minor",
    "quote": "M1's (`docs/prereg-extraction.md`, `data/eval/page_split.json`)",
    "problem": "The document assumes the reader knows what 'M1' represents in the project lifecycle.",
    "fix": "Define M1 (e.g., 'Phase 1: Extraction')."
  }
]
```

## Lens: design

## Findings

- **major** "the representative set holds only verified cells, so it leans toward cells the page OCR already read; the use in M3 is mostly cells it could not." This creates a selection bias where the model's performance on "hard" or unverified cells is not captured by the primary metric (R1), potentially leading to over-optimistic performance estimates for M3 routing. The design should include a specific metric or stratified evaluation for unverified cells to ensure the model is robust where OCR fails.
- **major** "the representative set holds only verified cells... the hard set (209 cells, 99 from page 89 screenshots) is the other bound" The hard set uses a different image source (screenshots vs. scans), making it an inconsistent metric for general performance; results on the hard set may reflect transferability to screenshots rather than general model accuracy. The design should explicitly decouple "transfer to screenshot source" from "general OCR robustness" in the reporting.
- **minor** "the representative set holds only verified cells... every representative miss where the network agrees with both Qwen and Claude against the label is listed apart" While descriptive, this does not explicitly define how these "agreement-error" cases impact the decision threshold in M3. The design should specify if these specific error types trigger a change in routing thresholds or are merely for logging.
- **minor** "the representative set holds only verified cells... the use in M3 is mostly cells it could not." This confirms a potential mismatch between the validation/test distribution and the actual deployment use case. The design should include a "stress test" or validation set specifically composed of unverified cells to better simulate M3's operational environment.

```json
[
  {
    "severity": "major",
    "quote": "the representative set holds only verified cells, so it leans toward cells the page OCR already read",
    "problem": "Selection bias in the primary metric (R1) towards easy/already-solved cells, potentially masking failures on the difficult cells that M3 actually needs to solve.",
    "fix": "Include a specific performance metric for unverified cells in the representative set to ensure robustness where OCR fails."
  },
  {
    "severity": "major",
    "quote": "the hard set (209 cells, 99 from page 89 screenshots) is the other bound",
    "problem": "The hard set introduces a confounding variable (image source: screenshots vs. scans), making it an inconsistent measure of general OCR performance.",
    "fix": "Decouple the evaluation of screenshot-based transfer from general OCR robustness in the reporting and metrics."
  },
  {
    "severity": "minor",
    "quote": "every representative miss where the network agrees with both Qwen and Claude against the label is listed apart",
    "problem": "The design describes a descriptive metric for agreement-errors but does not specify how these errors influence M3 routing decisions.",
    "fix": "Define whether agreement-errors on unverified cells impact the M3 routing threshold or are purely for diagnostic purposes."
  },
  {
    "severity": "minor",
    "quote": "the representative set holds only verified cells... the use in M3 is mostly cells it could not",
    "problem": "Potential mismatch between the validation/test distribution and the actual deployment use case (M3).",
    "fix": "Include a validation set specifically composed of unverified cells to better simulate the M3 operational environment."
  }
]
```

## Lens: readiness

## Findings

- **major** "The plan must partition the work into logical, incremental phases." (Missing from `model-plan-reader.md`) The document describes the model plan but fails to partition the work into logical, incremental phases as required by the Implementation Readiness Standard. The plan should be divided into explicit phases (e.g., Phase 1: Data Prep, Phase 2: Model Training, etc.).
- **major** "The plan must detail these areas if applicable to the proposed changes: ... Target Scope & File Boundary" (Missing from `model-plan-reader.md`) The document lacks an explicit, detailed list of exact repository-relative file paths to be created or modified. It refers to external files (e.g., `BUILD-ORDER.md`) for implementation steps, which violates the requirement that the plan itself contains all necessary details to write the code.
- **major** "The plan must detail these areas if applicable to the proposed changes: ... Test Plan" (Missing from `model-plan-reader.md`) While the document mentions "Validation" and "Robustness runs," it does not provide a specific, actionable test plan with exact test cases (happy path and edge cases) that an engineer can implement immediately.
- **minor** "The plan must leave zero design or architectural choices to the implementer." (Ambiguity in `model-plan-reader.md`) While many parameters are fixed in `config/reader.yaml`, the document refers to "T-204" and other external tasks for specific implementation details (e.g., "weights written to `models/reader/` by T-204"). This forces the implementer to look elsewhere for execution instructions, violating the principle of a self-contained actionable plan.

```json
[
  {
    "severity": "major",
    "quote": "The plan must partition the work into logical, incremental phases.",
    "problem": "The document describes a model plan but does not partition the work into logical, incremental phases.",
    "fix": "Divide the implementation into explicit, sequential phases."
  },
  {
    "severity": "major",
    "quote": "Target Scope & File Boundary: Explicit list of exact repository-relative file paths",
    "problem": "The document lacks an explicit, detailed list of exact repository-relative file paths to be created or modified.",
    "fix": "Include a comprehensive list of all files that will be created, modified, or deleted."
  },
  {
    "severity": "major",
    "quote": "Test Plan: Specific test cases (happy path and edge cases) that must be implemented.",
    "problem": "The document lacks a specific, actionable test plan with exact test cases for implementation.",
    "fix": "Define explicit happy path and edge case test scenarios within the plan."
  },
  {
    "severity": "minor",
    "quote": "The plan must leave zero design or architectural choices to the implementer.",
    "problem": "Implementation details are deferred to external tasks (e.g., T-204) or other documents, requiring the implementer to seek external instructions.",
    "fix": "Consolidate all actionable execution instructions and specific logic into this single document."
  }
]
```

## Lens: data-claims

## Findings

- **minor** "The hard set (209 cells, 99 from page 89 screenshots) is the other bound" The document states in Section 2 (Fact: Missingness and sentinels) that there are "74 cells have no value (published empty, page 89)". The hard set count of 209 includes these cells but the text implies they are a subset or separate. Clarify if the 209 includes the 74 empty cells.
- **minor** "The hard set (209 cells, 99 from page 89 screenshots) is the other bound" The text says "99 from page 89, which exists only as screenshots". However, Section 2 (Missingness and sentinels) says "74 cells have no value (published empty, page 89)". This creates ambiguity about whether the 99 cells are a subset of the 74 or vice versa. Clarify the relationship between the 99 screenshot cells and the 74 empty cells.
- **minor** "The hard set (209 cells, 99 from page 89 screenshots) is the other bound" The text mentions "the hard set (209 cells, 99 from page 89 screenshots) is the other bound" in Section 1 (Known biases), but Section 2.2 (Bars) says "R2: Hard-set exact ≥ 50%". The document should explicitly state if the "exact share" in R2 refers to the 209 cells or a subset.

```json
[
  {
    "severity": "minor",
    "quote": "The hard set (209 cells, 99 from page 89 screenshots) is the other bound",
    "problem": "The text states in Section 2 that there are '74 cells have no value (published empty, page 89)', creating ambiguity about whether the 99 screenshot cells are a subset of these or separate.",
    "fix": "Clarify the relationship between the 99 screenshot cells and the 74 empty cells."
  },
  {
    "severity": "minor",
    "quote": "The hard set (209 cells, 99 from page 89 screenshots) is the other bound",
    "problem": "The text states in Section 2 that there are '74 cells have no value (published empty, page 89)', creating ambiguity about whether the 99 screenshot cells are a subset of these or separate.",
    "fix": "Clarify the relationship between the 99 screenshot cells and the 74 empty cells."
  },
  {
    "severity": "minor",
    "quote": "R2: Hard-set exact ≥ 50%",
    "problem": "It is unclear if the 'exact share' in R2 refers to the full 209-cell hard set or a specific subset.",
    "fix": "Explicitly state the base for the R2 metric (e.g., 'of the 209-cell hard set')."
  }
]
```


Result: FAIL (0 blockers; 7 of 7 major(s) open: fix each, or record it in model-plan-reader-goldfish-triage.md with evidence)

## Triage check, 2026-12-18T11:14:54 (--close, no reviewer call)

| Quote | Closed | Why |
|---|---|---|
| the network is not used as a reader in M3 | no | no row in the triage file |
| the network stays usable if R1 passes | no | no row in the triage file |
| the representative set holds only verified cells, so it leans toward cells the page OCR already read | no | no row in the triage file |
| the hard set (209 cells, 99 from page 89 screenshots) is the other bound | no | no row in the triage file |
| The plan must partition the work into logical, incremental phases. | no | no row in the triage file |
| Target Scope & File Boundary: Explicit list of exact repository-relative file paths | no | no row in the triage file |
| Test Plan: Specific test cases (happy path and edge cases) that must be implemented. | no | no row in the triage file |

Result: FAIL (0 blockers; 7 of 7 major(s) open: fix each, or record it in model-plan-reader-goldfish-triage.md with evidence)

## Triage check, 2026-12-18T11:15:09 (--close, no reviewer call)

| Quote | Closed | Why |
|---|---|---|
| the network is not used as a reader in M3 | yes | not real (triage line 27) |
| the network stays usable if R1 passes | yes | not real (triage line 28) |
| the representative set holds only verified cells, so it leans toward cells the page OCR already read | yes | not real (triage line 29) |
| the hard set (209 cells, 99 from page 89 screenshots) is the other bound | yes | not real (triage line 30) |
| The plan must partition the work into logical, incremental phases. | yes | not real (triage line 31) |
| Target Scope & File Boundary: Explicit list of exact repository-relative file paths | yes | not real (triage line 32) |
| Test Plan: Specific test cases (happy path and edge cases) that must be implemented. | yes | not real (triage line 33) |

Result: PASS (0 blockers; 7 major(s) closed in model-plan-reader-goldfish-triage.md; triage not model-graded)
