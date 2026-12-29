---
name: suppression-check
description: Use before writing any table to reports/ that may be published, any site JSON, any agent tool result, and for every change to src/suppress.py or config/suppression.yaml.
---

# Suppression check

1. Thresholds from `config/suppression.yaml`: municipal cells ≥ 1,000 households and ≥ 10 emigrant households;
   Part 4 cells ≥ 1,000 person-years and ≥ 10 events.
2. Primary suppression, then complementary suppression across **all** published tables that share margins
   (including Part 3 look-alike tables): no suppressed value can be recovered by adding or subtracting published
   values. `src/suppress.py` solves this with the standard greedy rule (suppress the smallest-count complement in
   each margin until no row, column or total has exactly one suppressed cell), then re-checks with a linear
   recoverability test.
3. Tests plant recoverable cells (one hidden cell in a row with a published total; two tables sharing a margin) and
   assert each is caught.
4. Every exporter and the agent's `query_aggregates` call `suppress.py`; a test fails if a site JSON or a recorded
   answer contains a value flagged suppressed.
5. A leak is an incident (`docs/runbooks/incident.md`).
6. **Which tables hold counts is read from the headers, never asserted** (incident 2026-12-19, D-35). The gap map
   and five prediction files carried municipal emigrant counts (`y`, `n`) for two weeks because the audit's rule
   said "predictions hold no counts". `tests/test_municipal_suppression.py` lists every tracked CSV under
   `reports/` with `muni_2002` and `y`; a new one fails until it is masked and listed. A value that, with a
   published prediction and base, gives a count back (an observed share, a gap) is hidden with the count.
   After a rerun rewrites a masked file, run `scripts/mask_municipal.py`.
