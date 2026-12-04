# Hugo Mota

**Senior Product Manager · AI products, built end to end.**

Each project here starts with a question about real people, fixes its test before the data is opened, and ships as a
live site anyone can try, with the misses shown next to the passes.

## Projects

| Project | The question | Result | Try it |
|---|---|---|---|
| [**Customer Behavior Lab**](projects/customer-behavior-lab/) | Who says yes to a bank's offer, and why might someone still say no? A random forest on 31,294 real customers, with AI personas as a second view | Tested once on 2010 by rules written first: **pass** on level (45% predicted, 52% real), **miss** on ranking (0.689 against a 0.70 bar) and on type order | [customer-behavior-lab.pages.dev](https://customer-behavior-lab.pages.dev) |
| *Next project* | In planning: the question comes first, then the rules | | |

## How I build

1. **Story first.** One big idea, and chapters that answer the reader's next question, before any screen.
2. **Rules before results.** Pass and miss bars are committed before locked data is opened, and opened once.
3. **AI as a teammate, judged.** A local open-source model writes the production code from my briefs; I plan, write
   the tests and a hidden reference, and review every result. Customer Behavior Lab: 123 briefs, 113 passed first
   time, every failure logged with its root cause.
4. **Every mistake becomes a guard.** Checks that replay past failures run before each push.

## This repository

```
projects/<name>/   one folder per project, each with its own README, tests, CI workflow and live site
.github/workflows/ one workflow per project; each runs only when its own folder changes
```

Copyright © 2026 Hugo Mota. All rights reserved: published for viewing and evaluation only (see [LICENSE](LICENSE)).
