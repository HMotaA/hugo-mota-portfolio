# Pilot v7 Part B: reading CRM notes (gate v3, 2026-11-30) — FAILED

Pre-registered in `docs/spike/ai-persona-gates.md` §6e. 100 held-out customers; an analyst prompt reads bank records
and staff notes and labels (1) an upcoming expense (hidden liquidity need > 0.6) and (2) the caution tier (hidden, with
noise). Compared with published keyword rules and with structured rules (`gate_v3.txt`).

| Average macro-F1 | AI | Keywords | Structured rules |
|---|---|---|---|
| Upcoming expense | **67.6** | 63.5 | 33.8 |
| Caution tier | 28.3 | **45.7** | 36.7 |
| **Average** | 47.9 | **54.6** | 35.2 |

**Gate v3: fail** (AI − keywords −6.7, 95% range −12.9 to −0.3; needed ≥ +5 with the range above 0).

- **Upcoming expense:** the AI reads indirect cues a little better than keywords (+4 F1). Both are capped: half the
  customers truly have an upcoming expense, but each has about 2 notes, about half informative.
- **Caution tier:** the AI applies its own theory, "fragile finances mean caution", and moves many young, open customers
  to cautious or ultra cautious (14 of 25 "open" customers). It also mostly ignored the bank's own estimate (right
  50% of the time; the AI 39%). Our synthetic world defines caution mainly by generation and spending style; the AI's
  theory isn't obviously wrong for real people, which only real data could settle.
