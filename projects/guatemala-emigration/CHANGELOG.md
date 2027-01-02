# Changelog: Guatemala emigration

Newest first. Every change gets an entry.

## 2027-01-01: women and men, we no longer lean towards the US survey

- **Dropped:** the pages said that on the gap between women and men we leaned towards the US survey, "a judgement". That was a judgement, not a result: our rule let only that survey set its verdict, but nothing tested that the survey is right.
- **Why:** matching the census and the survey by age and years did not say which is right, and no outside source counts the same people as the census.
- **Now every page says** what follows if the survey is right (a narrower gap than ours), what follows if it is not (a gap near ours, or wider), and that we cannot tell.
- **Other sentences that took the survey as right** now say "if": in Parts 2 and 4, the data card, and the pages on bias, undercount, outside sources, matching and households that left whole. Committed rules and older entries here stay as they were.
- **No number changed.**

## 2027-01-01: the matched comparison and the reproduction page, read once more

- **One wrong number** on the page of the [matched comparison](docs/checks/matched-cohort/README.md): with a design effect of 2.5 the odds ratio at ages 26–59 goes up to 0.89, not 0.88. The test had passed because another row held the same text; it now looks for the row by its name.
- **"All at once" was too wide.** It left out the people whom households reported but did not describe. The row is now "Several at once", and the page says what share of those people would have to be women for the two sources to meet.
- **Said where it was not:** that as counted the census has 2% to 12% more men than the survey; which rows are only in the CSV files; which files named in the rule are not in the repository.
- **Reproduction page:** the choice of model and the 200 refits ran in parts, not as the single commands.
- No other number, and no result or verdict, changed.

## 2027-01-01: the reproduction page says what came back

- **Results compared:** the commands that read the 2018 files ran in a clone, and `docs/REPRODUCE.md` now says what came back the same, what did not and why, and what was not made again. Until now it said that no result was compared.
- **A missing step:** the command that writes `reports/part4_comparacion/` was not on the page.
- **Times:** the two longest steps now have an estimate. No result changes.

## 2027-01-01: nine sentences mended after a second look at the day's rewordings

An AI reader that had not written them checked the 38 passages reworded today against their tables. Nine were mended:

- **The gap map:** the model cannot tell "if any are real". The older words, "which are real", took for granted that some are. The Part 3 page now says that this caution was reworded after the blind reading.
- **Women and men, Part 4:** the sentence on the women's rates now says that one outside source points the other way.
- **Border distance:** the README said that it "halves". It now has the website's words, and both say that "half" is on the log scale.
- **No model beat earlier emigration:** the website adds, as the README does, that this does not argue against a gain that comes only from conditions in combination.
- **Dates on 2008:** "perhaps" from answers of "ten years ago", on two more pages.
- **Two lines of this log:** whose share the 21.5% is, and that the AI readers' rule and answers are not in the repository.

One test left a setting behind, so that later fits wrote into a committed log; it now cleans up. Another failed when a test before it had loaded a file of the same name; it now loads its own. No number and no result changed.

## 2027-01-01: whether the census misses more women than men, said by source

- **Part 4 page:** two sentences said that the women's rates are "probably" too low by more than the men's, and that the gap between men and women is "probably overstated". They now say what each source gives: by one US survey, yes; by most others it is not clear, and one gives a wider gap.
- **Two pages behind it:** the count of people missing from the census says in its heading that it holds if the US survey is right, and the page on outside sources no longer takes for granted that the census misses women.
- **Kept:** we still lean towards the US survey, and say that it is a judgement. **No number, no result and no verdict of a rule changed.**

## 2027-01-01: sentences of the website that AI readers misread

Three AI readers, playing a recruiter, a journalist and a researcher, read the page and answered 12 questions fixed before. They are not people. All three answered all 12 rightly, so the questions were too easy to rank anything. They also named the sentences they misread or read twice. Those are reworded, each checked against its table first. The rule, the questions and the answers are not in the repository.

- **Said for the first time on the page:** that no model beat earlier emigration does not show that 2002 conditions do not matter. It argues against a large, simple gain, not against a small one, as the README says.
- **Border distance:** "the border distance halves" now says that its association is about half as strong on the log scale, with both odds ratios, 0.769 and 0.596 per standard deviation.
- **Dates on 2008:** the page gives a possible reason, that some households answered "ten years ago". It is a guess, and is said as one.
- **Women and men:** the odds are followed by the share of women among the people listed with a year, 21.5%, so that one is not read as the other. Later that day the paragraph was made shorter, and this was said in fewer words.
- **The gap map's step** opens with "places to look at, not findings". The map was not read blind again after that.
- **Not changed:** the first screen. **No number, no result and no verdict of a rule changed.**

## 2027-01-01: the website's printed sheets, looked at one by one

The website, which is not online, was printed to PDF in ten states, on A4 and Letter, upright and sideways, from light and dark, and the sheets were looked at as pictures. Mended:

- **The map, its key and its caution stay on one sheet.** On A4 the key and the caution stood on the next one. Sideways, the steps' narrow column no longer leaves two sheets nearly empty.
- **Tables keep their caption, head and first rows together,** and no last row stands alone.
- **Links print their address;** buttons that only work on a screen are not printed; the words for a picked department no longer cover the key's title.
- **On screen:** at 400% zoom the map was under 100 pixels high, because a style rule never matched; it now uses the screen. In Windows' high contrast, names beside the map, the key's darkest colours and the current step can be seen.
- **No word of the page, no number and no data file changed.** The numbers on paper were compared with the screen and the data files: no difference.

Left as it was: paper shows the map of the step in view, not all five, and only the recorded answer that is open.

## 2027-01-01: two commands of the reproduction page, and the local Linux test

- **Household types:** the command in `docs/REPRODUCE.md`, run as written, would also have calculated and saved the emigration shares of the 4 set-aside departments. A step now keeps their rows out first. The published file never had them.
- **Part 4, the choice of model:** its command saved the folds in a folder that the next two commands don't read. It now uses the one they do, in a fresh clone.
- `tests/test_reproduce_2018.py` checks both. No result changes.
- **The Linux test** (`scripts/clean-test/`): two runs can no longer start together after one has died, and closing the terminal stops the run.

## 2027-01-01: bugs planted in the R code, and the seven untested scripts (branch test/gtm-mutation-2)

- **Why:** the second round left two gaps: no bug was planted in R, and seven scripts that were run once stayed without a test.
- **R, 40 bugs** by the same rule and a seed fixed first (20270102): 18 in the five fitting scripts of `src/` and 22 in scripts of `docs/checks/`. Before the draw, each script got a known answer: a second program in Python on made-up data, or the script's own published table.
- **Result:** 34 were caught and 6 were not. The tests we already had caught 15 of the 18 in `src/`; no test ran the other scripts. Of the 6, four cannot change a result. The other two, a search cut one round short and a table rounded to three decimals, now have a test that fails on the bug.
- **The seven scripts** now have tests on small made-up files, and the bug each had let through is caught.
- **Their published figures were computed again with separate code.** Nothing that is calculated differs. The simulated ones agree within the noise of a new draw.
- **New test files:** `tests/test_r_known_answers.py`, `tests/test_r_reruns.py` and `tests/test_one_off_checks.py`, with the second program in `tests/mixed_models.py`. Those that need R are skipped where R is missing.
- **No published number changed.**

## 2027-01-01: bugs planted to test the tests, second round (branch test/gtm-mutation-2)

- **What it is:** mutation testing again, by a rule and a seed (20270101) written before any bug was planted. 185 bugs, one at a time: 75 in `src/` and `scripts/` files that the first round did not touch or that changed since, 75 in scripts of `docs/checks/` and 35 in the website's code.
- **Result:** 111 were caught and 74 were not. Of the 35 in the website's code, 32 were caught, two of them only in the browser.
- **The 74:** 27 could have made a published number or table wrong, and now have a test that fails on the bug and passes on the code: 21 new tests and new checks in two older ones. 25 cannot change a result, 8 stop the program, and 7 change something else, such as a seed.
- **Left without a test:** 7, in scripts that were run once. They need the 2018 files, private tables or saved simulations. In them only the written-out output can be checked, not the code.
- **No mistake was found in the code,** and no published number changed. One note: the chance behind the band of moving draws, 0.195446 in the rule of 18 December, is 0.195236 with the cells corrected on 25 December. The band, 22 to 58, is the same.

## 2027-01-01: a shorter paragraph on women and men

- **On the README and the website** the paragraph held eight comparisons. It now gives the census figure, one source on each side of it, our judgement, and what stays open. Both also say that the figures are odds, not shares, with the share of women, 21.5%, because readers had taken one for the other; that other sources lie close to the census; and that all this was added after the results.
- **Nothing is lost:** every figure taken out is on the [page of sources](docs/checks/external-validation/README.md), one click away. A test checks that, and the length.
- **One more guard:** two tables of the matched comparison may hold only their present rows, all 18 departments together. A test fails if a row for one department is added.
- **No number and no verdict changed.** We still lean towards the US survey, as a judgement.

## 2027-01-01: the census and the US survey, matched by age and years

- **The question:** an AI referee asked whether the census lists so few women only because it and the US survey count people of other ages and years. A new check, [matched-cohort](docs/checks/matched-cohort/README.md), sets both on the same people: left or entered in 2008–2017, same ages in 2018. Exploratory, after the results; its rule was written first.
- **The answer:** matching does not close the gap. At ages 26–59 women are 21.2% in the census and 45.4% in the survey; at 10–59, 20.8% and 42.5%. Which source is right can't be told.
- **Two ranges now name their groups.** "0.10 to 0.59" (README, website) and "0.34 to 0.68" (Part 4) left out the highest figure; matched adults aged 26–59 give 0.71. (The first was taken out later that day, see the entry above.)
- **No verdict of a rule, and no number published before, changed.**

## 2027-01-01: the whole study read once more for what each sentence claims

Three AI readers asked of each sentence what it claims and whether its table or script says that. They found 15 sentences that claimed something else, all already public. All 15 are corrected, and so are the same faults found elsewhere. The main ones:

- **Listed is not left:** the website's map and its table of emigrants said how many people left. They now say how many people households listed as having left and still being abroad.
- **Women and men missing from the census:** "most of the women and about a quarter of the men" holds for the records with a year. Counting everyone households reported, by our estimate: if the US survey is right as counted, about 60% of the women and 3% of the men are still missing; if it misses people at the average rate, 61% and 13%; if it misses newcomers most, 61% and 28%.
- **Reading the 2002 report:** it was read mostly by a text-recognition program and checked against its printed totals, not cell by cell by two AI readers. "A human in the loop" said too much: only about 350 of the 75,468 count cells name a person's reading.
- **Where the numbers come from:** not every number in the results pages is from a census. Some are from outside sources, simulations and scores of the AI parts.
- **Of those who left, sex, age and year are known.** The README seemed to deny that.
- **The interval for women in Part 4** holds, in the four deciding runs where the gap differs by department, 87% to 91% of the time; in the four where it does not, 93% to 94%.
- **Clearer, not wrong before:** other sentences that were easy to misread, such as part of the rise over time "is" recall, now "may be".
- **No number, no result and no verdict of a rule changed.** The shares of women and men still missing and the 350 are new beside their sentences; they come from tables already published.
- **The study run again from a clean copy, on 2027-01-01,** without INE's 2018 files, the scan or a language model. Of 464 commands, 140 ran to the end, 282 stopped, most for a missing file or argument, 27 were cut after 12 seconds and 15 were not started: installs, long fits and steps that need the scan or a model. 52 comparisons with the published files gave the same bytes; four more differ as the page says they will. What needs the 2018 files, Parts 3 and 4 above all, was not computed again. The page on reproducing the study now has the missing commands.

- **A Linux test on the author's computer,** in `scripts/clean-test/` at the top of the repository: a fresh copy of the commit, tested in a throwaway container with the same workflow files GitHub runs. Its first run of the study, on an earlier commit of this version, passed 3,397 tests and skipped 137; the website's 333 passed. Tests that need R or INE's 2018 files are skipped there and run in the gate on the Mac.

## 2027-01-01: whom a sentence counts, said beside it

- **Listed against the finer group:** the page on outside sources now compares the people households reported, with or without a year or details (203,000 to 222,000 aged 10 to 59 in the United States, by our estimate), with the finer group in all three readings of the survey (131,000 to 166,000). The comparison it replaces, with the 162,000 listed with a year, does not hold if the survey misses newcomers most; the page says so.
- **README and website:** the 0.25 is from the US survey of 2018, of Guatemalans aged 10–59 who had entered since 2008.
- **22.6% women among everyone declared** is partly assumed: 58,866 of them have no sex in the census.
- **The base of the re-read, for older entries here:** "the 45,146 values no emigration model uses" are published municipal values of the 18 development departments. None of them is from the 4 set-aside departments.
- **No verdict of a rule, and no published number, changed.**

## 2027-01-01: the gap map read blind again, and two wordings made exact

- **Blind readings of the gap map:** the first AI reader scored 3 of 4, not passed. After its missing sentence was put under the map's key, a new AI reader of the changed page scored 4 of 4, passed; an extra reading of a phone screen also scored 4 of 4. The hatching and the spacing were changed after that, not the words (Part 3 page).
- **README and website:** beside the 0.25 they now also say that it is one survey year, and that living so may itself select men. The longer pages said so already.
- **Two intervals for one group:** the page on outside sources gives 38.6% and 38.5% as the low end for the same people. It now says why: two ways of working out the survey's error.
- **Turned phone, in Safari:** the entry on Safari below leaves this open. It is mended in Safari's engine; see "a phone turned on the map stays at its step" below. A real iPhone is still not tried.
- **No verdict of a rule, and no published number, changed.**

## 2027-01-01: an edge under the pinned map, and a clearer hatching

- **What was seen:** on a phone the step's text scrolled right against the sentence under the map's key, and a line looked cut in half there. A reader of a phone picture also found the hatching of "Too few to publish" hard to make out.
- **Now** the pinned block ends on phones and tablets with 8 px of space and the site's thin line, and the text passes under that line. On wide screens there are 4 px more above the sentence.
- **Hatching:** wider stripes in the site's darkest ink, a colour the page already has. The same pattern is in the key.
- **What it costs:** the map is 4 to 10 px shorter on phones, so the longest step keeps its heading in view.
- **Repaired on the way:** a rule for short wide screens, meant to take the space round the sentence away, was overridden and did nothing.
- **Tests:** the edge is tied in `map-css.test.ts`; the tests of readable lines and of the steady map hold from 320 to 1280 px.
- **No word and no number of the site changed.**

## 2027-01-01: what the map does not say, seen at every step

- **What was seen:** a reader of the map's last step alone missed that it says nothing about any one person. The sentence "These are municipal patterns, not facts about any person or household." stood only under the whole section, a screen or more away. The site's plan asks for it in every view.
- **Now** it stands under the map's key and stays there at every step; the long tables close with it too when they are open. The words are the same.
- **Room for it:** on phones the key's letters are 13 px instead of 14, and the map is 16 to 25 px lower in height; on a phone on its side it loses at most 4 px. Where the steps stood clear of the key they still do.
- **Left as it is:** on the shortest screens, where the map scrolls away with its key, the sentence scrolls away with them.
- **Tests:** seen whole and once at each of the five steps, at nine sizes from 320 to 1280 px; all nine failed before.
- **No number of the site changed.**

## 2027-01-01: three browser tests that could fail on a slow machine

- **What was tried:** the whole browser suite five times at normal load and five times with the processor busy, without a failure, then on the slow cores alone, where two old tests failed.
- **Both tests were wrong, not the page:** one looked at the map's step 0.15 seconds after the scroll, at times before the page had changed step; the other asked for six drawn frames in a time in which a slow machine draws four. They now look once the step has changed, and once there are six frames. The first fails every time when the change of step is held back, and passes as corrected.
- **The new test of the turned phone** turned it before the page had drawn the scroll, which no reader can do. It now lets the page draw first.
- **No word or number of the site changed.**

## 2027-01-01: the map's longest step fits under the map on a phone

- At 375 by 812 the heading of the fifth step stood 6 px under the map's key when its text ended at the foot of the screen. The gap between a step's heading and its words is now 8 px smaller on phones (`site/src/map/map.css`).
- **No word or number of the site changed.**

## 2027-01-01: a data file that lacks a field is said to be wrong, not drawn

- **What was seen:** a page left open can load a newer version's file. Where that lacked a field, a section was drawn with "undefined", "NaN" or a count called hidden that was not.
- **Now** each section checks its file against what it needs, and shows its usual message when something is missing (`site/src/data/shapes.ts`). The published files are as before.
- **Tests:** each field of the six files is taken away in turn, and seven such files are loaded in the browser.
- **No word or number of the site changed.**

## 2027-01-01: every table whole on paper, and the board when printed at once

- **A wrong number on paper:** with "Show the figures as a table" open, the table of departments by year was wider than the page, and its last column was cut: on Letter, 1,348 printed as "1,34". Tables now print whole, this one in smaller type (`site/src/print.css`).
- **Blank rows:** printed while the board's rows still turned into place, within about a second of opening, the rows came out empty. Nothing turns on paper now.
- **Checked:** every table's words against the page's edge at the widths of A4 and Letter and at a narrower one, and real printouts on both papers from Chromium and from Safari's engine. The tests failed on the old code.
- **No word or number of the site changed.**

## 2027-01-01: a phone turned on the map stays at its step, in Safari

- **What was seen:** in Safari's engine, turning the phone at the map's fourth step left the reader past the map, because the page on its side is thousands of pixels shorter. Other browsers hold the place themselves.
- **Now** the page goes back to the step the reader was at, if its words have left the screen (`site/src/map/ScrollMap.tsx`). A reader who was before or after the map is not moved, and zooming in with two fingers does not count as a turn.
- **Tests:** three screens, four steps, turned and turned back; on yesterday's code the steps tried (2, 4 and 5) all failed. Tried in Chromium with its place-holding off and in Safari's engine, not on a real iPhone.
- **No word or number of the site changed.**

## 2027-01-01: what the rules promised and the pages did not say

- **What it is:** the written rules were read again beside the pages. Seven things asked for were neither done nor said, and a few results were in a table only. Each now has a sentence on its page. One was done late, the blind reading of the gap map.
- **One reading sits near the line:** the second-hand copy of the returns of 2024 falls from 0.62 to 0.57 without the capital's department, and from "ranks alike" to "ranks loosely alike" ([outside sources](docs/checks/external-validation/README.md#2-departments)).
- **Not done, now said:** three reasons for the gap between women and men had no prediction tested, and three kinds of source have no record of a search (`docs/checks/whole-households/`); no record of a look at the larger crops of 95 values (`docs/checks/reread/`).
- **Done late, not passed:** the site's plan asked for a blind reading of the gap map against a rubric written before. An AI reader, not a person, did it after the results, on 1 January 2027: 3 of 4, where the plan asks for 4. It missed that the map says nothing about single people or households; that sentence stands below the map, not on its last step.
- **Done, now said:** three models' order inside departments is a "lean" in the rule's word (`docs/checks/finding3/`); which test sentence S6 fails (`docs/checks/part3-lean/`); first answers on page 89 apart; the intervals of the missing women; the errors on the 4 test departments weighted by households.
- **No verdict of a rule, and no published number, changed.**

## 2027-01-01: one published phrase about women and men was too strong

