# M4 browser engine performance

M4 plan, done-when 5 and 6. A reseed is 200 futures of every cell: about 152,000 Beta and 152,000 normal draws, the
noise, and acceptance for every type, channel and offer.

| Measure | Where | Budget | Result |
|---|---|---|---|
| Reseed, median of 5 after 2 warm-ups | CI and locally (Node, vitest, `tests/engine-timing.test.ts`) | ≤ 150 ms | **34.6 ms** on the judge's Mac (Apple M1 Ultra), 2026-12-02 |
| Reseed at `?bench`, median of 10 after 2 warm-ups | End-to-end (headless Chromium, `e2e/site.spec.ts`) | ≤ 300 ms (gate in CI) | **36 ms** on the judge's Mac, 2026-12-02 |
| Reseed at `?bench`, median of 10 after 2 warm-ups | The owner's iPhone, Safari, on the preview link | ≤ 300 ms | **Not measured yet** |
| First load (entry + static imports), gzip 9 | CI (`scripts/check-budgets.mjs`) | ≤ 200 KB, unchanged from M3 | **84.3 KB** (M3: 84.1 KB) |
| `engine.json`, gzip 9 | CI | ≤ 60 KB | **20.9 KB** |
| Chapters 4, 5, 7 load lazily; no first-load file names `engine.json` | CI | must hold | **Pass** (chapter chunks 1.3, 3.8 and 2.9 KB gzip) |
| `engine.json` fetched only by chapters 4 and 5 | End-to-end | must hold | **Pass** |

## How to measure on the phone

Open the `m4` preview (`https://m4.customer-behavior-lab.pages.dev/try?bench`, once Cloudflare has built the branch)
or, after the merge, `https://customer-behavior-lab.pages.dev/try?bench`. Half a second after the chart appears, a
line under it reads "Reseed of 200 futures: median N ms over 10 runs, after 2 warm-ups." Record the device, iOS and
browser versions and N here. Lock the screen off and keep the tab in front while it runs.
