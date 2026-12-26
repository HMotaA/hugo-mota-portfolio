# Results: the nine 2002 columns that no row total checks (D-42)

Rule: `docs/rule-unchecked-columns.md`, first commit `1bda650`, pushed before any cell was read; two amendments, both after the
first readings were seen. Data: `reports/extraction/unchecked/`. **No published value has changed. That is Hugo's decision.**

**Nine cells of C2 look misread: the six already suspected and three new ones.** In each department the misreads cancel, so
the column still adds up to its printed total. That is why the first check could not see them.

| Department | Column | Row | Published | Both readers |
|---|---|---|---|---|
| Suchitepéquez (new) | `actividad_economica_rural` | 11 | 0 | 1 |
| Suchitepéquez (new) | `actividad_economica_rural` | 18 | 15 | 6 |
| Suchitepéquez (new) | `actividad_economica_rural` | 19 | 0 | 8 |
| Chimaltenango | `actividad_economica_rural` | 7 | 9 | 6 |
| Chimaltenango | `actividad_economica_rural` | 12 | 1 | 4 |
| Santa Rosa | `actividad_economica_rural` | 5 | 6 | 9 |
| Santa Rosa | `actividad_economica_rural` | 6 | 9 | 6 |
| Jutiapa | `actividad_economica_urbana` | 12 | 9 | 6 |
| Jutiapa | `actividad_economica_urbana` | 15 | 6 | 9 |

**The counts.** 2,947 of the 2,979 cells were read; 32 have no box on the scan and were not.
- **Likely misreads by the rule:** 4 of 2,941 cells, 0.14% (95% interval 0.05% to 0.35%), leaving out the six known ones.
- **One of the 4 is a false alarm:** in C1, Alta Verapaz, row 0, our crop cut off the first digit of 2,324. The other three
  are the new cells above.
- **Unsettled:** 1 cell (C2, San Marcos, row 11), where a dirt mark covers part of the digit. One reader gave our 9.
- **Controls:** 0 of 150 differ. Before Amendment 1 it was 4, over the limit of 3, all from crops that cut a digit.

**Limits.** All readers are the same model family, so they can share a mistake. A cell that both we and the first reader
misread the same way is not found. No model uses these columns, so no result of the study depends on them.
