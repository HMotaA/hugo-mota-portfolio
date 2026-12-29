# Cold readers, round of 2026-12-19 (pages built from b46561e)

Each reader got only the page text of the seven chapters (`audit/story-all.md`, joined from `audit/story-text/*.txt`)
and the seven full-page screenshots, in order, plus the four questions of the story-audit skill and a fifth about the
chapter bar. Same prompt for all three: sha256 `430570abc1cf...` (the prompt is kept at the end of this file).

The goldfish `cold-reader` lens (a local model) was not run: the three readers below are three different models, so the
"at least one a different model" rule is met without it.

The screenshots are still frames: they can't show the bar's hover and keyboard-focus labels (B-099), which the e2e
tests check (`e2e/chapter-bar.spec.ts`).

## Reader 1: claude-sonnet, prompt sha256 430570abc1cf, 2026-12-19

1. A bank's past customers differ a lot in how often they say yes, and a model can rank the overall level, but not
   the customer types or the people. AI personas add a reason why a likely customer still says no, and a simulated
   channel test shows where an offer might be lost. Only the first part is real data; the rest is labelled as AI or
   synthetic.
2. - 1 Who are the customers?: 31,294 customers in ten types, with yes-rates from about 5 to 55 in 100, plus a
     one-line summary of the 2010 test.
   - 2 Who says yes?: The same ten types shown as dot grids, with the claim that some types say yes about 10 times as
     often.
   - 3 Why do they say no?: AI personas give a reason for refusals (mostly "money right now") for four customers per
     type, and a caveat that these are not real customers' words.
   - 4 Which channel reaches them?: Simulated open and yes rates by channel for one type (Married graduates); app push
     and SMS come out ahead, but only as simulated numbers.
   - 5 What would my offer do?: 200 simulated futures and a "whom to contact" table from the real-data model, with a
     cost-versus-value slider.
   - 6 Did the algorithm hold up a year later?: The 2010 test: level passed, ranking and type order missed, and the AI
     layer's reasons added as a separate layer.
   - 7 What's real, what's synthetic?: The source table for every number, the method, a fairness test (E6), and the
     limits.
3. Chapter 4 and chapter 5 blur together. Both use the same offer and channel idea, and chapter 4's headline says "App
   push or SMS reaches at least 8 of 10 types", but the chart on screen shows only Married graduates. I could not see
   the 8-of-10 claim anywhere on the page, so it is unverified in what I read. Chapter 6 is the densest: terms like
   "random forest", "rank correlation", "logit" and "range" appear before they are explained. Chapter 7 is also heavy,
   though it is the place a sceptic would check. The removable chapter is 2: it repeats the ten-type figures from
   chapter 1 almost line for line, and its only new content is the dot grid. Chapter 2 could be folded into chapter 1
   without losing anything.
4. It is a portfolio case on one Portuguese bank's phone campaign. The data splits the customers into ten types and
   shows some say yes far more often. A model ranks the overall level well in a later year but gets the type order
   wrong. AI personas explain why people refuse, and a simulated channel test suggests app push or SMS. The story is
   careful about labels: real, synthetic and AI are marked on every chart. The weak spot is chapter 4's headline
   claim, which the chart on the page does not show.
5. 5. The bar highlights "5 What would my offer do?" on its own screenshot, and chapter 4 ends with a link reading
   "Chapter 5: What would my offer do? →". That is how I knew.

## Reader 2: claude-haiku, prompt sha256 430570abc1cf, 2026-12-19

1. A bank can learn from real past data who tends to say yes, but a number alone can't say why people refuse or how
   to reach them, so the story layers real data, a simulation and AI personas, and then tests honestly how far each
   holds up. (It held its overall level in 2010 but not its ranking.)
