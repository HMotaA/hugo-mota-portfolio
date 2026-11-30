# Pilot v3: neutral persona prompt (2026-11-30)

Paired test: the same 10 customers, 2 term-deposit offers and 5 moments each as v2 (100 decisions); only the
prompt changed. Removed: "Most people ignore most bank messages. Do not be helpful to the bank; be realistic."

| Gate | Plain SMS: v2 / v3 / true | Jargon call: v2 / v3 / true |
|---|---|---|
| Read | 0.92 / 0.98 / 0.65 | 0.58 / 0.74 / 0.45 |
| Understood, if read | 0.83 / 0.86 / 0.82 | 0.72 / 0.78 / 0.64 |
| No deal-breaker, if understood | 0.29 / 0.43 / 0.72 | 0.10 / 0.14 / 0.64 |
| All gates | 0.22 / 0.36 / 0.38 | 0.04 / 0.08 / 0.21 |

**Reading:** the priming line explains part of the money caution (no deal-breaker rises 0.29 to 0.43 on SMS), but
removing it makes the AI read almost everything (0.98). The "all gates" match on SMS (0.36 vs 0.38) is two errors
cancelling, not accuracy. Comprehension stays close to the answer key either way. Read with
`docs/research/money-behaviour.md`: the research says the answer key's reading (~65%) and fit (~72–75%) are themselves
too high.
