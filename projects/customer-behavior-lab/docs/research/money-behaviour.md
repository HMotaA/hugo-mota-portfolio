# How people behave with money and with bank marketing (research, 2026-11-30)

| | |
|---|---|
| Why | To judge whether the AI personas or the synthetic answer key is more realistic (pilot v2), and to improve personas, assumptions and offers |
| Scope | Global (the user widened it): Portugal (PT), EU, UK, US and international surveys; every figure labelled by country |
| Method | Desk research by a research agent; items marked **[not re-checked]** are well-known studies cited without reopening, to verify before use |

## Summary

- **On money, the AI persona and our answer key are each half right.** In Portugal (2023), 54% of adults saved in the
  past year and about 20% say their income does not cover their cost of living: a real minority, not the norm. Iceland's
  large dataset finds fewer than 3% are literally out of money before payday. So "can't spare it before payday" is
  overstated as a hard limit for the typical customer, and realistic for lower-income or indebted minorities.
- **Reading bank messages:** no credible source supports our ~65% SMS read rate, and the AI's higher rate has even less.
  The famous "98% of texts are read" traces to a 2010 vendor white paper. Finance email opens are 20–31%; about 8 in 10
  US adults don't answer unknown numbers.
- **Lock-in is not the barrier people assume:** 34% of Portuguese adults hold a term deposit, and experiments show
  illiquidity deters deposits only when the rate doesn't compensate. **Inertia** is the bigger barrier: 84% of
  Portuguese savers leave money in the current account.
- **Presentation can matter as much as price:** in a loan-mailer field experiment, showing one option instead of four lifted
  take-up about as much as a 25% rate cut.
- **Debt-consolidation buyers often misjudge it:** card balances fall, then typically return within 3–18 months; borrowers
  focus on the monthly payment rather than the rate.

## 1. Money behaviour by age and generation

- **Saving and resilience (PT 2023, 4th Financial Literacy Survey, CNSF/Banco de Portugal):** 53.9% saved in the past year
  (65% in 2020); savers keep money in current accounts (84%) or at home (7.7%); term deposits 34.2%, shares/bonds/funds
  about 5%; 67.6% could pay a one-month-income expense without borrowing; about half could last 3+ months without their
  main income; 39.1% answer the simple-interest question correctly. Earlier waves say young adults and the over-65s score
  lowest on literacy (2023 age table not extracted).
- **US (Fed SHED, 2024 data):** 63% would cover a $400 emergency with cash or its equivalent.
- **UK (FCA Financial Lives 2024):** 24% have low financial resilience; about 1 in 10 have no cash savings; 21% more have under £1,000.
- **Global (Findex 2025):** 56% in low- and middle-income economies could raise emergency money within 30 days.
- **Country differences:** Portugal's household saving rate was 6.3% in 2022–23 vs. about 15% in the euro area; deposits
  are over half of Portuguese household financial assets.
- **Risk tolerance falls with age**, mainly after about 45–60 (US, Survey of Consumer Finances); and there's a **cohort
  effect**: people who lived through poor returns stay more risk-averse (Malmendier & Nagel 2011 [not re-checked]). For
  personas, age carries both life stage and lived experience; the UCI retirees of 2008–10 lived a different economy from
  today's.
- **Digital:** 59% of people in Portugal used online banking in 2023 (EU 64%); about a quarter of Portuguese adults don't
  use the internet; online banking falls steeply with age across the EU.
- **Trust:** no good Portugal source; in the EU (EIOPA Eurobarometer 2025), banks are the least trusted distributor of
  insurance and pensions (45%).

## 2. Drivers that matter as much as age

- **Education and literacy** (PT 2023): gender, schooling and income explain most literacy gaps; only 13% master basic
  concepts. Education is a stronger comprehension signal than age (moderate).
- **Existing debt** (US): consolidation-loan takers hold about twice the average number of cards at about 70% utilisation.
  In our data, "personal loan = yes" marks the relevant audience.
- **Income and job:** the payday spending spike appears at every income level (Iceland, Olafsson & Pagel 2018); real
  shortage concentrates in low-income households (SHED, FCA).