2. 1. Shows 31,294 real customers as a galaxy of ten types, floating higher the more likely they said yes. It sets the
      scene.
   2. Shows each type as 100 dots. The yes-rate runs from 5 to 55 in 100, so some types say yes about 10 times as
      often as others.
   3. Adds AI personas that give reasons why a likely customer says no (mostly "money right now"). These are labelled
      as not the customers' own words.
   4. Adds a simulated channel comparison (app push and SMS beat email and phone) and groups the refusal reasons into
      themes. Everything is labelled synthetic.
   5. Shows 200 simulated futures to judge how robust the channel lead is, with an "offer builder". It also adds "Whom
      to contact", a real-model list of who is worth contacting at a given value per yes.
   6. Tests the algorithm on 2010, a year no model saw. Overall level passed; ranking and type order missed. It also
      explains what the AI layer adds.
   7. Explains what is real, synthetic or AI, lists every number with its source file, and gives how it was built, a
      fairness test and the limits.
3. - Chapter 1's opening line says "The bright ones did" say yes. Only the later "Tested once in 2010" paragraph, with
     the pass and misses, appears before any context for it. It is odd to meet a verdict in chapter 1.
   - Chapter 5 is two things in one: the 200-futures chart and "Whom to contact". The "Whom to contact" part doesn't
     match the chapter title "What would my offer do?" and feels bolted on. The "Don't contact" results for 7 of 10
     types are puzzling when they sit next to a simulation that ranks channels.
   - Chapter 6 is dense. It has pass/miss jargon, rank correlation, bars and the AI layer, all in one chapter.
   - The "Missing-data group" is never explained.
   - Chapter 7's fairness test (the single-to-married shift, the 34% false-hit chance) is a side topic. It is the most
     removable part of the story.
   - Chapter 4 could be folded into chapter 5, since both give the same synthetic channel comparison. If I had to
     remove a whole chapter, I would remove 4 (or merge it into 5). Chapter 7 is useful as an appendix but could move
     out of the main sequence.
4. "It's an interactive story built on a real Portuguese bank's 2008-10 phone campaign. Customers fall into ten types,
   and the yes-rate runs from 5 to 55 in 100. An AI then plays each customer and gives reasons for saying no, mostly
   'I need the cash now' and 'I don't want it locked away'. A simulation compares app, SMS, email and phone, and the
   page is open about that part being made up. The honest twist is the 2010 test. The model got the overall level
   about right (45% against 52%) but failed at ranking customers. The next step is a real pilot to check whether the
   AI's reasons match real ones." I would add that it is unusually candid about what is real, simulated or AI.
5. I would press 5. In the chapter bar, the active chapter shows its number and its full title in a yellow pill, and
   the others show only bare numbers. In the chapter 5 screenshot, the pill reads "5 What would my offer do?".
   Without already being on chapter 5, I could not have known from the bar which number to press. The inactive
   numbers carry no titles, so I could only guess, or find the title in the "next chapter" link at the end of
   chapter 4. That is how I knew it was 5: chapter 4's closing link says "Chapter 5: What would my offer do?". The bar
   alone does not tell me.

## Reader 3: claude-opus, prompt sha256 430570abc1cf, 2026-12-19

1. A model trained on a bank's past customers can tell you which kinds of people tend to say yes, but not why a likely
   customer still says no. AI personas add the "why", a simulation tests channels and offers, and a one-time test on
   2010 showed the model got the overall level right but not the ranking.
