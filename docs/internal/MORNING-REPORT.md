# Morning report: Customer Behavior Lab (night of 2026-11-30 → 12-01)

Branch `spike/1a`. Story preview: https://claude.ai/artifact/NK4eqcxgZniWCRogZENKjC (private; version 4).

## Finished

| What | Result | Commit |
|---|---|---|
| **Story preview** | Chapter 3 = E (the forest's favourite, persona cards word for word); chapter 4 = D (where the message loses people) + the **rejection map** + the rivers; chapter 5 gains **decision A, the 200-futures fan chart** from the lab-notebook direction (badged Synthetic, "not yet validated"), before decision B. Audit token fixes applied; ui-audit rounds 3–5 pass (palette script; 375/768/1,024/1,440 px; console; reduced motion). Wide chapter-3 figures now readable on phones (scroll inside their own frame) | `32b5bc2`, `1ebfdc9`, `f5afe0c`, `9e23997` |
| Found and fixed while auditing | Without WebGL the page said "the data could not load"; chapter 3 said "thirty customers" (60 since pilot v7; rank correlation 0.26, not 0.42); chapter 4 quoted a "€100/month" misreading, a "no links" error and a not-interested answer that reads as interested (quotes now screened) | in the above |
| **R1 memory**, described | With memory, personas hold their position and recall their earlier refusal correctly in substance (18/18 hand-checked); interest lowest at contact 3. **Not described:** relationship (no sampled customer had an earlier campaign). **Design flaw:** contact 3 always repeats contact 1's date, so "about a week apart" never happened; to fix before any memory run | `7434b35` |
| **Rejection map** | 2,058 refusals → 12 themes (local model), hand check 35/40 agree (3 wrong, 2 borderline), by message, stage, tier, why short, debts, timing, each with its lever. "Money right now" is 59% of refusals; the loan offer fails on relevance (56%) | `8540900` |
| **B-013d decision B** | Coder pass first time, identical to the reference; full suite 258 passed, coverage 96%, all CI gates. **Pushed, CI green** | `d557217` (CI green) |
| **B-013e simulator checks** (M1 engine done) | Tests and reference first, three split briefs, all three coder runs passed first time, identical to the reference. `reports/simulator_pilot.json`: check 1 max bias 0.058 logit (bar 0.25); check 2 signs 49/49, 90% coverage 0.92 (bar 0.80–0.98); check 3 Robust calls right 40/40. Limit: every call came out Robust, so Leaning/Depends are untested. Full suite 279 passed, coverage 96%. **Pushed** | `ab53186`, `e7359e1` |
| **DESIGN.md** (M2) | Night-first system: tokens, ten type hues + numerals, badges, components; `@google/design.md` lint 0 errors | `13cc8f4` |
| **E8 runner** | Written and committed (2010 guard; no outcome read; resumable) | `be3b552` |

## Running

- **E8 AI-layer decisions** (`reports/e8/run/decisions.jsonl`, ignored by git while it runs): 12,348 decisions at about
  8 a minute → **about 26 hours**. Paused during coder runs and resumed (resumable by design).

## Decisions only you can make

1. **Open 2010** when the E8 run completes. It's once and final; nothing has been scored. Opening = run the four
   systems' predictions and the locked rules.
2. **Re-hue two types** (DESIGN.md known gaps): type 6 (Married graduates) is close to the accent gold, type 7 close to
   the Synthetic badge pink. Re-hue them, or move the accent?
3. **Cloudflare account** for M3 (you connect it).
4. **R1's date flaw:** re-run R1 with proper dates (≈ 30 min of model time) before the memory layer is used anywhere?
5. Check 3's honest limit: all 40 decision-A calls came out Robust, so the Leaning / Depends labels are untested.
