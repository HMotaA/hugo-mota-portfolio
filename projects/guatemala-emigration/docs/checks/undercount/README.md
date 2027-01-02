# How much emigration does the 2018 census miss?

Marks: **[R]** read from a source, **[C]** computed in `undercount.py`, **[A]** assumed. All sources read 2026-12-26.

## Answer

**The dated census records used by the study miss about half of matching arrivals: 37% to 57%, middle 49% [C].** Counting everyone households declared, dated or not: 17% to 44%, middle 33% [C]. These are scenario ranges, not confidence intervals; sampling error stretches the extremes to 3% and 60% [C].

- **Census:** households listed 160,790 people, still abroad, who left in 2010–2018 [C]; 210,625 with undated and unlisted people spread like dated ones [A, C]. The census did not ask where they went; we assume 89% to 97% went to the US, from two outside sources [A, R].
- **US:** 248,000 to 290,000 Guatemalan-born residents in 2018 had entered since 2010 [C], raised 0% to 15% for undercount [A, from Pew]. No 2018 table gives this directly; three routes from neighbouring tables do. They share the 2019 table, so they are not independent.

**Mismatches:** the window is 2010–2018, because the table's break is 2010. Entry year is not departure year. US figures cover all of 2018, the census only to July–August. Both sides omit people who returned. The survey also omits those who died; a household may still list them. "Missing" mixes whole households, non-reporting and lost dates.

**Dated note, 2026-12-26, reworded 2026-12-28 and 2027-01-01: if one US survey is right, the loss is uneven by sex; if not, it may not be.** The shares above are for men and women together. Set against the US survey of 2018, the census lists, with a year and wherever they went, about 74 men and 27 women for every 100 who had entered in 2008–2018 (73 and 28 with the share of women that UNDP gives for all 22 departments), more uneven than the Mexican census of 2000,
the most uneven loss documented here before. Among people whom households listed as having left and still being abroad, women's odds were 0.23 times men's (0.17 to 0.31) in the model (2008–2018), 0.29 in the published rates (2008–2017). One US survey points to a narrower gap over 2016–2019: 0.59 for everyone, even families with nobody left to list them, and 0.45 for non-citizens with no spouse there (groups chosen after the figures were read). But in 2018 people living there without a spouse, partner, parent or child give about 0.25, close to the census (exploratory, one survey year; living so may itself select men). Border arrests, returns from Mexico and a remittance survey, each taken whole, do not clearly: 0.28 to 0.31. Returns from the United States point the other way, to a wider gap: 0.10. If the US survey is right, the gap is narrower than ours; if not, it may be near ours, or wider. Which source is right, we cannot tell: the survey counts people living there, arrests and returns count other people or events, and the remittance survey asks households too. We cannot tell whether households that left whole explain the difference. ([Outside sources](../external-validation/README.md), [households that left whole](../whole-households/README.md).)

## Could it explain the urban finding?

An even loss changes nothing; only a loss that differs by place does. For equal true odds, the more urban municipality must record 20% fewer of its emigrant households, relative to the other [C]:

| Average missing | Less urban | More urban | Gap |
|---|---|---|---|
| 20% | 11% | 29% | 18 points |
| 30% | 22% | 38% | 16 points |
| 50% | 44% | 56% | 11 points (before rounding) |

Carried from fully rural to fully urban, cities would record one third of the rural rate [C].

- **Mexico, tracked migrants:** 53% of migrant households were reported in villages, 44% in cities [C]. Whole-household leaving was similar (7.4% and 6.8% [C], only 42 households [R]). If the same gap held in Guatemala, it would explain about 16% of the association: 0.80 would become 0.83 [C].
- **Guatemala, IOM 2016 survey:** 49.6% of remittance senders abroad come from urban homes, against 38.9% of the study's emigrants [C]. Read entirely as census loss, a harsh reading, it explains about 40%: 0.80 becomes 0.88 [C].

**Verdict:** explaining the whole estimate looks unlikely. **Removing its statistical support does not:** a 3% relative gap brings the leave-one-department-out interval to 1, and 11% the published one [C]. Both corrections above pass 3%; neither passes 11%.

## Sources

| Figure [R] | Base | Margin (90%) | Source |
|---|---|---|---|
| 352,101 entered 2010+; 759,394 before | Born in Guatemala, 2019 | 19,974; 23,572 | [ACS B05015](https://www2.census.gov/programs-surveys/acs/summary_file/2019/prototype/1YRData/acsdt1y2019-b05015.dat) |
| 1,006,987 | Same, 2018 | 28,488 | [ACS B05006](https://www2.census.gov/programs-surveys/acs/summary_file/2018/prototype/1YRData/acsdt1y2018-b05006.dat) |
| 883,535 entered 2010+ | Central America without Mexico, 2018 | 29,459 | [ACS B05007](https://www2.census.gov/programs-surveys/acs/summary_file/2018/prototype/1YRData/acsdt1y2018-b05007.dat) |
| 1,073,603 entered 2010+ | Same, 2019 | 32,992 | [ACS B05007](https://www2.census.gov/programs-surveys/acs/summary_file/2019/prototype/1YRData/acsdt1y2019-b05007.dat) |
| 5–7% added, 2010–16 | Unauthorised immigrants | none given | [Pew 2018](https://www.pewresearch.org/race-and-ethnicity/2018/11/27/unauthorized-immigration-estimate-methodology.md) |
| 5–15%, more for recent arrivals | Same | none given | [Pew 2019](https://www.pewresearch.org/short-reads/2019/07/12/how-pew-research-center-counts-unauthorized-immigrants-in-us/) |
| 991,516 of 1,118,115 in the US | Guatemalans abroad, 2015 | none given | [UN DESA 2020](https://www.un.org/development/desa/pd/sites/www.un.org.development.desa.pd/files/undesa_pd_2020_ims_stock_by_sex_destination_and_origin.xlsx) |
| 97.1% in US; 922,502 of 1,860,287 urban | Remittance senders | not found | [IOM 2016](https://infounitnca.iom.int/wp-content/uploads/2022/04/EncuestaRemesasGT.pdf) |
| 301,069 declared emigrants | 2018 census | count | [IOM/UNFPA 2021](https://guatemala.un.org/es/download/75491/140092) |
| 14.5% left whole, 36.2% misreported | Mexican migrants, 2002–05 | none given | [Hamilton & Savinar 2015](https://escholarship.org/content/qt0vz5n924/qt0vz5n924.pdf) |
| 12,185 (6,789 in 2017) | Guatemalan family members at ports, FY2018 | count | [CBP](https://www.cbp.gov/newsroom/stats/ofo-sw-border-inadmissibles) |

INE's own [slides](https://unstats.un.org/unsd/demographic-social/migrationstat-forum-2023/presentations/E.3/2.Mario-Anzueto%20.pdf) say households may not share complete information.

## What this cannot settle

- How many Guatemalan households left whole, or from where. I found no source.
- Whether Mexico's 2002–05 pattern holds for Guatemala, where family migration grew later.
- Whether the IOM gap is census loss: it covers all departure years, remittance senders and 22 departments; the study's urban figure covers 18.
- The direction of bias. If rural families left whole more often, the true association is stronger.
- Not opened: Census API (needs a key), CRS R46012, a Senate table of family apprehensions by country. INE's census coverage rate was not found.
