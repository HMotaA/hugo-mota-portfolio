# Rejection map: why personas refuse, and which lever answers it

Every refusal from pilots v4–v7 and R1: **2058** decisions where a persona didn't understand, had a deal-breaker, or wasn't interested. The local model (Qwen3.6-27B) sorted each persona's own words into one of 12 fixed themes; the judge hand-checked a random sample of 40. **Descriptive only**: these are AI personas on a synthetic background, not real customers, and no winner is called. Script: `rejection_map.py`; aggregation: `aggregate.py`.

## Hand check (judge, 40 random rows, `check_sample.csv`)

- **35 of 40** themes agree with the persona's words, or are an acceptable reading where the refusal gives two reasons
  (e.g. jargon *and* cash before payday, sorted as either).
- **3 clearly wrong:** payday cash plus penalties sorted as distrust/scam; "2% isn't worth moving my buffer" sorted as
  can't afford (should be low value); a "EUR 100 a month" misreading sorted as not interested.
- **2 borderline:** a before-payday cash refusal sorted as lock-in; "EUR 440 until payday" sorted as can't afford.
- **The blur is between the three "money right now" themes** (cash timing, lock-in, can't afford): the personas often
  give all three at once. Read them together as one family (below) as well as apart.
- One sampled answer is in Portuguese (a known issue of the AI layer).


## All refusals, by theme, with the lever that would answer it

| theme | refusals | % | lever |
|---|---|---|---|
| cash_timing | 519 | 25 | send just after payday |
| lock_in | 419 | 20 | shorter term, easy access, or a visible premium for locking |
| not_relevant | 305 | 15 | target only customers it applies to |
| cant_afford | 257 | 12 | lower the minimum, or target customers with savings |
| not_understood | 254 | 12 | plain wording; one clear example |
| distrust_scam | 106 | 5 | known channel, no links, say how to verify it's the bank |
| low_value | 61 | 3 | higher rate or clearer benefit |
| not_interested | 55 | 3 | different product or segment |
| debt_first | 41 | 2 | offer debt help first (consolidation) before savings |
| wrong_channel_moment | 25 | 1 | change the channel or the hour |
| minimum_too_high | 12 | 1 | lower the minimum amount |
| contacted_too_often | 4 | 0 | cap contact frequency; space contacts out |

## By family (the hand check's reading)

| family | refusals | % |
|---|---|---|
| money right now | 1207 | 59 |
| offer doesn't fit | 462 | 22 |
| the message | 389 | 19 |

## By message

| offer | refusals | top themes (% of the group's refusals) |
|---|---|---|
| Jargon savings call | 719 | lock_in 35%; not_understood 32%; cash_timing 19%; cant_afford 6% |
| Loan consolidation, app | 525 | not_relevant 56%; distrust_scam 13%; cash_timing 8%; low_value 5% |
| Plain savings SMS | 708 | cash_timing 42%; cant_afford 25%; lock_in 17%; low_value 4% |
| Plain savings call | 106 | cash_timing 43%; lock_in 36%; cant_afford 10%; not_understood 3% |

## By the stage where the persona stopped

| stage | refusals | top themes (% of the group's refusals) |
|---|---|---|
| deal_breaker | 1393 | cash_timing 31%; lock_in 22%; not_relevant 19%; cant_afford 16% |
| not_interested | 181 | not_interested 22%; lock_in 19%; not_relevant 16%; low_value 13% |
| not_understood | 484 | not_understood 52%; lock_in 17%; cash_timing 15%; distrust_scam 6% |

## By visible caution tier

797 refusals carry this field.

| tier | refusals | top themes (% of the group's refusals) |
|---|---|---|
| balanced | 404 | cash_timing 31%; lock_in 21%; cant_afford 20%; not_relevant 10% |
| cautious | 66 | cant_afford 24%; not_understood 20%; lock_in 18%; cash_timing 17% |
| impulsive | 25 | lock_in 36%; not_relevant 24%; cash_timing 20%; not_understood 12% |
| open | 279 | cash_timing 28%; lock_in 27%; not_relevant 18%; not_understood 15% |
| ultra cautious | 23 | not_understood 39%; distrust_scam 26%; cash_timing 13%; lock_in 9% |

## By why money is short (card v6 only)

1190 refusals carry this field.

| why_short | refusals | top themes (% of the group's refusals) |
|---|---|---|
| behavioural | 38 | lock_in 24%; not_relevant 21%; cash_timing 18%; cant_afford 11% |
| both | 44 | cash_timing 36%; cant_afford 18%; not_relevant 14%; not_understood 14% |
| none | 890 | lock_in 24%; cash_timing 23%; not_relevant 17%; not_understood 13% |
| structural | 218 | cash_timing 25%; cant_afford 21%; lock_in 15%; not_relevant 14% |

## By two or more debts

1845 refusals carry this field.

| two_debts | refusals | top themes (% of the group's refusals) |
|---|---|---|
| False | 1089 | not_relevant 25%; cash_timing 20%; lock_in 19%; not_understood 15% |
| True | 756 | cash_timing 29%; lock_in 19%; cant_afford 16%; not_understood 11% |

## By days since pay

1919 refusals carry this field.

| timing | refusals | top themes (% of the group's refusals) |
|---|---|---|
| 0–7 days after pay | 905 | lock_in 24%; cash_timing 17%; not_relevant 17%; not_understood 14% |
| 22+ days (before payday) | 1014 | cash_timing 36%; lock_in 16%; not_relevant 13%; cant_afford 12% |

## Reading it

- A theme is what the persona *said*, not a measured cause. The share depends on which messages and moments the pilots sent (many moments sit just before payday by design).
- Levers are hypotheses to test in the simulator (chapter 5) and, ultimately, a real pilot.
- **Timing moves the reason, it doesn't remove it:** cash timing is the most-cited reason just before payday, and still cited in the week after pay, where lock-in takes the lead (tables above). Sending after payday is one lever; a shorter or more flexible term is the next.
- **The loan offer mostly fails on relevance**, not on wording: most of its refusals say it doesn't apply (fewer than two debts). Targeting answers that, not copy.
