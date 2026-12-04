# Financial background: who is short of money, and why (strategy v0.2)

| | |
|---|---|
| Status | **Approved by the user on 2026-11-30 (F1–F5 as recommended).** Formulas: generator spec section 18 (amendment v0.7); gate v2: AI-persona design §6d |
| Date | 2026-11-30 |
| Why | Held-out pilot v5 showed the AI personas rank customers' affordability poorly (discrimination 44; a perfect persona would score about 83). The persona card gives only half a money picture. The user: give each person a coherent financial background, add credit cards and payment behaviour to both the persona and the answer key, and separate being short because of **low income** from being short because of **irresponsible credit use**, with financial literacy as the thread |

## 1. The idea

Two people can both be short of money before payday for opposite reasons:

| Cause | Who | What helps them | How they react to offers |
|---|---|---|---|
| **Structural squeeze** | Earns too little for their obligations (rent, loans, a family); careful with money | A smaller monthly payment | Rejects deposits for real lack of money; welcomes consolidation that lowers the payment |
| **Behavioural overspending** | Earns enough, but carries a credit-card balance and pays late; low financial literacy, present bias | Simpler products, help with discipline | May accept consolidation, then run the card up again (research: balances return within 3–18 months); rejects deposits ("can't spare it"), though the money exists on paper |

**Financial literacy is the thread:** it comes from who the person is (education, job, age, income) and shows in what
they do (card use, late payments, how they handled jargon-heavy messages).

## 2. The person's financial life (synthetic layer, generated from the real fields)

Every new attribute is generated from the real dataset fields (age, job, education, marital status, housing loan,
personal loan, credit default) so each person is coherent. Sources where they exist, otherwise labelled assumptions.

| Attribute | Driven by | Real or synthetic | Visible to a bank? |
|---|---|---|---|
| **Financial literacy** (hidden truth, 0–1) | education, **job** (new), age, income, noise | Synthetic | No; the persona gets an *inferred* level (section 3) |
| Income and pay calendar | job (Eurostat pay, pensions), as today | Synthetic | Yes (salary deposits) |
| **Monthly loan payments** | housing loan, personal loan (real), income | Synthetic amounts on real flags | Yes (direct debits) |
| **Structural squeeze** (obligations ÷ income) | income, loan payments, marital status | Synthetic | Partly (the bank sees its own loans) |
| **Credit card** (yes/no) | age, income, job | Synthetic, **assumption** (no PT source found) | Yes (its own cards) |
| **Revolving balance** (carries a balance month to month) and **card utilisation** | literacy (low → more), age (young → more present bias), income | Synthetic, **assumption**; research: consolidation takers run ~70% utilisation (US) | Yes |
| **Late payments** in the last 12 months | revolving and literacy (behavioural) **and** squeeze (structural); **real `default` field anchors it**: default = yes/unknown means more late payments | Synthetic on a real anchor | Yes |
| Savings buffer (months) | income, age, loans, default (as today) **plus** squeeze (less) and overspending (less) | Synthetic | Yes (savings accounts) |
| Liquidity need (an upcoming expense) | as today | Synthetic | **No**; stays hidden, so some uncertainty is real |
| **Why short** (hidden label: none / structural / behavioural / both) | derived from the above | Synthetic | No; the persona must work it out |

## 3. The persona card ("system prompt")

