# Pilot v5: the held-out gate test (2026-11-30) — FAILED

Pre-registered gate (`docs/spike/ai-persona-gates.md` §6c): total ≥ 85 and evidence-backed accuracy ≥ 90, on customers
and moments never used before. Prompt v4 unchanged; answer-format fix (deal-breaker as yes/no plus a reason). 15 fresh
customers (10 typical + 5 paying two loans) × 3 offers × 8 moments = 360 decisions.

| Part | v4 (tuning set) | **v5 (held-out)** |
|---|---|---|
| Reliability | 83.6 | 91.7 |
| Grounding | 80.0 | 88.6 |
| Evidence-backed accuracy | 97.5 | **88.3** |
| Discrimination | 54.7 | 43.6 |
| Agreement with unproven key parts | 73.9 | 68.8 |
| **Total** | 82.1 | **79.4** |

**Verdict: fails (79.4 < 85; 88.3 < 90).** The format fix worked (reliability +8). On fresh customers, the evidence
checks slipped: below-minimum balances were still always refused (4 of 4), but 10% of customers not paying two loans
said they wanted consolidation, and the two-loan gap shrank to 22 points (v4: 32). Some of those answers contradict
their own thought ("I don't need another loan" with interested = yes); one single-loan customer read "paying two
loans?" as an offer to refinance one.

The tuning-set score (82) overstated held-out performance, as expected; that is why the gate is held-out.
