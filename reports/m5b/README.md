# M5b recorded data (2026-12-03)

| File | What |
|---|---|
| `calls.py`, `calls.jsonl.gz` | 480 AI persona answers: chapter 3's 40 customers and their three moments, reused word for word; the example call asked again (new seeds) and three calls that each change one thing (bank jargon, 12 months, 3% a year). Qwen3.6-27B, the 2010 run's card and answer format. No failures |
| `hand_check.json` | The judge's hand check of those answers, M5's criteria fixed before reading: **78 left out**, each with its reason. 48 are on the 12-month call: "for 12 months" was often read as a monthly plan of 100 euros (a finding about the wording) |
| `themes.py`, `themes.jsonl.gz` | Every recorded 2008–09 refusal that passed the checks (5,024 for the example call, 395 for the four calls) sorted into the rejection map's 12 themes by Qwen3.6-27B, 10 per request, in four parts with one run's seeds |
| `theme_check.csv` | The judge's hand check of 40 random sorted refusals (seed 20261203): **39 of 40 agree** (the bar fixed in the M5b plan: 34), so chapter 4 shows themes, not only families. The one clear miss: a tight monthly budget sorted as "cash timing". Three accepted readings sit inside the "money right now" family, as in the earlier map |

Descriptive only: AI personas on a synthetic background, not real customers.
