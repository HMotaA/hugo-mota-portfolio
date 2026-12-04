# Phase 2 outline: a reusable synthetic-customer tool with fast feedback

| | |
|---|---|
| Status | **Idea, parked.** Starts only **after Customer Behavior Lab is finished**, in its own repository |
| Decided | 2026-12-01, with the user (goal, stress test, reuse argument, outline) |
| Depends on | Opening 2010 (E8): if the AI persona layer adds nothing or hurts, revisit before building |

All time and speed figures below are **rough estimates to measure**, not results.

## Why

A full persona run takes about a day (E8: 12,348 decisions at about 6–7 s each on Qwen3.6-27B; four requests at
once barely helped, because the GPU is the limit). Changing a message and waiting a day kills iteration.

**User and job:** a product or marketing team checks a message, offer or feature with synthetic customers
*before* paying for a real test, and gets an answer in minutes.

**Success measures:**
1. Time to feedback per comparison.
2. Agreement with the big model on **which message wins** (and the effect per customer type).
3. Agreement with **real data** wherever it exists.

## Reuse across products (user's argument, accepted with conditions)

The persona card describes a person, and the answer chain (understood → deal-breaker → interested → why) fits any
offer. So the engine can serve other products, if the personas are well made. Conditions:
- **Modular card:** a core (who, literacy, habits, caution, notes) plus domain modules (money, telecom, health…).
  Today's card is banking-shaped; redesign it before any training.
- **Real check per domain** before any decision uses its answers; otherwise label it "unvalidated in this domain".
- A big general model already handles new products by reading the card; a LoRA trained on one domain would
  *narrow* it. A LoRA is only reusable as a **persona-fidelity adapter** (stay in character, use the card's facts,
  invent nothing, respect literacy and caution, English, a consistent chain) trained on **several** product types.

## Outline (most important first)

1. **More real anchors than 2010.** Public datasets where real people accepted or rejected real offers, each
   treated like 2010 (rules locked first, opened once). Candidates to check for licence and fit: the UCI in-vehicle
   coupon dataset; an insurance cross-sell dataset.
2. **Persona-quality test suite** (the core asset): one command scores any engine (big model, faster model,
   untrained small model, tiny predictor, LoRA) on:
   - consistency (same situation → same kind of answer);
   - sensitivity (changes that matter move the answer);
   - invariance (irrelevant changes, such as a name, don't);
   - fairness (people identical but for gender, age or job answer comparably unless the card explains a difference);
   - faithfulness (no invented facts; answers match the card's literacy and money);
   - winner agreement on **message types never seen in training** (hold out whole families, e.g. all SMS).
3. **Known human-behaviour tests:** framing, defaults, present bias, jargon lowering understanding, lock-in
   aversion. Extends the spike's known-effects check (B-007).
4. **Manipulation guardrail:** if a variant raises interest mainly among vulnerable personas (low literacy,
   revolving debt, late payments) while understanding falls, the tool warns instead of celebrating.
5. **Workflow:** screen many variants fast, shortlist, confirm with the big model on a paired sample with
   uncertainty; a built-in sample-size check; a "why" view of which objections changed for which types
   (the rejection map's 12 themes).
6. **Modular persona card**, versioned and fingerprinted as in E8.
7. **Signature moment:** a message editor; customer types react live in their type colours with reasons; one
   button sends the best variant to the big model; the guardrail warning shows on screen.
8. **Optional human check:** the same 20–30 scenarios with 15–30 real people (costs money or favours; user's call).
9. **Operations:** local only, reproducible (seeds and fingerprints), coexists with ReelSaver, versioned results.

Keep-five if scope must shrink: 1, 2, 4, 5, 7.

## Engines and the LoRA decision

Order:
1. **Quick-compare mode**, no training: paired design (same customers, moments and seeds; only the message
   differs), stratified sample per type sized by a power check, card first for prompt-cache reuse, structured answer
   only for fast iterations. Estimate: about 1–2 h per comparison at today's speed.
2. **Model bake-off** of the faster installed models (Qwen3.6-35B-A3B, Gemma-4-26B-A4B); maybe 2–4× faster.
3. **Baselines:** an untrained small model (3–4B) given the same card, and a tiny predictor (card features +
   message embedding → gate pass) trained on the big model's answers.
4. **LoRA/QLoRA small model (MLX) only if all of these hold:**
   - 2010 shows the AI layer is worth copying;
   - steps 1–2 still leave comparisons too slow for the iteration volume;
   - the baselines fail winner agreement on unseen message types, and the LoRA clearly closes the gap.
   Training data: the big model's answers across varied offers and messages (rate, lock-in, channel, wording,
   timing, clarity) and several product types, clean answers only, a holdout of customers and message families
   fixed before training. It copies the big model, so it never claims real-world accuracy.

Stress-test risks to keep in view: a fast but wrong small model leads to tuning messages to its quirks; the
upfront data cost (perhaps 1–2 days of big-model answers) and retraining for new message kinds; small models read
jargon less well, which skews "didn't understand"; loss of answer variety; stereotypes amplified by job and
education. "We measured and chose the simpler tool" is an acceptable, even strong, outcome.
