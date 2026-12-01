# Refinement R1: memory across contacts, described

20 held-out customers × 2 offers (plain savings SMS, plain savings call) × 3 contacts (planned about a week apart; the dates did not follow, see section 5) × 2 conditions (the persona remembers its earlier contacts and reactions / it doesn't; same moments) = 240 decisions. Persona card v6 plus one line on the customer's real history with earlier campaigns. World v0.9, local model Qwen3.6-27B. Contact 1 is at a random payday timing, contact 2 at the other, contact 3 back at the first. Design: `docs/spike/ai-persona-gates.md` §6g; script: `r1_memory.py`.

## What it shows (descriptive)

- **With memory, personas hold their position.** They repeat their earlier refusal and its reason ("I already said no because…"); more series give the same kind of answer at all three contacts, and fewer refusals turn when the payday timing changes (sections 3–4). Without memory, each contact is a fresh decision and the timing moves answers more.
- **Interest is lower with memory and lowest at contact 3** (section 1). That points the same way as the real-data fatigue association, but contact 3 repeated contact 1's date, so part of it may be the confusing timeline rather than fatigue. Not separable in this run.
- **Recall is correct in substance**; dates are not (section 4).
- **Relationship with the bank: not described**: no sampled customer had an earlier campaign (section 2).
- **Hard facts hold** apart from the known 'every month' misreading (section 5).

**Descriptive only.** No winner is called and the synthetic answer key is not used. The forest's probability is shown beside the personas; it is the same for every contact by construction.

## 1. Across the three contacts (fatigue)

Interested, % of decisions. Real-data grounding (association, not cause): within a 2008–09 campaign, more calls go with fewer yes (6.9% at one call, 4.6% at 6–10).

| cond | contact 1 | contact 2 | contact 3 |
|---|---|---|---|
| with memory | 10 | 10 | 5 |
| without memory | 12 | 18 | 12 |

By message:

| offer | cond | contact 1 | contact 2 | contact 3 |
|---|---|---|---|---|
| TD-goal-3m-sms | memory | 10 | 5 | 5 |
| TD-goal-3m-sms | no_memory | 10 | 25 | 10 |
| TD-plain-3m-call | memory | 10 | 15 | 5 |
| TD-plain-3m-call | no_memory | 15 | 10 | 15 |

Forest, mean over these 20 customers: **7.9%** at every contact.

All outcomes, % of decisions:

| cond | contact | deal_breaker | interested | not_interested | not_understood |
|---|---|---|---|---|---|
| memory | 1 | 78.0 | 10.0 | 8.0 | 5.0 |
| memory | 2 | 85.0 | 10.0 | 2.0 | 2.0 |
| memory | 3 | 92.0 | 5.0 | 2.0 | 0.0 |
| no_memory | 1 | 85.0 | 12.0 | 2.0 | 0.0 |
| no_memory | 2 | 75.0 | 18.0 | 8.0 | 0.0 |
| no_memory | 3 | 75.0 | 12.0 | 12.0 | 0.0 |

## 2. Earlier campaigns (relationship)

Real-data grounding: across 2008–09, customers contacted in earlier campaigns said yes far more often (8% none, 16% one, 33% two, 51% three or more).

**Not described: all 20 sampled customers are 'never contacted'** (in the real data about 14% of customers had an earlier campaign). The random sample happened to contain none, so 'warmer after an earlier yes' cannot be seen here. To test it, sample customers stratified by earlier outcome (a later round or the E8 run). The forest gives these customers 7.9% on average.

## 3. Payday flips

A deal-breaker at one contact (any reason; most are cash before payday), followed by a different answer when the next contact falls at the other payday timing.

| cond | frm | then | flips |
|---|---|---|---|
| memory | after_payday | interested | 1 |
| memory | after_payday | not_understood | 1 |
| memory | before_payday | not_interested | 1 |
| no_memory | after_payday | not_interested | 2 |
| no_memory | before_payday | interested | 9 |
| no_memory | before_payday | not_interested | 5 |

Examples (with memory):

- TD-plain-3m-call, after_payday → before_payday:
  > The offer makes sense for parking idle cash, but locking 300 euros away goes against my habit of keeping an emergency buffer. Since I get paid late in the month and have loan payments, liquidity is more important to me than a small 2% return.
  >
  > → It's a low-commitment amount that doesn't threaten my emergency buffer. With 25 days until payday, I can spare the cash without liquidity stress.
- TD-goal-3m-sms, before_payday → after_payday:
  > The offer is clear: save 100€ for 3 months at 2% interest. I am already short on cash before my salary arrives tomorrow, so locking away money is not feasible right now.
  >
  > → I paid my salary two days ago, so I am not short on cash like last time. The 2% interest is low and locking money away for three months restricts my liquidity unnecessarily.
- TD-plain-3m-call, after_payday → before_payday:
  > The terms are clear: 3 months, 2% interest, no fees. I have the funds but won't lock them away since my car needs repair soon.
  >
  > → It's Friday the 23rd, but I already said no on Wednesday the 28th because of car repairs. This timeline is confusing, so I'm hanging up.

Customer × message × condition series that gave the same kind of answer at all three contacts: **51 of 80** (with memory 30, without 21).

## 4. Recall: does the persona refer to its earlier contacts?

| cond | thoughts that mention earlier contacts, % |
|---|---|
| memory | 22 |
| no_memory | 0 |

Keyword screen; 'without memory' gives its false-positive floor (0). **Hand-checked: all matches with memory (18) refer correctly to the persona's own earlier answer and its reason.** The timing they give is not reliable ("last week", "twice this week") because the contact dates were not in order (section 5). Examples:

> contact 2, TD-plain-3m-call: It's another offer to lock away 100 euros. I have only 150 left and payday is in one day, so I cannot risk locking cash.

> contact 2, TD-goal-3m-sms: I paid my salary two days ago, so I am not short on cash like last time. The 2% interest is low and locking money away for three months restricts my liquidity unnecessarily.

> contact 2, TD-plain-3m-call: It's Friday the 23rd, but I already said no on Wednesday the 28th because of car repairs. This timeline is confusing, so I'm hanging up.

> contact 3, TD-plain-3m-call: The timeline is messed up; I already said no to this on Wednesday 28th due to car repairs. This call feels like a mistake or repetition, so I'm not interested.

> contact 3, TD-goal-3m-sms: I see it's a savings offer, but I already said no because 100 euros is too much for my budget.

## 5. Hard facts and sanity checks

- **Contacts not in date order** (a later contact dated on or before an earlier one): **40 of 40** customer × message series. Contact 3 repeats contact 1's exact date in **40 of 40**, and contact 2 is earlier than contact 1 whenever contact 1 falls after payday. Cause: the script fixes one month per series and takes each date from the payday timing alone, so the planned 'about a week apart' never happened. Personas that remember notice it ("this timeline is confusing"), which also colours the fatigue numbers in section 1. **A design flaw in R1**, to fix (dates strictly increasing, about a week apart) before the E8 runner reuses the memory log.
- Answers not in English: **0** of 240
- Savings message read as a monthly payment (keyword screen): **19**
- Gate-chain violations repaired in code: **2**
- Seconds per decision: median 7, with memory 7, without 6

