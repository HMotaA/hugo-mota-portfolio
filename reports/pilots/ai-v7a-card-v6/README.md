# Pilot v7 Part A: persona card v6 (caution tier + CRM notes), described

Held-out: 30 customers (20 typical members of the types, 10 with two or more debts) x 3 messages x 8 moments = 720 decisions, world v0.9, local model Qwen3.6-27B. **Descriptive only**: no winner is called, and the synthetic answer key is our own assumption. Pilot v6 (card v5, a different 30 customers) is shown for context, not as a test.

## Outcomes by message (% of decisions)

**v7a (card v6)**

| offer | deal_breaker | interested | not_interested | not_understood |
|---|---|---|---|---|
| LOAN-one-option-app | 58.0 | 31.0 | 6.0 | 5.0 |
| TD-goal-3m-sms | 67.0 | 25.0 | 7.0 | 1.0 |
| TD-jargon-12m-call | 43.0 | 0.0 | 0.0 | 56.0 |

**v6 (card v5)**

| offer | deal_breaker | interested | not_interested | not_understood |
|---|---|---|---|---|
| LOAN-one-option-app | 53.0 | 32.0 | 7.0 | 8.0 |
| TD-goal-3m-sms | 69.0 | 15.0 | 12.0 | 3.0 |
| TD-jargon-12m-call | 47.0 | 0.0 | 1.0 | 52.0 |

## Interested by visible caution tier (the two savings messages)

| tier | interested % |
|---|---|
| balanced | 8 |
| cautious | 0 |
| impulsive | 44 |
| open | 15 |
| ultra cautious | 6 |

## Loan consolidation: does it reach the people it applies to?

| debts | interested % |
|---|---|
| fewer than two | 24 |
| two or more debts | 42 |

## Each customer answers in their own way

59 of 90 customer x message pairs gave more than one kind of answer across the 8 moments.

## Sanity checks (inputs to the next refinement round)

- Answers not in English: **7** of 720
- 'Interested' while the thought argues against it (keyword screen, to hand-check): **41**
- Savings SMS read as a monthly payment (keyword screen): **15**
- Gate-chain violations repaired in code: **48**

Examples from the contradiction screen:

> It's a simple savings offer for the holidays, which I can afford. I'll check it later, but not a priority right now.

> It sounds like I could save money on my monthly payments, which helps with my tight budget. But I am wary of bank offers and don't know if the new terms fit my situation right now.

> The math makes sense: consolidating my EUR 420 payments into one lower monthly fee fits my tight budget. I am interested because the reduced monthly outgo helps my cash flow before payday.

> I see a potential monthly saving of about EUR 20, which helps my tight cash flow before payday. However, I need to check if the total cost over 6 years is higher than my current setup.

**Reading the screens:** they are crude keyword filters. The contradiction screen over-counts on the loan message, where
"tight budget" is a reason *for* consolidating (examples 2–4 above). It needs a hand check or an AI check before any
number from it is used. The non-English answers and the "every month" misreading are real and repeatable.