- **Context in the UCI data itself** (Moro, Cortez & Rita 2014, PT): the strongest predictors included the Euribor rate,
  who started the call, and the agent's experience. Macro conditions and call context matter alongside demographics.

## 3. Behaviour under financial marketing

- **Channels:** no peer-reviewed SMS read rate (vendors now say about 55% "actively opened"; weak); finance email opens
  27–31%, clicks about 2.8% (Mailchimp, Campaign Monitor), inflated by Apple Mail privacy; 19% of US adults usually answer
  unknown numbers, the young more (Pew 2020); UCI outbound calls converted about 11.7% [not re-checked]; app push: no
  good source.
- **Fraud wariness:** Portugal lost EUR 8.9M to card and transfer fraud in H1 2024, driven by "Olá pai/Olá mãe" text scams;
  payment fraud is the top EU consumer issue (EBA 2025); impersonation is about 1 in 3 UK fraud cases (UK Finance 2026).
  Plausibly lowers reading and answering; no direct measurement found.
- **Timing:** spending jumps on payday for at least half of people, yet fewer than 3% are nearly out of money beforehand
  (Iceland): payday is about mental budgeting more than empty accounts. No credible bank source on day of week or hour.
- **Wording and framing:** in South Africa, the content of a loan mailer (one option instead of four, a photo, no suggested
  use) moved take-up as much as a 25% rate cut, and longer deadlines raised take-up (Bertrand et al., QJE 2010). Savings
  reminders raised saving 6%, best with a named goal; gain vs. loss framing made no difference (Karlan et al. 2016).
  More fund choices lowered 401(k) participation (Iyengar et al. 2004 [not re-checked]).
- **Lock-in:** with equal rates, deposits into commitment accounts *rose* with the withdrawal penalty; with a higher locked
  rate, illiquidity had no clear effect (Beshears et al. 2015/2020, US).
- **Debt consolidation:** balances fell about 57%, but many returned near prior levels by 18 months (TransUnion 2023, US);
  borrowers carried as much card debt within 3 quarters (FDIC conference paper); fintech borrowers ended more indebted
  (Di Maggio & Yao, NBER); borrowers react to loan length (monthly payment) more than the rate (Argyle et al., RFS 2020);
  people don't pay the highest-rate card first (Gathergood et al., AER 2019); people underestimate compounding (Stango &
  Zinman 2009 [not re-checked]).

## 4. Implications for this project

**Persona prompt**
1. "You ignore most bank marketing; you open SMS more than email; you don't pick up unknown numbers; you're wary of any
   message asking you to click or call." (moderate)
2. Ground money objections in the persona's own data: most aren't out of cash before payday, but they think in monthly
   budgets and leave savings in the current account by habit. Reserve "can't spare it" for low-income, indebted, unemployed
   or manual-worker profiles and students. (moderate)
3. Indebted personas focus on the monthly payment, not the rate, and don't foresee the balance creeping back. (moderate)
4. Older and less-educated personas are more risk-averse and prefer the branch or phone; make the era explicit: Portugal
   2008–10, crisis-era stress. (moderate)

**Synthetic answer key**
1. ~65% SMS reading: no credible basis; 40–60% is defensible, lower for older, non-digital or scam-looking messages. (weak)
2. 70–75% "no deal-breaker" for a 3-month EUR 500 deposit: too high as an average; about 55–65%, varying strongly with job
   and debt. The AI's higher rejection is closer to reality for indebted and low-income segments, overstated for the median
   customer. (moderate; the shares are 2023 Portugal, not 2008–10)
3. Add an **inertia** ("can't be bothered") gate, separate from affordability. (moderate)

**Offer design**
1. Debt consolidation: one example payment, one option, the total cost explicit; target personal-loan holders. (strong)
2. Deposits: a visible premium for lock-in, a low minimum, a named goal ("put aside for the holidays"), sent just after
   payday, generous deadlines. (moderate)
3. Channels: app for digital and younger customers; branch or known-number calls for older ones; never links in SMS,
   tell them to open the app instead. (weak to moderate)
4. Plain wording over jargon, especially for low-education segments. (moderate)

