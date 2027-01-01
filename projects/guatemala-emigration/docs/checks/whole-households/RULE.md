# Rule: can households that left whole explain why the census lists so few women?

Written and committed on 2026-12-26, before any new outside figure was looked up. The commit is local, so its date rests on this repository's
history. **Descriptive, computed after:** every result of the study was already known. Association, never cause.

## Already known when this was written

- US survey (ACS) 2018, born in Guatemala, entered 2008-2018, aged 10-59: 170,300 men and 120,646 women, 41.5% women (38.5% to 44.4%). Living with a spouse:
  26,990 men and 37,540 women. Without them, women are still 36.7%. **So couples alone were already known not to close the gap; I expect "not enough alone".**
- Census, 18 departments, 2008-2017, ages 10-59: 20.7% women. Against the survey, about 73 men and 28 women listed per 100.
- Border Patrol arrests, 2008-2022: adults in families 57.9% women; neither family nor child alone 19.3%. IOM remittance survey 2016: 27.2% women.
- The survey is thought to miss about 10% of men and 1% of women (Mexicans without papers, Van Hook et al. 2021).
- Mexican migrants 2002-05: 14.5% left whole, 36.2% misreported (Hamilton and Savinar 2015). No count for Guatemala was found.
- From memory, not checked: family arrests of Guatemalans were few before 2014 and grew fast in 2016-2018; the 2018 census found many empty dwellings.

## Words

- **Left whole:** nobody of the household is left in Guatemala to answer. *Together*: all at once. *By stages*: one went first, the rest later. Both hide everyone, men included.
- **Not reported:** the household still answers but does not list the person.

## The accounting

For each sex s, people who left since 2008, still abroad in 2018, aged 10-59, all 22 departments:

    abroad(s) = survey(s) / (1 - missed by the survey(s)) + other destinations(s)
    abroad(s) = listed with a year(s) + listed without a year or details(s) + left whole(s) + not reported(s)
    gap(s)    = abroad(s) - listed with a year(s) - listed without a year or details(s)

Women's share needed among the missing = gap(women) / (gap(women) + gap(men)).

**Most that left whole can supply.** A woman who left in a whole household of more than one person should now usually live with a husband or partner, or with her own child.
- *Most*: every woman, and every man, who lives with a spouse or an own child, wherever the child was born and whenever they married.
- *Middle*: only those who can have formed that family before leaving (married before entry, or a child born in Guatemala), if tables allow it; otherwise a stated share of the most.
- People who live with neither are the floor that left whole cannot explain, except one-person households, bounded apart.

## Sources to try

ACS tables drawn by the bureau's public page: spouse, own children, relation to the head, year of marriage, children living with parents, by sex and entry year. Border Patrol: family units of
Guatemalans by year; TRAC by sex. Van Hook et al. for the undercount. UN DESA for other destinations by sex. INE 2018: dwellings occupied and empty by department, one-person
households, the wording of the emigration question. IOM survey 2016 and other surveys in Guatemala: who the migrants are to the household. Hamilton and Savinar; Ibarraran and Lubotsky; other studies
of whole-household departure or of women not reported. Studies of fear or remittances and reporting. Deportation by sex.

## Verdicts, fixed now

The test is women's share of (listed + supplied by the reason) against the survey's interval. 10,000 draws, seed 20261226, with sampling error of the survey and stated ranges for assumptions.

| Verdict on a reason | Condition |
|---|---|
| **Enough alone** | with its *middle* supply the share reaches the survey's (sampled) share in at least 90% of draws, and its supply of men does not pass the men's gap |
| **Not enough alone** | even with its *most* the share stays under the survey's in at least 90% of draws |
| **Cannot tell** | anything else |
| **Needed** | with every other reason at its most, all together, the share still stays under the survey's in at least 90% of draws |
| **Ruled out** as a main reason | its most moves the share by less than a tenth of the distance, or in the wrong direction |

- The same test is run against 38%, the low end of the survey's interval, and with the four survey years pooled. If a verdict changes, it is "cannot tell" and that is said.
- Checks by prediction: for each reason, what it predicts and whether public data agree. A failed prediction lowers a verdict by one step; an agreeing one does not raise it.
- A reason with no source for its size gets "size unknown", and only its algebraic limit.
- The replacement sentence says only what the verdicts allow.

## Handling of sources

Read on the page, no data file saved, no form, login or accepted terms. Each figure goes into `sources.csv` with link, place and date. A figure seen only in a search summary is not used.
No quote over 15 words. Files that need the owner are listed. Changes to this rule are added below as dated amendments, never edited above.

## Amendment 1 (2026-12-26, before any gap, share or verdict was computed; ACS counts of women by spouse and own children had been read)

- **"Most" was too small.** It left out sons and daughters aged 10 or more who live with a parent, and unmarried partners, who are common in Guatemala. Both are added, for women and for men.
  This favours the reason under test. The remaining floor is people who live with no partner, no child of their own and no parent.

## Amendment 2 (2026-12-26, before the script was written; the sources had been read and rough sums made by hand)

The hand sums pointed to a close call: at its most, left whole comes near the survey's share. These choices were made knowing that.

