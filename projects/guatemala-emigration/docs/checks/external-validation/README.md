# Do sources outside the census agree with the two main findings?

Rule: `RULE.md`, committed at 1de9455 before any outside figure was read; amendment 1 at 768b6c1, after the figures by sex and before any rank
correlation. Descriptive, computed after the study's results. Associations, never causes. All sources read 2026-12-26, except the World Bank report (2026-12-28).

## Answer

1. **Men and women: the sources, each taken whole, agree on the direction, not on the size.** Among people whom households listed as having left in 2008–2017 and still being abroad, women's odds were 0.23 times men's (0.17 to 0.31) in the model, 0.29 in the published rates. One US survey points to a narrower gap over 2016–2019: 0.59 for everyone, even families with nobody left to list them, and 0.45 for non-citizens with no spouse there, closest to those a household can still list (groups chosen after the figures were read). Border arrests, returns and a remittance survey, each taken whole, do not clearly: 0.10 to 0.31. We lean towards the US survey, a judgement: it counts people living there, while arrests and returns count other people or events, and the remittance survey asks households too. We cannot tell whether households that left whole explain the difference.
   - **Households that left whole:** tested in [a later check](../whole-households/README.md); by its rule, "cannot tell".
   - **US survey:** 41.5% (38.5% to 44.4%) women among Guatemalans aged 10-59 who entered in 2008-2018 and lived there in 2018, or 1.4 men per woman. That is the highest of four survey years: 37.9%, 40.7%, 41.5% and 39.9% in 2016 to 2019, 40.1% pooled, which gives the 0.59 above. Non-citizens with no spouse at home are 33.6% women, which gives the 0.45.
   - **Reworded on 2026-12-28:** the sentence above leaned on the survey without saying that the other sources do not. The change log keeps the old one.
   - **Census:** 20.7% at ages 10-59, for departures of 2008-2017 (18 departments), or 3.8 men per woman.
   - For both to be right, the census would have to record 37 women for every 100 men, of equal true numbers. That is more uneven than our bias analysis assumed (70) and than the worst loss we had documented (Mexico, 49).
2. **Departments: the order holds against one kind of source and not against the other.** Departments where more households list an emigrant also had more people returned from the
   United States per household: rank correlation 0.95 in 2017. The IOM remittance survey of 2016 shows no such agreement (0.11 for senders, 0.22 for dollars). Border Patrol arrests by department could not
   be tested as rates: the file needs a download.

## 1. Men and women

R is the recording ratio: the census odds of a woman divided by the source's. The last column is 0.23 / R, the odds ratio if the source's mix were the true one, with 0.17 / R to 0.31 / R.

**It is not a correction of 0.23.** The census share is in both 0.23 and R and almost cancels: the 0.62 of the first row is the US survey's odds of a woman (0.71) times 0.88. So it is one end of a range, and it is only as good as the
survey. Its interval, 0.45 to 0.86 with sampling error added, leaves out whom the survey misses.

| Source | Women | R | Odds ratio if this mix were true | Census women, ages |
|---|---|---|---|---|
| ACS 2018, entered 2008-2018, aged 10-59 (chosen after it was read) | 41.5% | 0.37 | 0.62 (0.46 to 0.84) | 20.7%, 10-59 |
| ACS 2018, the same, all ages | 43.1% | 0.36 | 0.63 (0.47 to 0.86) | 21.5%, all |
| ACS 2018, the same, aged 26-59 | 44.6% | 0.34 | 0.68 (0.50 to 0.91) | 21.5%, 18 and over |
| ACS 2018, aged 10-59, without those living with a spouse | 36.7% | 0.45 | 0.51 (0.38 to 0.69) | 20.7%, 10-59 |
| ACS 2018, entered 2008-2012, all ages | 43.2% | 0.34 | 0.68 (0.50 to 0.92) | 20.5%, all, left 2008-2012 |
| ACS 2018, entered 2013-2018, all ages | 43.0% | 0.37 | 0.62 (0.46 to 0.83) | 21.9%, all, left 2013-2018 |
| ACS 2019, entered 2008-2018, all ages | 40.9% | 0.40 | 0.58 (0.43 to 0.78) | 21.5%, all |
| ACS 2017, entered 2008-2017, all ages | 41.7% | 0.38 | 0.60 (0.44 to 0.81) | 21.5%, all |
| ACS 2018, entered any year | 43.2% | 0.36 | 0.64 (0.47 to 0.86) | 21.5%, all |
| Border Patrol arrests, fiscal years 2008-2018 | 25.9% | 0.78 | 0.29 | 21.5%, all |
| Border Patrol arrests, adults in families, 2008-2022 | 57.9% | 0.20 | not read | 21.5%, 18 and over |
| Border Patrol arrests, children alone, 2008-2022 | 27.4% | 0.73 | not read | 21.5%, all |
| Border Patrol arrests, neither family nor child alone, 2008-2022 | 19.3% | 1.14 | not read | 21.5%, 18 and over |
| Returned from the United States, 2017-2018 | 10.2% | 2.41 | 0.10 | 21.5%, all |
| Returned from Mexico, 2017-2018 | 25.3% | 0.81 | 0.28 | 21.5%, all |
| IOM survey 2016, people who send remittances | 27.2% | 0.73 | 0.31 | 21.5%, all |

