# Do sources outside the census agree with the two main findings?

Rule: `RULE.md`, committed at 1de9455 before any outside figure was read; amendment 1 at 768b6c1, after the figures by sex and before any rank
correlation. Descriptive, computed after the study's results. Associations, never causes. All sources read 2026-12-26.

## Answer

1. **Men and women: the direction holds, the size does not.** Among people whom households in Guatemala listed as having left in 2008-2017 and still being abroad, women's odds were 0.23 times men's (0.17 to 0.31), but this gap is probably too wide. Households that left whole, which the census cannot list, may explain part of this, but probably not all: they would have to be roughly a third to three fifths of emigrants, against 10% to 15% (depending on the ages counted) in a three-year Mexican survey. Unlisted women and men missed by the US survey may also count; their weights are unknown. Outside sources suggest roughly 0.3 to 0.7, a sensitivity range, not a confidence interval: fewer women than men left, by an uncertain margin.
   - **Households that left whole:** tested in [a later check](../whole-households/README.md), which changed the sentence above on 2026-12-26.
   - **US survey:** 41.5% (38.5% to 44.4%) women among Guatemalans aged 10-59 who entered in 2008-2018 and lived there in 2018, or 1.4 men per woman. That is the highest of four survey years: 37.9%, 40.7%, 41.5% and 39.9% in 2016 to 2019, 40.1% pooled.
   - **Census:** 20.7% at ages 10-59, for departures of 2008-2017 (18 departments), or 3.8 men per woman.
   - For both to be right, the census would have to record 37 women for every 100 men, of equal true numbers. That is more uneven than our bias analysis assumed (70) and than the worst loss we had documented (Mexico, 49).
2. **Departments: the order holds against one kind of source and not against the other.** Departments where more households list an emigrant also had more people returned from the
   United States per household: rank correlation 0.95 in 2017. The IOM remittance survey of 2016 shows no such agreement (0.11 for senders, 0.22 for dollars). Border Patrol arrests by department could not
   be tested as rates: the file needs a download.

## 1. Men and women

R is the recording ratio: the census odds of a woman divided by the source's. The last column is 0.23 / R, the odds ratio if the source's mix were the true one, with 0.17 / R to 0.31 / R.

**It is not a correction of 0.23.** The census share is in both 0.23 and R and almost cancels: the 0.62 of the first row is the US survey's odds of a woman (0.71) times 0.88. So it is one end of a range, and it is only as good as the
survey. Its interval, 0.45 to 0.86 with sampling error added, leaves out whom the survey misses.

| Source | Women | R | Odds ratio if this mix were true |
|---|---|---|---|
| ACS 2018, entered 2008-2018, aged 10-59 (sets the verdict) | 41.5% | 0.37 | 0.62 (0.46 to 0.84) |
| ACS 2018, the same, all ages | 43.1% | 0.36 | 0.63 (0.47 to 0.86) |
| ACS 2018, the same, aged 26-59 | 44.6% | 0.34 | 0.68 (0.50 to 0.91) |
| ACS 2018, aged 10-59, without those living with a spouse | 36.7% | 0.45 | 0.51 (0.38 to 0.69) |
| ACS 2018, entered 2008-2012, all ages | 43.2% | 0.34 | 0.68 (0.50 to 0.92) |
| ACS 2018, entered 2013-2018, all ages | 43.0% | 0.37 | 0.62 (0.46 to 0.83) |
| ACS 2019, entered 2008-2018, all ages | 40.9% | 0.40 | 0.58 (0.43 to 0.78) |
| ACS 2017, entered 2008-2017, all ages | 41.7% | 0.38 | 0.60 (0.44 to 0.81) |
| ACS 2018, entered any year | 43.2% | 0.36 | 0.64 (0.47 to 0.86) |
| Border Patrol arrests, fiscal years 2008-2018 | 25.9% | 0.78 | 0.29 |
| Border Patrol arrests, adults in families, 2008-2022 | 57.9% | 0.20 | 1.16 |
| Border Patrol arrests, children alone, 2008-2022 | 27.4% | 0.73 | 0.32 |
| Border Patrol arrests, neither family nor child alone, 2008-2022 | 19.3% | 1.14 | 0.20 |
| Returned from the United States, 2017-2018 | 10.2% | 2.41 | 0.10 |
| Returned from Mexico, 2017-2018 | 25.3% | 0.81 | 0.28 |
| IOM survey 2016, people who send remittances | 27.2% | 0.73 | 0.31 |

