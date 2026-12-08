# Acceptance rule: Cuadros 16 and 17 (2002 report, page 29)

Written and committed 2026-12-08, before the second reader's answers were opened.

**Readers.** (1) macOS Vision OCR of the whole page (already run during the 2002 extraction); (2) a fresh model
context that sees only crops of the two tables, not the OCR or these checks (blind).

**A cell is accepted** only if both readers give the same value **and** every check below that involves it passes.
A disagreement is settled only by a value that passes every check; otherwise the cell stays empty and is reported.

**Checks.**
1. **Cuadro 17:** urban + rural = total (exactly); each percentage = count ÷ total, rounded to 0.1.
2. **Cuadro 16, columns:** the 22 departments of each column sum to 100.0 ± 0.5 (rounding to 0.1 in 22 cells); the
   actual sums are reported.
3. **Cuadro 16, rows:** for each department, Total = (Urbana × 64,508 + Rural × 67,720) ÷ 132,228 within ± 0.1
   (the most three values rounded to 0.1 can disagree).
4. **The report's own text** on the page (national and departmental shares it quotes) must match the table.
5. **Households:** the text's 2,200,608 households must equal the verified national household total of Cuadro C1.

**Use in the plan.** Households with an emigrant in department d ≈ share_d × 132,228 (± 66 households from rounding,
stated); the 1992–2002 department rate = that count ÷ the department's households from the verified Cuadro C1.

## Result (2026-12-08, after the blind answers were saved: SHA-256 `f83192b2…` for Cuadro 16, `cdba71d6…` for 17)

- **Agreement:** 65 of 66 Cuadro 16 cells and all 6 Cuadro 17 cells. The one disagreement, Zacapa's total (OCR
  "23", blind reader "2.3"), is settled by the checks: 2.3 makes the column sum 100.0 and its row agree within
  0.03; 23 would miss its row by 20.6.
- **Check 1:** 64,508 + 67,720 = 132,228; 48.8% and 51.2% match. **Check 2:** all three columns sum to exactly
  100.0. **Check 3:** every row within ± 0.1 (largest gap 0.085). **Check 4:** the ten shares the text quotes
  match. **Check 5:** 2,200,608 households matches; **disclosed slip:** the rule named Cuadro C1, which holds
  averages only; the count is in Cuadros C2 and B1, which both give 2,200,608.
- **All 66 + 6 cells accepted.** Department rates range from 1.19% (Alta Verapaz) to 11.17% (Huehuetenango); the
  national rate is 6.01%.
