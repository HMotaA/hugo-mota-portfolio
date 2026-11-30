# Coder brief log

| Brief | Model | Time | First attempt | Tests | Judge notes |
|---|---|---|---|---|---|
| B-001 data profile | Qwen3.6-27B | 512 s | **Pass** | 8/8, lint clean | Minor, deferred to engine (PR-1c): empty input gives an unclear error; month-index logic duplicated; CLI has no argument validation |
| B-002 clustering pilot | Qwen3.6-27B | 492 s | **Pass** (22/22) | 22/22, lint clean | **Bug the tests missed:** `top_job` held the count, not the job name. Root cause: **judge's test gap** (checked keys, not values). Prevention: acceptance tests assert real values for every report field, and the judge compares the full output with the reference. Fixed by B-002a |
| B-002a fix top_job | Qwen3.6-27B | 44 s | **Pass** | 23/23, lint clean | Output now identical to the reference |
| B-003 persona types (LCA) | Qwen3.6-27B | 584 s | **Pass** | 34/34, lint clean, full output identical to the reference | Nit, deferred to PR-1c: `encode` maps values one by one instead of with pandas `map`. First run through `scripts/run_coder.sh` (ReelSaver idle check) |
