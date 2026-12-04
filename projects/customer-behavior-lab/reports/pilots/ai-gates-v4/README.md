# Pilot v4: research-grounded personas, evidence-based offers (2026-11-30)

Design v0.2: the AI owns comprehension and deal-breakers (reading is statistical, so each persona is told it read the
message). Persona prompt v4 (research tendencies, no push towards "no"); offers v2 (goal-framed deposit from EUR 100,
no links; one-option consolidation loan with an example payment and total cost; the jargon call kept). 15 real
customers (the 10 typical members of v2 + 5 who pay two loans) × 3 offers × 8 moments = 360 decisions; answer key
v0.7. Numbers: `summary.txt`.

## Results
- **Relevance works:** customers who really pay two loans were interested in consolidation 40% of the time, others 8%
  (v2: 0% for everyone). Their reasons match the research: "reducing the monthly outgo is more important to me than
  the interest rate".
- **Deal-breakers on deposits:** the AI is still stricter than the answer key (35% vs 54% pass on the goal SMS; 12% vs
  35% for two-loan customers), but the gap narrowed, and individual answers track the real balance (a student with
  EUR 40 and a EUR 100 minimum: both say no).
- **Comprehension moved away from the answer key:** plain SMS understood 99% (key 82%); jargon call 33% (key 67%).

## Reading the disagreement honestly
The answer key is our own assumption, and the research (`docs/research/money-behaviour.md`) suggests it is too
generous on jargon: only 13% of Portuguese adults master basic financial concepts and 39% answer a simple-interest
question; a call about "non-mobilizable deposits, TANB and mobilization penalties" understood by 67% is optimistic.
Where the answer key isn't backed by evidence, AI-vs-key agreement can't validate the AI; it only compares two
assumptions.

## Quality
4.0 s per decision; 0 invalid replies; 45 answers broke the gate order (fixed and counted); about 13 deal-breaker values
were malformed ("yes", "true", "no") — the next version splits it into a yes/no field and a reason.
