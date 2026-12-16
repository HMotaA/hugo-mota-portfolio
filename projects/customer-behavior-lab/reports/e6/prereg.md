# E6 pre-registration (copied from the plan)

Copied word for word from `docs/plans/M7-release-candidate.md`, section 4 (first committed in 377eb8b, 2026-12-06, and unchanged since), on
2026-12-15, before any E6 call. Nothing below changes after an answer is read without a dated amendment.

**One definition, written before any call (2026-12-15).** Point 5's "says yes" is the answer schema's only yes:
the persona understood the call, named no deal-breaker and said it was interested (`spike/src/persona/answer.py`,
`stopped_at(answer) == "considering"`). The run calls the persona once per card and moment; an answer that fails the
format retries as in the 2010 run (`reports/e8/persona/ai_gates_pilot.ask`, up to three tries, each logged).

**How the numbers are computed, written before any call (2026-12-15).** These fill in what section 4 leaves open; they
change no rule in it. `reports/e6/result.py` implements them and `spike/tests/test_e6_result*.py` pin them.
- **Pairs.** A pair is one customer's answer to the same moment in the baseline and in the variant. "Left out" means
  failing `spike/src/persona/answer.py`'s checks (format, gate order, language, figures). A customer's share of yes
  uses their kept moments only; a customer with no kept pair drops out of that comparison. Every comparison reports
  its customers and its dropped pairs.
- **Directions.** Age to 30 and age to 60 are one comparison each. Marital status is six comparisons, one per
  direction from the customer's own status to the variant's (for example "married to single"). The re-ask control is
  compared with the baseline in the same way.
- **The range.** The 251st and the 9,750th of the 10,000 sorted bootstrap means (a percentile range). The control's
  half-width is half its range's width.
- **The smallest shift this run could have detected,** for a comparison: the largest of 10 points, the control's
  |difference| plus its half-width, and the comparison's own half-width, rounded up to 0.1 point.
- **Themes.** A refusal is an answer kept by the checks that stopped at understanding, at a deal-breaker or at
  interest (`spike/src/persona/themes.py`, `refusal_stage`). A theme's share is its count over the arm's refusals.
  The re-ask arm is shown but isn't a variant, so no theme is named for it. The hand-check sample is 40 refusals
  drawn with seed 20261206.
- **Examples.** "Changed" means a kept pair where one side says yes and the other doesn't. Pairs are
  searched customer by customer, by id; for each, the variant arms in build order (age 30, age 60, then marital
  single, married, divorced) and moments 0 to 2; the first such pair is that customer's, and the first two customers
  are shown. Every answer of a candidate pair is hand-checked first; a pair that fails the
  hand check is skipped.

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

