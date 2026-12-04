# AI-persona gate pilot v1 (2026-11-30)

3 real customers × 3 offers × 5 sampled moments = 45 decisions by Qwen3.6-27B (local, hidden reasoning
skipped). Design: `docs/spike/ai-persona-gates.md`. Files: the harness, every answer (`results.jsonl`),
`summary.txt`, the first persona card, and the 2 invalid replies that were retried (`failures.log`).

**This is a pilot: 5 moments per customer and offer is far too few for any verdict on accuracy.**

## What worked
- Personas reason from their real situation: the indebted customer (#155) keeps returning to "paying two
  loans, pay arrives on the 28th"; the retiree (#736) checks the EUR 500 minimum against a EUR 150–360
  balance; the young manager (#14430) reads plain SMS, says "I don't have any loans" to consolidation, and
  is the only one ever interested in the plain deposit.
- Read rates move with channel and moment; jargon calls almost never get through every gate.

## What to fix before scaling
1. **Speed:** 16.6 s per decision (median), because thoughts ran to ~1,200 characters. Cap the thought.
2. **Moments ignore the person:** a retiree was placed "at work". The moment sampler must use the job.
3. **Invented facts:** "my wife and kids" for customers whose records say nothing about children. The card
   must forbid adding facts.
4. **Gate consistency:** some answers give a deal-breaker after "didn't understand", or the string "None".
   Enforce the chain in code and count violations as a quality metric.
5. **Calls are over-answered:** the AI "answers" bank calls far more often than the answer key (e.g. 1.0
   vs. 0.32 for #14430). A measured bias to track, and to calibrate if it persists.
6. **The consolidation offer was not welcomed** by the indebted customer: he found "7.9% APR, up to 84
   months" confusing ("my head hurts"). A realistic, honest result; plain wording is worth testing.
