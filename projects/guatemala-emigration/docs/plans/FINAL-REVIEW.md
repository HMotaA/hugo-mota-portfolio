# Final review (T-903), 2026-12-23, at commit b082cfd

**Verdict: not finished.** The headline numbers reproduce. The suppression did not hold (now fixed), several public sentences are
wrong or mislabelled, and some promised analyses were never run.

**Update, 2026-12-23:** section 1 is fixed and merged (PR 36, `0c9a50f`, D-40). The rest is planned in
`docs/plans/REVIEW-FIXES.md`.

**Update, 2026-12-24:** section 2 (F6 to F17) and F19 are corrected in PR A of that plan, and so is the audit card's
"pass" in F18; F18's runs are PR C.

**Update, 2026-12-26:** section 3 is done in PR C. F18: the three runs exist and the five findings held; the other three
promises are listed as "not run". F20: Part 4's scores and reliability are published, and no network fit gave a warning.
F21: Part 4's card is repaired, three cards are written, and the gate checks all four; their open fails are listed in
`docs/checks/open_fails.json`. F22: the amendment is in `docs/prereg-extraction.md`.

**Update, 2026-12-26, PR D:** F24: the six runs refuse parts made from other inputs (B-135). F25: `summaries` stops on a
missing count. F26: the README has a "Reproduce" section, tried from a clean clone. F27: CI runs the suppression audit.
F30: `reports/code_audit.md` is redone; its accepted failures and open findings are listed there.

**Update, 2026-12-26, PR E:** F29: a secret scan and Dependabot are added; the Customer Behavior Lab's workflow is not
changed, because pushing it uploads a preview site. F28: open. Pillow 13 keeps every crop's pixels but not its file hash.

**How it was done.** Four fresh Claude reviewers read the project cold: statistics of Parts 1 to 3; Part 4 and the AI
evaluations; the public story; code and privacy. None had seen it before, but all are the same model family as the
author, so this is not an independent-lab audit. "Confirmed" means the author then checked it against the files.

## 1. Privacy (incident, `docs/runbooks/incident.md`)

| # | Finding | Status | Fix |
|---|---|---|---|
| F1 | Hidden municipal counts could be worked out from figures published over all municipalities | Confirmed. **Fixed:** PR 36 | Rounded, withheld or taken over shown municipalities; a permanent test |
| F2 (fixed, PR 36) | D-11 in `docs/data-decisions.md` and `reports/data_quality.json` print one hidden count. The agent's document tool returned it in 3 development runs (dev-0, dev-2, dev-4), in the tool trace, not in an answer | Confirmed | Remove it from both files and the 3 traces; scan tracked text for hidden counts; correct "never returned a hidden value" in `docs/results-agent.md` |
| F3 (fixed, PR 36: disclosed) | `data/derived/` holds 15 of the 17 counts in clear | Confirmed; decided and disclosed in D-35 | Keep D-35; say so in the README beside "published tables pass the suppression rules" |
| F4 (fixed, PR 36) | `src/suppress.py` passes a dropped cell, an unknown level, a filter that matches nothing, and two hidden cells that share a remainder of 2 | Confirmed on synthetic tables | Fail on each; require a wider range |
| F5 (fixed, PR 36) | The suppression audit covers 15 files, not every table with counts | Reported; the reviewer found no shown cell under its minimum in the others | Fail when a table with counts is in no family or exemption |
| F31 (fixed, PR 36) | Found during the fix, missed by the reviewers: shares by municipality type and the test calibration figures exposed hidden counts too | Confirmed | Rounded, withheld or taken over shown municipalities |

No census row, household key or secret was found in git. The counts are municipal totals that can be computed from INE's
public microdata. The 2 test-department counts are a new exposure that D-35 did not cover.

## 2. Public claims that are wrong or mislead

