# Sources for the behavior generator

Every rule in the synthetic behavior layer cites a row of this file, or is labeled **Assumption**.
Numbers below were read on 2026-11-29. Eurostat values were fetched from the Eurostat API
(`ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/<dataset>?geo=PT`).

## License check

| # | Source | License / reuse terms | Use here | Status |
|---|---|---|---|---|
| S1 | UCI Bank Marketing (Moro, Cortez & Rita, 2014) | CC BY 4.0 | Real customers (hard data) | **OK**, credited in LICENSE |
| S2 | Eurostat, Household Budget Survey, `hbs_str_t211` and `hbs_str_t223` | Reuse allowed, commercial or not, if the source is acknowledged and changes are stated | Spending mix, overall and by income group | **OK**, cite "Source: Eurostat", say figures were transformed |
| S3 | Eurostat, ICT usage by individuals, `isoc_ci_ac_i` (indicator `I_IUBK`) | Same as S2 | App / online-banking use by age | **OK** |
| S4 | ECB, *Study on the payment attitudes of consumers in the euro area (SPACE)*, 2024 | "Reproduction for educational and non-commercial purposes is permitted provided that the source is acknowledged" | Cash vs. card vs. mobile by age | **OK** for a non-commercial portfolio; we cite figures, we copy no charts |
| S5 | Portuguese Labour Code (Código do Trabalho), art. 263 (Christmas allowance) and art. 264 (holiday allowance) | Law, public | Pay calendar: 14 salaries | **OK**. Read through secondary guides (CGD Saldo Positivo); check the consolidated text on diariodarepublica.pt before v1.0 |
| S6 | Segurança Social pension calendar (press reports of the official calendar, 2025–2026) | Public facts | Pension calendar | **OK** as an approximate rule |
| S7 | UCI Online Retail II (Chen, 2012, DOI 10.24432/C5CG6D) | CC BY 4.0 | Optional: shape of purchase timing over the week and day | **OK**, only if the generator spec needs it |
| S8 | Eurostat, Structure of Earnings Survey 2022, `earn_ses22_48` | Same as S2 | Monthly pay by occupation | **OK** |
| S9 | Banco de Portugal, *Um retrato da literacia financeira em Portugal* (2026), from the 2023 survey; and old-age pension figures reported by Banco de Portugal economists (2024) | Public findings, cited | Financial literacy by education and age; pension amounts | **OK** as a directional source; exact tables still to read |
| — | Berka / PKDD'99 Czech bank dataset | No clear license found | — | **Not used** |

## Figures the generator uses

**S2. Spending mix in Portugal, 2020, per mille of household spending (Eurostat `hbs_str_t223`).**

| Category (COICOP) | Lowest income fifth | 2nd | 3rd | 4th | Highest fifth |
|---|---|---|---|---|---|
| Food (CP01) | 171 | 146 | 145 | 131 | 100 |
| Housing and utilities (CP04) | 414 | 424 | 390 | 379 | 382 |
| Transport (CP07) | 97 | 109 | 132 | 127 | 123 |
| Recreation (CP09) | 22 | 26 | 31 | 39 | 50 |
| Restaurants and hotels (CP11) | 75 | 74 | 71 | 90 | 99 |

Shape used: lower income spends a larger share on food and housing, and higher income spends more on
recreation, eating out and transport. The rule is directional. Exact shares are drawn around these values.

**S3. Internet banking in Portugal, % of individuals (Eurostat `isoc_ci_ac_i`, `I_IUBK`).**

| Age | 2010 | 2025 |
|---|---|---|
| 16–24 | 21 | 62 |
| 25–34 | 35 | 87 |
| 35–44 | 28 | 85 |
| 45–54 | 16 | 76 |
| 55–64 | 12 | 56 |
| 65–74 | 4 | 29 |
| All | 19 | 65 |

"Modern interpretation" uses the 2025 column. This is the real basis for "older customers prefer
calls and the branch". It is a **gradient, not a rule**: 29% of 65–74s do use online banking.

**S4. Payment behavior, euro area, 2024 (ECB SPACE). Portugal's own values are only in chart images.**
- Cash share of point-of-sale payments by number: 52% overall. Under-40s use cash for less than half
  of their payments, and 65+ use it for 57%.
- Mobile payments: 10% of payments in the youngest group, 3% in the oldest.
- Prefer cash when paying in a shop: 20% (18–39), 21% (40–54), 24% (55+).
- Portugal: the cash share fell 10 percentage points between 2022 and 2024, one of the largest falls.

**S5 and S6. Pay calendar in Portugal.**
- Employees receive **14 payments a year**: 12 monthly salaries, a holiday allowance (paid before the
  holidays, usually June or July) and a Christmas allowance (by 15 December). The two allowances can be
  spread over the year in twelfths if agreed in writing.
- Pensioners (Segurança Social) are paid monthly, around the **8th**, with an extra payment in July and
  in December.
- **Assumption:** private employees are paid at the end of the month (days 25 to the last day). This is
  common practice, not law.
- **Your idea that higher incomes are paid twice a month does not fit Portugal.** Monthly pay is the
  norm at every income level. The generator does this instead:
  - Employees: monthly pay plus the 14-payment calendar.
  - Self-employed workers and some `services` / `housemaid` customers: irregular income (several smaller
    payments with gaps), labeled **Assumption**.
  - Students: small, irregular transfers.

**S8. Gross monthly earnings in Portugal, 2022 (Eurostat `earn_ses22_48`, firms with 10+ employees).**

| Occupation (ISCO-08) | € / month | Bank Marketing jobs mapped to it |
|---|---|---|
| Managers | 3,543 | `management`, `entrepreneur` (assumption for entrepreneurs) |
| Professionals | 2,323 | none directly; university-educated `admin.` and `technician` lean here |
| Technicians and associate professionals | 1,723 | `technician` |
| Clerical support workers | 1,198 | `admin.` |
| Craft trades / machine operators | 1,083 / 1,087 | `blue-collar` |
| Service and sales workers | 1,014 | `services` |
| Elementary occupations | 929 | `housemaid` |
| All employees | 1,479 | `unknown`; `self-employed` (assumption, irregular) |

**S9.** Old-age pensions in 2024: average about €645 a month, median about €462 (Banco de Portugal
economists, general regime). Financial literacy is lower with less schooling and lower income, and
lower for the youngest and oldest adults than for ages 30–59; the national score is 63.4%.

## Still to source in the generator spec

Loan repayment day (assumption: the start of the month), branch visits by age, and when messages are
opened by time of day. Each one gets a source or an **Assumption** label in the spec.
