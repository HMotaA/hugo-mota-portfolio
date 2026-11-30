# Spike report, PR-1a (DRAFT, in progress)

| | |
|---|---|
| Status | **Draft.** Four items remain open (section 7); four decisions are the user's (section 8) |
| Date | 2026-11-30 |
| Branch | `spike/1a` (HMotaA/customer-behavior-lab, private) |

The spike's job: de-risk the idea with real numbers before building the engine and the product.

## 1. Data: real, profiled and audited

- **UCI Bank Marketing**, 41,188 calls from May 2008 to November 2010. The year was rebuilt from row
  order.
- **The yes-rate jumps by year**: 4.8% (2008), 19.5% (2009), 52.1% (2010). The cause is **whom the
  bank called**, not a change in people. The split follows from that: 2008–09 for development, and
  2010 locked as the "2010 challenge" (E8).
- **Data audit** (`data-audit` skill), details in `docs/data-decisions.md`:
  - 12 exact duplicates dropped before the split (4 had straddled training and test);
  - "unknown" kept as a category: `default = unknown` is informative (4.9% yes vs. 10.3%, Holm
    p ≈ 10⁻⁴¹);
  - no drift between training and test (largest PSI 0.002, adversarial AUC 0.499);
  - look-alike customers don't inflate the scores (they score worse, not better).
  - Cleaned training block: **31,294 customers**; test block 7,824; 2010: 2,058.

## 2. Persona types from real data

- **Six clustering methods compared** under a rule written before any result (`pre-registration`).
  Latent class analysis won clearly. k-means, Gaussian mixtures, k-prototypes and UMAP + HDBSCAN
  failed the stability gate or explained much less.
- The rule first picked 12 types, but the 12-type solution proved **fragile**: refit without 12
  duplicate rows, it agreed with itself at only 0.77 (ARI). By the user's decision (amendment 2,
  disclosed as after results), the persona types are **LCA with 10 types** (ARI 0.96).
- **The 10 types:** from older manual workers (5.4% yes) through married graduates (8.4%), young
  single graduates (10.9%) and young singles (12.5%), to retirees (18.8%) and previous responders
  (54.8%). One type is a missing-data group (housing and loan unknown), labeled as such. Mean
  membership 0.82.

## 3. The synthetic soft-behavior layer: a demonstration, honestly labeled

- **Purpose:** it demonstrates the *method*. Only real marketing data can test the *hypothesis*; a
  real-pilot design is in the backlog.
- **Generator** (`spike/src/generator/`):
  - income from Eurostat pay and Banco de Portugal pensions;
  - the Portuguese pay calendar;
  - hidden traits;
  - 64 offer variants with a logit-scale response funnel;
  - 32 randomized past messages per customer (amendment v0.6b);
  - seeded per customer, so results are reproducible and don't depend on the batch.
- **Research-based rates (amendment v0.6):** reading, fit and a new inertia gate follow global evidence
  (`docs/research/money-behaviour.md`).
- **The build passes** on 31,294 customers (generator v0.7):
  - every planted pattern is recovered by its exact expected value;
  - 3 of 4 are findable from data a bank could see; P2 (low education × jargon) is real but not visible in
    bank data at realistic response rates, so it's labelled so and personas aren't scored on it;
  - P6 (trust) is real but invisible in the data: the example of a driver bank data can't show;
  - both decoys show nothing.
- **Leak alarm quiet:** synthetic soft data does not improve predictions of the real outcome. That's
  correct, and the alarm was shown to fire on planted leaks.

## 4. The random forest (real outcomes)

- Tuned under a pre-registered rule (100 settings × 3 repeats of 5-fold) on the training block.
  Chosen: depth 6, leaf ≥ 100, 50 trees.
- **Out-of-fold quality:** AUC 0.733, PR-AUC 0.311 against a 0.091 base rate, log-loss 0.263, Brier
  0.072. **Calibrated:** the mean prediction equals the base rate, and every decile is within about
  1 point.
- A calibration bug was caught before use: unshuffled folds on date-ordered rows had doubled the
  probabilities. The fix is now part of the skills.

## 5. Engineering: local coder and quality

- **27 coder runs** (Qwen3.6-27B, local): 25 passed, 2 failed and were split, 2 bugs were caught by
  the judge after the tests passed. Each failure has a root cause and a prevention rule, and every rule
  is now in the `coder-brief` and `judge-review` skills (F-001 to F-006).
- **Code audit** (`code-audit` skill, `reports/code_audit.md`): mypy 0 errors; coverage 95%; no
  security or dependency findings; two complexity exceptions, both justified.
- **Six portfolio skills** came out of this project: data-audit, coder-brief, judge-review,
  pre-registration, code-audit, ui-design.

## 6. What the spike says about the idea

- **Real data supports persona types**, at a smaller, more honest grain than first chosen: 10 stable
  types, from manual workers at about 5% to previous responders at about 55%.
- The **synthetic layer works as a demonstration**: planted behavior is recoverable, and the parts a
  bank couldn't see are flagged as such.
- The **simulator design** separates what synthetic data can decide (how to contact a type) from what
  real data decides (whom to contact). That makes the product honest by construction.

## 7. Still to do in the spike

- The simulator pilot (design approved; briefs B-013a–e in progress).
- E2: persona cards find the planted patterns. It needs the persona-pipeline design.
- The 100-persona pilot for E4.
- E8: rules locked (`docs/spike/e8-pass-rules.md`); runs last, in M6.

## 8. Decisions waiting for the user

1. ~~12 or 10 persona types?~~ **Decided: 10** (amendment 2).
2. ~~Simulator design v0.2~~ **Approved** (S1–S4 as recommended).
3. ~~E8 pass rules~~ **Locked** (`docs/spike/e8-pass-rules.md`).
4. Open the PR for the studio skills (branch `feat/skill-data-audit`) and merge PR #1 (PR-000a).
