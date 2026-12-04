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

## How it was built

- **Product method:** a story spine and a Big Idea first. Every plan was reviewed (Elephant–Goldfish), and decision
  rules were pre-registered before results existed.
- **Two roles:** Claude planned the work, wrote the tests and a hidden reference solution, and judged every result.
  A **local open-source model** (Qwen3.6 in LM Studio, through OpenCode) wrote the production code. Every brief,
  result and failure is in [`briefs/LOG.md`](briefs/LOG.md): 123 briefs, 113 passed first time. Each failure has a
  root cause and a prevention rule.
- **Recorded AI:** the site shows recorded persona answers (6,174 for the 2010 test, with format checks and a hand
  check), so it costs nothing to visit and every answer can be traced.
- **Quality gates in CI** ([`customer-behavior-lab.yml`](../../.github/workflows/customer-behavior-lab.yml)), on every push:
  - Python: ruff, mypy, pytest with at least 90% coverage, bandit, pip-audit and radon.
  - Site: strict TypeScript, eslint, vitest, Playwright end-to-end tests with axe accessibility checks, and Lighthouse.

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