**Reading, by the rule:** the first row sets it. Same direction; our gap is too wide, by more than any loss we had documented. All nine US survey rows give the same reading.
The rule judged the first row alone; the range below was added after a review (2026-12-26) and is what we state.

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
- **0.3, the bottom:** non-citizens with no spouse at home, with newcomers missed three times as often: 0.34 pooled, 0.31 to 0.36 by year. The IOM survey (0.31) and Border Patrol arrests (0.29) sit there too.
- The ends are choices of groups and assumptions, not limits with a probability.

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
UNDP gives 22.5% women for all 22 over 2002-2018. Counting undated departures too, R is 0.37 at all ages. Households that left whole are in the US survey and not in the census; [a later check](../whole-households/README.md) finds that they are probably not the only reason for the difference.

**One national figure.** Within departments the crude odds ratio runs from 0.06 to 0.50. Nothing here says how the loss differs by age or place.

## 2. Departments

18 development departments. The four set aside (San Marcos, El Progreso, Suchitepéquez, Baja Verapaz) enter no computation here. Spearman's rank correlation; in brackets the percentile bootstrap over departments, then the Bonett-Wright interval.

| Source, per household | Rank correlation | Per person of 2002 | As a number | Reading |
|---|---|---|---|---|
| Returned from the United States, 2017 | 0.95 (0.82 to 0.99; 0.85 to 0.99) | 0.92 | 0.94 | ranks alike |
| Returned from the United States and Mexico, 2018 | 0.90 (0.66 to 0.98; 0.71 to 0.97) | 0.90 | 0.93 | ranks alike |
| Returned from the United States and Mexico, 2024 (second-hand copy) | 0.62 (0.16 to 0.90; 0.17 to 0.85) | 0.42 | 0.57 | ranks alike |
| IOM survey 2016, people abroad who send remittances | 0.11 (-0.43 to 0.62; -0.38 to 0.55) | -0.04 | 0.40 | no agreement shown |
| IOM survey 2016, dollars received | 0.22 (-0.30 to 0.61; -0.28 to 0.63) | 0.18 | 0.50 | no agreement shown |

- **Size does not make the agreement with returns.** As rates it is as strong as by number, and without the capital's department it stays at 0.95 and 0.89.
- **The 2024 copy depends on the base:** per person of 2002 its intervals include 0. It is second-hand and six years later.
- **Why the IOM survey may differ** (computed after, not in the rule): it counts people who left in any year, and it ranks with emigration of 1992-2002 (0.75) and not with returns of 2017 (0.16). Its 3,224 households are about 147 per department.
  This is a guess about a contrary result, not a reason to drop it.
- **Published for all 22 departments, the four set aside included:** Blanton (2026) finds 0.78 between numbers of apprehensions and of census emigrants in 2002-2017, and 0.96 in 2017. The rates are drawn there but not ranked. UNDP (2024) finds
  a Pearson correlation of only 0.36 between 340 municipalities' shares of households with an emigrant and of people returned in 2023.
- **What it does not show.** An agreement in rank says nothing about levels, nor about the associations with 2002 conditions inside departments. Returned people are not those the census counts: they are a sign of the same flow.

## Sentences to use

**The verdict, wherever the gap is stated:** "Among people whom households in Guatemala listed as having left in 2008-2017 and still being abroad, women's odds were 0.23 times men's (0.17 to 0.31), but this gap is probably too wide. Households that left whole, which the census cannot list, may explain part of this, but probably not all: they would have to be roughly a third to three fifths of emigrants, against 10% to 15% (depending on the ages counted) in a three-year Mexican survey. Unlisted women and men missed by the US survey may also count; their weights are unknown. Outside sources suggest roughly 0.3 to 0.7, a sensitivity range, not a confidence interval: fewer women than men left, by an uncertain margin."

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
