# AI-persona gate pilot v2 (2026-11-30)

10 real customers (one typical member of each persona type, membership > 0.8, seeded pick) × 4 offers × 10
sampled moments = **400 decisions** by Qwen3.6-27B (local). Fixes from v1: short thoughts, job-aware
moments, no invented facts, the gate chain enforced in code, a plain-language loan offer, and (after the
first two answers) "understood" separated from "can't afford it". Full numbers: `summary.txt`.

## Quality
- **4.2 s per decision** (v1: 16.6 s); 0 invalid replies; **0 invented family facts** (v1: several).
- 51 of 400 answers broke the gate order (e.g. "interested" after a deal-breaker); fixed in code and counted.

## AI vs. the answer key (term deposits, 100 decisions per offer)

| Gate | Plain SMS: AI / true | Jargon call: AI / true | Reading |
|---|---|---|---|
| Read | 0.94 / 0.65 | 0.57 / 0.45 | **AI reads too much** |
| Understood, if read | 0.84 / 0.82 | 0.68 / 0.65 | **AI matches the truth** |
| No deal-breaker, if understood | 0.27 / 0.75 | 0.15 / 0.68 | **AI rejects far too often** |
| All gates | 0.21 / 0.36 | 0.06 / 0.21 | Too low overall |

Across the 20 customer × offer pairs the AI ranks customers moderately well (correlation 0.57 for reading
and for all gates); mean absolute error on "all gates" 0.17.

## Debt consolidation (no answer key)
Nobody said yes (0 of 200). The reasons are mostly logical: customers without loans say "no loans to
consolidate", and customers with only a housing loan say the offer is for people paying more than one.
Few sampled customers pay two loans; the next test should sample them on purpose.

## What this means
1. **Comprehension is the AI's strength:** it judges whether a person understands a message as the answer key
   does, from wording and education alone.
2. **The AI is too cautious about money** ("I can't spare that before my salary comes in", with EUR 1,100 in
   the account). Two readings, both to test: a prompt bias ("most people ignore bank messages; don't be
   helpful"), or our generator is too optimistic about fit. The answer key is our own synthetic world, not
   reality, so a disagreement is not automatically the AI's error.
3. Both biases are systematic, which makes them measurable and correctable (calibration per gate, fitted on
   one group of customers and checked on another).
