---
name: agent-eval
description: Use for M6 (T-601 to T-609): the question set, the agent's tools and loop, the number checker, dev iterations and the one-time sealed run of "Ask the study".
---

# Agent evaluation

1. Questions before the agent (T-603). Expected numbers computed by script from published tables; expected refusals
   with their reason. A fresh subagent that never sees the agent's prompt or code writes them,
   at least 10 per category in the sealed half (EVALS §4). Sealed half to `~/gtm-private/eval-agent/sealed.jsonl`; its hash in `docs/prereg-agent.md`.
2. The agent may only call `query_aggregates`, `lookup_study`, `scan_cell`. The loop refuses any endpoint that is not
   loopback (`config/agent.yaml`).
3. Number checker (`src/agent_check.py`, yours): every number in `answer_short` and `claims` must appear in a cited
   tool result (after the rounding rule); otherwise the answer counts wrong.
4. Scoring per `EVALS.md` §4. Invalid JSON = wrong and `invalid_output`.
5. Dev iterations change prompts and tool descriptions only; at most 5; then `make open-agent-sealed` once.
6. Any suppressed value returned: stop M6, incident runbook.
7. Recorded answers for the site carry `pipeline.recorded: true` and validate against `answer.schema.json`.