Gains a money section built only from what a bank can see: income and how regular it is; monthly loan payments;
savings in months of expenses; credit card, whether a balance is carried, and late payments in the last 12 months;
the real default flag. Plus an **inferred literacy** line ("you're comfortable with financial terms" / "bank jargon
often confuses you"), computed by a published rule from bank-visible facts only: education, job, age, and behaviour
(late payments, revolving, how jargon-heavy messages fared in the history). The hidden literacy and "why short" are
never shown; the AI must reason its way there, and the scorecard checks whether it does.

## 4. The answer key (sealed generator) learns the same story

- **Fit (money gate) on deposits:** lowered by squeeze and by overspending through the savings buffer, and by recent
  late payments; the existing below-minimum and lock-in rules stay.
- **A new answer key for debt consolidation** (today it has none): relevant to people with two or more debts
  (counting a revolving card); interest rises with squeeze (they want the lower payment) and with overspending.
  This turns the loan offer from a demonstration into a scored product.
- **Comprehension:** literacy, now including job, drives jargon understanding as today (P2).

## 5. What it lets the product show (the story)

- "Two customers, both short before payday: one earns too little, one overspends on the card. The algorithm sees the
  same 'low balance'; the AI personas tell them apart, and the right offer differs."
- The simulator can rank whom to contact for a deposit (the careful, solvent) versus consolidation (the squeezed),
  with reasons.

## 6. How it's validated

- New planted pattern **P7**: behavioural overspenders accept consolidation more than squeezed customers of the same
  income, but reject deposits even with the same balance. A recoverability check like the others.
- The scorecard gains evidence checks: deposits refused when squeeze is high; consolidation of interest only to
  people with two or more debts. Discrimination now has the inputs it needs.
- Every generator check must still pass; the leak alarm must stay quiet (no synthetic attribute may improve
  prediction of the real 2008–09 yes/no).

## 7. Decisions for the user

| # | Question | Recommendation |
|---|---|---|
| F1 | Add the attributes in section 2, generated from the real fields, labelled by source | Approve |
| F2 | The persona sees only bank-visible facts plus an inferred literacy (section 3); hidden literacy and "why short" stay hidden | Approve |
| F3 | The answer key learns the same story, including a new key for debt consolidation (section 4) | Approve |
| F4 | New planted pattern P7 and the new scorecard checks (section 6) | Approve |
| F5 | The validation gate for the next held-out run: keep gate v1 (≥ 85 total, ≥ 90 evidence) or gate v2 (beat a rule-based persona by ≥ 10 points, with ranges) | **Gate v2**, decided before the run |


## 8. v0.2: the caution tier (user, 2026-11-30, after held-out pilot v6)

Pilot v6 (`reports/pilots/ai-gates-v6-gate-v2/`) failed gate v2: the AI refused deposits for money reasons far too often
(29% passed vs about 56% in the answer key and 55–65% in the research) and the same for everyone, so it barely told
customers apart. The user: give each persona a **caution tier**, from **who they are** (generation and persona type)
**and how they behave**. A senior is ultra cautious; a Gen Z big spender is not.

**Caution score** (higher = more cautious; directions from the research, values **assumptions**):

| Layer | Term |
|---|---|
| Generation (risk tolerance falls with age, mostly after 45–60; crisis cohorts stay cautious) | under 25 −1.0 · 25–34 −0.5 · 35–44 0 · 45–54 +0.4 · 55–64 +0.8 · 65+ +1.4 |
| Persona type, from its defining real fields | retired +0.4 · blue-collar or housemaid aged 45+ +0.2 · single graduates under 35 −0.2 |
| Big spender (revolving, card utilisation > 50%) | −0.8 |
| Previous campaign success (real field) | −0.6 (corrected: the history term was circular; see spec §19) |
| Almost no savings (< 0.5 months) | +0.3 |
| Two or more late payments (stress) | +0.3 |
| Individual noise (answer key only; new random stream) | +0.4·ε |

**Tiers:** ≤ −1.0 impulsive · ≤ −0.3 open · ≤ 0.4 balanced · ≤ 1.2 cautious · above: ultra cautious.

- **Persona card:** one line with the tier, computed **without the noise** from bank-visible facts only (the persona
  knows its temperament as a bank would infer it, not its hidden truth).
- **Answer key:** deposit fit and the decision fall with caution; consolidation interest falls with caution but the
  relevance rule stays (no second debt, no interest).
- **Hard limit:** a balance below the minimum is always a no, whatever the tier.
- **Expected effect:** the population's refusal level lands in the research range through who the people are, and
  customers differ, which is where the AI scored weakest.

## 9. An honest correction: where the AI can really beat rules

The earlier proposal to test the AI on diagnosing *why* someone is short is **circular as defined**: the hidden "why
short" label is computed from facts a bank can see (savings, debt-to-income, income, revolving, late payments), so a
rule reproduces it exactly and the AI can't win. The same is true wherever the truth is a formula of structured fields.

**Where language models genuinely beat rules is unstructured text.** A bank holds plenty: call-centre notes, complaint
messages, chat logs ("customer said her hours were cut", "asked twice about raising the card limit"). Proposal for the
user's decision: give each customer a few **synthetic CRM notes**, written from their hidden situation with realistic
noise and ambiguity (some notes say nothing useful, some mislead). The AI reads them; rules can't, beyond keyword
matching. Then "why short", caution and relevance depend partly on information only text carries, and the test of the
AI against a keyword baseline is fair. That is where the AI's time to shine is real and provable.

**Decision (user, 2026-11-30): add synthetic CRM notes, aligned with the project's principles:** bank-held information
only (hidden traits stay hidden); labelled Synthetic, each note with a source column naming the hidden fact behind it;
template-based with many paraphrases from a seeded stream, **not written by an AI** (an AI reading another AI's text
would get an unfair style advantage); realistic noise (many uninformative notes, some ambiguous, a few misleading);
the leak alarm must stay quiet; the AI is compared with a published keyword baseline, pre-registered, on a fresh
held-out set; the caution tier and the below-minimum hard limit apply as agreed.

## 10. Build order (v0.2)

1. Generator spec amendment v0.8: caution formulas (section 8) and the CRM-note templates, written before any code.
2. Reference implementation; population checks (tier shares by age; notes per customer; share informative).
3. Coder briefs, one file each, exact code; regenerate world v0.9; every check and the leak alarm.
4. Persona card v6 (tier line, notes) and the keyword baseline; gate v3 pre-registered.
5. Held-out pilot v7.
