# AI personas make the behaviour gates (design v0.2)

| | |
|---|---|
| Status | **Direction agreed with the user on 2026-11-30; this document is for approval before any product code.** A pilot (section 7) runs first |
| Date | 2026-11-30 |
| Changes | Simulator design v0.2 (decision B formula, gate columns); plan v4.6 M5 moves earlier as a pilot; persona cards (E2, E7) |

## 1. The idea (the user's words, summarised)

**Human behaviour is a chain of gates, and the AI is where this project makes the difference.**

```
P(yes) = gates (did this person notice it, open it, understand it, and is there no deal-breaker?)
         x the real forest's probability (given all that, would someone like this want the product?)
```

If any gate closes, the answer is no, whatever the forest says: **a 90% forest score is worthless if the
call came the week before payday, or the offer was written in jargon, or the person can't lock money
away.** The forest (real data) answers only the last question. The gates are where people differ.

## 2. Why the AI, and not more algorithms

The algorithms already estimate average behaviour per persona type. The AI adds what they can't:

- **It reads the actual message.** Not a "jargon: yes/no" flag: the real SMS, app notification or call
  script, judged by this person with this education and history. Any wording a marketer writes can be
  tested.
- **It reasons about the moment and the life.** "It's the 27th, my pay hasn't arrived, I'm at work, and
  I'm paying two loans."
- **It handles the new:** a new product, channel or market, which no planted rule covers.
- **It says why**, in words a marketer can act on.

## 3. The persona card ("system prompt"): what a bank could know, nothing hidden

| Part | Source | Badge |
|---|---|---|
| Age, job, marital status, education | Dataset | Real |
| **Housing loan, personal loan, credit default** | Dataset | Real |
| Past contact and outcome | Dataset | Real |
| Income and payday (salary deposits), balance at the moment, app logins | Synthetic layer, observable fields only | Synthetic |
| Message history: what they opened and accepted, by channel and wording | Synthetic history | Synthetic |

**Never in the card:** the hidden traits behind the answer key (financial literacy, trust, liquidity need,
digital habit, active hours). The AI must infer them, as a bank would. A test checks that the card builder
cannot read them.

**Real debts drive relevance:** a customer paying two loans has little to lock away for 12 months, and a
debt-consolidation offer speaks to them directly. The AI decides that from the real fields.

## 4. Where the randomness comes from: sampled moments, decided by the AI

Every customer is different (their own facts and history), and **the same customer isn't consistent**.
For each simulated contact, code samples a **moment** from what the bank knows: the day relative to
payday, the hour the channel sends, the balance that day, and what the person is likely doing. The AI
persona lives that moment and decides, gate by gate:

1. **Noticed and opened?**
2. **Understood** what is offered and its terms?
3. **Deal-breaker?** (can't lock the money, below the minimum, wrong product for me)
4. **Interested?** For term deposits this is shown but not used: the real forest decides the last step.
   For products with no real outcome data (loans), it is the AI's answer, badged AI-inferred.

Many moments per person give that person's **gate-pass rates**. Seeds are fixed, so runs are
reproducible.

## 5. Products

| Product | Real outcome data? | Final step |
|---|---|---|
| **Term deposit** (the dataset's product) | Yes (2008–09 yes/no) | The real forest |
| **Debt consolidation loan**, and later others | No | The AI's "interested", badged AI-inferred; a demonstration |

## 6. Proving it: the AI against the answer key (the headline experiment)

The synthetic world knows each customer's **true** gate probabilities in each moment (the sealed
generator). So the project can ask, and answer with numbers:

> **Can AI personas reproduce human behaviour gates from what a bank knows?**

- Per gate, per type: AI pass rate vs. the true probability, with ranges.
- If the AI is biased (for example, it overestimates understanding), the bias is measured, reported, and
  corrected by calibration, never hidden.
- This is experiments E2 and E7, now the centre of the evidence chapter.

## 6b. v0.2: each gate goes to whoever does it best (approved 2026-11-30)

Pilots v2 and v3 (`reports/pilots/`) and the research (`docs/research/money-behaviour.md`) showed:

| Gate | Owner | Why |
|---|---|---|
| **Read / answer** | **Statistics**: the customer's message history and research-based rates | An AI handed a message can't simulate ignoring it (98% read with a neutral prompt vs. 40–60% in reality) |
| **Understood** | **The AI persona** | Matches the answer key closely (84% vs. 82%; 68% vs. 65%) from the real wording and education |
| **Deal-breaker** | **The AI persona**, research-grounded prompt (v4), then calibrated | Too strict (43% vs. a realistic 55–65%), but partly realistic for indebted and low-income people |
| **Inertia** | Statistics (new gate, labelled assumption) | No per-offer evidence; one probability |
| **Want it** | The real forest (term deposits); the AI, labelled AI-inferred (other products) | Unchanged |

**Persona prompt v4** (from the research): money objections grounded in the person's own situation ("can't spare it" for
indebted, low-income, unemployed, manual-worker and student profiles; most others think in monthly budgets); indebted
personas look at the monthly payment, not the rate; older and less-educated personas are more cautious; the era is
stated (Portugal, 2008–10); otherwise neutral, with no priming towards "no".