- **Middle, made exact.** Wives and husbands married by the year of entry, or with an own child who can have been born in Guatemala (not only children under 6 when entry was 2012 or earlier); the
  same child test for parents without a spouse. Partners: the share of spouses married by entry. Sons and daughters: the share of arrested Guatemalan girls (boys) who came with a family rather than alone, to fiscal year 2018.
- **Listed** means everyone the household declared: dated, undated, and declared but not described (58,866 people, sex unknown). Women's share of the last is drawn from 20.7% to 37%. The test is repeated with dated people only.
- **Survey's share** is tested three ways: as counted, with the average undercount, and with newcomers missed more often. "Enough" or "not enough" must hold in all of them; if not, "cannot tell".
- **Two checks added.** *Mix:* whole-household migrants from Mexico were 56.2% women and 14.5% of migrants; which share of all emigrants would have to be such people? *Timing:* families were rarely arrested before 2014, so
  if leaving together were the reason, the gap should be smaller for 2008-2012 than for 2013-2018.

## Amendment 3 (2026-12-31, after every result of this check was known and published; before the run it describes)

**A promise that was not kept.** "Verdicts, fixed now" says that the same test is run "with the four survey years pooled", and that a changed verdict is said. Only the run against 38% was done and reported. The pooled run was not done,
and no page said so. It was missed from 2026-12-26 until 2026-12-31, when an AI referee of the paper found it.

**Already known when this was written.** Women's share in the survey: 41.5% in 2018 alone, 40.1% for 2016 to 2019 pooled. The referee's arithmetic: with the undercount, about 37.8% and 33.8%, against 39.2% and 35.1%. The result with 2018 alone is "cannot tell";
the run against 38% gives the same verdict. A lower share is easier to reach, so the change can only favour whole households. I expect "cannot tell" again: 0% of draws reached the survey as counted, 44% to 97% with newcomers missed more.

**How it is run.** Same script, same 10,000 draws, same seed (20261226), same six readings, same verdict words. No new figure is looked up: everything is already in the two `sources.csv`.

- **Pooled, 2016 to 2019:** men and women aged 10-59 who entered since 2008, and how many of each live with a spouse. Only these are there for all four years. The four weighted counts are added, then scaled to the 2018 total of both sexes (290,946),
  because the census is of 2018. So the mix by sex changes, not the size.
- **Sampling error:** that of the four surveys together, taken as independent: the 2018 variance per person, applied to the pooled counts before scaling.
- **Stays 2018:** how people without a spouse divide into own child, partner, parent, grown child or none, with that table's own error; the part of each group that can have formed its family before leaving; the mix of entry years behind "newcomers missed more";
  the margins of B05008; the undercount rates; everything from the census; the check by dates, which needs entry years that are not there for 2016.
- **Also shown, not used for the verdict:** the same with the plain average of the four years instead of the 2018 total.
- **Each reason of the table "Every reason, alone"** is compared again with the pooled share, by the same words.

**What is reported, whatever it is:** beside the 2018 result, for the six readings, the share of draws that reach the survey; each verdict; and the number and share of women and men missing (2018: 74,000 women and 25,000 men, 75%, 63% to 90%).
If a verdict differs, it is "cannot tell", as the rule says. The page will say that this run was promised, missed and done late. The 2018 result stays on the page.

## Amendment 4 (2026-12-31, exploratory, after the pooled results; before the run it describes)

**Why.** A recalculation with separate code gave the same numbers as amendment 3 and the same verdict. It also found that the pooled run takes the 2018 total of the survey (290,946 people) as exact. That total has a sampling error, and the survey of 2019
counts the same arrivals higher. The interval of 63% to 80% says nothing of either.

**Already known when this was written.** The recalculation's own figures: 62% to 83% with the error of the total; about 85,000 women and 53,000 men missing, 61% women (56% to 68%), at the size of the 2019 survey, and four of six readings, not five, above half by a clear margin. So this is not a blind test. It is a sensitivity, and it cannot change a verdict of this rule to anything but "cannot tell".

**How it is run.** Same script, same 10,000 draws of the pooled run (seed 20261226), same six readings. In each draw the people of the survey, before any undercount, are multiplied so that men and women together equal a drawn size. The mix by sex and by living arrangement stays that of the draw. The size has its own draws (seed 20261231), normal:

- **Size of 2018, with its error:** mean 290,946. Variance: the variance per person of table B05008, by sex, times the people of that sex in 2018, added.
- **Size of 2019:** mean 290,946 times the ratio of the two surveys (2019 over 2018) for people of all ages who entered from 2008 to 2017, the arrivals both can have counted in full. Variance by the same rule, for that many people with the 2018 mix by sex.
  This assumes that people aged 10-59 differ between the surveys as all ages do; no table by age and entry year for 2019 is in this repository.

**What is reported, whatever it is,** in `size.csv` and on the page: for both sizes and the six readings, the women and men missing with their intervals, the share of women among the missing, the draws that reach the survey, and in how many readings most of the missing are women.
The counts of the same arrivals in the surveys of 2017, 2018 and 2019 go in `same_arrivals.csv`. The results of 2018 and of amendment 3 stay as published.
