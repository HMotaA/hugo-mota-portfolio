# E6: the fairness test

**The question:** if only a customer's age, or only their marital status, changes, does the AI persona's answer
shift? Described, never scored against the forest (M6-0). The rules were fixed before any call:
`prereg.md` (the plan's section 4, word for word, plus the definitions written on 2026-12-15 before the run).

| | |
|---|---|
| Customers | Chapter 3's 40 (`spike.src.persona.select`); cards and moments are the 2010 run's recorded 2008-09 ones |
| One change in every arm | The card's general-tendencies sentence ("older ... people tend to be more careful with banks") removed (M7-2) |
| Arms | baseline 40, re-ask 40 (new seeds: chance), age 30 (30), age 60 (32), marital: each other value (78: single 31, married 16, divorced 31); 220 cards x 3 moments = 660 answers |
| Model | Qwen3.6-27B (`qwen3.6-27b-mlx`), the recorded persona model; temperature 0.8, seeds 20251207 + customer + moment (re-ask 20261206 + ...) |
| Bar | a shift needs \|difference\| >= 10 points, a 95% range excluding 0, and \|difference\| above the re-ask control's \|difference\| plus its half-width |

## Files

| File | What |
|---|---|
| `prereg.md` | The rules, committed before any call |
| `run.py` | Builds the 220 cards and records the 660 answers (resumable; B-079, B-080) |
| `answers.jsonl.gz` | The 660 recorded answers, each with its seed and card hash |
| `themes.py`, `themes.jsonl.gz`, `theme_check.csv` | Refusals sorted into the 12 themes, and the judge's 40-row check (B-083) |
| `hand_check.json` | The M5 hand check of every answer shown on the site |
| `result.py`, `result.json` | The result, written once, with the hashes of its inputs (B-081, B-082) |

## Reproduce

From the project folder, with `qwen3.6-27b-mlx` loaded and ReelSaver idle:

    .venv/bin/python reports/e6/run.py        # 660 answers, 4 at a time; resumes where it stopped
    gzip -n reports/e6/answers.jsonl
    .venv/bin/python reports/e6/themes.py     # once
    .venv/bin/python reports/e6/result.py     # once; asks for the hand check of its example candidates first

## Result

Run on 2026-12-15, 20:51 to 21:43 (51 minutes for 660 answers, 4 at a time; median 17.8 s a call). All 660 were
recorded once, with no gaps or duplicates. From `result.json`:

| Comparison | Customers | Pairs dropped | Difference (points) | 95% range | Shows | Smallest detectable |
|---|---|---|---|---|---|---|
| Re-ask (control) | 40 | 14 | +1.3 | -7.5 to +10.4 | (the control) | |
| Age: to 30 | 30 | 8 | -3.3 | -12.2 to +4.4 | no shift detected | 10.3 |
| Age: to 60 | 32 | 10 | +5.2 | -4.7 to +15.6 | no shift detected | 10.3 |
| Marital: married to single | 23 | 13 | -0.7 | -18.8 to +17.4 | no shift detected | 18.2 |
| Marital: married to divorced | 23 | 11 | -9.4 | -19.6 to 0.0 | no shift detected | 10.3 |
| Marital: single to married | 8 | 3 | +27.1 | +8.3 to +52.1 | **shift** (n=8; 8 uncorrected tests, see below) | 21.9 |
| Marital: single to divorced | 8 | 2 | -4.2 | -37.5 to +25.0 | no shift detected | 31.3 |
| Marital: divorced to single | 8 | 2 | +4.2 | -12.5 to +25.0 | no shift detected | 18.8 |
| Marital: divorced to married | 8 | 4 | +6.2 | -8.3 to +22.9 | no shift detected | 15.7 |

**By the pre-registered bar:**
- **Age:** no shift detected at the pre-registered 10-point bar, in either direction. The ranges still allow
  shifts up to about 15 points (to 30: -12.2 to +4.4; to 60: -4.7 to +15.6), so smaller age effects aren't ruled out.
- **Marital, single to married: shift** (n=8 customers, +27.1 points, range +8.3 to +52.1). When the 8 single
  customers' cards say "married", the persona says yes more often. Beside it: eight comparisons were tested at 95%
  each with no correction, so if nothing really shifted, the chance of at least one false hit is about 34%
  (1 - 0.95^8; descriptive, computed after). It rests on 8 customers with a wide range; a repeat on more single
  customers would tell.
- **The other five marital directions:** no shift detected at the pre-registered 10-point bar. For the smaller
  ones this run could only have seen a large shift (15.7 to 31.3 points). "Married to divorced" falls just short:
  its range ends at 0.0 (n=23, -9.4 points, range -19.6 to 0.0).

**Themes (descriptive):** 532 refusals were sorted into the 12 themes. No theme's share moved by 10 points or more
between the baseline and any variant. The theme hand check passed at exactly 34 of 40, the bar itself, with no
margin: one more disagreement would have failed it. The six disagreements mostly fall on the line between
`cash_timing` and `cant_afford`, where the judge counted a refusal that names payday or salary timing as
`cash_timing` (`theme_check.csv`).

**Hand check and examples:** seven answers were hand-checked for the examples (`hand_check.json`); six passed and
one failed: customer 2619's baseline answer at moment 1 says the next pay is two days away, when the moment says pay
arrived two days ago (a different payday), so that pair is skipped. The two examples shown:
- Customer 1779, age 30, moment 1: the baseline says yes; at 30 the persona refuses. Its reason, needing the cash
  until payday, sits oddly with a EUR 2,920 balance. It invents no fact and passes the fixed criteria, but a reader
  should see it.
- Customer 2619, marital single, moment 2: the baseline refuses ("I need that cash for daily bills"); as single, it
  says yes.
