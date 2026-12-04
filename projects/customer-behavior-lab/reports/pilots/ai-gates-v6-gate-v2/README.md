# Pilot v6: held-out test under gate v2 (2026-11-30) — FAILED

Persona card v5 (bank-visible money background + inferred literacy) on world v0.8. 30 held-out customers (20 typical +
10 with two or more debts) × 3 offers × 8 moments = 720 decisions, scored against the pre-registered marketer baseline
on the same moments (`gate_v2.txt`).

| Part | AI | Marketer rules |
|---|---|---|
| Reliability | 94.3 | 100 (given) |
| Grounding | 88.3 | 100 (given) |
| Evidence-backed accuracy | **94.9** | 90.5 |
| Discrimination (money) | 36.5 | **44.4** |
| Agreement with the unproven comprehension key | **81.7** | 76.1 |
| **Total** | 83.1 | 84.8 |

**Gate v2: fail.** The difference is −1.7 points (95% range −8.8 to +3.3); the gate needed +10 with the range above 0.
The AI's evidence range is 76.6–97.9 (needed ≥ 80 at the lower end).

## Where each side wins
- **Money (deposits): neither is right, in opposite directions.** Share with no deal-breaker, once understood: goal SMS
  AI 29% / rules 100% / answer key 56%; jargon call AI 3% / rules 88% / key 39%. The AI is far too strict, even by the
  research range (55–65%), so it barely separates customers (discrimination 37).
- **Comprehension:** the rules' simple education test tracks the answer key better across customers (correlation 0.44
  vs 0.28), though the AI is closer on the jargon call's level.
- **Consolidation:** customers with two or more debts: AI 47% interested, key 40% (good). Others: AI 15%, key 1% (bad).

## What it means
On predicting this synthetic world's numbers, the AI personas do not beat a marketer's simple rules. Their measurable
strengths are elsewhere: reading the actual wording, giving reasons, and judging relevance for people who do have
debts. That supports a hybrid design: numbers from data and rules, language and reasons from the AI.
