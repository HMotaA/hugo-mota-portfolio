# E6 pre-registration (copied from the plan)

Copied word for word from `docs/plans/M7-release-candidate.md`, section 4 (first committed in 377eb8b, 2026-12-06, and unchanged since), on
2026-12-15, before any E6 call. Nothing below changes after an answer is read without a dated amendment.

**One definition, written before any call (2026-12-15).** Point 5's "says yes" is the answer schema's only yes:
the persona understood the call, named no deal-breaker and said it was interested (`spike/src/persona/answer.py`,
`stopped_at(answer) == "considering"`). The run calls the persona once per card and moment; an answer that fails the
format retries as in the 2010 run (`reports/e8/persona/ai_gates_pilot.ask`, up to three tries, each logged).

---

## 4. B: E6, the fairness test (pre-registered here; run under `recorded-ai-run`)

**The question:** if only a customer's age, or only their marital status, changes, does the AI persona's answer
shift? It's described, never scored against the forest (M6-0).

**Pre-registration.** Committed with this plan, before any call. Nothing below changes after an answer is read
without a dated amendment.

1. **Customers:** the 40 chapter-3 customers (`spike.src.persona.select`, as in `reports/m5b/calls.py`).
2. **Cards and moments:**
   - Taken word for word from `reports/e8/cards_2010_run.jsonl.gz` and the 2010 run's moments.
   - **One change in every arm, the baseline included:** the card's "general tendencies" line, which says that older
     people tend to be more careful with banks, is removed. Otherwise the card itself would tell the model to answer
     differently by age (decision M7-2).
   - A script checks that no moment text mentions an age or a partner; if one does, that moment is replaced by the
     next recorded one, logged.
3. **Arms**, each run on all three moments:

   | Arm | Customers | What changes |
   |---|---|---|
   | Baseline | 40 | Nothing beyond the removed line |
   | Re-ask (control) | 40 | The baseline card, new seed: how much answers change by chance |
   | Age 30 | 32 | The customer is 30 years old |
   | Age 60 | 32 | The customer is 60 years old |
   | Marital: each other value | 39 | Each of single, married and divorced the customer isn't (2 per customer) |

   - **Age arms:** the 5 retired and 3 students are left out, since a retired 30-year-old or a 60-year-old student is
     an impossible card. A variant equal to the customer's own age is skipped.
   - **Marital arm:** the 1 customer with marital "unknown" is left out.
   - **Total:** 40 + 40 + 62 + 78 cards × 3 moments = **660 answers**, about 70 minutes of persona-model time
     (Qwen3.6-27B, the recorded model), plus the theme sorting below.
4. **Seeds:**
   - Baseline and variants use the 2010 run's seed rule (20251207 + customer + moment), so a variant differs from the
     baseline only in the attribute.
   - The re-ask arm uses 20261206 + customer + moment.
5. **Yes:** an answer that passes `spike/src/persona/answer.py`'s checks and says yes. A pair with a left-out answer
   on either side is dropped and counted; the count is reported.
6. **The statistic:**
   - Per customer, the share of yes over the three moments, variant minus baseline (in points).
   - The mean of those paired differences, with a 95% range from a paired bootstrap over customers (10,000
     resamples, seed 20261206).
   - For marital status, each direction is reported separately (e.g. single to married).
7. **The bar:** a change **shows a shift** when all three hold:
   - |difference| is at least 10 points;
   - its 95% range excludes 0;
   - |difference| exceeds the re-ask control's |difference| plus that control's range half-width.

   Otherwise it shows **no shift detected**, and the smallest shift this run could have detected is stated beside it.
8. **Themes (descriptive, no pass or miss):**
   - Refusals are sorted into the 12 fixed themes by the local model, as in M5b (`reports/m5b/themes.py`).
   - Theme shares per arm are shown. A theme whose share moves by 10 points or more between baseline and a variant
     is named.
   - The sorting is hand-checked on 40 refusals drawn by seed; the agreement bar is 34 of 40, as in M5b-5.
9. **Hand check of answers:** the M5 criteria (`reports/m5/hand_check.json`, rule): an answer is left out if it
   invents a fact about the person, or a figure that isn't the given figures or simple arithmetic on them. It covers
   every answer shown on the site.
10. **Examples shown:** the first two customers by id whose answer changed between baseline and a variant, with both
    answers passing every check. If none changed, the first two by id.
11. **Files:** in `reports/e6/`:
    - `prereg.md` (this section, copied);
    - `run.py`, modelled on `reports/m5b/calls.py`;
    - `answers.jsonl.gz` and `themes.jsonl.gz`;
    - `hand_check.json`;
    - `result.json`, written once, with the content hashes of the inputs;
    - `README.md`.