**Offers v2** (from the research): the loan shows one option and one example monthly payment, total cost explicit,
aimed at personal-loan holders; the deposit names a goal ("put aside for the holidays"), a low minimum and a visible
premium for lock-in; SMS never contains links ("open the app").

## 6c. How AI personas are validated (user decision, 2026-11-30; pre-registered before pilot v5)

**Evidence-backed gates plus a score gate.** The synthetic answer key is our own assumption; where it isn't backed by
evidence, matching it proves nothing. So:

- **Scorecard v1** (`reports/pilots/ai-gates-v4/scorecard.py`), 1–100, weights fixed now:
  reliability 20 (well-formed answers that keep the gate order), grounding 15 (reasons cite the person's own facts;
  nothing invented), **evidence-backed accuracy 35** (balance below the minimum means no; customers not paying two loans
  don't want consolidation; customers who do are clearly more interested), discrimination 15 (correlation with the
  answer key's affordability across customers), agreement with the unproven parts of the key 15 (comprehension, per
  offer, labelled as an assumption).
- **The gate:** personas go into the product only with **total ≥ 85 and evidence-backed accuracy ≥ 90**, measured on
  **held-out customers and moments** that no prompt was tuned on (a new seed for both).
- **Rerun on every change** to the persona prompt, the answer format or the model.
- Comprehension against the answer key is always reported **labelled as an unproven assumption**, never as truth, and
  the AI is not calibrated towards it. Real proof needs a real marketing pilot (backlog).
- Pilot v4 scored 82.1 (evidence-backed accuracy 97.5) on the tuning set; it would not pass.

## 6d. Gate v2 (user decision F5, 2026-11-30; pre-registered before pilot v6)

Gate v1 (≥ 85 total, ≥ 90 evidence) failed on held-out pilot v5 (79.4; 95% range 72–85) and stays on record. Its flaw:
one number from 15 customers, and no baseline. Gate v2 judges the **next** held-out run only:

- **Baseline:** the rules a bank's marketer would write today, from bank-visible facts, deliberately **not** using the
  answer key's formulas: deposit is understood if plain, or if jargon and the customer has a university degree or a
  professional course; deposit is refused if the balance is below the minimum, otherwise wanted; consolidation is
  understood, refused by customers with no loan, wanted by anyone with a loan.
- **Pass:** the AI's total beats the baseline's by **≥ 10 points**, and the 95% range of that difference (customer
  bootstrap, 1,000 resamples) lies **above 0**; and the lower end of the AI's evidence-backed accuracy range is **≥ 80**.
- **Sample:** 30 held-out customers (20 typical members of the persona types + 10 paying two loans), 8 moments each.
- Every number is reported with its 95% range.

## 6e. Pilot v7 and gate v3 (pre-registered 2026-11-30, before any v7 result)

World v0.9 adds the caution tier and synthetic CRM notes (spec amendment v0.8). Pilot v7 has two parts, both on
held-out customers never used before.

**Part A, the persona's decisions (gate v2, unchanged rule).** Persona card v6 = card v5 + the persona's *visible*
caution tier ("You are cautious with money…") + its CRM notes, framed as the bank's records of recent contacts. Same
offers, 30 customers (20 typical + 10 with two or more debts), 8 moments, scored against the marketer baseline exactly
as gate v2 (§6d): AI total − baseline total ≥ 10 with the 95% range above 0, and the lower end of the AI's evidence range
≥ 80.

**Part B, reading the notes (gate v3, new).** An *analyst* prompt (not a persona) reads one customer's bank-visible
facts and CRM notes and labels two things a bank's structured data can't show:
1. **Upcoming expense** (yes/no): the hidden liquidity need > 0.6, the cause of the 12-month lock-in deal-breaker.
2. **Caution tier** (5 levels): the hidden tier, including its individual noise.

"Why short" is **not** scored: its truth is a formula of bank-visible fields, so a rule reproduces it exactly (§9 of the
strategy).

**Two baselines, fixed now:**
- *Structured rules:* the visible caution tier (computed without noise) for the tier; "no upcoming expense" for
  everyone (structured data has no signal for it).
- *Keyword rules:* the structured rules, plus generic banking-risk keywords in the notes, case-insensitive. A note with
  any of *repair, wedding, withdraw, car, roof, transfer clears* marks an upcoming expense; *guarantee, keep cash,
  can't withdraw, confirm a call* moves the tier one step more cautious; *better rate, savings goal, higher-rate,
  options* one step more open. The list is published here before the test; it was written as generic vocabulary, and
  the judge also wrote the note templates, which is disclosed.

**Score:** macro-F1 per label against the hidden truth, averaged over the two labels; 95% ranges by customer
bootstrap (1,000 resamples). **Sample:** 100 held-out customers, one analyst call each.

