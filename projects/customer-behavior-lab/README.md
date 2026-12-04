# Customer Behavior Lab

**An algorithm learns from past data who is likely to say yes, but it can't see the person. So AI simulates each
customer, from who they are, their situation and the moment, to understand how they might respond.**

**Live:** [customer-behavior-lab.pages.dev](https://customer-behavior-lab.pages.dev): seven short chapters, on phone or
desktop, with nothing to install.

![Chapter 1: 31,294 customers, coloured by type](docs/img/chapter1.jpg)

## What it is

A Portuguese bank made 41,188 calls between 2008 and 2010 to offer a term deposit
([UCI Bank Marketing](https://archive.ics.uci.edu/dataset/222/bank+marketing), CC BY 4.0). This project builds two
layers on that data and keeps them apart:

| Layer | What it answers | Built from |
|---|---|---|
| **The algorithm** (a random forest and ten customer types) | *How likely* is someone like this to say yes? | Real 2008–09 data |
| **AI personas** (a local language model, one persona per customer) | *Why* might this person, in this moment, say no, or yes? | Real facts plus labelled synthetic behaviour |

The personas are not a rival model: the site never ranks the two layers. (2010's one pre-registered combined score
is shown as a single neutral line.) They are a second view: they flag customers the algorithm may have wrong, and
give a reason that can be tested.

## The one real test

2010 was locked away before any model was built and opened once, on 2026-12-02. It was judged by rules written and
committed beforehand ([pass rules](docs/spike/e8-pass-rules.md)).

| Rule | Result |
|---|---|
| Level: predicted yes-rate within 10 points of the real one | **Pass:** 45% against a real 52% |
| Ranking: who is more likely than whom | **Miss:** 0.689, under the bar |
| Type order: which types say yes most | **Miss** |

The bank called a very different list in 2010 (52% said yes, against 9% in 2008–09), and the site says so. The
2008–09 test block, opened once under its own rules, passed all three of its rules (ranking 0.725; 9.13% predicted
against 9.11% real). Chapter 6 shows both results, with the AI layer in its own section.

## Decisions and trade-offs

| Decision | Trade-off |
|---|---|
| Seal 2010 before building, commit the pass bars, open it once | An honest test that could, and partly did, fail in public |
| Ten customer types from a pre-registered clustering rule, beside the forest | Types are easy to read and act on, but on 2010 their order didn't hold |
| AI personas as a second view of *why*, never scored against the forest | No "AI predicts better" claim. Instead, the cases where the two disagree, each with a reason a bank can test |
| Recorded persona answers, no API key needed | Free to visit and traceable; no live questions on the site |
| Simulated message history for channels and wording, labelled Synthetic | Chapters 4–5 can show the method, but not real behaviour, and can't be tested on 2010 |

## What we learned, and what's next

- **Level held, order didn't.** 2010's callers reached a very different list (52% said yes, against 9% before). The
  forest predicted the overall rate within the bar (45% against 52%) but missed the ranking bar (0.689 against 0.70)
  and the type order. A model trained on one calling strategy transfers its level better than its ranking.
- **The personas' doubts are a pointer, not a verdict.** On 2010 they doubted 78% of the forest's correct "likely"
  calls and 71% of its wrong ones. Useful for "where to look", not for "who is wrong".
- **Next:** a small real pilot that records why customers say no, to test the personas' reasons against real
  answers. Then the fairness check (E6) and a design review.

## How it was built

- **Product method:** a story spine and a Big Idea first. Every plan was reviewed (Elephant–Goldfish), and decision
  rules were pre-registered before results existed.
- **Two roles:** Claude planned the work, wrote the tests and a hidden reference solution, and judged every result.
  A **local open-source model** (Qwen3.6 in LM Studio, through OpenCode) wrote the production code. Every brief,
  result and failure is in [`briefs/LOG.md`](briefs/LOG.md): 125 briefs, 115 passed first time. Each failure has a
  root cause and a prevention rule.
- **Recorded AI:** the site shows recorded persona answers (6,174 for the 2010 test, with format checks and a hand
  check), so it costs nothing to visit and every answer can be traced.
- **Quality gates in CI** ([`customer-behavior-lab.yml`](../../.github/workflows/customer-behavior-lab.yml)), on every push:
  - Python: ruff, mypy, pytest with at least 90% coverage, bandit, pip-audit and radon.
  - Site: strict TypeScript, eslint, vitest, Playwright end-to-end tests with axe accessibility checks, and Lighthouse.
- **Every interactive state checked:** before release, every picker, switch and slider is driven through all its options at
  phone and laptop width (1,712 states). What each state shows is recomputed from the published data and compared
  ([`site/audit/content_check.mjs`](site/audit/content_check.mjs)).

## What's real, what's synthetic

- **Real:** the customers' facts and outcomes, the 2008–09 and 2010 results, the forest and the types.
- **Synthetic:** the message history behind chapters 4–5 (channels and wording), which the bank's data doesn't have.
  It is badged Synthetic on the site and can't be tested on 2010.
- **AI-inferred:** persona answers, badged as recorded AI output.

## Repository map

| Folder | What's inside |
|---|---|
| `site/` | The static site: Vite, React 19, TypeScript, tests (`tests/`, `e2e/`) |
| `spike/` | Python: data audit, types, forest, generator, simulator, the site's data export |
| `reports/` | Every experiment's results and checks |
| `docs/plans/` | The plans each milestone was built from |
| `briefs/` | Every brief given to the local coding model, and the log |
| `design/` | Design system and story previews |

## Run it

From `projects/customer-behavior-lab/`:

```bash
scripts/fetch_data.sh                   # downloads the UCI data and checks its hashes
pip install -r requirements.txt
npm --prefix site ci && npm --prefix site run dev
```

## License

Copyright © 2026 HMotaA. All rights reserved: published for viewing and evaluation only (see [LICENSE](LICENSE)).
The UCI Bank Marketing data is by Moro, Cortez and Rita (2014), CC BY 4.0.
