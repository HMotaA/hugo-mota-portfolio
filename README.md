# Hugo Mota

**Senior Product Manager · AI products, built end to end.**

Product Manager at WillowTree, where I own Agent Simulator, an AI platform that trains call-centre agents on soft and
hard skills by simulating their processes and internal tools: strategy, build direction and each client rollout.
Before that I worked in consulting and led multi-country projects across Latin America. Since 2021 I have also taught
Business Analytics and AI for Leaders at INCAE as a part-time Assistant Professor.

I build AI products from the question to a live site. Each one sets its test before the data is opened, and shows
the misses next to the passes. The first, Customer Behavior Lab, is below; more are in progress.

[![Customer Behavior Lab: 31,294 bank customers as a galaxy, coloured by type. Click to open the live site.](projects/customer-behavior-lab/docs/img/chapter1.jpg)](https://customer-behavior-lab.pages.dev)

**[Try the live site: customer-behavior-lab.pages.dev](https://customer-behavior-lab.pages.dev)**: seven short
chapters, on a phone or a laptop, nothing to install.

## Review it in 5 minutes

1. **[Open the live site](https://customer-behavior-lab.pages.dev)** and pick a customer type: who they are and who
   says yes.
2. **[Chapter 6, "Can we trust it?"](https://customer-behavior-lab.pages.dev/trust)**: the one real test, judged by
   rules written before the data was opened. One pass, two misses.
3. **[The build log](projects/customer-behavior-lab/briefs/LOG.md)**: each of the 125 coding briefs an AI model was
   given, whether its first run was accepted, and the root cause and fix of each failure.

## Projects

| Project | The question | Result |
|---|---|---|
| [**Customer Behavior Lab**](projects/customer-behavior-lab/) · [live](https://customer-behavior-lab.pages.dev) | A Portuguese bank's savings offer ([public UCI data](https://archive.ics.uci.edu/dataset/222/bank+marketing), 2008–10): who is likely to say yes, and why might someone still say no? Built for a bank's marketing team deciding whom to contact and how to word the offer (a demo on public data) | Built on 2008–09; tested once on **2010, a later year held back from every model**. **Pass** on the overall yes-rate (45% predicted, 52% real; the bar, set in advance, was within 10 points; within 5 would have been "excellent"). **Miss** on ranking customers (AUC 0.689 against a 0.70 bar) and on ordering the ten customer types |
| [**Guatemala emigration**](projects/guatemala-emigration/) · results; website not online | Which 2002 conditions of a municipality went with more emigration in 2008–2018, beyond what earlier emigration predicts ([INE censuses](projects/guatemala-emigration/README.md#sources))? | **Those conditions did not predict emigration detectably better than the department's earlier emigration alone;** a real gain could have been missed. In 4 departments kept for a final test, one model beat it by more than the bar set in advance; that questions this only weakly and names no winner. More urban municipalities had less emigration, which is only suggestive |

## Decisions I'd defend

| Decision | Why | What it cost |
|---|---|---|
| **Lock the hardest test away before building anything.** The 2010 data was sealed, its pass and miss bars committed, then opened once | A result is only evidence if its rule came first | The test could fail in public, and on ranking it did. The miss is on the front page |
| **Keep the AI personas as a second view, never a rival model** | The algorithm says *how likely*; a persona says *why this person might not*. Scoring them against each other would answer the wrong question | No claim that AI predicts better, and the data agrees: on 2010 the personas doubted 78% of the algorithm's correct "likely" calls and 71% of its wrong ones, so their doubt alone barely separates right from wrong. Their value is the reason each one gives, which a bank can test; that test is the next step |
| **Record the AI answers once; never ask visitors for an API key** | Recruiters won't paste a key, and recorded answers can be checked and traced | The site can't take new questions live |
| **Let a local open-source model write the production code; I write the briefs, tests and a hidden reference, and judge** | It shows how a PM can direct AI engineering with evidence, not vibes | Slower: 125 written briefs. 115 were accepted on their first run; each failure got a root cause and a prevention rule |
| **Label everything synthetic** | The bank's data has no channel or wording, so chapters 4–5 run on a simulated message history | Those chapters show the method, not real behaviour, and carry a Synthetic badge in every state |

## What I learned

- **A model can get the level right and the order wrong.** In 2010 the bank changed whom it called: 52% said yes,
  against 9% in 2008–09. The model still predicted the overall rate within its bar, but not who ranks above whom. To
  rank well, train on customers called the way the next campaign will call them.
- **Tests only check what they name.** So now every interactive state is checked against the data, not only the
  default screen. The first sweep of 1,712 states found a verdict whose number contradicted its own label; it's fixed.
- **Next:** a small real pilot that records *why* customers say no, to test the personas' reasons against real
  answers.

## Terms, in one line each

- **Random forest:** a standard machine-learning model that learns from past outcomes who is likely to say yes.
- **AI persona:** a language model given one real customer's facts, plus a labelled synthetic background, and asked
  how they'd answer.
- **Pre-registered:** the pass and miss rules were written and committed before the results existed. For 2010:
  [rules locked on 2026-11-30](https://github.com/HMotaA/hugo-mota-portfolio/commit/ca3ef9b167ea163f5c4feba834a90a1c7eed4a6f),
  [2010 opened on 2026-12-02](https://github.com/HMotaA/hugo-mota-portfolio/commit/1a251e12f1c897b46783f5e7210bff2eb4dd5f7b).

Copyright © 2026 Hugo Mota. All rights reserved: published for viewing and evaluation only (see [LICENSE](LICENSE)).
