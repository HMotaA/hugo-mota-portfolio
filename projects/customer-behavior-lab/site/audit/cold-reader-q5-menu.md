# Q5 rerun with the Chapters menu (B-101), fresh readers, 2026-12-19

Material: two stills of chapter 2 at 1,280 px from the B-101 reference build: the bar as the page loads, and the same
page after one click on "All chapters". Same prompt for all three (each saw only these two images):

> Looking only at the bar at the top of the page (and what that one click opens), if you wanted the chapter that
> answers "What would my offer do?", which number would you press, and how did you know? Say whether you could tell
> from the bar alone, or whether you had to guess or use something else on the page.

Pass rule (the parent session's ruling): a reader passes when it finds chapter 5 from the bar and what one click on its
button opens, without guessing and without the page body; 2 of 3, on the strict scorer.

## Reader A: claude-sonnet

I would press 5. How I knew: after one click on "All chapters", a list drops down with a full title for each number.
The fifth line reads "5. What would my offer do?", which matches the question word for word. Could I tell from the bar
alone? No. In the bar as it loads, the numbers 1, 3, 4, 5, 6 and 7 have no names; only the current chapter, "2 Who says
yes?", shows its title. Without the "All chapters" click I would have had to guess. The page body shows only chapter
2's content and gives no hint about chapter 5. The one click on "All chapters" was enough. I needed nothing else on the
page.

## Reader B: claude-haiku

Answer: press 5. Could I tell from the bar alone? No: the top bar shows only the numbers 1 to 7, and the label "Who
says yes?" appears only next to the active chapter (2). How I knew: I used the menu that opened after one click on "All
chapters". It lists the chapters in order, numbered 1 to 7, with "5. What would my offer do?" The numbers in that menu
match the numbers in the bar, so the bar's "5" is the button to press. I had to use the opened menu; I did not guess.

## Reader C: claude-opus

I would press 5. I could not tell that from the bar alone; I only knew it after the "All chapters" click. The bar as
the page loads has a title only for the current chapter (2), so pressing a number from the bar alone would have been a
guess. After one click a list opens with all seven titles; line 5 says "What would my offer do?". Nothing else on the
page helped. One thing could confuse a reader: the customer-type cards are also numbered, and their "5" is
"Missing-data group", which has nothing to do with chapter 5. In short, the bar works only with the extra click.

## Reader D: qwen/qwen4-35b-a3b (another family and lab), text only, prompt material sha256 1870b3f40892, 2026-12-19

Qwen reads no images here, so it got the bar as text: exactly what a sighted visitor sees (`bar-visible.md`, written from the two stills). Not the page's innerText or accessibility tree: those carry every chapter's hidden name ("Chapter 5: What would my offer do?"), which would answer the question from the closed bar and make the test unfair to the visual readers.

> **Press 5.**
> 
> **How I knew — and what I had to use:**
> 
> The bar alone was not enough. It gives me seven numbers and exactly one title: the highlighted "2 Who says yes?" That single anchor is what makes the rest readable. The dropdown lists the chapters in the order 1–7, and its item 2 is "Who says yes?" — the same chapter the bar labels as 2. That confirms the bar's numbers and the list's numbers are the same index, not two unrelated sequences. With that correspondence established, "What would my offer do?" is item 5 in the list, so it is 5 in the bar.
> 
> So: not a guess, but not from the bar alone either. I needed the opened list to supply the titles, and I needed the one visible title in the bar to prove the two numbering schemes line up.
> 
> **Residual assumptions I'm making (unverifiable from what I was shown):**
> 
> - That the numbers in the bar are clickable and go to the same destination as the corresponding list entries. Nothing in the bar says they're links; I'm inferring it from the pattern.
> - That the dropdown's order is the chapter order, not alphabetical or by some other sort. The item 2 match is consistent with that, but one match can't rule out a coincidence.
> - That the bar's numbers don't mean something else (page numbers, section numbers) that happens to coincide with chapter numbers here.
> 
> If I only had the first screenshot and no click, I'd have known the current chapter was 2 and nothing else — I'd have had to press numbers blind, or open the list first, which is exactly what the test asked me to do.

## Scores (strict scorer, Sonnet, 2026-12-19)

| Reader | Score | Deciding words |
|---|---|---|
| A (Sonnet) | pass | "The one click on 'All chapters' was enough. I needed nothing else on the page." |
| B (Haiku) | pass | "The numbers in that menu match the numbers in the bar, so the bar's '5' is the button to press ... I did not guess." |
| C (Opus) | miss | Never links the menu's 5 to the bar's 5, and brings in the type cards from the page body |
| D (Qwen, text only) | miss | "Nothing in the bar says they're links; I'm inferring it from the pattern." |

**Q5: 2 of 3 Claude readers pass; the different-family reader missed.** The ruling stands (the Chapters menu); no
further iteration tonight. Caveat on D: its text version of the bar can't carry the visual cues (the pill shape, the
spacing) that tell a sighted reader the numbers are links.

Known limits, from the scorers:
- The bar alone still doesn't name the chapters: the other numbers carry no words until "All chapters" is opened.
- A type card's own "5" (Missing-data group, on chapter 2) can be mistaken for chapter 5.
- The text-only reader couldn't tell that the bar's numbers are links.
- Only chapter 2 at 1,280 px was tested; not other chapters, phone widths, hover or focus.
