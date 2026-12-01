# E8 amendment 1: the forest + AI persona layer joins the 2010 challenge (DRAFT)

| | |
|---|---|
| Status | **Draft for the user's approval. 2010 is still sealed.** Once approved it is added to `e8-pass-rules.md` (locked) before 2010 is opened, once |
| Date | 2026-11-30 |
| Why | The project's goal (user): the forest gives the static historical start; an AI persona for every customer adds a layer of behavioural complexity. 2010 is the one real benchmark, so the AI layer must be in it. The locked rules compare forest, persona types and forest + types only |

## The added system: forest + AI persona layer

For each customer, the AI persona (card v6 + memory, the current refinement) lives **three sampled moments** of the
offer the 2010 customers actually received: a term deposit by telephone (their real `contact`), plain script, dated in
2010. Each moment gives a gate pass: understood and no deal-breaker. The customer's **gate-pass rate** g is the share of
the three that pass.

**The forest already contains real behaviour** (2008–09 yeses happened after people read, understood and could afford
the offer), so multiplying by g would count behaviour twice. The AI layer therefore **redistributes** the forest's
probability:

```
P_AI(customer) = clip( F(customer) × g(customer) / ḡ_2008-09 , 0, 1 )
```

ḡ_2008-09 is the average gate-pass rate of the AI personas on a random sample of 2008–09 development customers under the
same protocol. Customers whose personas pass more often than the 2008–09 average move up, those who pass less move
down; if 2010's customers are behaviourally more receptive as a group, the overall level rises.

## Protocol (fixed now)

- **2010 sample:** 600 customers drawn at random (seed 20251207) from the 2,058; 3 moments each (1,800 AI decisions).
- **2008–09 reference for ḡ:** 600 random development customers, the same protocol (1,800 decisions).
- **The persona's background for 2010 customers** comes from the same generator (seeded per customer), with no 2010
  outcome anywhere: the 2010 guard is checked before any persona is built.
- **Scored with the locked E8 rules unchanged** (level ±10 / ±5 points, AUC ≥ 0.70, per-type rank correlation ≥ 0.8,
  median per-type error ≤ 10 points), on the 600 sampled customers for all four systems so they're compared on the same
  people, with 95% customer-bootstrap ranges.
- **On real 2010 outcomes a comparison is legitimate** (this is real data). It is reported as which system is closer to
  what happened, with "no measurable difference" when the ranges overlap.
- **Runtime:** about 3,600 AI decisions, roughly 5 hours on the local model, run while ReelSaver is idle.

## Decisions for the user

| # | Question | Recommendation |
|---|---|---|
| E8-A1 | Add "forest + AI persona layer" as a fourth system, defined as above (redistribution, not multiplication) | **Approve** |
| E8-A2 | 600 + 600 customers × 3 moments (about 5 hours), instead of all 2,058 (about 9 hours) | **Approve**; ranges are reported |
| E8-A3 | When to open 2010: after the AI layer's current refinement rounds (R1 memory, and any you add) are done | **Your call**; opening is once and final, so later refinements can't be tested on 2010 |