2. - Ch 1 (Who are the customers?): sets the scene. 31,294 real customers of a Portuguese bank fall into ten types
     with very different yes-rates. It also gives away the 2010 result early (1 pass, 2 misses).
   - Ch 2 (Who says yes?): the same ten types shown as 100 figures each. The gap is large: 5 in 100 for older manual
     workers against 55 in 100 for previous responders. It then says the data can't explain why people say no.
   - Ch 3 (Why do they say no?): AI personas of four real customers per type answer a scripted call in their own
     words. The main reason given is "money right now" (89% of 91 refusals). The page labels this clearly as AI, not
     the customers' words.
   - Ch 4 (Which channel reaches them?): simulated data shows app push and SMS beat email and phone. For the picked
     type it also sorts the persona refusals into themes, each with an untested lever.
   - Ch 5 (What would my offer do?): 200 simulated futures show whether one channel's lead holds. A second part,
     "Whom to contact", uses real data and a value slider to give a contact or don't-contact call per type.
   - Ch 6 (Did the algorithm hold up?): the honest test. In 2010 the model predicted 45% yes against a real 52% (pass),
     but it missed on ranking (0.689 against a 0.70 bar) and on type order (0.19 against 0.8). The personas raise
     doubts almost as often when the model is right (78%) as when it is wrong (71%).
   - Ch 7 (What's real, what's synthetic?): separates the real, synthetic and AI layers, lists every number with its
     source file, adds a fairness test of the personas, and states the limits.
3. - The thread switches between three sources (real data, simulated channels, AI personas) every chapter or two. In
     chapters 4 and 5 all three appear on the same screen, under three different badges (Real, Synthetic, AI). I had
     to keep checking which numbers I could believe.
   - Chapter 4's simulated yes-rates (2.5% to 4.1%) don't match chapter 2's real rates (8 in 100 for married
     graduates). The page admits this, but it is jarring, and I could not see what the channel chart is worth if its
     levels are not real.
   - In chapter 5, "Whom to contact" says "Don't contact" for married graduates, right under a chart about the best
     channel to reach them. The two halves seem to pull against each other. That section also seems to belong in the
     trust chapter or in chapter 2 rather than under "What would my offer do?".
   - Chapter 3's 89% / 7% / 4% (across all types, 91 refusals) and chapter 4's 85% / 13% / 2% (this type, 708
     refusals) look like the same statistic with different numbers. It took me a while to see why they differ.
   - Chapter 6 is dense: rule-by-rule results, type by type, the AI layer, quotes, the 38% adjusted figure, and "Before
     2010" all on one page. "With the types" and "the ten types alone" are new comparisons I had to work out.
   - Chapter 7's last line says the next step is in chapter 6, which sends the reader backwards.
   - Could be removed: chapter 2 adds the least. It repeats chapter 1's ten types with the same numbers in a different
     chart. Folding its 10x headline and the "can't see why" turn into chapter 1 would lose almost nothing. Chapter 4
     is the next candidate, folded into chapter 5, since both use the same offer builder on the same simulated data.
4. "It's a story about a Portuguese bank's savings campaign. A model trained on 2008–09 sorts customers into ten types
   with very different yes-rates. Then local-model AI personas play real customers and explain why they'd say no,
   mostly 'I need the cash now'. A simulator, clearly labelled synthetic, compares channels and offers. The best part
   is the honesty: the model was locked and tested once on 2010 and passed only one of three rules. It got the overall
   rate roughly right but couldn't rank people or types. The author says so plainly, and the last chapter traces every
   number to a file. The weak spots: the synthetic channel numbers don't match the real ones, and it's dense. Mixing
   real, simulated and AI layers takes concentration."
5. I would press 5. But the bar itself did not tell me. In every screenshot the bar shows a full label only for the
   chapter you are on; every other chapter is a bare number (1 to 7). I only knew it was 5 because the 05
   screenshot's bar shows "5 What would my offer do?" when you are already there, and the link at the bottom of
   chapter 4 reads "Chapter 5: What would my offer do?". From any other chapter's bar alone, I would have had to guess
   or click through. Going by the other chapter titles, "offer" might also have sent me to 4 ("Which channel reaches
   them?"), which has its own "Build an offer" panel.

## Prompt (sha256 430570abc1cf...)

The prompt is in the scratch file this hash was taken from; its text is the paragraph above each reader's task: the
page text and the seven screenshots, then questions 1 to 5 as numbered in each reader's answers, word for word from
the skill for 1 to 4, plus "5. Look only at the chapter bar at the top of the screenshots. If you wanted the chapter
that answers 'What would my offer do?', which number would you press, and how did you know?"