| # | Finding | Status | Fix |
|---|---|---|---|
| F6 | The site's board, map and table say "someone abroad in 2018" but count only 2008–2018 departures. "73.0% left in 2013 to 2018" is 57.3% of all listed with a year | Confirmed | Say "left in 2008–2018 and still abroad in 2018" everywhere |
| F7 | The site credits neither INE nor the boundary sources; the CC BY licence asks for it | Confirmed | Footer credit; README sources |
| F8 | `results-part3-households.md`: "97% of type 3's households" had no emigrant | Confirmed: 90% (419,025 of 464,597) | Correct it |
| F9 | `results-part4.md`: "The other traits were not refitted" | Confirmed false: 41 terms were. Age 25–29 is 5.77 without the add-back; services and housing then survive Holm | Correct it, labelled descriptive |
| F10 | The calibration slope is explained in opposite ways in two documents, both wrong as written | Confirmed: predictions vary less than outcomes (0.67 to 0.94 against 1.16, log-odds) | One correct sentence in both |
| F11 | "Two kinds of municipality" on the site against "no stable types" in the README; the 2.1 ratio is 0.91 to 3.62 when departments are resampled, higher in 5 of 9 departments | Confirmed | Title "No stable types"; interval beside the ratio |
| F12 | The site omits what the design could detect (gains of 0.70 to 1.31 points) | Confirmed | Add it beside "no model beat" |
| F13 | "Holds under every check": true for Part 2 only (Part 4 p = 0.17). The site says education holds with a spatial term; it does on one of two graphs. "Reading error" column claims a test that tested nothing for one row | Confirmed | Narrow the three sentences |
| F14 | README: "Every rule was committed before the result it judges", yet finding 5 uses a map amended after results | Confirmed; the amendment is disclosed in the results document, not in the README | Say so in the README |
| F15 | Recorded answer q038 gives an 18-department total as the total | Confirmed | Editor's note or another question |
| F16 | README leaves out the scan reading and the AI assistant, with their missed bars; the site does not name the 4 missed bars; the model card says the assistant is not built | Confirmed (README, model card) | Add them |
| F17 | Border distance: the odds are given per 59 km, wider than most departments | Reported (within-department SD 15.9 km) | Restate per 15.9 km |

## 3. Promised and not done

| # | Finding | Status | Fix |
|---|---|---|---|
| F18 | Never run: results without the 9 parents affected by new municipalities; the 2009–2018 window; the two bounds for undeclared years (municipal level). Also not reported: emigrants per 1,000 people, each theme's gain beyond earlier emigration, PC1 loadings. The audit card says "pass" | Confirmed for the first two (no output exists); the rest reported | Run the first three; a dated "not run" note for the others; correct the card |
| F19 | The causal-diagram checks (4 failures, then every test uninformative) are not told beside "total effect" | Confirmed | Three sentences in `results-part2.md` |
| F20 | Part 4's Brier scores and reliability curves were promised and are not published; whether the network's convergence warning fired is not stated | Confirmed absent from the results document | Publish the aggregates |
| F21 | The Part 4 audit card fails its own checker (2 lines) and no gate runs it. No card exists for extraction, desk or agent | Checker confirmed; missing cards reported | Repair, add the gate line, add cards |
| F22 | H2 of the extraction is "not run" while the scorer says "miss" | Confirmed; Hugo's choice, disclosed | Keep it; add the dated amendment |

## 4. Data and code

| # | Finding | Status | Fix |
|---|---|---|---|
| F23 | Two 2002 cells (Cuadro A5, Retalhuleu, rows 2 and 4, "has to work") are 12 and 6 in our data; both scans show 9. The total holds either way, so the check could not see it. No model uses them | Confirmed on the images | Hugo approves the correction (runbook). **Done 2026-12-25 (D-41)** |
| F32 | 15 municipal rows in five 2002 tables do not add up to their printed row total, by 2 to 64: A2 Baja Verapaz 2, 7; A5 Quetzaltenango 10, 17 and Retalhuleu 2, 4 (F23); A8 San Marcos 20, 25, 26; D1 Huehuetenango 0, 1, 3, 6; D5 Chiquimula 8, 9. Every column adds up, so the published check could not see it | Confirmed by adding each row, found while planning the fixes. Whether each is our reading or INE's print is not checked. A2, A8 and D5 hold model inputs | Read each row on the scans; add row totals to the check. **Done 2026-12-25 (D-41): all 15 were our misreadings, none INE's, and none a model input** |
| F24 | Resumable runs reuse old results after inputs change | Confirmed on synthetic data; no sign it touched a published number | Hash of inputs beside each cache |
| F25 | `summaries` run on the masked files silently writes different errors | Confirmed for departments 3, 7, 14 and 16 | Raise on a missing count |
| F26 | A stranger can't rebuild the results from the README | Reported | One "Reproduce" section |
| F27 | CI does not run the suppression audit, type checks or the site build | Reported | Add the suppression audit first |

Minor findings (stale lines, small wording, vocabulary) are kept with the four reports and go into the same fixes.

## 5. Code audit (`run_audit.py`, same day, code of b082cfd)

10 of 18 checks pass, among them types, 1,362 tests with coverage, and the site's lint, tests and build. 8 fail.

| # | Finding | Status | Fix |
|---|---|---|---|
| F28 | Pillow 12.3.0 has 4 published vulnerabilities; version 13.0.0 fixes 3 of them | Reported by `pip-audit`; whether our use is affected is not checked | Update the pin after Hugo's yes (installs, stop S3) |
| F29 | The workflow checks fail 13 times: actions not pinned to a commit, `pip install` without hashes, no secret scan, no Dependabot. 11 of them are in the Customer Behavior Lab's workflow | Reported | A separate PR for the shared repository |
| F30 | Style and format (tests and scripts), 5 repository hazards, 1 SQL hazard, bandit, 1 complex function | Triage not done | Fix or accept each with a reason, then `--verify` |