**The rows do not share one census base** (column added 2026-12-28). At ages 10-59 the census share is for departures of 2008-2017; the other bases run to 2018. The survey's ages 26-59 are set against census ages 18 and over, and children arrested alone against all ages.
The three rows of 2008-2022 are parts of one source by construction, so none can be the mix of all emigrants: their odds ratios are no longer shown here (they stay in `sex.csv`).

**Reading.** The rule let only the US survey set the verdict, but did not name the year or the ages. Amendment 1 chose the first row after its figure had been read, so it is not a choice made blind.
Against that survey: same direction; our gap is too wide, by more than any loss we had documented. All nine US survey rows give this reading, and so does the pooled figure of 2016-2019 (0.59), which we now put first because it rests on no single year.
**It is one survey.** The four other sources, each taken whole, give 0.10 to 0.31. The rule gives them no reading, because they count other people or events. Preferring the survey is a judgement.
**How much too wide depends on the group.** For non-citizens with no spouse at home R is 0.51, not 0.39 as for everyone: in the rule's words, too wide "by no more than the Mexican loss" (R of 0.49). With newcomers missed more, R is 0.67, and in the survey of 2016 alone 0.75, which the rule words as "agrees".
At 0.45 the gap is still clearly narrower than 0.23 (0.17 to 0.31). At 0.34 it is only just above that interval, so no longer clearly narrower.
The World Bank (2022, [Figure 15](https://doi.org/10.1596/38444)) had already set this census beside this survey by sex: women are 23% of the emigrants listed and 45% of those who arrived in 2017–2019. It uses the same US survey, so it is not another independent source.

### Where 0.3 to 0.7 comes from

ACS, ages 10-59, entered since 2008 (`sensitivity.csv`). The last two columns let the survey miss men and women as it misses Mexicans without papers: 10% of the men and 1% of the women in 2018 (Van Hook et al. 2021, Table 2; the women's figure is uncertain, SD 5).
The authors take newcomers, under 5 years, to be missed three times as often as people there 10 years or more. "Newcomers" applies that, with 10% and 1% as the rate after 10 years and twice that from 5 to 9 years, both our assumptions.

| Group, 2016-2019 pooled | Women | As counted | Undercount, average | Undercount, newcomers | 2018 alone, same three |
|---|---|---|---|---|---|
| Everyone | 40.1% | 0.59 | 0.54 | 0.45 | 0.62, 0.57, 0.48 |
| No spouse at home | 35.5% | 0.48 | 0.44 | 0.37 | 0.51, 0.46, 0.39 |
| Non-citizens | 38.8% | 0.56 | 0.51 | 0.43 | 0.58, 0.53, 0.44 |
| Non-citizens, no spouse at home | 33.6% | 0.45 | 0.41 | 0.34 | 0.46, 0.42, 0.35 |

- **0.7, the top:** the highest US survey row of the first table, ages 26-59 and people who entered in 2008-2012: 0.68.
- **0.3, the bottom:** non-citizens with no spouse at home, with newcomers missed three times as often: 0.34 pooled, 0.31 to 0.36 by year. The IOM survey (0.31) and Border Patrol arrests (0.29) sit there too. The low end is an assumption: it borrows undercount rates by sex measured for Mexicans, and nothing here shows that they hold for Guatemalans.
- The ends are choices of groups and assumptions, made after the figures were read, all within one survey. They are not limits with a probability, and not what "outside sources" as a whole suggest (corrected 2026-12-28).

**The strongest evidence against our number.**
- It is not only children: at 26-59 the share of women is higher, not lower.
- It is not only couples: without everyone who lives with a spouse, women are still 36.7%, and R is 0.45. In Mexico the same step brought it to 0.71.
- It is not one survey year: at ages 10-59 the four years give 37.9% to 41.5%, and an odds ratio of 0.54 to 0.62.
- Set against the same US survey, the census lists about 74 men and 27 women for every 100 there (73 and 28 with the share of women that UNDP gives for all 22 departments). So the census misses most of the women and about a quarter of the men, before any correction for the survey's own misses.
- Among adults arrested in families, women are the majority (57.9%).

**The strongest evidence for a gap nearly as wide as ours.**
- **Non-citizens with no spouse at home**, the group closest to people whom a household in Guatemala can still list: 34.3% women in 2018 (0.46), 33.6% pooled (0.45). If the survey misses newcomers as assumed above, 0.35 and 0.34.
- Border Patrol arrests have 25.9% women, returns from Mexico 25.3%, and the IOM survey 27.2%, all close to the census. But arrests count events and include people sent back, and the IOM survey asks households in Guatemala, so it can miss women as the census does.
- In 2017-2018, arrests were 30.8% women; taking away the people returned from the United States leaves 48.2% (rough: those returns include people who had arrived earlier).

**What could make the US figure wrong.** The survey misses more men than women, as above. For the census mix to be right there would have to be 2.7 men for every man it counted, far more than any undercount we found.

**"Still abroad" is not "left".** Both sides count people still abroad, so returns do not explain the difference between them. They matter for the question of who left: returns from the United States are 90% men, so among all who left the share of women was
lower than among those who stayed.

**Other mismatches.** The survey gives year of entry, not of leaving, and age when interviewed, not at departure; it covers only the United States, all 22 departments, and arrivals up to the interview. The census share is for 18 departments and stops at 2017, because 2018 is a partial year;
UNDP gives 22.5% women for all 22 over 2002-2018. Counting undated departures too, R is 0.37 at all ages. Households that left whole are in the US survey and not in the census; [a later check](../whole-households/README.md) cannot tell whether they explain the difference.

**One national figure.** The gap differs between departments. Nothing here says how the loss differs by age or place.

## 2. Departments

18 development departments. The four set aside (San Marcos, El Progreso, Suchitepéquez, Baja Verapaz) enter no computation here. Spearman's rank correlation; in brackets the percentile bootstrap over departments, then the Bonett-Wright interval.

| Source, per household | Rank correlation | Per person of 2002 | As a number | Reading |
|---|---|---|---|---|
| Returned from the United States, 2017 | 0.95 (0.82 to 0.99; 0.85 to 0.99) | 0.92 | 0.94 | ranks alike |
| Returned from the United States and Mexico, 2018 | 0.90 (0.66 to 0.98; 0.71 to 0.97) | 0.90 | 0.93 | ranks alike |
| Returned from the United States and Mexico, 2024 (second-hand copy) | 0.62 (0.16 to 0.90; 0.17 to 0.85) | 0.42 | 0.57 | ranks alike; per person, no agreement shown |
| IOM survey 2016, people abroad who send remittances | 0.11 (-0.43 to 0.62; -0.38 to 0.55) | -0.04 | 0.40 | no agreement shown; per person, disagrees |
| IOM survey 2016, dollars received | 0.22 (-0.30 to 0.61; -0.28 to 0.63) | 0.18 | 0.50 | no agreement shown |

- **Size does not make the agreement with returns.** As rates it is as strong as by number, and without the capital's department it stays at 0.95 and 0.89.
- **Nor does a shared base** (added 2026-12-29, computed after). Each rate above divides both sides by the same count. With households on one side and people of 2002 on the other, 2017 gives 0.96 or 0.91, by which side has which.
- **The 2024 copy depends on the base:** per person of 2002 it is 0.42 (-0.12 to 0.80; -0.08 to 0.75), "no agreement shown" by the rule's words. So the agreement is not firm outside 2017 and 2018. It is second-hand and six years later.
- **Why the IOM survey may differ** (computed after, not in the rule): it counts people who left in any year, and it ranks with emigration of 1992-2002 (0.75) and not with returns of 2017 (0.16). Its 3,224 households are about 147 per department.
  This is a guess about a contrary result, not a reason to drop it.
- **Published for all 22 departments, the four set aside included:** Blanton (2026) finds 0.78 between numbers of apprehensions and of census emigrants in 2002-2017, and 0.96 in 2017. The rates are drawn there but not ranked. UNDP (2024) finds
  a Pearson correlation of only 0.36 between 340 municipalities' shares of households with an emigrant and of people returned in 2023.
- **What it does not show.** An agreement in rank says nothing about levels, nor about the associations with 2002 conditions inside departments. Returned people are not those the census counts: they are a sign of the same flow.

## Sentences to use

**The verdict, wherever the gap is stated:** "Among people whom households listed as having left in 2008–2017 and still being abroad, women's odds were 0.23 times men's (0.17 to 0.31) in the model, 0.29 in the published rates. One US survey points to a narrower gap over 2016–2019: 0.59 for everyone, even families with nobody left to list them, and 0.45 for non-citizens with no spouse there, closest to those a household can still list (groups chosen after the figures were read). Border arrests, returns and a remittance survey, each taken whole, do not clearly: 0.10 to 0.31. We lean towards the US survey, a judgement: it counts people living there, while arrests and returns count other people or events, and the remittance survey asks households too. We cannot tell whether households that left whole explain the difference."

**`docs/checks/bias-analysis/README.md`:** its statement that the gap is in "no main draw" rests on a prior centred on 0.70; this source puts it at 0.37, outside that prior's 95% range (0.45 to 1.08). "Most solid" is true of the direction only.

## For the owner: sources that need a download, a login or a form

| Source | What it would settle | Link | Size |
|---|---|---|---|
| CBP, Guatemalan apprehensions 2002-2017 | Department ranks as rates, over the study's own years. **First choice** | [xlsx](https://www.cbp.gov/sites/default/files/2024-10/usbp_nationwide_guatemalan_apprehenions_fy02_-_fy17.xlsx) | 5.8 MB |
| Linke et al. 2023, family apprehensions 2012-2018 | The same for families | [Dataverse](https://dataverse.harvard.edu/file.xhtml?fileId=6414736&version=DRAFT) | not shown |
| ACS microdata, IPUMS USA | Exact margins, age at entry, who arrived with family | [IPUMS](https://usa.ipums.org/usa/) (account and terms) | depends on the extract |
| Census Bureau API | The same tables with replicate weights | [key request](https://api.census.gov/data/key_signup.html) (form) | small |
| Migration institute, returns of 2024 | Replaces the second-hand copy | [xlsx](https://igm.gob.gt/images/attachtments/estadistica/base-de-datos/GUATEMALTECOS-RETORNADOS-DEL-01-ENERO-AL-31-DICIEMBRE-2024.xlsx) | 4.2 MB |
| IDB on ENCOVI 2014, remittances by department | A second household survey | [pdf](https://publications.iadb.org/publications/spanish/document/La-poblaci%C3%B3n-receptora-de-remesas-en-Guatemala-Un-an%C3%A1lisis-de-sus-caracter%C3%ADsticas-socioecon%C3%B3micas.pdf) (blocks automated reading) | not shown |

**Not found or not readable:** remittances by department from Banguat; the Mexican border survey (EMIF) by sex and nationality for 2008-2018 (its report links gave errors), so that comparison was not made; Migration Policy Institute pages (blocked).

## How it was done, and its limits

- **Methods:** ratio of odds; error propagation on the log scale; Spearman's rank correlation; percentile bootstrap (10,000 resamples, seed 20261226); Bonett-Wright interval.
- **Copying:** every figure is in `sources.csv` with its link. The US survey figures are tables that the bureau's public page draws from a link; each was drawn a second time as a total and matched. The tables for the four survey years were read once, and their rows add up to their totals. Arrests by year and by group give the same totals. The other tables add up to their
  printed totals, except returns of 2018: 89,822 by department against 94,306 printed, so 4,484 have no department there.
- **The survey's margins are approximate:** scaled from table B05008. 2,168 people were interviewed.
- **Files:** no data file was saved. The reading tool keeps copies of the PDF reports it opens in its own folder; one census table and one article were read in memory. On the arrests page, columns were chosen from its menus.
- One direct request to the census site's data service was refused (403) and not repeated; only its public page was used after that.
- The rule's words for R were written for the US survey. For arrests, returns and the IOM survey no reading is given, because they count other people or events.
- With 18 departments, "no agreement shown" is not proof of disagreement.

Run: `.venv/bin/python docs/checks/external-validation/validate.py`. Tests: `tests/test_external_validation.py`.