- **What was wrong:** the pages said that non-citizens with no spouse in the United States (0.45) were "closest to those a household can still list". No table says that. A reader, a Claude agent in the role of a referee, found it, and found in our own table a finer group that gives another answer.
- **The finer group:** of the Guatemalans aged 10 to 59 who had entered since 2008 and in 2018 lived there without a spouse, partner, parent or child, 21.9% are women. That gives about 0.25, close to the census's 0.23. It does not show that the census is right: living without close family may itself select men, and it is one survey year.
- **Changed wherever the gap is stated:** the phrase is gone and the finer group stands beside the other two, also in the README and the website. We still lean towards the US survey, as a judgement.
- **Added, exploratory:** [what the group holds](docs/checks/external-validation/README.md#people-there-with-no-close-family), and the gap by period, age and home. Arrests give 0.18 for 2008-2012 and 0.32 for 2013-2018, so their 0.29 is an average of two periods that differ.
- **An estimate called one:** about 162,000 of the people listed with a year from 2008 to 2018 were aged 10 to 59 and went to the United States, by our estimate; the census did not ask where they went.
- **Also corrected:** the whole-households page took the people in "none of these" for one-person households; the row holds others too.
- **New:** `docs/checks/whole-households/finer.py`, with its two tables. Older entries below keep the old phrase.
- **No verdict of a rule, and no published number, changed.**

## 2027-01-01: the map's steps stand still in Safari, every time

- **What was seen:** the full gate failed now and then on `site/e2e/no-anchor.spec.ts`. The test was right; yesterday's correction for Safari had two faults, and a reader could meet both.
- **The place was held a frame too late:** a reader sent to a section in the same frame as the departures board arrived was then moved again by the board's growth, 310 px on a tablet and 2,470 in the worst case seen. The growth is now answered together with the change that makes it.
- **The map's room was measured too early:** before its font arrived, the key had a line less, so at the second step the words jumped 26 px. Turning the phone moved them 43 px, and text at 200% 156 px. The block now takes the new room when one of these changes it, and only a new step leaves it as it was (`site/src/keepPlace.ts`).
- **Tests:** each cause is now made to happen every time, by holding back the font or the board; those tests, the turned phone and the 200% text failed on yesterday's code.
- **Left as it is:** in Safari's engine, turning the phone at the map's fourth step can leave the reader past the map, because the page gets shorter. A real iPhone was not tried.
- **No word or number of the site changed.**

## 2026-12-31: eighteen sentences made exact, and "no model" narrowed

- **"No model" was too wide.** Finding 1 now says that none of the study's main models predicted detectably better. With all 18 departments, no later model built on the same 2002 conditions passed the 0.5-point rule for this outcome; the best, a stacked model, gained about 0.5, with an interval that includes zero (0.46, −0.2 to 1.0; with better fits of its Gaussian processes 0.5, −0.1 to 1.0). One more, the hierarchical model, passes when either of two departments is left out. Changed in the README, the prediction page, the model card and the title of finding 1 on the site. Not changed everywhere: the site's opening sentence still says "no model" and waits for its author.
- **Chance and the 4 test departments:** 30% to 63% is for some model passing; for boosting itself it is 14% to 25%. The README gave only the first, beside boosting's gain.
- **Left out before, now said:** education survives Holm in one side run of Part 4; earlier emigration's bootstrap depends on the version; the urban share bends too before adjustment; from 4 types on, the fits' BIC is no evidence.
- **Wording:** units, bases and counts set right on the pages of Parts 1 to 4, the reader, the agent and the data card.
- **Tests:** each new number is tied to its table.
- **No published number or verdict changed.**

## 2026-12-31: 50 unsettled 2002 values confirmed from a sharper picture

- **What it is:** round seven of the re-read (`docs/checks/reread/`, RULE-7.md, committed first on the author's computer). Three of the four tiles of page 89 open sharp once an empty part of the file is left out. Two new Claude agents read the 50 unsettled cells there.
- **Result:** 50 of 50 confirmed, 41 by a printed row total that did not choose our values and 9 by the column alone. All 50 controls were read as ours and all 50 planted errors were caught.
- **The repair changes nothing else:** the other tiles' bytes are the same, two decoders agree to 1 grey level, and the same cut on a sound page leaves its other tiles as they were.
- **The count over all rounds:** of the 45,146 values no emigration model uses, 45,131 read, 53 unsettled (before: 103), 15 not read. README, data card, model card, extraction page and the 2002 data page say so. No published value changes.

## 2026-12-31: the 74 empty cells of page 89, read

- **What it is:** round six of the re-read (`docs/checks/reread/`, RULE-6.md, committed first on the author's computer). Two Claude agents read the 74 cells of table A3 that have no published value, each alone, mixed with 74 published cells of the same blur.
- **Result:** 14 cells can be proposed: both readers agree and the row adds up to a printed total of another table. 31 more are agreed but no total could be made, 2 break their row, and on 27 the readers do not agree. On the 57 controls they agreed on, no misread.
- **No published table changes.** The proposals are in `proposals6.csv`, for the study's author to decide. No model uses table A3.
- **Why page 89 is blurred:** the finest part of its first tile is zeros in the PDF itself. The other three tiles are sharp when that part is left out; round five had read them blurred.

## 2026-12-31: the website in Safari's engine, and on paper

- **What was tried:** the browser tests and the sweep of every state in WebKit 26.6.2, the engine of Safari on this Mac, driven through the system's own web view; before this only Chromium had been tried. Also Google Chrome, Lighthouse, 200% zoom, text spacing, no script, a slow network with a lost file, and every section's address.
- **Map on phones and tablets, in Safari:** stopped between two steps, the page shook without end. The key is taller at some steps, which moved the steps, which changed the step. Chromium hides this by holding the reader's place; Safari does not. The map's block now always takes the same room (`site/src/keepPlace.ts`).
- **Slow data, in Safari:** sections that loaded late above the reader moved the page by up to 5,900 px. The place is now held there too.
- **Slow script, in Safari:** the words for it never showed, only a blank page. They now show after a second.
- **Links in Safari** were 43.3 px tall, not 44.
- **On paper, in every browser:** the board printed in pale grey, the map's key without its colours, and the map's steps over three nearly empty pages. `site/src/print.css` corrects the three.
- **Tests:** `site/e2e/no-anchor.spec.ts` (Chromium with its place-holding off, as in Safari), `site/e2e/print.spec.ts` and `site/tests/keep-place.test.ts`. The two browser tests, and the checks of the slow-script words and the links, failed first.
- **Not tried:** Firefox (not on this Mac), the Safari application itself, a real iPhone, a screen reader.
- **Icon of the browser tab:** the departures board with one row lit, a small drawing in the design's own colours (`site/public/favicon.svg`). Before, the browser asked for an icon that was not there.
- **No word or number of the site changed.**

## 2026-12-31: the pieces of the evening joined, and what one of them had left behind on other pages

- **The urban share with all the other conditions at once** is now on the Part 2 page too: −0.28 (−0.53 to −0.03) with a random slope, the interval to quote; −0.38 (−0.57 to −0.19) with the published kind, and −0.38 (−0.78 to +0.03) with departments left out. Only the check's page had it.
- **The model card** gives both re-reads: the 15,428 inputs, and the 45,146 other values.
- **README, four places where test readers got lost:** what the 30% to 63% counts, what the four parts are, which intervals "survives" refers to in the table of conditions, and that the page does not name the department part of the urban link rests on. Same numbers and limits.
- **Page 89 of the 2002 report:** the data's README said that no decoder could open it. ffmpeg's does, and the README now says so, with what the re-read found there.
- **No published number or verdict changed.**

## 2026-12-31: a week of code read again, four small faults

- **What it is:** a cold reading of the code that changed in the last week, with planted faults. Each fix has a test that fails on the old code.
- **`neighbour-intervals/intervals.py`:** after its last start time it skipped every part and still ended well. It now says how many parts it skipped and fails, as `holm-spread/spread.py` does. The published run is whole: 2,000 datasets in every cell.
- **`reread/compare2.py`:** a file of second looks that lacked some slots was taken as whole. It now stops. The committed files lack none.
- **`src/suppress.py`:** a table with both `hidden_by` and a filter would have had its bases set beside the wrong rows. It is now refused; no table has both.
- **`plain_errors.py`:** without R, a check said that the repository does not hold the file "Rscript". It now says that the program is missing.
- **Tests:** faults planted in the privacy audit's search for a second hidden cell passed unseen; new tests catch them.
- **Wordings of the checks' pages:** sentences on 17 pages under `docs/checks/` corrected, each read against its table first (`tests/test_check_wordings.py`). No table or verdict changed.
- **No published result changed.**

## 2026-12-31: the 2002 values that had no box, read again

- **What it is:** round five of the blind re-read (`docs/checks/reread/`, RULE-5.md, committed first on the author's computer). Three Claude agents read 700 of the 715 values that round four left out, each cell by two of them.
- **Result:** none found wrong. 605 were read as ours by two readers. **95 stay unsettled,** all on page 89, which is blurred. 15 stay unread: they are in the rows right above a set-aside department. All 112 planted errors were caught.
- **Page 89** opens with ffmpeg's decoder. Until now it was known only from screenshots.
- **The count over all rounds:** 45,131 of the 45,146 values no emigration model uses, 103 unsettled. README, data card and extraction page say so. No published value or finding changes.
- **Limit:** one model family, and no person has checked the readings.

## 2026-12-31: four points from the website's check

- **Urban finding:** the site now says, as the README does, that no condition passes the correction for 12 tests once alike neighbours are allowed for.
- **What the public history cannot show:** README, model card, reproduction page and site said "those of 30 December"; they now say "those since then", because checks went on.
- **The desk's answer on the Part 4 models:** its editor's note adds that the logistic regression's scores come from a fit later found faulty, and that it is still the winner with the corrected fit. The recorded answer is unchanged.
- **Map on the narrowest phones:** at 320 px the words for three departments took a third line and hid the key's first colours. They now fit in two.
- **No number changed.**

## 2026-12-31: the website read against the study again, two sentences corrected

- **What was compared:** every sentence, number, chart and link of the site (still offline) with the study's pages and tables. Its figures agree.
- **Map:** pointing at the department of Guatemala said "Guatemala, 1.47% of households had someone who left", which reads as the country (4.03%). It now says "Guatemala department".
- **Findings:** the lead said that "exploratory" marks a number that no rule was set for. The checks behind those numbers each had a rule, and the question came after the results; the lead now says so.
- **`site/audit/full_sweep.mjs`** still looked for five older sentences and failed on them. It now looks for today's; its five planted faults are caught.
- **No number changed,** and the first screen is as it was.

## 2026-12-31: what the plans promised and the pages did not say

- **How it was found:** an AI agent read the study's plans, designs and rules again, promise by promise, and looked for each on the result pages.
- **Never done, and now said** (`docs/results-part2.md`, "Still not done"): a secondary view of single variables, and the theme indices fitted again on all 331 municipalities.
- **Promised sentences, now written:** the reader network's error is probably too low for doubtful cells; ages can be off by one year; the network's share of hard cells has its interval, 63.6% (56.9% to 69.9%), computed after (`docs/checks/second-look/hard_interval.py`).
- **Done before, now on the pages:** the network's robustness rows read against the plan, the other readers on the same cells, the spread of the 20 imputations in every crossing, the Part 4 hand check, the range of the seeds' other scores,
  the table of residuals by tenths, and the older result of 298 and 300 of 300 cells. The README and the model card give the network's hard cells beside its 1.12%.
- **No record found:** the plan of the site asked for a blind reading of a screenshot of the gap map (`docs/plans/SITE.md`). Nothing shows that it was done.
- **No published number, verdict or rule changed,** and no model was run.

## 2026-12-31: what the rules of the checks promised, read against their pages

- **How:** a Claude agent read all 32 `RULE*.md` under `docs/checks/`, line by line, and looked for a result and a sentence for each promise. For 30 promises the result was in a table and no sentence was on the page.
- **Not done, and no page said so.** The design check never ran the secondary form of a combination. The fit audit repeated six spatial refits, not every fiftieth subset. No chance rate was worked out for two readings of finding 3.
  Nothing shows that the surveys ENEI and ENSMI were looked for. Each page says it now, and none of it was run.
- **One sentence was too kind to boosting.** Its gain of 0.79 on the test departments comes by chance in 4% to 15% of groups of 4. But it was not named in advance, and some model reaches 0.79 in 12% to 37%. `docs/checks/committee/` and the prediction page now give both.
- **Short dated sentences** on 14 check pages for the results that stood only in tables. One is less kind than the page was: in the check of Part 4's intervals, the cautious interval is too narrow for the rates by sex and department, 79.9% to 89.9% for these 18 departments.
  Some results still stand only in their tables.
- **Corrected before publishing, after an independent recalculation:** eight of the new sentences said too much or left out which measure or interval they used. One said that all 200 refits of Part 4 converged; that was never recorded.
- **Left as they were:** the committed rules, the tables and every published verdict and number. New tests read the added figures from their tables (`tests/test_promised_results.py`).

## 2026-12-31: whole households, one wrong sentence and the limits of the pooled run

- **Found by a recalculation with separate code.** It gave the same numbers and the same verdict, "cannot tell". It also found a wrong sentence on `docs/checks/whole-households/README.md` and limits that the page did not state.
- **Corrected:** the page said that pooling the survey years does not change who is asked. It does: the four surveys cover people who entered in 2008-2016, 2008-2017, 2008-2018 and 2008-2019, and the last includes arrivals after the census.
  "Both sides count only people still abroad" holds for the survey of 2018, not for the pooled years; the outside check says so too.
- **New, exploratory:** amendment 4 of the rule was committed first, then the run. The pooled interval of 63% to 80% women took the survey's size as exact. With the error of the size it is 62% to 82%.
  The survey of 2019 counts the same arrivals 12% higher; at that size, with the average undercount, 85,000 women and 53,000 men are missing, 61% women (56% to 68%), and most of the missing are women in four of the six readings, not five.
- **Also stated now:** deaths and moves to a third country are not handled; two choices in the script; and that "72% to more than 99%" runs from the middle count to the most.
- **Tables:** `size.csv` and `same_arrivals.csv` are new. No earlier table or verdict changed.

## 2026-12-31: the counts of the re-read side by side, and the survey years named

- **The re-read, both counts together:** 15,425 of the 15,428 inputs, and 44,431 of the 45,146 other published values. The three cells that look misread are in a test department, so "none found wrong" does not cover them. README, data card and extraction page say so.
- **Whole households:** the page's first answer now names the survey year of each range, 2018 alone or four years pooled.
- **Tied:** the new sentences of the README and the extraction page are filled from `docs/checks/reread/summary4.json` and `left_out4.csv` by the tests.
- **No published result changed.**

## 2026-12-31: the published 2002 values the study does not use, read again

- **What it is:** round four of the blind re-read (`docs/checks/reread/`), by 112 Claude agents and 8 more for second looks. The rule was committed first, on the author's computer.
- **Result:** 44,431 of 45,146 values read. **None found wrong, 8 unsettled, 715 not read.** The eight have a digit nobody could read; the printed sums fit our values. All 1,335 planted errors were caught.
- **Limit:** all readers are of one model family, so a mistake they share with us would not show, and no person has checked the readings. No published value or finding changes.
- **Correction on the way:** the rule first said that no model uses these values. That holds for the emigration models; the project's reader network was trained on 29,328 of them.

## 2026-12-31: all 4,000 spatial refits repeated

- **The 3,830 fits behind `reports/espacial_estabilidad/` that had not been repeated** were run overnight, under a rule committed first (`docs/checks/refits-sample/RULE-rest.md`). All 3,830 have the same bytes as the study's own; none failed and none was cut off.
  With the random sample of 150 and the 20 of the first subset, that is all 4,000.
- **It shows** that the same code and inputs give the same numbers on the same Mac. **It does not show** that the model is right, or that another computer gives the same.
- **Pages:** the check's page and `docs/REPRODUCE.md` now say all, not a sample. No published number changed.

## 2026-12-31: two results that a rule asked for and no page gave

- **Part 4's refits (`docs/checks/part4-variance/`):** the rule asked for a control on the full data before any searched refit. It ran on 2026-12-26 and passed (department SD 0.598, score 2,301,124.58), but only a commit message and a log on the author's computer said so.
  The page now gives it, with where the record stands and what it does not show. It was not run again.
- **Outside sources (`docs/checks/external-validation/`):** the rule asked for the largest and the smallest R in the answer. They were only in the table; the answer now gives them, 2.41 and 0.20.
- **No published number or verdict changed.** Both gaps were found by reading the rules of `docs/checks/` against their pages.

## 2026-12-31: whole households, the run with four survey years that was promised and missed

- **What was missed:** the rule of `docs/checks/whole-households/` (2026-12-26) asked for its test also with the four survey years pooled. Only the other variant, against 38%, was run, and no page said so. An AI referee found it on 2026-12-31.
- **Now done:** amendment 3 of the rule was committed first, then the run. **The verdict stays "cannot tell"**, and so does the verdict of every other reason.
- **What moved:** with the average undercount, 70,000 women and 29,000 men are missing from the census, 71% women (63% to 80%); with 2018 alone it was 74,000 and 25,000, 75% (63% to 90%).
  If the survey misses newcomers more often, whole households reach its share in 72% to more than 99% of draws (44% to 97% before). So the pooled years are kinder to that reason, under that assumption.
- **What stays 2018:** who people without a spouse live with, the entry years, the undercount rates and the check by dates. No other year is in this repository, and nothing was downloaded.
- **Tables:** `pooled.csv` and `pooled_reasons.csv` are new; the earlier tables did not change. No sentence of another page changes, because they carry only the verdict.

## 2026-12-31: plain error lines also work on a newer Python

- **Found by GitHub's checks, not on the Mac:** ten tests failed there. Python 3.14.11 clears a script's file name before its last error is shown; the Mac's 3.14.6 does not.
  A check script that lacked a file or an argument then showed a long error instead of one plain line. `docs/checks/plain_errors.py` now keeps the name from the start.
- **New test** that clears the name by hand, so the fault shows on any version. No number, table or result changed.

## 2026-12-31: the result pages below the verdicts are filled from their tables too

- **New list (`tests/published_numbers_more.py`):** 421 sentences of ten result pages, each filled from its committed table and looked for on the page: Part 1 (prediction), Part 2 and Part 4 below their verdicts, the two pages of Part 3,
  and the pages on the scan, the network, the desk, the assistant and the error budget.
  Seven more were added when the branches were joined: the two readings of model (c)'s graph and the census of 2002.
- **Numbers with no committed table** are listed with a reason and only kept as written: levels and bars fixed by a rule, assumed values, and a few counts from logs or from files that are not published.
- **What it does not reach:** step numbers, the levels in table headings, and tables that other tests already read. Their count per page may fall but not grow.
- **No published number changed,** and none was found to differ from its table.

## 2026-12-31: the check of intervals for alike neighbours claimed too much

- **Corrected after a cold audit** (`docs/checks/neighbour-intervals/`): the page said that the interval that passed "also holds with other neighbours". It holds only in part: its single intervals for the two distances miss in 9.5% to 14.7% of
  those datasets, and an outside check with likeness over 150 km found 6.9% to 9.9% false findings after Holm.
- **Added to the verdict:** the distance to the capital newly excludes 0, only with that interval's own neighbour graph. The urban share excludes 0 with all three kinds of neighbours tried, narrowly, and passes Holm with none.
- **Taken back:** that the real data look like the hard setting. A likeness that fades with distance fits somewhat better.
- **No figure of the tables changed.** The auditor recomputed them all with no difference; its scripts are in `audit/`.

## 2026-12-30: an interval that keeps the 5% also when neighbours are alike

- **New check, `docs/checks/neighbour-intervals/`** (exploratory, computed after; rule committed first): four other intervals on 32,000 simulated datasets, 2,000 per cell.
- **One of the four passes:** a random slope in a model with effects alike between neighbours. It reports a false finding in at most 2.5% (plain) and 1.8% (hard) of datasets; the recommended intervals reach 7.9%.
  Average power is the same or a little higher, but lower for the border distance.
- **On the real 12 conditions** none survives Holm, as before. With this interval, earlier emigration and the border distance include 0; the urban share still excludes it.
- **Also** (cold code review, 2026-12-31): `holm-spread/spread.py simulate` now fails when parts were skipped for the hour; before, it said nothing. The command written in `site/scripts/check-live.mjs` now works. No number changes.
- **A fault was found after the results were read:** a step that failed unseen in 15 simulated datasets. Fixed, those parts run again; no verdict changed.
- **No published number and no recommendation changed.** The author chose to say this in one sentence of the README and the Part 2 page, beside the published ranges.

## 2026-12-30: the census of 2002 beside the gap between women and men (after the results, from outside sources)

- **Added:** the census of 2002 listed 276,215 emigrants, 42.6% women; our 2018 tables have 21.5% of 150,278 (18 departments, left in 2008–2018). The forms differ (permanently, returned people, period). Four readings, which can combine, are named and none is chosen. No result changes.
- **Where:** README, `docs/results-part4.md`, the data card (both questions side by side) and `docs/checks/external-validation/`, with five new rows in its `sources.csv`. A test recomputes the 2018 share.
- **Earlier emigration:** "by department only" now says that this is so here. The public 2002 sample has the question for smaller areas; it has not been used.
- **Website:** one sentence beside the table by sex.

## 2026-12-30: model (c)'s graph rule allows two readings (new check, `docs/checks/fold-graph/`)

- **What:** the pre-registration says that (c)'s graph of neighbours is rebuilt in each fold, and not how. The code drops the edges of the municipalities left out. A new triangulation in each fold is the other reading; it was run after the published result was known, and is labelled so.
- **What holds:** no model beats the baseline by the 0.5-point bar in either reading, in the main run and in the three sensitivity runs.
- **What depends on the reading:** (c) is not calibrated as published (slope 0.70), and is with the other graph (0.87). On the gap map 6 of 266 development municipalities change class at 90%.
- **Where it is said:** the prediction page and the gap map's section, both rows together; a dated note in the rules audit. **No published figure changed,** and the 4 test departments were not predicted again.
- **Corrected on 2026-12-31, after a cold audit** that reproduced every figure: the new slope is loosely known (95% interval about 0.25 to 1.28), one fold holds more than all of the gain in error, and the study's own record (D-20) points to the published reading. The explanation drawn from one fold is withdrawn. `audit.py` has the figures, computed after.

## 2026-12-30: each number of the front page is filled from its table

- **Why:** a review changed numbers on the pages on purpose, and many changes passed every test.
- **New list (`tests/published_numbers.py`):** each sentence of the README, the model card and the verdicts of the prediction, Part 2 and Part 4 is
  filled from its committed table and looked for on the page. A number outside the list fails too, unless a short list of exceptions gives the reason.
- **Rate tables:** each observed rate must be departures over person-years, and each modelled rate must lie inside its interval.
- **`reports/SHA256SUMS`:** the hash of every published table, checked by a gate. A rerun that changes a table must write the list again.
- **Two older tests** compared the text with typed figures; they now read the tables (the nine unchecked columns, and the 7.6% on the test departments).
- **No published number changed.**

## 2026-12-30: checks that could not see a fault (branch feat/gtm-m10-w30-guards)

- **No published figure, table or rule changed.** A search for holes in the tests found seven kinds; each is closed by a test that was tried on a planted fault and on a look-alike that must pass.
- **New tables (privacy):** `tests/test_new_tables.py` reads every CSV and TSV outside `data/`. A table by municipality must be masked or listed with a reason, whatever its columns are called.
  A score may show no more decimals than its rule, and a renamed column fails. The list is `config/score_tables.json`; six existing tables with more decimals wait there to be judged. JSON files and figures in the text are not covered.
- **Rules:** the text of the Part 2 and Part 4 rules before their first amendment is pinned by its SHA-256. A rule that loses its declared bars now fails, and `.gates` checks the reading rule's layout too.
- **Audit cards:** a failed row on the two oldest cards is seen. They do not meet the card checker's layout, so they have a test and no gate line.
- **Three tests that missed their own fault** now see it: the ratio of the two municipality types without its interval, the corrected Part 4 model with a worse score, and a date format removed from the assistant's contract.
- **Data folders:** a file that its folder's `SHA256SUMS` does not list now fails.

## 2026-12-30: the front page answers its question, and says what was read again

- **The re-read of the 2002 values covers the 18 development departments,** not every input: the pages said "the values the study uses". The inputs of the 4 test departments were not part of it.
- **README:** the answer now says that no condition is firmly established; who made the study and what the AIs did; how many people were listed as having left; and that "17% to 57%" is about arrivals in the United States, not all emigrants.
- **Model card, reproduction page and site:** for the checks of 30 December too, the public history cannot show that the rule came first. The Part 2 page and the model card now give the false-alarm rate of the Holm column (22% to 46%).
- **What "urban" means in the 2002 census** is now written in the data card, and the Part 2 page says what it does to the urban link. No result changes.
- **Labels:** look-alike households, not municipalities; the site gives the 20% lower odds beside its table.

## 2026-12-30: every number on the pages traced to its table

- **What was done:** each number in 66 pages and site files was compared with the table it comes from. No headline result and no verdict changes. The pages below had a wrong, badly rounded or too strong statement.
- **Yearly rates (Part 4):** the published intervals held the true rate about 68% to 82% of the time, not 70% to 80%: the rounding hid the lower end. The cautious interval's worst single group is 44% (in the setting with a few extreme places), not 64%.
  The main reason for the narrow intervals is the fixed map: a later check measured it.
- **`docs/checks/interval-coverage/`:** one row of the missing-condition table pooled two settings (largest change 0.2 points), and a source table held a wrong standard error (0.3546; it is 0.3082). The intervals and p values were right.
- **`docs/checks/committee/`:** "holds in 100% of simulations" needs a missing condition that makes the whole gap.
- **Women and men:** "the census misses most of the women" now says "if that survey is right".
- **Urban share and neighbours:** with something unmeasured behind the whole association, urban share passes the check with both ways of drawing neighbours in 91% to 100% of simulations. The 93% was for one way alone.
- **Part 3:** the count 386,013 cannot be recomputed from the published pattern table; the page says so.
- **Answer key of the 2002 report:** with both corrections, Claude's upper bound prints as 2.9%, not 3.0%, and the whole-row reader's error as 12.1%, not 12.2%. The published scores stay.
- **Numbers with no table** (run times, tolerances, planted tests) are now marked as printed by the scripts, not saved.
- **Labels:** the women-to-men figures now say which years they cover (0.23 in the model, 2008–2018; 0.29 in the published rates, 2008–2017). "13% lower odds" is for 20 points more urban. On the site, the national rate is no longer counted as a model: four models, not five.
- **Smaller:** the typical miss of the models is 3.1 to 4.0 points, not 3.1 to 3.5; the models' level gaps differ; a few second decimals.

## 2026-12-30: two independences of the diagram that were never tested, and scorers that refuse incomplete files

- **The causal diagram implies 16 independences, not 14** (9, not 7, after Amendment 1). The two left out, services with labour and housing with labour, are now tested with the same method, computed after: both uninformative, one of them failing before Holm.
  No verdict and no estimate changes. Dated notes in `docs/prereg-part2.md` (at its end; the committed text is untouched) and `docs/results-part2.md`; `docs/checks/diagram-independences/` has the runs, and a new test derives the list from the arrows.
- **`src/compare.py`, `src/seed_check.py` and `src/step9.py` refuse predictions with a missing value.** Given the published files, whose hidden counts are blank, they printed other numbers without a word. No published table came from such a run.
- **The five R fitting scripts run from a folder with a space in its path** (`tests/test_r_paths.py`); before, they did not find `fit_check.R`.
- No published figure changed.

## 2026-12-30: plainer words after a cold reading, and four statements corrected

- **README and site:** a phrase that could be read backwards ("excludes no association"), the type with more Maya people read as a cause, a share that looked like a rising trend, and headings that said more than their text. The paragraph on women and men and the one before
  the desk's questions are shorter; every source stays one link away. No number of a finding changed.
- **Limits said earlier:** the README's first lines now give the size of the undercount (17% to 57%) and say that the yardstick is weak too.
- **`docs/checks/rates-intervals/`:** a learned tail of 5 does not show that the real data are like the hard setting; it comes up as often in another one.
- **`docs/checks/holm-spread/`:** the range for the hard setting is 35% to 59% with the interval that fits it, not 45% to 59%.
- **`docs/checks/misread-stress/`:** 135 planted errors take 0.03 points from the best gain of each set; the 0.07 was for one model. Finding 3 is not settled if all errors fall in one theme.
- **Checks of 30 December:** their pages say that the public history cannot show that the rule came first.

## 2026-12-30: the map's lines no longer change the colours under them

- **The fault:** where lines crossed, their ink added up over the departments. By calculation, 7 of the 22 looked for 36% to 70% of their area like a darker band of the key than their own.
- **The change:** over the land the lines are now one layer of the same ink, however many cross. Over the sea nothing changes, and each department's own lines still start dark on its own land.
  What remains is those starts: under 10% of any department and under 3% of the land. `site/tests/map-ink.test.tsx` keeps it there and fails on the old map.
- **Pointing at a department** no longer works out every shape on the map again (`site/tests/map-hover.test.tsx`).
- **"Who left" without its file** said that no group met the publication rule, which was false. It now says that the data is missing from the build.
- **The largest group's sentence** now says when a hidden count is missing from its total. No count is hidden today, so the page reads the same.
- No figure changed.

## 2026-12-30: how large a gain the design could have found

- **Joined with the list of published numbers:** the detectable gains and the shares in 10 are now filled from their tables; the old power figures left the README, the model card, the prediction page and the site.
- **Repeated by a second program,** written without opening the first one's code (`docs/checks/design-power/replica/`). They agree on a straight line and differ on combinations; the words now cover both.
- **New check, `docs/checks/design-power/`** (exploratory, computed after): 127,050 simulated datasets with a known true gain, sent through the study's five models and its rule. No published result changes.
- **The answer:** if conditions act in a simple, straight-line way, a gain of 1.5 points would probably have been found and one of half a point in roughly 3 to 4 of 10 cases; for 1 point the answer runs from under half to nearly always, depending on assumptions. "No model beat the baseline" argues against a large, simple gain, not against a small one, nor against one that comes only from conditions in combination (there, 1 point would be found in roughly 1 to 4 of 10 cases).
- **Corrected twice before anything was published.** The first version's worlds made one model steadier than it is in the study, a comparison that the rule had promised and the page had left out. Results are now read at the study's own interval width, as ranges.
  A cold audit then found that this step hides a choice, how the noise behaves at larger gains. The page now shows what other choices give. The old figures stay there, marked as superseded.
- **The published range, 0.70 to 1.31 points, stays; its low end is optimistic.** `docs/rule-mde.md` and `docs/results-prediction.md` say why, with the date.
- **What the order rests on:** the rule and its first three amendments were fixed by file hashes on the author's computer and were not in git before the results. Nobody outside can verify that order, and the page says so. Amendment 4 was committed before its results.

## 2026-12-30: a fault in the assistant's program, and small repairs (branch feat/gtm-m10-w30-agentfix)

- **The assistant could be cut off before its last message.** After six tool calls, a model that asked for a seventh got the note "give your final answer now" only on paper: the program stopped before sending it.
  Some of the 5 invalid answers of the sealed run may come from that; how many is not known, because the last message was not saved. **The published scores stay; nothing was run or scored again.**
- **Repaired in `src/agent_loop.py`:** the note is sent, the model gets one last turn without tools, and its last message is saved. Three new tests fail on the old code. The new turn was tried only with a made-up model, not with LM Studio.
- **Said where the bars are told:** results page, README, model card and the site's desk.
- **Reading of the 2002 report:** the interval of the two-reader vote against Claude leaves out the variation inside page 89. With it, −24.0 to −8.8 points instead of −22.6 to −10.6. The published interval stays.
- **2002 data README corrected:** the totals of 1981 and 1994 can't be checked from the file, and 74 cells are still doubtful, not 1,092. A test keeps both in step.
- **Described, not changed:** two faults in the imported extraction scripts, kept byte-identical (`extraction/SOURCE.md`); 21 corrected cells that name no reader; a citation rule in the scorer that is looser than its text.

## 2026-12-30: every 2002 value the study uses, read again

- **What it is:** two more rounds of the blind re-read (`docs/checks/reread/`), 4,000 random cells and then all that was left, by 36 Claude agents. The rules were committed first, on the author's computer.
- **Result over the three rounds:** 15,425 of 15,428 values read. **None found wrong, 2 unsettled, 3 not read.** The two have a blotted digit; our values for them rest on the printed sums. All 448 planted errors were caught;
  the 733 cells read twice agree. This count replaces the bound of 135 possible errors.
- **What went wrong on our side:** the script that cuts the images put the brackets on or beside a neighbouring column or over two rows in 9 of the 13 cells that first disagreed. They were cut again and read by a new reader.
- **Limit:** all readers are of one model family, so a misread they share with us would not show. No published value or finding changes.
- **Where:** README, extraction results, model and data cards, and the page of the misread stress test.

## 2026-12-30: what the public history can and cannot prove

- **Correction:** the README said that rules came before results, with no word on 11 later checks (26 to 29 December) whose public history was condensed. It cannot show that order; only the author's own copy does.
  The README, `docs/REPRODUCE.md`, the model card, Part 2, Part 4 and the site now say so. The rules of the four parts are not affected.
- **Commit numbers:** six check pages cited commits that are not on GitHub. Each now gives the date of its public copy, whose rule text is the same, compared with git. Pages that called their commits "local, not pushed" are up to date.
- **What a clone can run:** `docs/REPRODUCE.md` names the checks that need private files, and gives the count of tests with its commit.
- **The fit audit's page** says which of the 40 later files with a fitting call it audited: 10. The other 30 it did not. A test keeps the page and `inventory.py` in step.
- **A check that no longer ran:** since 26 December `docs/checks/cluster-intervals/part2_departments.py` and one step of `interval-coverage/run.py` stopped at a stricter test in `src/part2.py`. Both run again (`cluster-intervals/random_slope.py`).
  The first gives the committed tables back.
- **Time of the main command:** the README said about 30 minutes. That holds with 9 processes; with 3 it takes over an hour.
- **Wrong command on a check's page:** `docs/checks/replication-2/` said `types_checks.R 3`; its files were made with 2 processes, and the random draws depend on that number. With 2 they come back with the same bytes. The readings hold with 1 to 4.
- **What a clone gives back:** `docs/REPRODUCE.md` now counts the checks tried in a clone (54) and names the 6 that change a committed file, and why.
- **Part 4's cautious interval:** the page now says what the setting is where it holds less often: a few extreme places. No figure of any finding changed.

## 2026-12-30: three more ways to make the yearly rates' intervals, none good enough

- **New check** (`docs/checks/rates-intervals/`, rule first, descriptive, computed after): can an interval hold the average rate in departments like these in all six simulated settings, without being wider than the cautious one? None of the three tried does. **The cautious interval stays the one to quote; no published interval or rate changes.**
- **With a few extreme places** (`heavy`), it holds 85.3% of the time. An interval that learns the tail from the municipalities holds 91.5%; one that is told the tail holds 97.1% but is 5% to 14% wider in the other settings; a studentised bootstrap holds 65.7%.
- **Not shown to be impossible:** two bounds leave room for a method not tried here.

## 2026-12-30: more of the study's tables repeated

- **Sensitivity runs:** all four were repeated, and the three tables of `reports/sensibilidad/` came back with the same bytes. Before, only the control run was reported as repeated.
- **Spatial refits:** a random sample of 150 of the 4,000 fits behind `reports/espacial_estabilidad/` came back with the same bytes. The size and the seed were committed before the first fit (`docs/checks/refits-sample/`). With the 20 of the day before, 170 were repeated and 3,830 were not.
- No result file and no code of the study changed.

## 2026-12-30: a stricter check of the published tables' small counts

- **What changed:** the audit now uses what a reader knows about why a cell is empty, checks tables that share totals together, and names only tables when it fails. It refuses a shown cell that is not a plain number.
  Why and how: `docs/rule-suppression.md`, Amendment 4, added after the results.
- **What stays the same:** every published table. All pass the stricter audit.

## 2026-12-30: would the findings survive 135 misread values of the 2002 report?

- **What was added:** `docs/checks/misread-stress/` plants realistic misreads in the study's 2002 inputs and computes the findings again, 2,334 times. Its rule was committed first. Exploratory, computed after.
- **Answer:** with 135 errors, the most that may remain, the four findings tested survive: no model beats the baseline (changed in 0 of 40 sets), the lower emigration where the urban share is higher (0 of 600), none of
  the 12 conditions survives the correction (10 of 600) and no stable number of municipality types (0 of 120).
- **Not settled:** the urban share's interval to quote ends at −0.01, and includes 0 in 50 of 600 sets. The README and Part 2 say so beside the interval.
- **What stays the same:** no published value or finding. `docs/checks/reread/README.md` points to the new page.

## 2026-12-30: how false findings depend on the spread between departments

- **New check, `docs/checks/holm-spread/`** (exploratory, computed after; rule committed first): own code, 36,000 simulated datasets, 3,000 for each of 6 spreads in 2 settings.
- **The published 22% to 46% is confirmed** (21.4% and 45.1% at a spread of 0.17). It holds for the published intervals; the recommended ones stay between 1.1% and 7.4%.
- **What is new:** the plain rate goes from 6.1% with no spread to 51.8% at 0.35. The hard one is already 35.0% with no spread, because neighbours are alike there. So the spread explains only part of the 46%.
- **The real data** put the spread at 0.235 (0.166 to 0.326), or at 0 to 0.327 if neighbours may be alike. A second program (mgcv) gives the same 0.235. No published figure changed.
- **Two sentences completed:** the README and the site said that the 22% to 46% depends on how much associations differ by department. They now also name neighbours that are alike, and say that the rate is that of the published intervals.

## 2026-12-30: Pillow 13.0.0 in the pinned packages

- **What it is:** the image library moves from 12.3.0 to 13.0.0 in `requirements.in` and `requirements.txt`. It fixes 43 of the 44 open GitHub alerts on Pillow. The one left has no fix yet; it is about `ImageMath`, which the study does not use.
- **No image changes:** all 148,898 cell images of the 2002 scan, cut again with 13.0.0, have the same pixels. What the reader network is given is also the same, value for value.
- **The files' bytes do change.** So the recorded hashes (`data/cells/crops.sha256`, `data/eval/read_list.jsonl`) stay those of 12.3.0, the version the readers saw. No published number changes.
- **On the Mac,** `.venv` still has 12.3.0: it is not installed there yet.
- **Two scripts for later:** `scripts/pillow13.sh` holds the steps of that install, and `scripts/rehash_crops.py` records new hashes only if every image keeps its pixels. The recorded hashes have not been rewritten.

## 2026-12-30: three GitHub actions updated in the study's and the shared workflows

- **What it is:** `actions/checkout` 5 to 7.0.1, `actions/setup-python` 6 to 7.1.0, `actions/setup-node` 5 to 7.2.0, pinned by full commit SHA. Each SHA was compared with its version's tag on GitHub.
- **Not changed:** the Customer Behavior Lab's workflow, because a change there can upload its live site. The secret scan's own action (gitleaks) also stays.
- **Not tested:** the new versions run only on GitHub, so the first push is their first run in these workflows.

## 2026-12-30: one loose phrase replaced on two pages

- **What changed:** "no longer clearly narrower" read like a test, and none was made. `docs/results-part4.md` and `docs/checks/external-validation/README.md` now give the ratio of the two odds and say what the interval cannot test. No figure changed.

## 2026-12-30: a strict first visit to the site before it goes online

- **Upload:** an old run that is started again, or approved late, no longer puts an old version online. The upload now asks GitHub where `main` is at that moment and stops if it is not at the named commit, or if GitHub does not answer. Before, it compared the name only with the run's own commit.
- **Upload, second look:** the step also stops when git fails after a right answer, or answers about another branch whose name ends like main's. The first version let the first of these pass.
- **Upload, after a review:** the same question is asked again right before the upload, so a move of `main` during the build stops it. The upload job no longer shares a queue with other runs: there, an old run started again could cancel a newer upload.
- **No script:** when the page's script was late, failed or did not run, the visitor saw a blank page. After one second it now shows the title, says that the page needs its script, and links to the study on GitHub.
- **Wrong address:** it showed the whole study under the title "Page not found". It now shows a short page that says so and links to the study.
- **One bad data file:** a file of another shape, as when an open page loads a newer version's file, left the whole page blank. Now only the section that needs it says that it could not be shown.
- **Security headers:** Cloudflare Pages will send a Content-Security-Policy that allows the site's own files only, and no other page may show the site in a frame. It also sends `nosniff` and a referrer policy; the noindex mark stays. A browser test opens every chapter under these exact lines and expects an empty console, and `check-live.mjs` compares every header with the build.
- **Map key:** on a short wide window, such as a laptop at 200% zoom or a phone on its side, the last lines under the map were cut off. From 384 px of height the pinned map now leaves room for its whole key, and its year letters stay at 11 px or more. Below that height, as on a phone on its side with the browser's bar, both do not fit: the map scrolls away with its key, so the later steps are read without the map beside them. Checked in Chromium at 648 sizes, 821 to 1440 px wide and 300 to 760 px high.
- **What stays the same:** no figure and no word of the first screen.

## 2026-12-30: new words on the site's first screen, chosen by Hugo

- **Opening sentence:** "Emigration is uneven across Guatemala. No model built on 2002 conditions predicted where people left in 2008 to 2018 detectably better than each department's earlier emigration, itself a weak guide." The old one said that emigration leaves "from a few places".
- **First line:** after 11.28% and 4.03% it now says "Both are probably too low." The reason stands under the table. No figure changed.
- **What it costs:** one row of the table less at first sight, on phones and at 1280 by 720. The limits in the browser tests moved by that much and no more, with a dated note.

## 2026-12-29: the site says which municipalities 4.03% covers

- **What changed:** the site compared the leading department with "4.03% nationally". That share covers the municipalities whose counts are published, as the README already said. The first line, the map's first step, the map's key and the note under the departures table now say so.
- **The departments' shares:** the note under the table says once that they cover published municipalities only. No figure changed.

## 2026-12-29: the check scripts say in one line which file is missing

- **Missing files and arguments:** a script of `docs/checks/` that needs a file a clone does not have, or an argument, now ends with one line that names it (`docs/checks/plain_errors.py`). Any other error is shown in full.
- **No half-written tables:** the scripts of `finding3`, `interval-coverage` and `part3-lean` that build on an earlier step stop before they write when its files are missing.
- **`fit-audit/inventory.py`** passes. It lists apart the 29 files with a fitting call that came after its rule, named in a dated note of RULE.md, and replaces `inventory.txt` only with `--write`.
- **`docs/REPRODUCE.md`:** the sensitivity runs and the refits behind spatial stability have their commands and what came back. The control run gave the published numbers, and 20 of the 4,000 refits gave the same bytes; the rest was not repeated.
- No published result file changed.

## 2026-12-29: the site made ready to go online (nothing is online)

- **Upload:** the site's workflow can put it on Cloudflare Pages, only when a person starts it by hand on `main`, and only after its checks. The person names the commit, and the upload stops if `main` is at another one. A push or a merge never uploads. Hugo's approval in GitHub is a second lock. Until the token is set up in GitHub, the job stops at its first step.
- **Links:** the site's links to the study point to `main`, not to the study's branch. They answer once the study is in `main`.
- **Checks on a web address:** the browser tests and Lighthouse accept one (`SITE_URL`), and `site/scripts/check-live.mjs` compares every served file with the build.
- **Back and reload:** a reader who followed a source and came back landed at the top of the page. They now return to their place.
- **What three simulated readers missed** (one AI model in three roles; no person read it): the answer on Los Amates has an editor's note that its interval includes zero; the site says that six audit checks stay failed, and what no log proves; it gives the check of the yearly rates on the 4 test departments; it says that figures for people and households describe groups; the assistant's answers open with "Not a live assistant", and say that always refusing would have passed four of the seven bars; two findings open with a plain sentence; the gap map's label names the department as one. No figure changed and no limit was dropped.
- **Not done:** the first screen's text; Safari, Firefox, a screen reader, a real phone.

## 2026-12-29: two sentences made exact after a recalculation

- **Women and men, what we now say:** Among people whom households listed as having left in 2008–2017 and still being abroad, women's odds were 0.23 times men's (0.17 to 0.31) in the model, 0.29 in the published rates. One US survey points to a narrower gap over 2016–2019: 0.59 for everyone, even families with nobody left to list them, and 0.45 for non-citizens with no spouse there, closest to those a household can still list (groups chosen after the figures were read). Border arrests, returns from Mexico and a remittance survey, each taken whole, do not clearly: 0.28 to 0.31. Returns from the United States point the other way, to a wider gap: 0.10. We lean towards the US survey, a judgement: it counts people living there, while arrests and returns count other people or events, and the remittance survey asks households too. We cannot tell whether households that left whole explain the difference.
- **Why:** "0.10 to 0.31" for four sources hid that one points the other way. Three are near our figure; people returned from the United States are the fourth. No figure changed.
- **False findings after Holm's correction:** "where nothing is there" was wrong for the 22% to 46%. In those simulations every average association is zero, but associations differ by department, with a spread that we assumed.
  A recalculation with other code gave 24% and 51%, and 10% with a smaller spread (`docs/checks/interval-coverage/`).

## 2026-12-29: who wrote the code, and points from an AI examiner

- **Who wrote the code:** two pages said that a local model wrote most of this project's code. That was true of the main code until 26 December, not of the whole today. Both now say who wrote what, with a rough count by `git blame`
  (`docs/checks/code-authorship/`).
- **A municipality's own record:** the README, the model card and the site now also say that, with that record known, the 2002 conditions do add: 0.64 points (0.35 to 0.94), over the bar. Exploratory, and still not a forecast.
- **Said where it matters:** the 0.52 correlation seen before Part 2's rule; the exceptions to "each rule before its result"; an outside survey that does not agree on which departments send people (0.11); emigrants are placed where the household lived in 2018.
- **The 21 corrected cells:** 15 broke a printed row total, so the totals did catch them. The README said they could not.
- **D-44** (six cells of C2) is marked as approved on 2026-12-29. No published number or finding changes.

## 2026-12-29: refitting the recalibration map does not fix Part 4's intervals

- **What it is:** `docs/checks/map-refit/` refits the map inside each of the 200 resamples of departments, on predictions with every copy of a department left out. Rule committed first, after the earlier check had been read. 6,000 simulated datasets, then the real cells once.
- **Result:** it helps, but not enough. For departments like these, the two versions held the true rate 86% to 98% of the time in five of six settings and 74% to 75% when a few places are extreme.
- **So nothing changes on the pages:** the cautious interval stays the one to quote (97% to 99% in five settings, 85% in the sixth). No published rate or interval was replaced.
- **Now measured:** the fixed map is the main reason why the published intervals are too narrow. An outside simulation that gave about 98% for refitted maps is not confirmed.

## 2026-12-29: more reports came back the same from a clean clone

- **Added to `docs/REPRODUCE.md`:** Part 2's models and the prediction pass `scripts/reproduce.py`; the other prediction files, the post-hoc model and the Gaussian-process seed runs come back the same.
- **Not repeated:** the sensitivity runs and the refits behind spatial stability.

## 2026-12-29: a link to a section opens on it, and a plainer note on women and men

- **Links to a section:** opening the page at `/#desk`, or at any other section, showed the top of the page first and then jumped. It now opens on the section and holds it there while the data loads. The reader can still scroll away at any moment. A reload waits for the data, as before.
- **Women and men:** a reader stopped at "do not clearly" and at two figures for the same thing. The note now says what the arrests, returns and remittance survey do not clearly point to, and what 0.23 and 0.25 each count. No figure changed; the README keeps its shorter wording.

## 2026-12-29: an independent recalculation of the newest checks

- **What it is:** the main numbers of six recent checks were computed again with other code. Every main verdict held; two sentences were corrected.
- **Neighbouring municipalities (Part 2):** "93% to 100%" was written as if it held for any unmeasured condition. It belongs to the two we had tried; a third one gives 59%. "Weak support" stays.
- **Part 4:** the departures expected before the recalibration map were from the older, faulty fit. With the corrected fit they are about 105,000 (−17%), not 107,298 (−15%). No published rate changes.
- **Part 4, coverage:** the worst case, 43%, is now also on the results page.

## 2026-12-29: bugs planted to test the tests (branch feat/gtm-m10-mutation)

- **What it is:** mutation testing by hand. 125 realistic bugs were planted in `src/` one at a time, and the tests that reach each module were run.
- **Result:** 107 were caught and 18 were not. Of those 18, 13 now have a test that fails on the bug and passes on the code: 11 new tests and one new check in an older test.
- **Left without a test:** 5. One changes nothing unless a random draw falls exactly on a boundary. Four are about the upper bound of the emigrant count, and the tests on the real files pass with them.
- **No mistake was found in `src/`,** and no published number changed.

## 2026-12-29: an outsider's run from a clean clone (branch feat/gtm-m10-outsider)

- **What it is:** the study was cloned afresh and run with only what the repository says. No published number changes.
- **`docs/REPRODUCE.md`** lists each report with its command and what came back, what a clone cannot do, how to build the site, and which tests skip and why.
- **Missing files:** 14 command lines that need INE's 2018 files, what is made from them or the file with the test departments stop with one sentence that names the file and the page to
  read. They ended in a traceback (`src/cli.py`, `need`).
- **`src/mde.py`** refuses the published predictions, which leave out hidden counts. It gave other numbers without a word. `src/gap_map.py` says why it refuses them.
- **`docs/checks/finding3/fixed.py`** makes the folder it writes to.
- **"Ask the study":** scoring the current files gives 23, 29, 34, 36 and 33; the page had 28 and 35 in place of 29 and 36.

## 2026-12-28: six more misread values of the 2002 census corrected

- **What was wrong:** six cells of table C2 (households with a business at home), off by 3 each. They cancel in pairs, so their columns added up.
- **On what evidence:** no row total exists for these columns. Two blind readers and the study's own reader network give the same
  new value, under a dated exception to the rule, written after the readings were seen (D-44).
- **Left out:** three cells in Suchitepéquez look wrong too, but only one kind of reader has read them. They stay as published.
- **Nothing else moves:** no model uses these columns, no finding changes, and the scan readers keep their published scores.
- **The random re-read** (`docs/checks/reread/`) had used these six as planted wrong values. It still compares its readings with the values published then, and its result is the same.

## 2026-12-28: the site's opening sentence corrected

- **What was wrong:** it said nothing in the 2002 census predicted where people left better than the earlier pattern. That
  earlier pattern, each department's earlier emigration, comes from the same census.
- **Now:** "no model built on 2002 conditions predicted where people left in 2008 to 2018 detectably better than each
  department's earlier emigration". The README already said this. No number changes.

## 2026-12-28: why the input tables keep small counts

- **Said openly:** the data card now explains why the tables in `data/derived/` keep counts that the reports and the site do not show. They are sums of
  census files that INE offers for public download, and others need them to check the study.
- **No data file changed.**

## 2026-12-29: plainer words on the site, below the first screen (branch feat/gtm-m10-site-plain)

- **Why:** a cold reader stopped at the last map step and at the study's own words.
- **Last map step:** it says first what the reader sees, then the limit. Every number stays; "at the 90% level" is now in brackets. That the model missed its calibration limits is now "the model is not exact enough" there, with the slope and its limits in the note under the table.
- **The test municipalities:** 65 of the 331 are in the 4 departments set aside to check the models, and the study had already looked at them once. This is now a paragraph of its own in the map step.
- **Inside words:** "Holm", "Part 4", "pre-registered", "development municipalities", "spatial term" and others are replaced, or explained where they stand. No figure changed. The recorded question on "Part 4" and the "bake-off" stays as recorded, with a line under it.
- **Who did what:** the method section now says which AI wrote the code and which wrote the plans and the tests and judged, as in `docs/how-the-coder-was-judged.md`.
- **Tests:** a new test fails if one of those words reaches the reader unexplained.
- **Two cold reads,** by AI agents: in `site/audit/ui-audit.md`, with what still stops a reader.



## 2026-12-29: the baseline's own input read again, and tests that pass in any order (branch feat/gtm-m10-reread)

- **Table 16 (earlier emigration):** all 72 cells of the 18 development departments read again blind; no error. One share must be wrong by at least 2.6 to move the baseline's 3.45 points by 0.5, and
  every one-digit error that large breaks the row's own check (`docs/checks/reread/`).
- **Tests:** a study script that imports another when called left it loaded, so `test_check_guards.py` failed when it ran after `test_study_checks.py`. `tests/conftest.py` now unloads such scripts after
  every test; `tests/test_order.py` runs the two files in both orders. In the gate's alphabetical order the guards ran first, so no result there came from it.

## 2026-12-28: a random re-read of the 2002 inputs (branch feat/gtm-m10-reread)

- **What it is:** 1,038 of the 15,428 municipal values the study uses, drawn at random and read again blind from the scan, under a rule committed first (`docs/checks/reread/`).
- **Result:** no error found. At most about 0.9% of the values could be wrong (95%). 16 planted wrong values were all caught.
- **Not covered:** the department shares behind earlier emigration (read on 2026-12-29), and columns no model uses. No published value changes.

## 2026-12-29: the gap between men and women, two figures from the US survey (branch feat/gtm-m10-women-wording-2)

- **What we now say:** Among people whom households listed as having left in 2008–2017 and still being abroad, women's odds were 0.23 times men's (0.17 to 0.31) in the model, 0.29 in the published rates. One US survey points to a narrower gap over 2016–2019: 0.59 for everyone, even families with nobody left to list them, and 0.45 for non-citizens with no spouse there, closest to those a household can still list (groups chosen after the figures were read). Border arrests, returns and a remittance survey, each taken whole, do not clearly: 0.10 to 0.31. We lean towards the US survey, a judgement: it counts people living there, while arrests and returns count other people or events, and the remittance survey asks households too. We cannot tell whether households that left whole explain the difference.
- **What we said on 2026-12-28:** "One US survey points to a narrower gap, 0.59 over 2016–2019", with nothing on who is in it.
- **Why:** 0.59 is everyone in the survey, also people whom no household in Guatemala could list. The closer group gives 0.45, still clearly narrower than 0.23 (0.17 to 0.31), and 0.34 with an assumed correction for newcomers, which is not.
- **Order of departments:** the check on outside sources now gives the interval per person for the returns of 2024 and its reading, "no agreement shown", and tests 2017 with a different base on each side (0.96 or 0.91; computed after).
- **Where:** README, Part 2 and Part 4 results, model and data cards, four checks and the note of "Who left" on the site. No published number changed; the committed rules are untouched.

## 2026-12-28: the site audited before Hugo judges it (branch feat/gtm-m10-site-audit)

- **Audit:** every control in every state at 4 widths, with the system set to light and to dark: 2,760 checks against the report files, 0 problems. The page and its limits are in `site/audit/ui-audit.md`.
- **Independent numbers:** `site/audit/truth.py` recomputes what the site shows with DuckDB, not with the site's code; `site/audit/full_sweep.mjs` compares it with the screen. No shown number was wrong.
- **Wording:** the site no longer counts departments for the municipal types, whose gap is fragile; the served `hallazgos.json` drops that count too. It still says, as the README does, that part of the urban finding rests on one department and that boosting passes without one. A new test ties the two.
- **Part 4:** beside "70% to 80% of the time" now stands the worst case, 43% for departments like these when a few places are extreme.
- **Board:** the rows turn into place without fading, so their letters keep their contrast. Same lines and tests as in `feat/gtm-m10-site-next`; nothing else on the first screen changed.
- **Cold read:** an AI reader in the role of a recruiter found the main result fast, but not who made the site, what he did or why. The list is in `site/audit/ui-audit.md`; nothing was changed for it.

## 2026-12-28: the gap between men and women, reworded (branch feat/gtm-m10-women-wording)

- **What we now say:** Among people whom households listed as having left in 2008–2017 and still being abroad, women's odds were 0.23 times men's (0.17 to 0.31) in the model, 0.29 in the published rates. One US survey points to a narrower gap, 0.59 over 2016–2019. Border arrests, returns and a remittance survey, each taken whole, do not clearly: 0.10 to 0.31. We lean towards the US survey, a judgement: it counts people living there, while arrests and returns count other people or events, and the remittance survey also asks households in Guatemala. We cannot tell whether households that left whole explain the difference.
- **What we said from 2026-12-26:** "this gap is probably too wide. Households that left whole may explain part of this, but probably not all. [...] Outside sources suggest roughly 0.3 to 0.7, a sensitivity range, not a confidence interval".
- **Why:** a cold reader found it stronger than the checks behind it. The range came from one US survey, with ends chosen after its figures were read, while four other sources give 0.10 to 0.31. On whole households the rule's own verdict is "cannot tell".
- **The survey row that set the verdict** was named in an amendment written after its figure had been read. The check now says so and puts the pooled surveys of 2016 to 2019 first. All nine survey rows give the same reading.
- **Credit:** the World Bank (2022, Figure 15) had already made the comparison of the census with this US survey by sex. The check, Part 4 and the model card now say so.
- **The low end, 0.34,** is now called an assumption: its undercount rates by sex were measured for Mexicans.
- **Bases:** the check's table now shows the census share each row is set against. Three rows for groups of arrested people no longer carry an odds ratio.
- **Where:** README, Part 2 and Part 4 results, model and data cards, four checks and the note of "Who left" on the site. No published number changed; the committed rules are untouched. The paper is not changed here.

## 2026-12-28: a cold read of the joined pages (branch feat/gtm-m10-coldread)

- **What it is:** a fresh reader compared the pages with each other and with their tables. 21 findings; each was checked against its table first.
- **Two models, two gaps:** for the urban share with departments left out, a gap in reporting of 2.5% to 3% brings the interval to no association. The older check, which said 2%, and this branch's own first
  correction, which called that a rounding error, are both corrected (`docs/checks/committee/tipping.py`).
- **Older records caught up,** with dated notes: the card of Parts 1 to 3 (convergence is now a flag; the two-type split does not hold at the best fits), the household and desk cards, four check pages.
- **Wording:** the test municipalities confirm no gap between types; the border distance's random-slope interval is named as withdrawn; the model card gives both household counts and lists all eight audit cards.
- **Test figures:** `tests/test_suppression_attack.py` covers every page under `docs/`.
- **Women and men:** the published rates come after the recalibration map, where women's odds are 0.29 times men's; 0.23 is the model's coefficient before it. Now said on three pages.
- **README:** five passages in plainer words, and the lower half of the coverage result. Not longer than the version of 28 December morning.

## 2026-12-28: the site says no more than the pages

- **Why:** the results pages were corrected today and the site's text was not. The opening sentence and the first screen did not change, and no published number did.
- **Urban share:** beside it now stand the interval that lets departments differ (about 15% lower odds, 1% to 27%), the gap in reporting that would undo it (1%), a municipality's own past, and that holding with a spatial term is weak support.
- **Prediction:** "no model beat" is now "none predicted detectably better". The 4 test departments question the finding only weakly: by chance some model would pass in 30% to 63% of groups of 4.
- **Part 4:** the site says that the published intervals of the yearly rates are too narrow, and that choosing the logistic regression does not show that the others predict worse. The recorded answer about that choice carries an editor's note; the record is unchanged.
- **Captions:** two tables say that their intervals are too narrow where an association differs by department.
- **Types, map and limits:** the size of the gap between the municipal types should not be read; chance would mark about as many municipalities on the map; dates pile up on 2008; the undercount has its second range, 17% to 44%.
- **Tests:** `tests/test_site_words.py` ties each new figure to its table, and fails if the findings or the limits name a department.
- **Also fixed:** a site test looked for a whole README sentence that had been reworded, and failed the gate. It now looks for the figures and key words.

## 2026-12-28: a hostile review, tested before it was believed (branch feat/gtm-m10-committee)

- **What it is:** a reviewer wrote five objections. `docs/checks/committee/` computes them again with new code, under a rule committed first, when the reviewer's
  numbers were already known. Exploratory, computed after. No published estimate, sign or interval changed.
- **Confirmed, and now on the pages:**
  - the urban interval assumes no gap between town and country in reporting emigrants, and 1% fewer recorded per 20 points more urban is enough to undo it;
  - the rule behind "the 4 test departments question this" would fire by chance in 30% to 63% of groups of 4;
  - within-department rows are not adjusted for a municipality's own past, and with it education changes sign;
  - the urban share still "holds" with a spatial term in 93% to 100% of simulations where an unmeasured condition makes the whole gap;
  - the neural network of Part 4 lost on calibration maps that Amendment 1 later judged too noisy.
- **Declined:** that losing the signal with a spatial term is weak evidence. True for the border distance (37% of simulations), not for earlier emigration (4%).
- **Corrected:** "a gap of 2% is enough" for the interval that leaves departments out is about 3%. (Refined the same day: 2.5% to 3%, see the entry above.)
- **Not run:** the paired comparison of Part 4's models. It needs sealed predictions.
- **README:** no longer than before. Cut to make room: how the 12 recorded answers were chosen, repeated statements and part of the citations' titles. The site's own copy was not changed.

## 2026-12-28: the intervals of Part 4's published rates are too narrow (branch feat/gtm-m10-rates-next)

- **What we now say:** in simulated data with known answers, the published intervals of the yearly rates hold the true rate about 70% to 80% of the time, not 95% (`docs/checks/rates-coverage/`). For departments like these it falls to 43% when a few places are extreme.
- **The real data agree:** the observed rate is outside the published interval in 70 of the 250 groups that are not single departments.
- **Added:** a cautious interval beside the seven rates by sex and age, computed after the results had been seen. It held in five of six settings, and 84% of the time in the sixth. No point rate changes.
- **Also corrected:** after the recalibration map, a published rate is not the rate of a typical place, as the page said.
- **Reviewed:** an independent review confirmed the main result and asked for changes in the wording; they are made.
- **Where:** Part 4 results, model card, audit card, two earlier checks, and one more source for the interval gate of the Part 4 page.

## 2026-12-28: stricter checks on the checks (branch feat/gtm-m10-code-fixes)

- **After a code review:** the fit table's count of variances comes from each model's design; two programs that disagree fail the gate; a missing department or variance stops the script with a message. Each case has a planted failure in `tests/test_check_guards.py`.
- **Part 3 sentences:** the proof now covers all 23 (37 numbers, was 25). All came back and no verdict changed.
- **One shared Holm adjustment and one delete-one-department jackknife** (`src/inference.py`) replace copies in ten check scripts and the site export. Second programs keep their own. No published number changed.

## 2026-12-28: the Gaussian processes of finding 1, searched again (branch feat/gtm-m10-gp-next)

- **New check** (`docs/checks/gp-starts/`, exploratory; its rule was committed first): each Gaussian-process fit that leaves a department out was searched again from at least 200 random starts, chosen on the training data only.
- **Result:** 38 of 306 fits had stopped before a better answer. No verdict changes, and finding 1 stays as fragile as it was.
- **Where:** finding 3's check page, one sentence in the prediction results, two rows in `docs/checks/fit-audit/fits.csv`, and tests. No published number changed.

## 2026-12-28: older access problems of the site fixed (branch feat/gtm-m10-site-access)

The site is not online. The first-screen branch below is merged into it. No figure, finding or opening sentence changed.

- **Contrast:** the board's rows turn into place without fading, so their letters are never dim. With reduced motion they still show at once.
- **Targets:** every link and button outside a sentence is at least 44 px; 17 were 27 to 33 px tall. The list of method documents is longer for it.
  The first screen on phones keeps its 4 and 9 rows of the board: the gaps around the links gave the room.
- **Where am I:** the section links mark the section being read, also when the page opens at a section's address. On wide, tall screens they now stay
  at the top; on phones they scroll away as before, because the pinned map needs the room.
- **A source line:** one answer named its source by an internal id; it now says section 1, "Which model", and the answer is marked "Reworded" like the others.
- **Dark mode:** not added. The site is light only by Hugo's decision of 2026-12-19 (`docs/ui-plan.md`).
- **Checks:** `site/audit/ui-audit.md`. A screen reader and five new readers are still owed.

## 2026-12-28: three changes to the site's first screen (branch feat/gtm-m10-first-screen)

The site is not online. Each letter is two commits, the change and its fix after an independent review, so any of them can be left out; delete its line here too.

- **B, who and how:** a line with the author's name, the two censuses and what the study's own audit of its rules found, linked to Limits and method. On
  phones only the name and the link show. That section now links the audit and says what the order of commits cannot show; it no longer says when
  results were read. The gap map's note says where its intervals are.
- **C, the figures first:** the line under the title gives the highest department's share of households with someone who left (11.28%, Huehuetenango)
  against the national rate (4.03%). The site reads both from `tablero.json`; none is typed.
- **D, plain example answers:** recorded queries show as the tables they read, and Spanish field names as what they mean. No number changes, and
  `mesa.json` keeps the recorded text; the section says so and links to it. Each reworded answer says what was reworded.
- **With B and C:** on wide screens the lines sit side by side, so the board stays above the fold. On a phone 390 px wide, the opening sentence
  and 4 rows show at first with the browser's bars (664 px high) and 9 without them (844 px), as before B and C; the first version showed 0 and 3.
- **Not included:** the map before the table (A).


## 2026-12-28: how firm each headline sentence of Part 3 is (branch feat/gtm-m10-part3-lean)

- **New check** (`docs/checks/part3-lean/`, exploratory, computed after; its rule was committed first): 23 sentences, each repeated without each of the 18 departments, with departments as the unit, and without putting emigrants back.
  10 hold, 11 are fragile and 2 do not hold.
- **Household types:** three types come back every time. Type 3's high emigration survives every department left out (at least 1.5 times the average), but only while emigrants are put back into their household.
- **Municipal types:** no number of types is stable in any refit. The best two-type split jumps between two answers when a department is left out, so the size of the gap between the types should not be read.
- **Not supported:** that earlier emigration is about the same in both municipal types (difference −3.5 to 3.5 points), and that the better split is even less stable.
- **Pages reworded** (branch feat/gtm-m10-part3-next): README finding 3, both Part 3 results pages and the households audit card. No published number
  changed. The sentences the check found too strong are gone, for example that the 2018 gap is not simply "places that already sent people".
- **Limits added:** leaving out some departments changes the municipal types, so the size of their gap should not be read; type 3's lead in remittances
  exists only when emigrants are put back and is not firm.
- **After an independent review:** no verdict changed. Two sentences had become too weak: without putting emigrants back, type 2 has the highest share inside each of the 18 departments, and type 3 has less internet in each of the 18.
  Added: the wide department interval of the look-alikes, the better split's own instability, a dated amendment to the rule, and where not to trust the jackknife. Some findings change noticeably when one department is left out; the check says so once, and not which.
- **Tests** in `tests/test_part3_lean.py` tie each reworded figure to the check's tables. Finding 3 is not longer than before.

## 2026-12-28: the README's first minute (branch feat/gtm-m10-first-minute)

- **Rewritten:** the opening now gives the question, the answer, how sure it is and why to trust it, in that order, and links the 5-minute review.
  Terms are explained nearer their use, and the status says the website is not online. No number changed.
- **Tested on AI readers, not people:** two fresh Claude agents per version answered four questions, scored blind by a third against a key fixed first
  (14 points). Old text 13.0 on average; new text 13.5, then 14.0 after one revision. A second revision scored 13.0 and was dropped.
- **How to read that:** the gap is too small to show an improvement, the author wrote the key, and the kept version is the best of three. The clearest
  sign: both readers of the old text took the prediction test to rest on 4 departments; none of the six readers of the new versions did.
- **Fixed after an independent review; the reader scores belong to the version before this fix:** one sentence read as if earlier emigration had failed
  to beat the national rate in the 4 test departments. That result is from the other 18; in the 4 it missed by 0.31 points less, with no interval. The
  opening now also says that the test names no winner. Two definitions that the rewrite had lost are back: leaving out departments, and what the 18 are for.

## 2026-12-28: two gaps in the checks on GitHub (branch feat/gtm-m10-ci-gaps)

- **The secret scan was green while it read almost nothing:** 2 of 857 commits on a long pull request (simulated), 0 on four pushes of merges (GitHub's logs).
  `scripts/scan_secrets.py` now has gitleaks read every commit, merges included, and fails when gitleaks read fewer than git counts with text.
- **How that count was checked:** on the 25 runs so far it equals the number that gitleaks printed, 25 of 25.
- **The site has its own workflow,** `guatemala-emigration-site.yml`: `npm ci`, types, lint, unit tests, build. An update of the site's packages no longer goes green untested.
- **Not shown yet:** gitleaks is not on the Mac. The commit ranges were tested with a stand-in and a harmless marker, so the first real run is on GitHub.
- **After a review:** a `.gitattributes` line could hide text files from the scan while it passed. It no longer can, and a gitleaks config in the checkout fails the run.
- **Known limits:** gitleaks does not read binary files; the script lists the others. The site's browser tests and `npm audit` still run only on the Mac. Older commits were not all read: run the workflow by hand once it is on `main`.

## 2026-12-28: what the pages say about the department that the urban share leans on

- **Said plainly:** the pages do not name it, but the public data and code are enough to work it out. Two pages read as if it could not be known.
- **The fit audit's table** (`docs/checks/fit-audit/fits.csv`) has shorter notes. Every verdict stays, and no finding or estimate changed.
- **`docs/checks/part4-coverage/recommended_intervals.csv`** gave another interval than its page for 8 of 13 terms; the page was right.
- **The map:** after Escape the mouse reads it again, and a tap no longer passes through the first department of the list.
- **Test coverage of model (c):** one results page and the site's map gave it over all 65 test municipalities, although D-40 says to use only the 63
  whose count is shown. It is now 100% of those 63. The gap map's dated rule keeps the old figure.
- **Wording and figures** in several files now match the results pages. No result changed.
- **Every number of thirteen pages was traced to its table again** (2,594 values; 98 cannot be checked from the public files). No finding or verdict changed. Corrected: nine 2002 columns lack a row sum,
  not a total; the 33 municipalities flagged on the map are about as many as chance would flag; two roundings now agree; a sentence with no source left;
  household size is not the largest association of Part 4, age is; and ten smaller words or roundings.
- **Wording:** "Women are probably missed more than men", as its own text says; the fit audit's total is up to date.

## 2026-12-27: about this day's history

- **The public history of 26 and 27 December was condensed:** first the rule of each check, as it was written, then one commit with all the results.
  The original commits and their times are on the author's computer. So the public order alone does not prove that a rule came before its results, and
  some commit numbers named in the checks of these two days are not public; the commits of the rules name the original ones.
- **Corrected on 2026-12-30:** the same was done on 28 and 29 December. In all, 11 checks have only a condensed public history: `committee`, `external-validation`, `finding3`, `gp-starts`, `map-refit`,
  `part3-lean`, `part4-coverage`, `part4-jackknife`, `rates-coverage`, `reread` and `whole-households`. So have two later additions to the rule of `fit-audit`; its first rule has its own date.
  The checks of 30 December are in the same position: their pages say that the public history cannot show that the rule came first.

## 2026-12-27: how firm "no model beat earlier emigration" is (branch feat/gtm-m9-finding3)

- **What we now say:** finding 1 is fragile. Without one of the 18 departments, gradient boosting, refitted, gains 0.73 points (0.1 to 1.2) over earlier emigration and passes the rule. That shows too little data, not a winner.
- **Also new:** boosting partly orders municipalities inside departments (mean rank correlation 0.34, 0.15 to 0.52), which the baseline cannot do. This is a description, not a significant result.
- **Tried and not passed:** three new models, seven measures of error and rank, two new targets (`docs/checks/finding3/`, exploratory, checked by an independent review).
- **Where:** README, prediction results, model card. The site's findings page says it too. No published number changed.

## 2026-12-27: how far Part 4's intervals can be trusted (branch feat/gtm-m9-part4-coverage)

- **What we now say:** four municipal conditions pass Holm in Part 4 only if each association is the same in every department. For education it is not, and for the urban share it probably is not. When each may differ, none of the 12 passes
  (lowest p 0.23), and the urban share is 0.78 (0.60–1.02) instead of 0.71 (0.59–0.86). "None passes" is not proof of no association.
- **Women against men:** 0.23 stays the published number, pooled over the 18 departments. Beside it, 0.25 (0.19–0.34) in the average department.
- **Why:** 24,000 simulated datasets with known answers (`docs/checks/part4-coverage/`), reproduced by an independent review. With differing associations, the model's own interval lets Holm declare something in 23% to 36% of datasets when every
  average association is zero.
- **Weak spot:** if associations are lower where more people leave, the recommended interval is too narrow for the distance to the Mexican border (91.2%).
- **Where:** README, Part 4 results, model card, audit card, four checks and the site's note on the urban share. No published number changed. The paper is not changed.

## 2026-12-26: households that left whole are probably not the only reason (branch feat/gtm-m9-whole-households)

- **Corrected on 2026-12-28:** "probably not all" went past the rule's verdict, "cannot tell". See the entry of that day.
- **What we now say:** Households that left whole may explain part of the gap between men and women, but probably not all. The pages used to call them the likely reason, which nobody had tested.
- **Why:** if whole households in Guatemala had the mix by sex of those that left Mexico, they would have to be roughly a third to three fifths of emigrants, against 10% to 15% (depending on the ages counted) in a three-year Mexican survey (`docs/checks/whole-households/`).
- **How sure:** by the rule committed first, the verdict is "cannot tell". Departure by stages, or a US survey that misses more newcomers than assumed, could still make them enough.
- **Where:** README, Part 2 and Part 4 results, model and data cards, three checks, the entry below on the gap, and the note of "Who left" on the site. No published number changed. The paper is not changed.

## 2026-12-26: the urban share leans on one department (branch feat/gtm-m9-part4-jackknife)

- **Part 4:** a second program confirms that none of the 12 conditions passes Holm when each department is left out in turn (smallest p 0.17; published 0.16). The urban share rests on one of the 18 departments: without it the odds ratio is 0.82
  instead of 0.71 and it no longer passes, even with the model's own interval (`docs/checks/part4-jackknife/`).
- **Part 2:** the same department carries part of the urban share there: without it the estimate is −0.19 instead of −0.29 and Holm p is 0.13. It still excludes no association, also with a spatial term. README, Part 2, Part 4 and the model card say so.
- **Side runs of Part 4:** no condition passes with departments left out, except education in the extended model (Holm p = 0.034), which is not read as a finding.
- **No published number changed.** The site's text and the paper are not changed yet; the paper's sentences are listed in the check's README.

## 2026-12-26: the instructions for repeating the study, tried from a clean clone (branch feat/gtm-m9-clean-reproduce)

- **`docs/REPRODUCE.md`:** step 3 left out the command that writes `hallazgos.json`. It now also says that step 2 runs up to 9 processes, which checks need `numba` or `mypy`, and where INE offers the 2018 files, with their names and hashes.
- **`scripts/reproduce.py`** takes a number that limits its processes.
- **`docs/checks/fit-audit`** stopped on a table that only exists on the study's Mac. It now leaves those fits out with a message, and does not write over `fits.csv` without them.
- `mixed.py` no longer needs a setting that no page named.
- Nine tests of the reader's scores crashed where the scan's crops are missing; they now skip and say why.
- **How to repeat** `part4-variance`, `part4-replication`, `fit-audit` and `people-target`: added to their pages, with what cannot run without the 2018 microdata.
- No published number changed.

## 2026-12-26: the gap between men and women is probably too wide (branch feat/gtm-m9-sex-gap)

- **Corrected on 2026-12-28:** the range came from one US survey, not from "outside sources". See the entry of that day.
- **What we now say:** Among people whom households in Guatemala listed as having left in 2008–2017 and still being abroad, women's odds were 0.23 times men's (0.17 to 0.31), but this gap is probably too wide. Households that left whole may explain part of this, but probably not all. Women whom households did not list, and men whom the US survey missed, may also matter. Outside sources suggest roughly 0.3 to 0.7, a sensitivity range, not a confidence interval: fewer women than men left, by an uncertain margin.
- **Why:** in the US survey, 40.1% of the Guatemalans aged 10 to 59 who had entered since 2008 were women (surveys of 2016 to 2019; 41.5% in 2018, the highest year). The census has 20.7% for departures of 2008–2017.
- **What it is not:** a correction. The survey also misses people, more men than women. The two ends come from the choice of group and of undercount (`docs/checks/external-validation/`).
- **Where:** README, Part 2 and Part 4 results, model and data cards, the bias and undercount checks, and "Who left" on the site. No published number changed; the sentences that called the gap firm are marked.
- **Superseded:** the entry below that put the gap at 0.47 with the most uneven loss then documented, Mexico's.
- **Departments:** the share of households with an emigrant ranks the 18 departments like the people returned from the United States in 2017, per household (rank correlation 0.95, 0.82 to 0.99), and not like an IOM survey of 2016 (0.11, −0.43 to 0.62).

## 2026-12-26: the fit audit's second round, and 14 fits corrected on their pages (branch feat/gtm-m9-fit-audit-2)

- **Every row of the table that development data can judge now has a verdict:** for 656, no better answer in the starts tried; 71 are corrected on their pages; 16 stay open (15 have nothing to compare with, 1 needs a closed file).
  Some rows stand for a family of refits, and several families were only sampled (last point).
- **14 newly found, and no conclusion changes.** Nine are folds of the three sensitivity runs: the largest gain over the simple model is 0.35 points (−0.23 to 0.86), published as 0.42. Four are Gaussian processes with municipal history: they still beat history alone,
  by 0.63 and 0.57 points (published 0.66 and 0.58). One is the stability of the three household types: 1.000, published as 0.996.
- **An independent reader found the fourteenth,** which this check had missed with 41 starts. All 182 Gaussian-process fits were searched again from 100 more: no other changed.
- **Part 4:** the published call, repeated on development cells, lost the department effect in three side runs. Their pages already carried the correction.
- **Published numbers stay visible** beside the corrected ones, and `docs/checks/fit-audit/corrected_gains.csv` feeds the interval gate.
- **Some families were only sampled** (111 of 200 subset refits of the main run; 6 of 4,000 with a map term; 8 of Part 4's 200; 4 fits in each of 17 leave-one-out families; part of bias-analysis and of the simulations). `docs/checks/fit-audit/README.md` lists them.
- **Fits with unread variances:** the list in `docs/checks/unread_fits.json` went from 15 entries to 1, the fit on the 4 set-aside departments, whose file stays closed.

## 2026-12-26: the fit gate and the as-on-GitHub check, after an independent review broke them (branch feat/gtm-m9-night)

- **`scripts/fit_gate.py` no longer passes** a second method called "none", a fit "corrected" to 0, a table in which nothing was checked, or a variance left out: `fits.csv` has a new column, `variances`, the number each model has.
- **154 fits have variances that nobody read.** That was so before; the gate did not say it. They are the runs that the fit audit had planned and not done, or that need a sealed file. `docs/checks/unread_fits.json` lists them with the reason, and the gate prints them each time. No number in the table changed.
- **`scripts/ci_like.py`** keeps what a listed package needs, lets pytest decide what a test is before it splits the work, and prints the skipped tests and the workflow steps it does not repeat.
- **`src/variance_check.R` stops** when the score never moves, which means that the refit ignored the values it was given.
- **Tests:** each fault failed on the old code first. One more second program is listed as unpublished (`replication-2/sensitivity_gp_study.py`).

## 2026-12-26: the site's findings say no more than their checks (branch feat/gtm-m9-ui-pass)

- **Shares are "probably too low", not "a lower bound".** Households that left whole and emigrants with no declared year are not counted.
- **"What holds" is now "Four suggestive associations".** Only the urban share passes the table's checks, and it fails the stricter one, leaving each department out; its result in Part 4 does not confirm it.
- **Reading errors:** none of the 200 simulations changed an input, so no model was fitted again. The table had said that each finding "held in 200 of 200", which reads as a test passed.
- **Types of municipality:** a better-fitting split, 95 and 171 municipalities, is even less stable.

## 2026-12-26: the map does what its text says, and its colours are told apart (branch feat/gtm-m9-ui-pass)

- **Step 3 names the three departments with the highest shares; step 4 draws a bar for each year.** The approved plan promised both, and the map had not changed at those steps.
- **Pointing at a department, tapping it or using the arrow keys** shows its name and its published share, under the map so that no department is covered. The map is one Tab stop, and a passing mouse does not change a choice made with the keys.
- **"More than predicted" is now plum.** It was almost the purple of the 3% to 5% band; it is now distinct from every other map colour, also for colour-blind readers. "Less than predicted" carries dots, so the two differ in greyscale too.
- **Phones and tablets:** the findings table stacks with its headings, bullets sit by a link's first line, the map uses the height of a tall tablet, and its letters stay readable on a phone held sideways.

## 2026-12-26: layout fixes from a pass over every state of the site (branch feat/gtm-m9-ui-pass)

- **Phones and tablets:** the first year beside the map, 2008, is no longer cut by the top of the screen, and the headings of the "Who left" table take 2 lines at 390 px, not 4.
- **Short laptop windows:** the pinned map shrinks, so its legend is no longer cut off.
- **Figures tables:** captions start at the left and are not squeezed into a narrow column; each heading sits over its numbers.
- **Spacing:** the board's status stands clear of the count, the section links sit closer to the title, and a recorded answer's sources stand clear of its claims.
- **No word or number changed.** Each fix has a test in `site/e2e/layout-details.spec.ts` that fails on the old page.

## 2026-12-26: the README and three results pages say the answer first (branch feat/gtm-m9-story-pass)

- **README:** it opens with the short answer, then one idea per sentence. The checks on the four 2002 conditions are now a table. No finding changed; every correction, limit and interval is still there.
- **Added to the README** from published tables: the national share (4.03%), the highest and lowest departments (11.28% and 0.73%), and the interval of the best model's gain (−0.13 to +0.72 points).
- **Results pages:** Part 2, Part 3 households and Part 4 now start with an "Answer" section.
- **Part 4 correction page:** the stricter test, which no condition passes, now follows the urban share's new value directly.
- **Two overstatements corrected:** shares and rates are "probably too low", not "a lower bound", because household types and sizes depend on how emigrants are counted. In Part 4, no 2002 condition passes a Holm adjustment with departments left out, though farm work and education keep intervals that exclude 1.
- **Moved:** the review path, the file map and most commands are now in `docs/REPRODUCE.md`.

## 2026-12-26: the tests also run as on GitHub before a push (branch feat/gtm-m9-ci-gate)

- **A new gate,** `scripts/ci_like.py`: a clean copy of the commit, only the pinned packages, no R. Two tests had passed every local gate and failed on GitHub, because this Mac has more packages.
- **Proven** on the commit that GitHub rejected: it fails there for the same reason. It cannot show what differs between macOS and Linux.

## 2026-12-26: what the code audit had left open (branch feat/gtm-m9-loose-ends)

- **No published number changes.** Two command lines now count and name their arguments. A new comparison of the Part 4 models
  names the hashes of its inputs in its summary; the saved reports stay as they are.
- **Tests that were missing:** one planted difference in the Part 4 hand check, the digit-reader baseline run whole, and two faults of the scan
  scorers, each shown to fail on the code before its fix.
- **Eight complex functions split,** with the same result for every saved answer of the assistant's development runs and all 200 saved error draws.
- **For new fits only:** more starts with a floor on the variance (municipality types), and a stop rule over 200 steps (household types).

## 2026-12-26: Part 4 corrected, its fit had lost the department effect (branch feat/gtm-m9-part4-fix)

- **What was wrong:** the published fit of Part 4 had lost its effect for departments while the software reported success. The odds ratios of the municipality's 2002 conditions were wrong
  ([what changed](docs/checks/part4-variance/README.md)).
- **What changes:** the urban share is 0.71 (0.59 to 0.86) per standard deviation, not 0.78, and passes a Holm adjustment with the model's own interval (p = 0.005; we had published 0.17). Housing falls from 1.33 to 1.12.
  When each department is left out in turn, none of the 12 conditions passes.
- **What does not change:** everything about people. The rates by sex and age move by at most 1.2%, and the logistic model is still the one chosen.
- **Checked** by a second program, written from scratch and run blind (`docs/checks/part4-replication/`). The 200 refits behind the intervals of the rates were repeated: in the middle group of each table, the interval is 0.90 to 1.02 times as wide.
- **Side runs fitted again** (`docs/checks/part4-robustness/`): with the unknown departure years filled in, every published rate rises by 1% to 17%; we had said that some fell. Without the add-back, the urban share passes Holm
  and housing no longer does.
- **Not redone:** the score on the 4 departments set aside, which are not a clean holdout.

## 2026-12-26: a gate that would have caught Part 4's lost department effect (branch feat/gtm-m9-fit-guard)

- **The gate:** `scripts/fit_gate.py` reads the table of fits (`docs/checks/fit-audit/fits.csv`) and stops a push when a mixed
  model has no row, a variance was not read, an SD near 0 has no second method that agrees, or a better answer exists. Part 4's published row fails it.
- **The check for new fits:** `src/variance_check.R` scores a fit again on a coarse grid of SDs and stops with an error if any
  point is better. On made-up data split into 1,152,000 sparse rows, the usual call loses a planted SD of 0.6, says "converged", and is stopped.
- **Not published fits:** ten second programs and simulations need no row; `docs/checks/unpublished_fits.json` gives each its reason.
- **Proposed, not applied:** the same check in the studio's audit skill (`docs/plans/fit-guard-proposal.md`).

## 2026-12-26: Part 4 with each department left out, and the census undercount (branch feat/gtm-m9-part4-departments)

- **People:** the gap between men and women holds when each department is left out in turn: odds ratio 0.23, now 0.17 to 0.31.
  The patterns by age and by rural home hold too.
- **Places:** none of the 12 municipal conditions in Part 4 survives a Holm adjustment that way. Three did with the
  published intervals. The published table stays, with the check beside it.
- **Which interval to believe:** in simulations, the published interval for the urban share contained the truth 78% to 90% of the
  time, not 95%, when its slope differs by department as the data suggest. The interval to quote is −0.22 (−0.42 to −0.01).
- **Blind replication:** a fresh Claude agent rebuilt Parts 1 to 3 in R from the written rules, without seeing the code, and
  reached every verdict it checked. It found that the two municipality types come back in only about half of the resamples, and
  that the pre-registration contradicts itself on one model. Both are now said; no verdict changes.
- **AI results said more plainly:** a fresh evaluator recomputed every published score it could and found no difference, but some
  sentences read better than the evidence. The README and the site now say what the reading sample leaves out, that 9 cells still look wrong,
  and that a program refusing every question would have passed four of the assistant's seven bars, against its three.
- **Rules audit:** 441 clauses of the 27 rule files checked against what was run: 361 followed, 54 departed and said so, 16 cannot be
  checked, and 7 departures had not been said. They are now, each beside the result it touches. No verdict changes
  (`docs/checks/rules-audit/`).
- **A municipality's own past** (exploratory): its departures in 2002–2007 predict those of 2008–2018 with an error of 2.04 points, against 3.45 for the
  department's earlier rate. No model that uses only 2002 conditions came near it. It uses the same census as the outcome, so it is a benchmark and not a forecast,
  and uneven reporting could explain part of the gain, roughly a fifth at the unevenness the census suggests.
- **A second replication** of the spatial models, the Gaussian processes and the detectable gain reached every verdict it checked.
- **The site and the cards** were read against their sources after all this: the site now names the department's earlier emigration, a municipality's own later record and
  the size of the undercount, and six contradictions between the README and the data card are gone. The site's opening sentence is unchanged and still to be corrected.
- **Every other published fit checked** (`docs/checks/fit-audit/`), for a tool that says it succeeded on a wrong answer. Part 2 is sound. The two municipality types were not the best two-type answer: a better split exists, even less
  stable, so "no stable number of types" stands. Two folds of the Gaussian process and the household fits with 4 or more types had stopped early; no conclusion changes.
- **A new gate** (`scripts/fit_gate.py`) fails when a published fit has no second check, or a lost variance.
- **Sources found late:** INE estimates that the 2018 census omitted 9% of the population; its form never asked where emigrants went; and a Mexican comparison gives a first source for how
  unevenly a census records men and women. With that unevenness the odds ratio of women against men would be 0.47, not 0.23 (superseded the same day by the newest entry).
- **The last promised outputs:** no single theme of 2002 conditions adds a detectable gain to the department's earlier emigration, and the weights of the six indices are published. Two index
  names misled and are described better now.
- **The promised target of emigrants per 1,000 people** is now run: no sign changes, and two intervals that only just excluded no
  association now reach it.
- **Exploratory:** no bend in the urban pattern is detectable, and the undercount would have to be very uneven to erase the gap between men
  and women, but not the border-distance or education associations.
- **Undercount:** set against US survey data, the dated census records miss 37% to 57% of the matching arrivals of
  2010–2018. The README and the data card now say so.

## 2026-12-26: Part 4's changed calibration is said on the site (branch feat/gtm-m9-part4-disclosure)

- The finding "Who left, year by year" now says that the step that turns the model's scores into rates was changed after the
  results were seen. The README and the results doc already said so. No number changes.
- **Clearer wording after a cold read:** README findings 1, 2 and 4, two site lines and the note on the 4 test departments,
  which were opened for the prediction and again for Part 4. The site now says that earlier emigration itself did not
  detectably beat one national rate.
- **Assistant:** a wrong server address now stops the run. It was recorded as a bad answer from the model.
- **Tests:** one test failed whenever ReelSaver was working on this Mac; it now uses a stand-in.

## 2026-12-26: open findings of the code audit (branch feat/gtm-m9-findings)

- **Command lines:** 28 of them now count their arguments and name the ones expected, before reading any file.
- **Reports** refuse a NaN, which is not valid JSON. A training run that diverges still writes its card, with a null.
- **Error messages** in five places name the municipality or key at fault, never a count.
- **Tests:** `compare`, `part2` and `spatial` are now run from end to end, with their slow fits replaced.
  `make test-quick` leaves out the two tests that take over 30 seconds; the gate and CI still run them.
- **The assistant's database** can use at most 1 GB of temporary disk.
- No published number changes.

## 2026-12-26: a stricter local assistant (branch feat/gtm-m9-assistant-hardening)

- **Numbers:** the local assistant now gives an answer only if every number in it is in a result it cites or in the
  question. A sum it worked out itself is refused, even when it is right.
- **Queries** can call only a short list of functions, and cannot return very large results or read other files.
- **Failures:** a broken reply from the model ends in a refusal, not a crash. The assistant talks only to this Mac.
- **Published scores do not move:** they use the old check, which is unchanged. On the 244 answers it gave in the five
  development runs, the new check would refuse 1, a correct sum.
- **What still gets past:** a real number with the wrong meaning, an invented figure written as a year or a label, and
  numbers in words with no counted noun after them. The list is at the top of `src/agent_live.py`.

## 2026-12-26: tests for errors that nothing would have caught (branch feat/gtm-m9-test-gaps)

- A hunt planted 147 errors in the code; 37 showed real gaps in the tests. The gaps in seven modules now have tests.
- `src/dataset.py` refuses a municipality with no 2002 row; it used to give it blank inputs without a word. The published
  data has none, and builds to the same bytes.

## 2026-12-26: blind re-read of the nine unchecked 2002 columns (branch feat/gtm-m9-unchecked-columns)

- All 2,979 cells were read again. **Nine cells of table C2 look misread:** the six already listed and three new ones in
  Suchitepéquez. Their columns still add up, so the check against printed totals could not see them.
- No published value changes: correcting them is an open decision. No model uses these columns.

## 2026-12-26: secret scan for the shared repository (branch feat/gtm-m9-shared)

- **Secret scan:** gitleaks runs on every push and pull request. (Corrected 2026-12-28: until then it read only part of the commits,
  at most the first 30 of a pull request, and none on a push that is a merge. This entry said "over the commits they bring".)
- **Dependabot:** weekly pull requests for newer versions. It starts only once this file is on `main`.
- **Not done, waiting for Hugo:** Pillow stays at 12.3.0, and the Customer Behavior Lab's workflow is unchanged (see
  `docs/plans/BUILD-LOG.md`, PR E).

## 2026-12-26: corrections to published wording (branch feat/gtm-m9-second-look)

No verdict changed, and no published table or data file did. Three fresh reviews recomputed the headline numbers and read the copy against its sources.

- **Interval method disclosed:** the two column-check intervals in `docs/results-extraction.md` were Wilson intervals,
  but the rule asked for resampling pages. Pages give 54% to 72% (test) and 54% to 81% (validation).
- **Corrected:** the 20-point urban gap goes with about 20% lower odds, not 19%; which condition limits the detectable gain
  for the best model; the calibration note on the test departments.
- **Eight mismatches corrected** after a fresh reviewer traced about 2,700 published numbers to their files: which model
  questions finding 1 in the model card, which departments each model misses most, which places with high remittance
  shares the gap map marks, which household type is meant, one missing range, and two roundings (1.23%, 3.4%). The eighth,
  on the site, is the odds of leaving by household size: they cover 2008 to 2018, not 2017.
- **README** now says that the 4 test departments question finding 1, that the gap map's model missed its calibration
  limits, for which ages Part 4 predicts too few departures, and which promised checks were not run.
- **Site:** Part 4's rates say they cover ages 10 to 59; the reading-error check is described as weak; the remittance
  figure links to the right document; the scanned values are "checked against printed totals", with that check's limit.
- **`scripts/reproduce.py --help`** prints the usage instead of starting a 30-minute refit.

## 2026-12-26: reruns that refuse stale parts, and a way to reproduce (branch feat/gtm-m9-code)

- **Stale parts refused:** six long runs saved finished parts and skipped them on restart, even when an input had
  changed. Each now keeps a hash of its inputs and stops if they differ (B-135). No published number was affected: the
  parts behind them were made in one go.
- **`summaries`** stops when a count is missing, instead of leaving the row out without saying so.
- **Reproduce:** the README says what can be rebuilt from a clone, and `scripts/reproduce.py` refits Part 2 and the
  prediction step and compares every number. A trial from a clean clone matched, except the Gaussian process, whose error
  moved by 0.006 points with another linear algebra library.
- **CI** also runs the suppression audit.
- **Code audit** redone (`reports/code_audit.md`): the one function graded D was split. 11 checks pass and
  7 fail and are accepted with a reason; 7 findings are left open there, besides the 18 complexity reasons.

## 2026-12-26: the map's figures as text (branch feat/gtm-m9-map-table)

- "Show the figures as a table" now also names the 25 municipalities the gap map marks as more or less than predicted, and
  gives departures by department and year. Both were readable from the map only. Municipalities hidden for small counts are
  not named. `brecha.json` gains their names; the other four data files are byte for byte the same.
- **Large text:** the page no longer scrolls sideways on phones at up to 200% text size.
- **Gap map:** the table says what the 90% level means; it and the step say that those with less in Alta Verapaz are one
  department-wide difference, and that the model missed its calibration limits. The table carries the note on the test
  departments too.
- **Forced colours:** the map's year labels and lines now show on a dark page.
- **Year table:** the "Department" heading stays over the names while the years scroll.
- **Links such as `/#desk`:** the next Tab goes on from that section, not from the top of the page.
- **What holds:** the rule now reads "excludes no effect (an odds ratio of 1)", the scale its table uses.
- **Keyboard:** a table is a Tab stop only when it scrolls.

## 2026-12-26: the 2002 associations are worded as suggestive (branch feat/gtm-m9-cluster-intervals)

- **Wider intervals, computed after:** Part 2's intervals assumed that each condition works the same way in every department.
  If it may differ, all four widen and none of the 12 conditions survives a Holm adjustment. Urban share is the firmest:
  −0.29 (−0.54 to −0.04). The pre-registered labels and tables stand.
- **README, model card and site** call the urban share the firmest association, and suggestive; they said it held under
  every check.
- **Also said now:** earlier emigration did not detectably beat one national rate; Part 4's intervals for people's traits are
  too narrow; whole households that left could explain the urban share.

## 2026-12-26: seven accessibility fixes on the site (branch feat/gtm-m9-site-access)

The page looks the same at normal sizes.

- **At 400% zoom or with large text,** the map no longer covers the text of its own story: on short screens it scrolls
  away with the page.
- **Recorded answers:** opening one no longer throws the pressed button off the screen.
- **Retry** moves focus to the section's heading, and a screen reader hears when the section has loaded.
- **Skip link** now passes the section links. **Links such as `/#desk`** open at that section.
- **Tables** scroll in their own named box when text spacing is widened, instead of the whole page.
- **Forced colours** (Windows high contrast) keep the map legend's colours.
- **Not tested:** a real screen reader, and browsers other than Chromium.

## 2026-12-26: promised analyses run or declared missing (branch feat/gtm-m9-missing)

- **Three sensitivity runs** the plan had promised now exist, with their rule committed first: without the municipalities
  later split, departures of 2009–2018 only, and the upper bound for undeclared years. All five main findings held.
  Three other rows and five prediction gains changed by the rule; none is a finding (`docs/results-part2.md`,
  `docs/results-prediction.md`, `reports/sensibilidad/`).
- **Part 4:** the promised Brier scores and reliability tables are published. All 216 fits of the model comparison were
  repeated with warnings kept: none warned, and the predictions are the same.
- **Not run, said plainly:** emigrants per 1,000 people, each theme's gain beyond earlier emigration, and the loadings of
  the first component.
- **Audit cards** for the scan reading, the reconciliation desk and the AI assistant, and a repaired one for Part 4. The
  gate now checks them. Six checks stay failed, each listed with what may not be claimed (`docs/checks/open_fails.json`).
- **Extraction rule, Amendments 6 and 7:** hypothesis H2 stays "not run", as Hugo decided; under Amendment 4 it would be
  a miss.
- **Correction to the entry about the desk below:** it says the site shows readings without explanations. The site shows
  error rates only, no readings.

## 2026-12-26: two published figures made coarser for privacy (incident D-43, branch feat/gtm-m9-counts-fix)

- The gap map's flag at 95% is empty for the 17 hidden municipalities, and its totals cover the 266 development ones. The
  intervals of the test departments' shares by type have 3 decimals. With other public files, these could narrow at least
  one suppressed count. The 90% flags, the site and every finding are unchanged.
- The test that attacks the published files now covers both, and prints nothing about a count when it fails.

## 2026-12-25: 15 misread values of the 2002 census corrected (branch feat/gtm-m9-values-2002)

- **What was wrong:** 15 cells in tables A2, A5, A8, D1 and D5, off by 2 to 64. The extraction had checked that columns
  add up, not rows, and errors in the same column cancelled out.
- **How they were corrected:** two blind readers re-read every cell of those rows on the scan. Both gave the same new
  value, and with it every row and column meets its printed total (D-41).
- **Nothing else moves:** no model input changed, so no model was rerun and no finding changed. Scores of the scan readers
  that used the old values stay as published, with a dated note. No verdict would change.
- **New test:** every row of the 22 municipal tables must add up.
- **Still open:** six cells in table C2 look swapped too, and nine columns have no row total to check them (D-42). No model
  uses them.

## 2026-12-24: public claims corrected after the final review (branch feat/gtm-m9-claims)

- **Two false statements corrected.** 90% of the households assigned to the third household type had no emigrant (by the
  upper-bound test; 93% by the main definition), not 97%. And Part 4's run without counting emigrants back did refit the other traits: without the add-back, ages 25–29
  have an odds ratio of 5.77 instead of 9.79, and services and housing survive a Holm adjustment.
- **The site says who it counts:** people who left in 2008 to 2018 and were still abroad, not everyone abroad in 2018.
- **Municipality types:** the title is now "No stable types". The ratio between the two types, 2.11, has a 95%
  interval from 0.91 to 3.61 when whole departments are resampled, so the data cannot rule out no gap (computed after).
- **Now stated:** the gains the prediction rule could detect, the checks of the causal diagram, the bars the scan
  readers and the assistant missed, the recalibration changed after results, and the boundary sources.
- **Reopened:** the audit card of Parts 1 to 3 said "pass" for sensitivity runs that nobody had run.
- **Map fixed:** on a laptop the scroll map could stop on the next step while the current one was still in full view.
- No model was refitted and no pre-registered verdict changed. The final review and its fix plan are published.

## 2026-12-23: hidden counts can no longer be worked out from published figures (branch feat/gtm-m9-privacy)

- Some model scores and shares were precise enough to give back municipal counts that the project hides. They are now
  rounded, taken over the municipalities whose count is shown, or withheld (D-40).
- **Published numbers that changed:** the test departments' calibration slopes and coverages, now over 63 of 65
  municipalities; both department error tables; and precision elsewhere. Model (d)'s test calibration verdict is
  withheld. No model was refitted and no conclusion changed.
- The attack is now a test, and the suppression check fails on cases it used to let through.
- **Not hidden:** the study's input files in `data/derived/` still hold the counts of 15 development municipalities.

## 2026-12-23: style debt cleared in `src` (branch feat/gtm-m9-style)

- The 100 style findings left in `src` from the 2026-12-16 baseline are cleared: 45 fixed (mostly limits written as
  bare numbers, now named) and 55 exempted, each with its reason on the line. No published number or file changed.
- `tests/test_style_clean.py` keeps it so: it fails on a new finding, an exemption without a reason, a kind of
  exemption not on its list, or a named limit whose value changes.

## 2026-12-22: type debt cleared in `src` (branch feat/gtm-m9-close)

- The 88 type findings accepted as a baseline on 2026-12-16 are fixed: `mypy --strict` now reports none in the 77
  modules, and the ratchet's baseline is 0, so a new one fails the gate. No published number or file changed.
- `src/lca.py` refuses a fit with zero starts with a clear error instead of returning nothing.

## 2026-12-20: self-hosted fonts (branch feat/gtm-m8-fonts)

- The page now loads its own fonts: Epilogue for headings, Inter for text and IBM Plex Mono for the board and
  labels; before this, every reader saw system fonts (Courier on the board). Three WOFF2 files, 94 KB in all, latin
  subsets from Google Fonts, unchanged, under the SIL Open Font License 1.1; the licences ship with the site in
  `licences/`. The heading face is preloaded. Lighthouse (phone, median of 3): performance 100, accessibility 100,
  best practices 96, LCP 1,111 ms, CLS 0.000.
- The departures board fits a 320 px phone screen (the WCAG reflow width): it was 6 px too wide and the page
  scrolled sideways. On screens up to 360 px its cells and type tighten; an end-to-end test checks 320 px.

## 2026-12-20: M8 finishing (branch feat/gtm-m8-finish)

- Section and sub-section headings take their size from the type tokens; sub-headings were the browser's default.
- The footer is a trail, Portfolio / Guatemala emigration, with this study marked as the current page.
- `npm run lighthouse` works (it pointed to a missing script): three mobile runs on the built site; median
  performance 100, accessibility 100, best practices 96, LCP 1,123 ms.
- UI audit: the interaction sweep (every desk ticket and the figures table, at laptop and phone widths, checked
  against the published data) and the poster frame now run and pass; "where am I" passes.

## 2026-12-20: M8 site, findings, limits and audit fixes

- Six short findings after the desk ("What else the study found"): the two kinds of municipality, what holds (the
  four 2002 conditions with odds ratio, Holm, spatial term and reading error), prediction against the baseline,
  Part 4, remittances and the 2002 rebuild; each with its interval and a link to its document. Numbers come from
  `site/public/data/hallazgos.json`, written by `src/site_findings.py` and checked by an independent path in
  `scripts/check_site_data.py`.
- Odds-ratio intervals are exported with the ratio, so the page never re-rounds a rounded number (the upper bound
  had shown 3.03 for 3.05).
- "Limits and method" closes the page: six limits and eleven links to the method documents, each tested to exist.
- Earlier on 2026-12-20: the departures board, the manifest (who left, by sex and age at leaving) and the
  information desk (12 recorded answers of the study's assistant) reached the page, after the scroll map.
- From the UI audit: a skip link, the sections as one row of labels, styled Retry and table buttons, and every
  link and button at least 24 px tall. Lighthouse (phone): performance 100, accessibility 100.
- After a cold read of the page: the prediction finding no longer claims a tie or a cut in error that its interval
  does not show, the readers finding drops "help", "lower bound" is limited to the shares it covers, the test
  departments are defined, and the board's national base says it counts published municipalities.

## 2026-12-19: M8 gap map, the scroll map's last step

- Step 5, "More or less than predicted", switches the stage to the 331 municipalities: 15 with more emigration in 2018
  than their 2002 conditions predicted and 10 with less (90% level), 289 with no clear gap, and 17 hatched because
  their counts are too small to publish. Its legend and the figures table give the same counts. The year rail's
  labels are larger and read "2018*" and "No year", explained in the legend.

## 2026-12-19: M8 scroll map, first four steps

- The page now has its first section, "Where and when": the 22 departments shaded by the share of households with
  someone abroad in 2018, then lines from each department to the year its emigrants left, with four step paragraphs
  built from the data, a legend, a table of the same figures, and the loading, missing-data and error states. Light
  only; laptop and phone layouts checked in the browser. The gap map (step 5) comes next.

## 2026-12-19: M8 site data (T-804)

- `make site-data` writes the departures board (`site/public/data/tablero.json`: 22 departments, share of households
  with someone abroad in 2018 over the 314 published municipalities, status against the national 4.03%) and the year
  rail (`anios.json`), validated against schemas and recomputed from the published tables.

## 2026-12-19: M8 emigrants by year of leaving (T-804a)

- `reports/emigrantes/emigrantes_departamento_anio.csv`: emigrants still abroad in 2018, by department (all 22) and
  year of leaving, 2008 to 2018, with a not-declared bin; 192,724 emigrants, no cell under 10. A year counts only
  those who left that year and were still abroad in 2018, so early years are undercounted by design.

## 2026-12-19: M8 map geometry (T-802b)

- `site/public/geo/muni2002.topo.json`: Guatemala's 331 municipalities on 2002 boundaries, its 22 departments and
  2 lakes, in one 155 KB file built from geoBoundaries (CC BY 3.0 IGO). No coordinate finer than the municipal
  boundary.

## 2026-12-19: M8 design tokens (T-803)

- `site/design/DESIGN.md`: the Salidas colours on the studio base, light only. A boarding-orange accent, five ink-blue
  bands for the share of households with an emigrant, and three gap-map classes. Every colour passes the base's
  contrast rules; the page stays light on a dark-mode system.

## 2026-12-19: M8 site scaffold (T-803)

- `site/`: React, Vite and TypeScript shell from Customer Behavior Lab's setup, light only, with map packages from
  d3 and topojson. Type, lint, unit, build, end-to-end and accessibility checks pass and run in the gate.

## 2026-12-19: M8 Salidas approved; municipal boundaries (T-801)

- Hugo approved the Salidas storyline and the five recommendations. `docs/plans/SITE.md` carries a dated amendment:
  light only, and the new chapter order.
- Municipal boundaries from geoBoundaries (CC BY 3.0 IGO), fetched and hash-checked by `scripts/fetch_geo.sh`;
  licence and attribution in `data/geo/LICENSES.md`.
- Each of the 342 boundary polygons is matched to its municipality on 2002 boundaries (331, each once), to the
  parent of the 9 municipalities created since, or marked as a lake: `data/geo/poligonos_a_muni2002.csv` (T-802a).

## 2026-12-19: M8 the site, direction "Salidas" (plan for Hugo's approval)

- Hugo rejected the three directions as too generic and picked "Salidas": a departures board of the 22 departments,
  a scroll map whose lines leave each department, a manifest of groups and an information desk, light theme only.
  `docs/ui-plan.md` is rewritten as its plan, with what each section reads, what exists today, and five decisions
  (boundaries, where the lines go, board columns, manifest rows, the other findings). The census has no destination
  for emigrants, so the plan points the lines at the year of leaving. A cold review found that the board's rates
  counted suppressed municipalities in their base (national 3.96% instead of 4.03%) and that a single-year table could
  undo suppression; both fixed in the plan.
- At Hugo's request the plan states one storyline in one sentence and shows, section by section, the question
  each part answers and the one it hands on, and which marks carry across sections.

## 2026-12-19: M8 the site, three art directions (stop S5b)

- Three directions for the site, each shown on the first screen and the gap map in light and dark:
  `site/design/directions.md` and `site/design/mockups/` (the ledger, the atlas, the brief). The map colours are the
  published gap map; municipalities are dots until the open-licence boundaries are downloaded. The UX plan is
  `docs/ui-plan.md`.

## 2026-12-19: M7 Part 4, published wording and the list of runs

- **Household size without the add-back (T-710; rule `docs/rule-part4-addback.md`, pushed before the run):** on the
  same risk set, counting each household only by its 2018 members, the size odds ratios reverse (5-6 members: 0.43
  against 7.34 with the add-back), so size stays reported but not read. Code by the local coder (B-075, first
  attempt, byte-identical to the reference). The README's household finding now says its gap depends on the add-back.
- Part 4's rule gets Amendment 2 (after results, words only): following Hugo's stop S4 decision, published copy no
  longer carries "never a probability for a named person or household" or "not for screening people". The
  thresholds, suppression, titles and the sentence that group rates are not facts about any person stay.
  `docs/results-part4.md` and the README follow.
- `docs/plans/part4-runs.md` lists every Part 4 run the plan and rule promised, each with its output; all are done.
  One run was never promised and is missing: household size without the emigrants added back.

## 2026-12-19: M6 "Ask the study", sealed result

- The sealed half (80 questions) was opened once: the agent misses four of seven bars (numeric exactness 29 of 40,
  citation 35 of 45, 1 wording violation, 75 of 80 schema-valid) and passes three (trap recall 29 of 30, refusal
  precision 29 of 29, 0 suppressed values). `docs/results-agent.md` reports it; the site will show only recorded
  answers checked by hand, labelled with this result.
- Five dev runs changed only the prompt (`config/agent_prompt.yaml`, iterations 0 to 4).
- 12 recorded showcase answers from the sealed run in `agent/recorded/`, each re-derived from the tables by a test.

## 2026-12-19: M6 "Ask the study", tools, loop, scorer and pre-registration

- The agent's three tools (`src/agent_tools.py`, `src/agent_docs.py`), its runtime pieces and loop
  (`src/agent_runtime.py`, `src/agent_loop.py`), written by the local coder (B-070 to B-074, each accepted on the
  first attempt). SQL is locked at the engine and every result passes `suppress.check_rows`.
- 160 questions written by a fresh subagent: 80 dev in `agent/questions_dev.jsonl`, 80 sealed outside the repo.
- The scorer `src/eval_agent.py`, the runner `scripts/m6_agent.sh` (`make agent-dev N=0`, `make
  open-agent-sealed`) and the rule `docs/prereg-agent.md`, committed before any answer.
- The coder note's counts now include B-070 to B-074.

## 2026-12-19: suppression incident, municipal counts hidden in published tables (D-35)

- 17 municipalities (15 development, 2 test) with fewer than 1,000 households or fewer than 10 households with an
  emigrant had their 2018 emigrant count, observed share and gap shown in `reports/gap_map.csv` and in five
  prediction files since 2026-12-08. These values are now hidden; flags, predictions and household counts stay.
- `tests/test_municipal_suppression.py` fails on a shown row under the limits, on a hidden row that still gives
  the count back, and on any tracked municipal count table it does not list. `scripts/mask_municipal.py` hides
  them.
- `docs/results-part3-municipios.md` no longer quotes Lanquín's gap. `docs/rule-suppression.md` has Amendment 1.
  The study inputs in `data/derived/` keep the full counts (D-35). Git history was not rewritten.

## 2026-12-19: M5, the cards and the coder note (T-501 to T-504)

- `docs/data-card.md`: sources, units and the split, the outcome and inputs, and the known biases (households that
  left entirely, people who came back, recall, 2018 traits applied back, the scan's printed totals), every number
  linked to the file it comes from.
- `docs/model-card.md`: every model and AI component with its role (pre-registered, sensitivity or post hoc), its
  headline and its rule and results files.
- `docs/how-the-coder-was-judged.md` (397 words): how the local coder's work was judged, with counts from
  `src/log_stats.py` (B-069, written by the local coder) on `briefs/LOG.md`, checked by a test.
- A cold read of the cards found 5 majors (one overclaim about reading error, a wrong count of changed file hashes,
  the test departments' second opening, missing biases, and the step-9 result left out of Part 1); all fixed.

## 2026-12-19: M4 results, the error budget (T-401 to T-404)

- Results in `docs/results-error-budget.md`, under the rule committed and pushed before any draw (5d6375d), no
  amendments. 200 draws of the 2002 report's cells from the values readers recorded, each column held to its printed
  department total: every column met its total (B1 pass), 40 of 200 draws moved a filled cell (B0 pass, 22 to 58
  required), and no draw changed a model input, so each of the five graded claims (four in Part 2, one in Part 1) held in 200 of 200 draws. The rule
  predicted this before the run: none of the 28 columns where recorded misreads could cancel is a model input.
- The result covers only recorded misreads that cancel inside a column, and it trusts the printed totals: 82
  cells with a recorded alternative in model-input columns are ruled out only by those totals. Not covered: table 16, the department
  totals, single misreads and misreads nobody wrote down. Each finding in `docs/results-part2.md` and
  `docs/results-prediction.md` now carries this line.
- New disclosure: 4 of Part 2's 200 department-subset refits log an mgcv warning (NaNs in deviance residuals) that
  the earlier audit, which reran 20 of them, never saw. All 200 refits have finite estimates; no published number
  changes.


## 2026-12-18: M3 results, the reading desk (T-301 to T-305)

- Results in `docs/results-desk.md`, under the rule committed before any M3 result (35f8a27), with two disclosed
  amendments made during the run and one after results (Amendment 3). With the network out (M2) and Vision OCR not
  counting in the column sets (M1), the desk is M1's vote by construction; the router reproduces that vote exactly on
  both column sets (D2 pass).
- Readers gave different answers on 4 cells. The explainer's first allowed run returned empty answers, which the rule
  scores as "unclear": 0 of 4, a miss. After a disclosed change to its token limit it ran once more, and a Claude
  judge, after a blind first pass, agreed with all 4 explanations, with no invented numbers (pass on the bars; 95%
  interval 51% to 100%). Hugo chose the first-written reading: D3 is a miss, the rerun is descriptive, and the site
  shows readings without explanations. With 4 cells and one cause named for all of them, neither run shows a rate.
- New: `src/desk_router.py` and `src/desk_explain.py` (local coder, briefs B-064 to B-066), the scorer
  `scripts/m3_score.py`, the explainer runner `scripts/m3_explain.py` and its run record, and `scripts/m3_attempt1.py`
  (attempt 1 scored as first written).

## 2026-12-18: M2 results, the reader network (T-204 to T-207)

- Results in `docs/results-reader.md`, under the rule committed before training (68cabbb). The network read 28 of
  2,500 representative cells wrong (1.12%), just over its 1.0% bar, so by the rule it does not join M3 as a reader.
  It passed the other bars: 133 of 209 hard cells right, calibrated confidence, a vote that covers more cells, and a
  lower hard-set error than Vision OCR. It is far ahead of the POC's SVM reader (12.36% wrong).
- One non-blind look at the 28 misses after results: in 20 of them the crop's box cuts off part of the number or
  holds no digit. Every reader saw the same crops; the look is descriptive, not a measurement.
- Audit card `docs/ds-audit-reader.md`; a 20-crop gallery in `reports/reader/gallery.md`.

## 2026-12-18: M2 reader network, rule and training code (T-201 to T-204, before any run)

- A small reader network (1.15 million parameters) will be trained on the train pages of the scanned 2002 report and
  scored on M1's sets. Its bars (at most 1.0% wrong on the 2,500 representative cells, at least 50% of the 209 hard
  cells right, calibrated confidence, a vote that covers more cells) are fixed in `docs/prereg-reader.md`, committed
  before any training run, with the script that scores it.
- The training code was written by the local coder (`src/reader_data.py`, `src/reader_model.py`,
  `src/reader_train.py`); the POC's SVM digit reader is retrained on the same pages as the baseline.

## 2026-12-18: M1 results (T-109 to T-116)

- Results in `docs/results-extraction.md`. The readers work, but not yet without a person: Qwen and Claude read 97%
  to 98% of cells right (2.8% and 2.2% wrong against a 0.5% bar), so published values still need human review, as in
  the POC. H2 was not run: Vision OCR did not pass its quality check, so no three-reader vote was possible
  (Hugo's choice, after results). H3: not testable. The column check accepts 76 and 80 of 120 columns.
- New limits: M1 tested the POC's single-crop OCR, not its page OCR with column sums; the source scan is not of the
  best quality, a possible factor in every reader's accuracy.
- Prereg Amendment 4 (after results): the scorer now follows the rule's own text; the first scoring is kept in
  `first_scoring/` and shown beside the re-scored numbers.
- The mismatch review was over its 1% control limit (4 of 262); its verdicts are not used, and its 4 suggested
  corrections stay for Hugo's review.

## 2026-12-18: M1 readers, scorer and night runs (T-108 to T-113, in progress)

- Claude's blind reads of the 288 sheets are joined to the keys: 283 sheets blind, 5 not blind and never scored;
  every answer matched its hash. Rerun agreement on 19 repeat sheets: 445 of 445 crops identical (descriptive).
- Vision OCR read all 6,891 cells; the Qwen and whole-row Qwen runs started in the night window.
- Added before any scoring: the scorer (`src/eval_extraction.py`), the compensating-error method (prereg
  Amendment 2), the whole-row reader (`src/row_reader.py`, written by the local coder) and the hand-check flags.

## 2026-12-16: code-audit standard adopted with a ratchet baseline (M0 T-012, Hugo: option A)

- mypy, radon and pytest-cov installed from the hashed lock; `pyproject.toml` carries the studio standard (ruff rule
  groups, strict mypy, 85% branch coverage; coverage is 95%).
- Findings that predate the standard (452 ruff, 96 unformatted files, 88 mypy errors) are counted in
  `config/quality_baseline.json`. `scripts/quality_ratchet.py`, a gate and a CI step, fails if any count grows, and
  when one falls until the baseline is lowered. Coder briefs lower it alongside M1.
- `reports/code_audit.md` passes `--verify` with five rows accepted for written reasons and the manual findings
  listed. CI actions are pinned by commit; `requirements.txt` is the CI lock.
- README: how to run it, and what is real, synthetic or illustrative.

## 2026-12-16: results-first README, Makefile targets, Linux CI (M0 T-009 to T-011)

- `README.md` now leads with the five findings, each with its limit, the ecological sentence and a 5-minute review
  path; the repository's root README gains a Guatemala row ("results; site in progress").
- `make help` lists every command of CLAUDE.md; targets of later milestones say "not built yet (<milestone>)" and
  exit 2; `make open-part4-test` refuses (opened once on 2026-12-14). `make check-prereg`
  (`scripts/check_prereg.py`) compares the bars a prereg copies with `config/*.yaml`; it is also a gate.
- Linux CI (`.github/workflows/guatemala-emigration.yml`): ruff, the tests that need no R and no microdata, data
  checksums, contract schemas (`src/validate_contracts.py`, also a gate) and prereg bars, with hash-pinned packages
  at the study's versions (`requirements.txt`).

## 2026-12-16: what the prediction comparison could detect (M0 T-007)

- `docs/results-prediction.md`: the Answer now says how large a gain the rule could find, and a new last section
  (computed after) gives the minimum detectable effect by simulation: 0.70 to 1.31 points at 80% power, against
  observed gains of +0.19 and +0.32. "No model beat (b)" reads as "the design could not detect gains of that size".
  Rule `docs/rule-mde.md` pushed first. No pre-registered result changes.

## 2026-12-16: post-hoc model (d) tuned on municipality MAE (M0 T-006)

- `docs/results-prediction.md`, new last section, labelled "post hoc, computed after": tuned on the metric it is
  scored on, boosting still does not beat (b) (gain +0.22, −0.62 to +0.82 points). Its calibration slope moves from
  0.75 to 0.83, inside the pre-registered range. Rule `docs/rule-posthoc-d.md` pushed first. The pre-registered
  result is unchanged.

## 2026-12-15: Part 4 locked-department disclosure (M0 T-008, D-34)

- `docs/design-part4.md` §7 and a line in `docs/results-part4.md` §6: the 4 test departments' municipal emigration
  shares were opened at Part 2's step 9, so Part 4's locked test is not clean for the outcome's municipal level.
  Disclosed after Part 4's results (it was due before). No number or rule changed.

## 2026-12-15: footnote for baseline (b)'s "calibrated" (M0 T-005)

- `docs/results-prediction.md`: (b)'s "yes" now says it is the pre-registered slope and coverage rule only, and that
  (b) under-predicts the municipal mean by 1.28 points like every model. No pre-registered number changes.

## 2026-12-15: spatial stability refits read (ds-audit E1 closed)

- `src/spatial_stability.py` (B-053) on the 4,000 refits (none failed, no R warnings; a planted warning was caught):
  `reports/espacial_estabilidad/`. Coder output byte-identical to the hidden reference; sign shares recomputed by SQL.
- `docs/results-part2.md`, new last section (sensitivity, computed after): urban share held on both graphs, education
  on Delaunay only; the border and earlier-emigration findings changed (full-fit intervals reach 0; signs kept in at
  least 90.5% of refits). Card row E1 and "Still open" item 1 in `docs/ds-audit-parts1-3.md` updated; the two tables
  added to the interval gate.

## 2026-12-15: remittance share, suppression audit, spatial stability refits started

- `docs/rule-remittances.md`, `src/remittances.py` (B-050), `reports/remesas/`: households receiving remittances
  regularly, by municipality (8.5% nationally); 6 small municipalities hidden. Section in
  `docs/results-part3-municipios.md`.
- `docs/rule-suppression.md` (D-33), `src/suppress.py` (B-052), `config/suppression_families.json`,
  `reports/suppression_audit.json`: every published count table checked for minimums and for hidden cells
  recoverable by sums (20 families, 0 problems); added to `.gates`.
- `docs/rule-spatial-stability.md`, `src/spatial_refits.py` (B-049): the 4,000 spatial stability refits are running
  (resumable, outside iCloud); their reading comes in a later entry.
- `docs/rule-full-cov.md`: the full-covariance check's rule, with a disclosed early look (see BUILD-LOG).

## 2026-12-15: gap map (plan step 10)

- Start of the Full-scope hand-off (Portafolio-Ideas `plans/guatemala-full`, HANDOFF v2): start check and the tasks
  already done are in `docs/plans/BUILD-LOG.md`.
- `docs/rule-gap-map.md` (committed before the map), `src/gap_map.py` (B-048), `reports/gap_map.csv` and
  `reports/gap_map_resumen.json`: model (c)'s out-of-sample prediction against the observed share, 90% interval.
  33 of 331 municipalities flagged (15 more, 18 less). Section added to
  `docs/results-part3-municipios.md`, with its miscalibration and department-level limits beside the numbers.
  Descriptive, computed after the comparison.
- `.gates`: the results doc's `interval_check` line also reads `reports/gap_map.csv`.

## 2026-12-14 (later): Part 4 results, robustness, locked departments, audit; temp-file cleanup
- **Bake-off:** logistic regression wins as the only calibrated model (held-out log loss 0.011253 recalibrated); the
  MLP ensemble had the lowest raw log loss (0.010975) but failed calibration. Baselines computed after: one rate
  0.012447, sex and age 0.011768.
- **Amendment 1 (Hugo):** the pre-registered 3-department map predicted 199,966 departures in 2008–2017 against
  126,202 observed (+58%); the final map is now fitted on all 18 held-out departments (117,883, −6.6%). Both are
  published (`reports/probabilidades/`, `reports/probabilidades_prereg/`).
- **Robustness** (`reports/robustez/`): run (b), the sensitivity run and the extended model keep the pattern by sex,
  age, area and year; run (b) moves identity and department rates by −20% to +29%.
- **Locked departments, opened once** (`reports/part4_bloqueados/`): slope 1.04, intercept 0.069, −7.6% in total; age
  misfit of 0.68 to 3.52 times.
- **Results doc and audit:** `docs/results-part4.md`, card `docs/ds-audit-part4.md`, checks in `docs/checks/part4/`;
  a cold audit found 14 issues (5 major), all fixed. Gates now cover the new doc and the Part 4 warning disclosures.
- **Temp files:** the amended run left 240 GB of fit files in `sealed/` (iCloud-synced). Moved to the Trash with
  Hugo's approval, with 5 GB of other leftovers and 24 GB from run (b); refits and robustness fits now delete their
  own temp files (B-046, B-047, written by the local model, identical to the references).

## 2026-12-14: Part 4 code complete; housing and appliances per type; Part 3 audit
- **Part 4 code, B-031 to B-041,** all written by the local model and identical to the hidden references: scores and
  winner rule, boosting and MLP, bake-off pieces and runner, published crossings with the publication rule, final
  fit and 200 department refits, odds ratios in R, the output runner, the robustness runs (extended model, run (b),
  sensitivity) and the locked-department check (refuses a second opening). The bake-off is running.
- **Fixes found by the gates:** Part 4's R call bypassed `rlog.run_rscript` and dropped R's warnings (B-035; caught by
  the full suite, before any fold finished); a missing final newline in an R file led to `tests/test_src_hygiene.py`.
- **Hand check** (prereg §6, `docs/checks/part4_hand_check.py`): three crossing-2 cells recomputed from the raw CSVs
  by a separate query; person-years and events equal.
- **Housing and appliances per household type** (D-32 fixed first; B-042; `reports/tipos_hogares/bienes.csv`): type
  3 has the fewest goods (earth floor 42% against 23%) and the most remittances (10.8% against 7.2% and 8.7%).
- **ds-audit card for the household part** (`docs/ds-audit-part3-households.md`); the doc now gives the
  department leave-out range for type 3 (5.9% to 8.3%) beside the municipality-resample intervals.

## 2026-12-13: Part 3 households, emigrant tables, look-alikes; Part 4 cells and pre-registration
- **Audit 3.2:** 2018 data contract (`tests/test_data_contract_2018.py`), D-23 to D-28.
- **Part 3 (3.4–3.6), B-021 to B-027,** all written by the local model, identical to the hidden references:
  3 stable household types; type 3 (large households) sent emigrants at 7.2% (6.1–8.5) against 3.83%; it is the one
  high-emigration type and meets the decision-4 label; 449,116 expected look-alikes. Results:
  `docs/results-part3-households.md`. Development departments only (D-30); D-31.
- **Part 4:** person-year cells (B-028; 100,444,352 person-years, 173,925 events, equal to an independent recount),
  model frame (B-029), logistic model in R (B-030). Timing run 39.4 s: the municipality random intercept stays.
  `docs/prereg-part4.md` committed after a cold review, before any model is scored; D-29.





## 2026-12-09: interval checks in the gates
- `.gates` runs the studio's `interval_check.py` on the three results docs: every interval must come from a report
  row (46 intervals, all found). A planted +1.12 made the gate fail.
## 2026-12-09: ds-audit fix list (Parts 1–3)
- **Seeds** (`docs/rule-seeds.md`, `src/seed_check.py`, B-017; `reports/semillas/`): 3 more seeds for the GP and the
  Part 3 stability change no verdict (e_lineal MAE 3.13–3.20; k = 2 ARI 0.84–0.90; k = 3 ARI 0.62–0.71).
- **Residual checks** (`docs/rule-residuals.md`, `src/residual_checks.py`, B-018; `reports/residuos/`): no curvature
  after Holm; every model's residuals cluster on the map (Moran's I 0.19–0.22).
- **Disclosures** in the three results docs: Holm and BH for Part 2 (computed after), residuals, GP limits, boosting
  at its smallest tree count, calibration-in-the-large, (c)'s median-type target, the bootstrap limit, test-easier
  departments, the weak step-9 consistency check, Part 3 interval and covariance caveats.
  `reports/disclosed_warnings.json` lists every Python fit warning with its reason.
- **R logging** (`src/rlog.py`, B-019; B-020): every R call runs with English messages and keeps stderr, in the
  log named by `R_STDERR_LOG` or as a Python warning.
## 2026-12-09: pre-registered k = 5 graph sensitivity (ds-audit E1)
- `src/knn_graph.py` (B-016) and `data/derived/vecinos_knn5_dev.csv` (833 edges). The Part 2 spatial sensitivity
  was rerun on this graph (`reports/espacial_knn5/`): Moran's I 0.14 (p = 0.001). Education's interval now reaches
  0, so **only urban share holds in all three fits**. Results in `docs/results-part2.md`. R stderr was kept and
  scanned: no warnings.
- Fixed two rounding errors in `results-part2.md`, found by checking every interval against the report files:
  earlier emigration's upper bound is +1.11, not +1.12, and the Delaunay urban lower bound is −0.40, not −0.41.
## 2026-12-09: first ds-audit of Parts 1–3
- `docs/ds-audit-parts1-3.md`: the studio `ds-audit` card. A cold audit corrected 7 of 29 rows. Fails: E1 (the
  pre-registered k = 5 nearest-neighbour sensitivity was never run), E2 (GP and Part 3 ARI on one seed) and F4 (no
  multiple-comparison control in Part 2: under Holm, computed after, only Urban and Earlier emigration remain).
  Flags: C3, C4, C5, D3, F2. The card lists the blocked claims and a 5-item fix list.
- C1: every R fit discarded its stderr; all 51 R fits were rerun with stderr kept, and there were no warnings. The
  capture was proven by planting a warning, which exposed a scanner bug (Spanish "Aviso:"), fixed in studio PR #11.
## 2026-12-09

- **results(part3):** municipality types (`src/gmm_types.py` B-014, `src/types_muni.py` B-015, both accepted first
  attempt; `reports/tipos_municipios/`, `docs/results-part3-municipios.md`). No k passes the rule; k = 2 reported as
  unstable. Type 2 (Maya-majority, poorer, nearer the Mexican border) had 6.0% of households with a 2008–2018
  emigrant against 2.9% in type 1 (development); test municipalities show the same gap.
- **docs(part3):** Hugo approved the Part 3 design note and its three deviations; two implementation details fixed
  before any fit (BIC edge case, type numbering by urban share).
- **docs(part3):** design note draft (`docs/design-part3.md`): municipality GMM, household LCA on pattern counts,
  emigrant cross-tabs, look-alike counts and the "pushed to leave" definition, before any Part 3 result.
- **docs(part4):** Hugo approved the three deviations from plan §6b (household traits for head traits, identity and
  language combined, scikit-learn for LightGBM/PyTorch) (`docs/design-part4.md` §6).
- **results(step9):** the 4 test departments opened once (`src/step9.py`, B-013, accepted first attempt;
  `reports/prueba/`). All models consistent with development; the development conclusion is **questioned**: gradient
  boosting misses 0.79 points less than (b) on the test departments (no interval with 4 departments).
- **docs(step9):** rule for opening the 4 test departments once, committed before opening (`docs/rule-step9.md`,
  Hugo's word 2026-12-09).
- **docs(part4):** design note draft (`docs/design-part4.md`): variables with dictionary codes, household rebuild,
  person-year cells in DuckDB, scikit-learn in place of LightGBM/PyTorch (not installed). Corrects §6b: the census does
  not say whether an emigrant was the head, so the 2018 head is used as a proxy.
- **docs(part2):** spatial grading confirmed by the owner: pre-registered models primary, spatial models kept as a
  reference, claims graded by robustness (`docs/results-part2.md`).
- **feat(summaries):** GP length-scale rule and errors per held-out department (`src/summaries.py`, B-012,
  accepted first attempt). Border distance, capital distance and earlier emigration pass the rule; no theme does.
- **feat(spatial):** Moran's I and the per-theme spatial sensitivity as tested code (`src/spatial.py`,
  `src/spatial.R`, B-011, accepted first attempt); outputs in `reports/espacial/` replace the prototype files.
- **results(prediction):** five models compared by leaving out one development department at a time
  (`src/predict_base.py`, `src/predict_glmm.py`, `src/predict_ml.py`, `src/glmm_pred.R`, `src/compare.py`; B-007 to
  B-010, all accepted first attempt). No model beats the earlier-emigration baseline (b) (MAE 3.45 points; best gain
  +0.32, 95% interval −0.13 to +0.72); only (b) is calibrated. `docs/results-prediction.md`, `reports/prediccion/`.
- **results(part2):** the pre-registered spatial trigger fired (Moran's I 0.18, p = 0.001). Spatial sensitivity of the
  per-theme models: urban share and education hold; border distance and earlier emigration do not (provisional
  grading, owner to confirm). Prereg amendment 3 fixes the comparison details before scoring. D-21, D-22 recorded.

## 2026-12-08

- **feat(part2):** per-theme binomial multilevel models with department means and stability (`src/part2.py`,
  `src/glmm.R`, B-006, accepted first attempt). Development departments only: 4 of 10 themes stable (Mexican border
  distance, urban share, earlier emigration, education). Results in `reports/part2_models.csv` and
  `docs/results-part2.md`; spatial check and prediction comparison still to do.
- **feat(dag):** theme indices (`src/themes.py`, B-004) and the outcome-free checks of the causal diagram
  (`src/dagchecks.py`, B-005), both accepted first attempt. Results in `reports/dag_checks.csv`: 4 of 21 tests failed
  (Farm and Age tied to Education and Services), so pre-registration amendment 1 adds income → Farm and income → Age;
  4 of 10 themes stay readable as effects. Round 2: no failures (all underpowered). Amendment 2 records how each model
  is implemented with the installed tools (R `mgcv`, scikit-learn), before any outcome model.
- **docs(prereg): pre-registration of part 2 committed** (`docs/prereg-part2.md`, renamed from the draft) before any
  outcome model. Hugo's decision: the 4 unidentified themes are labelled adjusted associations, and every theme's
  model adds department means (Mundlak terms; plan amendment 3). Edges and fixed values set under Hugo's standing
  instruction; changeable by dated amendment until the first outcome model.
- **docs(prereg):** draft v2 of the part-2 pre-registration (`docs/prereg-part2-draft.md`): a 42-edge causal diagram
  with latent income and department factors, one model per theme, 14 outcome-free checks with an exact power rule,
  and proposed fixed values. Cold-reviewed (13 findings, all applied). Under the diagram, 4 of 10 themes (earlier
  emigration, education, housing, services) are not identified and are labelled adjusted associations. **Draft only:
  nothing binds until Hugo approves the pre-registration commit.**
- **feat(geo):** 2018 geography inputs on 2002 municipalities (`src/geo2018.py`, brief B-003): household-weighted
  centres, distance to the capital and to the Mexico border (Natural Earth 1:10m line, `data/geo/`), and a Delaunay
  neighbour list. Output byte-identical to the hidden reference; audited (D-16, D-18 to D-20) and pinned by
  `tests/test_geo_contract.py`. The coder run hit its time limit after LM Studio's context filled; logged in
  `briefs/LOG.md`.
- **docs(audit):** owner decision: no fresh `HOGAR_BDP.csv` download. The content check against INE's table B2.2
  (340 of 340 municipalities equal) is enough; the hash difference stays unexplained and disclosed (D-02).
- **fix(audit):** cold review of the data audit, 10 findings applied. HOGAR_BDP checked against INE's published
  households per municipality (340 of 340 equal). 32 category-sum blocks checked: 4 fail in 11 rows that hold a derived
  cell (kept, flagged, pinned by a test). Contract now hard-codes both hashes, tests all 19 identities, the split's
  coverage and the category sums. The outcome correlation moved to a disclosure; 2018 distance inputs to be audited
  before any model.
- **feat(data):** development dataset (266 municipalities × 239 columns) from `src/dataset.py`, written by the local
  model (B-002, accepted first time, identical to the hidden reference). Data audit: `reports/data_quality.json`,
  `docs/data-decisions.md` (16 decisions; open: HOGAR_BDP's hash differs from INE's published one, though its
  household total matches), contract tests; plan amendment 2 (household size from D1 and C2); census month corrected
  to July–August 2018. Disclosed: one department-level outcome correlation computed during the audit (D-16).
- **test(dataset):** row key for the 2002 tables (`data/crosswalk/filas_2002_a_codigo.csv`; A2 prints two Santa Rosa
  municipalities in the opposite order, found by names and confirmed by 14 exact identities); brief B-002 and its
  tests for the development dataset.
- **feat(target):** `src/target2018.py` written by the local model (B-001, accepted first time, output identical to
  the hidden reference) and the 2018 target for the 266 development municipalities (`data/derived/`); the 65 test
  municipalities are sealed, with their file's hash recorded.
- **test(target):** brief B-001 (2018 target per municipality on 2002 boundaries) with its acceptance tests;
  crosswalk gains each parent's 2018 code (checked against the 2018 catalogue); plan amendment 1 (bounds include
  emigrants without details; 2009–2018 sensitivity), both before any 2018 outcome was read; coder setup for this
  project (OpenCode config, runner, build log).
- **feat(config):** step 3 of the plan: 4 test departments locked by the rule and seed committed in 49cc0e0
  (one per stratum of earlier-emigration rate × size): San Marcos, El Progreso, Suchitepéquez, Baja Verapaz. Their
  2018 outcomes are opened once, at step 9.
- **feat(data):** step 2 of the plan: Cuadros 16 and 17 (households with someone who left the country in
  1992–2002, by department and area). Rule committed before the blind read; two readers agree on 71 of 72 cells,
  the one disagreement settled by the column and row checks; every check passes. Adds the department rate used as
  "earlier emigration" (count ÷ households of Cuadro C2).
- **feat(data):** step 1 of the plan, the 2018 → 2002 municipality crosswalk: 9 new municipalities, each mapped to a
  single 2002 parent from written sources and confirmed by a 2002–2018 population check; decree texts not read
  (stated limit). Decision: go.
- **docs(plan):** the approved emigration plan (v4), with the owner's decisions and two cold reviews applied.
- **feat(data):** the checked 2002 census annex tables (INE report, extracted from a scan; 5,008 of 5,016 columns
  sum to the report's printed totals; 74 doubtful cells left empty), with SHA-256 checksums.

## 2026-12-16: M1 extraction, T-101 to T-103

- `extraction/`: the method and records that read the INE 2002 report, imported byte-identical from the
  extraction repo (`extraction/SOURCE.md` lists the source commit and every file's SHA-256).
- `reports/extraction/box_test.csv` and `box_test_review.md`: the box test on 500 confirmed cells, 0 wrong boxes.
- `data/cells/index.jsonl`: 75,468 municipal count cells with their boxes (74,393) or the reason a box is missing.
- Extraction pre-registration `docs/prereg-extraction.md` (6e399ed, pushed before any reading) and the drawn sets
  in `data/eval/`: page split, 2,500 representative cells, 120 + 120 whole columns, 647 decoys (Amendment 1).
- `data/eval/hard_set.jsonl` and `HARD-SET.md`: 209 cells read by Hugo, his typed answer as truth; exclusions and
  differences from the published values listed.
- `make cells`: rebuilds the working layout, boxes, index and crops (crops stay on the Mac; `data/cells/crops.sha256` is
  tracked).