## Gaps

Not extracted (PDF tools unavailable in that session): Portugal age breakdowns, ECB HFCS tables, OECD 2023 age tables. No
credible sources found for push or SMS read rates, day-of-week or hour effects, or Portuguese trust in commercial banks.

## Sources

- CNSF/Banco de Portugal, 4th Financial Literacy Survey (2023): https://www.todoscontam.pt/sites/default/files/2024-04/relatorio4ilf2023.pdf ; ECO (2024): https://eco.sapo.pt/2024/10/31/maioria-das-familias-deixa-as-poupancas-paradas-em-depositos/ ; Forbes PT: https://www.forbespt.com/literacia-financeira-795-dos-inquiridos-dizem-ter-rendimento-suficiente-para-cobrir-custo-de-vida ; Jornal Económico on the BdP bulletin (2026): https://jornaleconomico.sapo.pt/?p=1388785
- Fed SHED 2024: https://www.federalreserve.gov/publications/2025-economic-well-being-of-us-households-in-2024-executive-summary.htm
- FCA Financial Lives 2024: https://www.fca.org.uk/news/press-releases/more-people-have-bank-accounts-one-ten-have-no-cash-savings
- World Bank Global Findex 2025: https://www.worldbank.org/en/publication/globalfindex/report
- OECD/INFE 2023: https://www.oecd.org/en/publications/2023/12/oecd-infe-2023-international-survey-of-adult-financial-literacy_8ce94e2c.html
- Moro, Cortez & Rita (2014): https://repositorio.iscte-iul.pt/bitstream/10071/9499/5/dss_v3.pdf ; UCI: https://archive.ics.uci.edu/dataset/222/bank+marketing
- Olafsson & Pagel (2018): https://econpapers.repec.org/RePEc:oup:rfinst:v:31:y:2018:i:11:p:4398-4446.
- Bertrand et al. (2010): https://ideas.repec.org/a/oup/qjecon/v125y2010i1p263-306..html
- Karlan et al.: https://www.nber.org/papers/w16205
- Beshears et al.: https://www.nber.org/papers/w21474.pdf
- Gathergood et al. (2019): https://www.aeaweb.org/doi/10.1257/aer.20180288
- Argyle, Nadauld & Palmer: https://www.nber.org/papers/w25668
- Di Maggio & Yao: https://www.nber.org/system/files/working_papers/w28021/w28021.pdf ; FDIC: https://www.fdic.gov/analysis/cfr/bank-research-conference/annual-18th/24-paradkar.pdf ; TransUnion (2023): https://newsroom.transunion.com/debt-consolidation-aug2023/
- Pew (2020): https://www.pewresearch.org/short-reads/2020/12/14/most-americans-dont-answer-cellphone-calls-from-unknown-numbers/
- Mailchimp benchmarks: https://mailchimp.com/resources/email-marketing-benchmarks/ ; on the 98% SMS figure: https://blog.burstsms.com.au/sms-marketing/2015/12/1/how-accurate-is-the-98-sms-open-rate/
- Fraud: RTP on BdP data (2024): https://www.rtp.pt/noticias/economia/perdas-em-fraudes-com-pagamentos-sobem-para-89-me-no-1o-semestre-de-2024_n1653295 ; EBA: https://eba.europa.eu/publications-and-media/press-releases/eba-identifies-payment-fraud-indebtedness-and-de-risking-key-issues-affecting-consumers-eu ; UK Finance (2026): https://www.ukfinance.org.uk/news-and-insight/press-release/fraud-report-2026-press-release
- Risk tolerance by age (SCF): https://www.nber.org/papers/w14813.pdf ; EIOPA Eurobarometer 2025: https://www.eiopa.europa.eu/tools-and-data/eurobarometer-2025-consumer-trends-insurance-and-pension-services_pl
- [not re-checked] Malmendier & Nagel, QJE 2011, doi:10.1093/qje/qjq004 ; Stango & Zinman, J. Finance 2009, doi:10.1111/j.1540-6261.2009.01518.x ; Gelman et al., Science 2014, doi:10.1126/science.1247727
