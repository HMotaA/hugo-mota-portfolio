# Cold readers on main (1f39e72), the baseline for tonight's round, 2026-12-19

Same three models, same prompt as `audit/cold-reader.md` (only the file paths point at main's pages), same material:
the page text of the seven chapters and seven full-page still screenshots, built from main at 1f39e72. On main the bar
shows every chapter's short name ("1 Meet them" ... "7 How it's built") at screenshot width.

## Reader 1: claude-sonnet, 2026-12-19

1. A bank's customers fall into ten types that say yes to a savings offer at very different rates. An algorithm
   tested on a later year got the overall level right but not the ranking, and AI personas can add the reasons people
   refuse. A simulator then shows which channel to try.
2. - Ch1 (Meet them): shows the 31,294 customers as ten glowing clusters, with each type's yes-rate. It also drops the
     2010 test result (1 pass, 2 misses) up front.
   - Ch2 (Ten kinds of people): turns each rate into 100 dots, so "10 times as often" is something you can see.
   - Ch3 (What the numbers can't see): says a number can't tell you why someone refuses. It shows four AI-persona
     customers with their reasons, labelled as AI and not real words.
   - Ch4 (Why they say yes or no): simulated channel results (app push or SMS lead), plus the personas' refusal
     reasons. The main reason is "money locked away".
   - Ch5 (Try it): 200 simulated futures for channel choice, with a Robust label. It also has a Contact / Don't contact
     list by type, driven by a slider.
   - Ch6 (Does it hold up?): the honest check on 2010. The level passed. Ranking and type order missed. The AI layer
     adds reasons, not accuracy.
   - Ch7 (How it's built): separates real, synthetic and AI. It lists every number with its source, then the fairness
     test and the limits.
3. Ch1's opening is hard to follow ("The higher a type floats" is unclear; "The bright ones did" is cryptic) and states
   the 2010 verdict before the reader knows what the test is. The type list appears twice in ch1 and again in ch2.
   "Algorithm" and "forest" are never plainly introduced. Ch5's "Don't contact" for most types, beside ch6's missed
   type order, leaves the reader unsure whether to act on it. The ch4 and ch5 simulator takes two chapters though it is
   synthetic and untested, and its rates (about 4%) don't match the real ones. Ch6 is very dense; ch7 reads as a
   separate story; the persona-disagreement table is hard to read. Chapter that could go: ch4 (its rivers repeat ch5's
   channel comparison, its refusal themes repeat ch3). Second choice: the fairness test in ch7.
4. "There's a site about a Portuguese bank's savings-offer calls. Customers cluster into ten types, and the yes-rate
   ranges from 5 in 100 to 55 in 100. The site adds AI personas that explain why people refuse. Mostly they don't want
   money locked up or are short of cash before payday. It also has a simulator for picking a channel, and the site says
   plainly that this part is simulated. Tested on 2010, the model got the overall rate roughly right (45% against 52%).
   It failed at ranking people and types. Everything is labelled real, synthetic or AI. It's honest, but heavy."
5. I would press 5, "Try it". "What would my offer do?" is a try-it-yourself question, and "Try it" is the only
   imperative, hands-on label. I also checked it against page 5 itself: its heading is exactly "What would my offer
   do?". Without the page headings I'd have been less sure; ch4's "Why they say yes or no" also has a Build-an-offer
   box, so 4 is a plausible wrong pick. The bar labels differ from the chapter headings, so you can't match words
   directly.

## Reader 2: claude-haiku, 2026-12-19

1. The bank's customers fall into ten types with very different yes-rates, and a model can rank who is likely to say
   yes. It cannot say why someone still refuses. AI personas add those reasons, and the story keeps real data,
   simulated channels and AI output apart, and reports plainly what held up on 2010.
2. - 1 Meet them: 31,294 customers, ten types on a galaxy chart. A yes-rate hides the people behind it.
   - 2 Ten kinds of people: each type as 100 dots, filled for yes. Yes-rates run from 5 to 55 in 100, so "10 times as
     often" is the headline.
   - 3 What the numbers can't see: AI personas give reasons for "no" on the same bank call. The page warns these are
     not the customers' own words.
   - 4 Where the offer loses people: a simulated funnel by channel (app push 4.1%, SMS 4.0%, email 2.8%, phone 2.5%)
     and the reasons people refuse, with untested levers.
   - 5 Try it: 200 simulated futures for the chosen offer, a "Robust / Leaning / Depends" label, and a real-data forest
     list of which types to contact.
   - 6 Can we trust it: the 2010 test. Level passes; ranking and type order miss. The AI layer's disagreements with the
     algorithm are shown as a description, not a test.
   - 7 How it's built: a source table that tags every number Real, Synthetic or AI with its file, plus the limits.
3. Lost on the first screen: "ranking" and "type order" appear before anything explains them; the Real / Synthetic /
   AI tags are unexplained until chapter 7. Chapter 5 mixes Real and Synthetic numbers. Chapter 4 could be removed with
   the least loss: its refusal themes repeat chapter 3 and its channel rates are simulated.
4. "It's a portfolio case on a public Portuguese bank campaign. Ten customer types differ a lot in yes-rate. A random
   forest ranks customers, but it fails to rank people and fails to order the types on a later year. The AI personas
   add reasons for no, like cash locked up before payday, and the page labels every number as real, simulated or AI.
   Read chapter 6 first if you want to judge whether to trust it."
5. Press 5, "Try it". The chapter heading on screen reads "5 · WHAT WOULD MY OFFER DO?", and the active pill in the top
   bar is "5 Try it". Chapter 4 is the near miss, but its heading is about where the offer loses people.

## Reader 3: claude-opus, 2026-12-19

1. Real bank data can tell you which kinds of customers are likely to say yes to a savings offer, but not why the
   others say no. So the story adds AI personas to suggest the reasons, and a simulator to try channels and offers. It
   keeps real, synthetic and AI labelled apart, and it tests the model once on a year it never saw. I had to piece this
   together; no single line on the site says it.
2. - Ch 1, Meet them: 31,294 customers fall into ten types, yes-rates from 5 to 55 in 100; gives the 2010 result early.
   - Ch 2, Ten kinds of people: the same ten rates as 100 figures per type; "10 times as often" makes the gap feel real.
   - Ch 3, What the numbers can't see: the turn. The model can't say why a likely customer says no, so AI personas
     answer the bank's call in their own words. Mostly "money right now".
   - Ch 4, Why they say yes or no: a simulated funnel by channel, then the personas' refusal themes with untested ideas.
   - Ch 5, Try it: pick an offer and see which channel wins across 200 simulated futures; a real-data "whom to contact"
     list below.
   - Ch 6, Can we trust it?: on 2010 the level was close (45% against 52%) but ranking and type order missed; the
     personas doubt correct calls about as often as wrong ones.
   - Ch 7, How it's built: which numbers are real, synthetic or AI, with source files; a fairness test, the limits and
     the next step (a real pilot).
3. The chapter bar doesn't match the pages (bar 4 "Why they say yes or no" vs a page about channels). Ch 5 says "App
   push leads for Married graduates" and then "Don't contact" for the same type. Ch 4's rates vs ch 2's; the refusal
   shares on two bases (91 vs 708); "rivers" that are bars; the 2010 jump from 9 to 52 in 100; the result in ch 1 before
   the test is explained; the galaxy's height; ch 6's 78% vs 71%. Removable: chapter 2 (it repeats ch 1's ten rates).
   Second choice: the fairness test in ch 7.
4. "It's a demo on a public Portuguese bank dataset. A model sorts customers into ten types and finds who says yes to a
   savings offer, from 5% for older manual workers to 55% for past responders. Then it asks a local LLM to role-play
   customers and say why they'd refuse. Mostly it's cash-flow. There's a simulated channel tool too, clearly marked as
   not real behaviour. What I liked is the honesty: rules fixed in advance, one test on 2010, and it admits the model
   missed on ranking and type order. But it's dense, the chapter names don't match the content, and chapter 5 says 'app
   push leads' and 'don't contact' about the same type. Worth a look, but expect to reread."
5. I'd press 5 ("Try it"), but only by elimination. No bar label mentions an offer. "Try it" was the only one that
   sounded interactive. I wasn't sure: "4 Why they say yes or no" also seemed possible. The question itself only appears
   as the kicker once you're on chapter 5, not in the bar.

(Reader 3's question 3 is shortened here: every point it raised is listed; its full wording is in the session record.)
