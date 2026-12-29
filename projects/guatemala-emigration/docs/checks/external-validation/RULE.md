# Rule: do outside sources agree with the study's gap between men and women, and with its order of departments?

Written and committed on 2026-12-26, before any new outside figure was looked up. The commit is local, so its date rests on this
repository's history. **Descriptive, computed after:** every result of the study was already known. Association, never cause.

## Already known when this was written

- Census, 18 development departments, dated departures of 2008-2018: 117,934 men and 32,344 women, so women are 21.5% (3.6 men per woman).
  Adjusted odds ratio of women against men 0.23 (0.17 to 0.31).
- Bias analysis: women would have to be 53% of all who left for the gap to vanish and 46% for its interval to reach 1. The assumed recording
  ratio (women recorded per man recorded, of equal true numbers) is 0.70; the most uneven one documented (Mexico 2000) is 0.49, which gives 0.47.
- US survey tables already used: 352,101 people born in Guatemala and in the US in 2019 had entered since 2010. Their sex was not read.
- Blanton (2026), as cited in the paper: census emigrants and US apprehensions by department rank alike by number (0.78 over 2002-2017,
  0.96 in 2017). The ranking was not repeated with rates.
- The share of households with an emigrant of each development department, from 0.65% to 11.28%.
- General knowledge, no figure checked: many Guatemalan families were apprehended in 2014-2019, and returned migrants are mostly men.
  I expect the outside sources to show more women than the census does.

## Question 1, men and women

**Sources to try, best match first.** (a) American Community Survey (ACS): people born in Guatemala by sex and period of entry, tables or published
tabulations of its microdata. (b) ACS: all people born in Guatemala by sex. (c) US Border Patrol apprehensions of Guatemalans by sex, and by family
unit, child alone and single adult. (d) Returned migrants by sex: Guatemalan migration institute (IGM), IOM. (e) Mexican northern and southern border surveys (EMIF).
(f) IOM remittance surveys. (g) Others found on the way, listed as such.

**Measure.** For each source, w = women's share, and the implied recording ratio R = (census odds of a woman) / (source odds of a woman), with odds = w/(1-w).
R = 1: both see the same mix. The corrected odds ratio is 0.23 / R, and 0.17 / R to 0.31 / R. Same period and ages as the source where the census table allows it.

**Reading, fixed now, for the best-matched source found:**

| Result | Words |
|---|---|
| R of 0.70 or more | agrees; no more uneven than the bias analysis assumed |
| R from 0.49 to 0.70 | same direction; our gap is too wide, by no more than the Mexican loss |
| R under 0.49, corrected odds ratio under 1 | same direction; our gap is too wide, by more than any loss we had documented |
| Corrected odds ratio's upper end 1 or more | the outside source does not support the size, and the direction is not safe |

- Only (a) sets the verdict: the same people (left or entered recently, still there). (b) mixes decades. (c) counts events, includes people sent back and
  repeats, and changed after 2014. (d) and (e) count people who came back or were in transit, not those who stayed. They are shown beside it with the expected direction of their mismatch.
- If (a) can't be found, there is no verdict, only a range.
- A source that disagrees is reported as strongly as one that agrees. The largest R and the smallest R go in the answer.

## Question 2, departments

**Outcome.** Share of households with someone who left in 2008-2018, for the 18 development departments, from `data/derived/dataset_dev.csv`.
Second: emigrants of 2008-2018, as a number and per 1,000 people. The four departments set aside (San Marcos, El Progreso, Suchitepéquez, Baja Verapaz)
are never computed on here. They appear only inside figures that others published for all 22, and it is said each time.

**Sources to try.** (a) Border Patrol apprehensions by department of origin. (b) Returned migrants by department (IGM, IOM). (c) Remittances by department
(Banguat, IOM survey). (d) Other surveys that count households with a migrant by department (ENCOVI, ENEI, ENSMI, IOM).

**Measure.** Spearman's rank correlation across the departments a source gives, never fewer than 10. Two intervals: percentile bootstrap over departments (10,000
resamples, seed 20261226), and the Bonett-Wright interval on the Fisher z scale. Two versions: number against number, and rate against rate with the same people as base.
**The rate version decides,** because big departments have more of everything. The number version is shown to say how much of the agreement is size.
Without the department of Guatemala (the capital) as a check.

**Reading, fixed now, for the rate version:** rho of 0.6 or more and both intervals above 0: "ranks alike". Both intervals above 0 but rho under 0.6: "ranks loosely alike".
Any interval that includes 0: "no agreement shown", which with 18 departments is not the same as disagreement. Rho under 0: "disagrees".
Every source gets its reading; none is dropped after its result is seen. No p-value picks a source. If a source gives only the top few departments, no correlation is computed: the overlap is
listed and called weaker.

## Handling of sources

- Read on the page, no file downloaded, no form, no login, no terms accepted. A source that needs that is listed for the owner.
- Each figure goes by hand into `sources.csv` with source, page or table, and date, and is read a second time against the page. Figures that differ on the second reading are resolved on
  the page or dropped, and it is said.
- A figure reported only by a search summary, not seen on the page, is not used.
- Changes to this rule are added below as dated amendments, never edited above.

## Amendment 1 (2026-12-26, before any rank correlation was computed; the figures by sex had been read)

- **Base of the department rates.** The rule asked for one base without naming it. Main pair: the study's share of households with an emigrant, against the
  source's count per household of 2018. Second pair: emigrants per 1,000 people of 2002, against the source's count per 1,000 people of 2002. The main pair gives the reading;
  if the second would give another, that is said.
- **Best-matched US figure by sex.** Written after seeing the figures: ACS 2018, people born in Guatemala who entered in 2008-2018, aged 10 to 59 (Part 4's ages).
  All ages, people aged 26 to 59 (at least 15 on arrival), and the 2017 and 2019 surveys are shown beside it.
- **Interval for the ACS share.** The census site gives no margin for a custom table. The margins it publishes for the same table of all Central America without Mexico (B05008, 2018)
  are scaled by the square root of the ratio of the populations. That is an approximation.
- **Remittances** are dollars, so their rate is dollars per household or per person.
