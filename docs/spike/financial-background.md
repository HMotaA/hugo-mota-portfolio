# Financial background: who is short of money, and why (strategy draft v0.1)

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
