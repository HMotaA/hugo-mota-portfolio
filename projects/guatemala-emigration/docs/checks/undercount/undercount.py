"""Arithmetic behind README.md. READ = from a source, ASSUMED = my choice; everything printed is COMPUTED.

Run from the project root: .venv/bin/python docs/checks/undercount/undercount.py <project folder>
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import csv
from collections import Counter
from math import exp, log, sqrt

STUDY = sys.argv[1]  # study folder, read only
by_year = Counter()
with open(f"{STUDY}/reports/emigrantes/emigrantes_departamento_anio.csv") as f:
    for r in csv.DictReader(f):
        by_year[r["anio"]] += int(r["emigrantes"])
area = Counter()
with open(f"{STUDY}/reports/emigrantes/emigrantes_area.csv") as f:
    for r in csv.DictReader(f):
        area[r["area"]] += int(r["2008-2012"]) + int(r["2013-2018"])

print("== 1. Census side, people who left 2010 to mid-2018")
dated = sum(by_year[str(y)] for y in range(2010, 2019))
dated08 = dated + by_year["2008"] + by_year["2009"]
LISTED, UNDATED, UNLISTED = 242_203, 12_368, 58_866  # READ, design-part4.md and D-09
wide = dated * (LISTED + UNLISTED) / (LISTED - UNDATED)  # ASSUMED: undated/unlisted follow the dated years
US_LO, US_HI = 991_516 / 1_118_115, 0.971  # READ, UN DESA 2015 stock; IOM 2016
print(f"dated 2008-18 {dated08:,}; dated 2010-18 {dated:,}; with undated and unlisted {wide:,.0f}")
print(f"US share {US_LO:.3f} to {US_HI:.3f}")

print("== 2. US side, born in Guatemala, entered 2010 or later, in the US in 2018 (90% MOE)")
G19, G19m, G19pre, G19prem = 352_101, 19_974, 759_394, 23_572  # READ, B05015 2019 1-year
O19, O19m, O18, O18m = 1_073_603, 32_992, 883_535, 29_459  # READ, B05007 other Central America, 2010+
S18, S18m, S19 = 1_006_987, 28_488, 1_111_495  # READ, B05006 Guatemala stock
C18, C19 = 3_581_747, 3_782_310  # READ, B05007 other Central America stock
a = O18 * G19 / O19
am = a * sqrt((G19m / G19) ** 2 + (O19m / O19) ** 2 + (O18m / O18) ** 2)
b = a * (S18 / C18) / (S19 / C19)
c = S18 - G19pre
cm = sqrt(S18m**2 + G19prem**2)
print(f"A constant 2019 share: {a:,.0f} +/- {am:,.0f} (MOE ignores covariance)")
print(f"B share scaled by stock: {b:,.0f}")
print(f"C 2018 stock minus 2019's pre-2010 entrants: {c:,.0f} +/- {cm:,.0f}")

print("== 3. Share missing = 1 - census(US part) / US")


def miss(cen, us, us_share, under):
    return 1 - cen * us_share / (us * under)


for name, cen in (("used by the study (dated)", dated), ("everyone declared", wide)):
    lo = miss(cen, c, US_HI, 1.00)
    mid = miss(cen, b, (US_LO + US_HI) / 2, 1.06)
    hi = miss(cen, a, US_LO, 1.15)
    print(f"{name}: low {lo:.0%}, middle {mid:.0%}, high {hi:.0%}")
print(f"extremes with sampling error: {miss(wide, c - cm, US_HI, 1):.0%} to {miss(dated, a + am, US_LO, 1.15):.0%}")

print("== 4. Tipping point, per 20 points of urban share")
B, LO, HI, SD = -0.29, -0.43, -0.15, 26.7  # READ, results-part2.md
or20 = {k: exp(v * 20 / SD) for k, v in dict(point=B, lo=LO, hi=HI, jack_lo=-0.54, jack_hi=-0.04).items()}
print({k: round(v, 3) for k, v in or20.items()})
# observed odds = true odds * (1 - m), where m = share of emigrant households that left whole
for avg in (0, 0.15, 0.20, 0.30, 0.50):
    mr = 1 - 2 * (1 - avg) / 1.8
    if avg == 0:
        print("rural-side missing 0% -> urban-side 20%")
    else:
        print(
            f"average missing {avg:.0%}: less urban {mr:.0%}, more urban {1 - 0.8 * (1 - mr):.0%}, gap {0.2 * (1 - mr) * 100:.0f} points"
        )
# numerical check of the identity, 100,000 other households, true odds equal
N, true_e = 100_000, 5_000
obs = [(true_e * (1 - m)) / N for m in (1 / 9, 1 - 0.8 * 8 / 9)]
assert abs(obs[1] / obs[0] - 0.8) < 1e-9
print(f"same relationship carried to 0% v 100% urban: capture ratio {0.8**5:.2f}")
print(
    f"relative capture gap that pulls the interval to 1: published {1 - or20['hi']:.0%}, leave-one-department-out {1 - or20['jack_hi']:.0%}"
)

print("== 5. What evidence suggests")
rep, mis, who = 0.510, 0.421, 0.069  # READ, Hamilton & Savinar table 1, households, weighted
small, big = (0.437, 0.396, 0.454), (0.214, 0.285, 0.243)  # READ, table 2: under 2,500 people; 100,000 or more
res = {}
for n, (x, y, z) in (("small", small), ("big", big)):
    tot = rep * x + mis * y + who * z
    res[n] = (rep * x / tot, who * z / tot)
    print(f"Mexico {n}: reported {res[n][0]:.1%}, left whole {res[n][1]:.1%}")
mex = res["big"][0] / res["small"][0]
print(
    f"Mexico capture ratio, city v village {mex:.3f}; per 20 points {mex**0.2:.3f}; whole-household only {(1 - res['big'][1]) / (1 - res['small'][1]):.3f}"
)
cu = area["urbana"] / sum(area.values())
iu = 922_502 / 1_860_287  # READ, IOM 2016 cuadro 13
crude = (cu / (1 - cu)) / (iu / (1 - iu))
print(
    f"Guatemala: census urban share {cu:.1%}, IOM survey {iu:.1%}; crude capture ratio {crude:.3f}; per 20 points {crude**0.2:.3f}"
)
for n, r in (("Mexico", mex), ("IOM", crude)):
    k = r**0.2
    print(
        f"{n}: explains {log(k) / log(or20['point']):.0%} of the log odds ratio; corrected {or20['point'] / k:.2f} "
        f"(published {or20['lo'] / k:.2f}-{or20['hi'] / k:.2f}; leave-one-out {or20['jack_lo'] / k:.2f}-{or20['jack_hi'] / k:.2f})"
    )