**Gate v3 passes** when the AI's average macro-F1 beats the **keyword** baseline by **≥ 5 points** with the 95% range of
the difference above 0. Beating only the structured rules is reported but doesn't pass: the point is whether the AI
reads text better than keywords do.

## 6f. How the AI layer is judged from now on (user, 2026-11-30)

The random forest gives the static historical starting point; **an AI persona for every customer adds the layer of
behavioural complexity** (context, background, the moment). Without real data on that layer, we **compare but never
call a winner**: results against rules or the synthetic answer key are descriptions, not verdicts (the gate results
above stay on record as such). The one real benchmark is **2010**, used once at the end (E8 to be amended, before
opening 2010, to include "forest + AI persona layer"). Work proceeds in **refinement rounds**: add complexity → sanity
checks (hard facts, directions backed by real data or research, coherence) → describe differences with examples.

## 6g. Refinement R1: memory across contacts

**Grounding in the real data (2008–09, association, not proven cause):** within a campaign, more calls go with fewer
yes (mass campaigns: 6.9% at one call, 4.6% at 6–10, 2.8% at 11+): **fatigue**. Across past campaigns, more previous
contacts go with far more yes (8% none, 16% one, 33% two, 51% three or more): **relationship**.

**What changes in the persona:** a contact log in its prompt: the recent offers of this campaign, each with the
persona's own previous reaction and reason, plus its longer relationship with the bank (earlier campaigns, real field).

**Simulation:** the same offer three times in one campaign, about a week apart, with memory vs. without memory,
20 held-out customers, two offers.

**Sanity checks (descriptive):** acceptance falls across repeated contacts with memory; customers with earlier
successful campaigns are warmer; a "not before payday" refusal can turn when the moment changes; the persona refers to
the earlier contacts correctly; hard facts still hold. Shown beside the forest, whose probability is the same for every
contact.

## 7. The pilot (first, before any product code)

3 real customers × 3 offers × 5 moments = 45 AI decisions, with the loaded Qwen3.6-27B.

| Customer | Who (real fields) |
|---|---|
| #155 | 36, blue-collar, married, 9 years of school, **housing loan and personal loan**, paid on the 28th |
| #736 | 56, retired, married, 4 years of school, no loans, pension on the 8th |
| #14430 | 25, manager, single, university degree, no loans, high income, active in the app |

| Offer | Channel | Answer key? |
|---|---|---|
| Term deposit, plain words, 3 months, 2.0% | SMS | Yes |
| Term deposit, jargon, 12 months, 3.0% | Phone call | Yes |
| Debt consolidation loan | App | No (relevance demo) |

**It measures:** seconds per decision (sets the budget); whether answers are valid and consistent;
whether the persona reacts to its real situation (the indebted customer welcomes consolidation and turns
down locking money away); and the first, rough AI-vs-truth comparison (5 moments is far too few for a
verdict; it shows the direction).

## 8. How it scales (after the pilot)

The AI decides for a sample of real customers per type (size set by the pilot's speed); their measured
gate rates feed the 200-futures engine (badged AI-inferred); the real forest decides the final yes. The
site ships the recorded runs; `make live` lets an interviewer type any offer and watch personas react.

## 9. What changes elsewhere (after approval)

- **The engine's decision B:** expected value = gate-pass rate × forest probability × value − cost.
- **The synthetic history** also logs gate outcomes (as a bank's call-centre objection codes would), so
  type-level gate rates can be estimated without the AI and compared with it.
- **Plan:** the persona-card work (M5) starts with this pilot, right after M1.

## Backlog

- **Persona model bake-off** (user, 2026-11-30): Qwen3.6-27B runs at ~25 tokens/s here. Compare it with lighter
  mixture-of-experts models already installed (Qwen3.6-35B-A3B, Gemma-4-26B-A4B) on the same pilot: accuracy
  against the answer key, gate-rule violations and invented facts first, then speed. Loading models needs
  ReelSaver idle and the user's OK.

- **Competitor benchmarking** (user, 2026-11-30): put the same customers in front of competing offers
  (other banks' deposits and loans) and see whom each bank would win, and why.

- **Phase 2: fast feedback on message changes** (user, 2026-12-01; **after this project is finished**, in its own
  repository). A full persona run takes about a day (E8: 12,348 decisions at ~6–7 s each; four requests at once
  barely helped, the GPU is the limit). Goal: change a message or offer and see the reaction in minutes. Order:
  1. **Quick-compare mode**, no training: a paired design (same customers, moments and seeds; only the message
     differs), a stratified sample per type sized by a power check, the card first so the model can reuse it from
     its prompt cache, and the structured answer only for fast iterations.
  2. **The model bake-off above**, for a possible 2–4× from the faster installed models.
  3. **A small fast model** (3–4B, LoRA/QLoRA, MLX) for quick checks, with Qwen3.6-27B confirming promising changes on paired samples.
     It needs varied offers and messages in its training data, clean answers only, and a customer-ID holdout fixed
     before training. It is distillation, so it never claims real-world accuracy.
