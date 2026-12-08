# Step 1: municipality crosswalk, 2018 → 2002 (go/no-go gate)

**Result: go, with one limit stated.** Run 2026-12-08.

## What was checked

The 2018 census catalogue has 340 municipalities; the 2002 tables have 331. Matching names within each department
left 42 unmatched 2018 names: 33 are spelling variants of a 2002 name (e.g. "Petapa" / "San Miguel Petapa"), and
9 are new municipalities. The plan requires each new one to come from a single 2002 parent.

| 2018 code | New municipality | Department | 2002 parent | Created by |
|---|---|---|---|---|
| 514 | Sipacate | Escuintla | La Gomera | Decreto 4-2015 |
| 1021 | San José La Máquina | Suchitepéquez | Cuyotenango | Decreto 7-2014 |
| 1230 | La Blanca | San Marcos | Ocós | Decreto 1-2014 |
| 1332 | Unión Cantinil | Huehuetenango | Chiantla | 2005 (decree number not found) |
| 1333 | Petatán | Huehuetenango | Concepción Huista | 2015 (decree number not found) |
| 1617 | Raxruhá | Alta Verapaz | Chisec | Decreto 10-2008 (cited by one source only) |
| 1713 | Las Cruces | Petén | La Libertad | Decreto 32-2011 |
| 1714 | El Chal | Petén | Dolores | Decreto 5-2014 |
| 1911 | San Jorge | Zacapa | Zacapa | Decreto 2-2014 |

## Two independent checks

1. **Written sources.** Press reports (Prensa Libre, AGN), encyclopedias and citypopulation.de each name one
   parent for each new municipality. **Limit:** the decree texts themselves (Diario de Centro América) were not
   read.
2. **Population.** 2018 population per municipality was counted from the census microdata (total 14,901,286,
   the official figure) and compared with 2002 (11,237,196). For each parent, 2018 population **including its new
   municipality** grew in line with its department: every parent lies within 1.7 robust standard deviations of its
   department's growth. Without the new municipality the parents fell back (Ocós kept 37% of its 2002 population),
   as a split should look. No neighbouring municipality in those 9 departments shows the low growth that losing
   territory to a new municipality would cause. **Limit:** this check cannot see a transfer smaller than about 10%
   of a neighbour's population.

The per-municipality figures are in [`../data/crosswalk/growth_check.csv`](../data/crosswalk/growth_check.csv)
(`g` = 2018 ÷ 2002 population with any new municipality added back; `gdep` = the same for the department; `z` =
robust z-score of their log ratio across all 331 municipalities).

## Decision

Single-parent mapping holds for all 9. The analysis uses 2002 boundaries: each new municipality's 2018 counts are
added to its parent. The plan's sensitivity run (results without the 9 affected parents) still applies.
