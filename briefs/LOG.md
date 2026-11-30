# Coder brief log

| Brief | Model | Time | First attempt | Tests | Judge notes |
|---|---|---|---|---|---|
| B-001 data profile | Qwen3.6-27B | 512 s | **Pass** | 8/8, lint clean | Minor, deferred to engine (PR-1c): empty input gives an unclear error; month-index logic duplicated; CLI has no argument validation |
| B-002 clustering pilot | Qwen3.6-27B | 492 s | **Pass** (22/22) | 22/22, lint clean | **Bug the tests missed:** `top_job` held the count, not the job name. Root cause: **judge's test gap** (checked keys, not values). Prevention: acceptance tests assert real values for every report field, and the judge compares the full output with the reference. Fixed by B-002a |
| B-002a fix top_job | Qwen3.6-27B | 44 s | **Pass** | 23/23, lint clean | Output now identical to the reference |
| B-003 persona types (LCA) | Qwen3.6-27B | 584 s | **Pass** | 34/34, lint clean, full output identical to the reference | Nit, deferred to PR-1c: `encode` maps values one by one instead of with pandas `map`. First run through `scripts/run_coder.sh` (ReelSaver idle check) |
| B-004 generator traits | Qwen3.6-27B | 739 s | **Pass** | 61/61, lint clean; all 39,130 customers identical to the reference | Judge: one 150-line function and a function-level import with `# noqa`, against the brief's rules. Root cause: the brief said "small helpers" but gave no helper list, while it gave an exact list for everything else. Prevention: briefs name the helpers when structure matters. Fixed by B-004a |
| B-004a refactor traits | Qwen3.6-27B | 362 s | **Pass** | 61/61, lint clean, output still identical | 12 small helpers, normal imports |
| B-005 offers and response | Qwen3.6-27B | 900 s (time limit) | **Pass, work complete** | 78/78, lint clean; identical to the reference on 25,600 cases | **F-004:** hit the 15-minute limit during its final full-suite check. Root cause: **the brief did not say which files to read**, so it also read the 370-line spec, and the long context slowed every step. Prevention: every brief lists "Files to read" and says not to read `docs/`. Nit deferred to PR-1c: parameter `date` shadows the imported `date` type in `payday_distances` |
| B-006 sampling and history | Qwen3.6-27B | 525 s | **Pass** | 93/93, lint clean; 192,000 responses and 48,000 history rows identical to the reference | First brief with "Files to read": no timeout (F-004 prevention worked) |
