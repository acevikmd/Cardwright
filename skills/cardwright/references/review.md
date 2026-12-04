# Review before delivery (mandatory)

After writing, review all cards against the material and this skill in a
separate pass. Fix obvious problems without asking (split, merge, delete,
rewrite, add what is missing). Ask the user only about cards you cannot
decide; never send the whole deck for approval.

## 1. Weight pass (first)
Look at the cards as a set. Do most come from the lecture's core? For each
card ask: *in this subject's exam, would this fact get a question right?* If
the honest answer is "probably not", remove it. Is the count proportional to
the questions this lecture gets?

## 2. Accuracy and writing pass
- Does the card match the material? Is it understandable without the slide?
  Is the language plain?
- Is it also scientifically correct? Matching the slide is not enough.
  Especially for cards from diagrams, tables and figures in another language:
  does a broad category word ("reproductive tract", "urinary tract") turn the
  card into a false generalisation? Narrow it to what the material clearly
  means; if you cannot tell what it means, drop the card and ask the user.
- One question, one kind of answer? A second fact hiding on the back or in a
  parenthesis?
- Same fact on two cards? A card showing another card's answer? Visible text
  giving the answer away?
- A mechanism, process-flow or visual-recognition card left over? A list of
  more than 4 items? A meaning-changing word dropped?
- If past exams exist: go through them one by one. For each question whose
  fact is in the material, is there a card that asks that fact directly (a
  parenthesis does not count)? Is the priority tag only on facts that were a
  correct answer or stem?
- Run `cw check cards.json` and act on its output (`checks.md`).

## 3. Blind check
If you can start a separate helper (sub-agent), do it; the helper must **not
see the answers**.

1. Write the questions into their own file: the front of each basic card, and
   the cloze text with the deletions blanked. Keep the answers elsewhere and
   do not mention them.
2. Give the helper only the material (and class notes, if any) and that
   questions file. It must also look at image-only pages.
3. Ask it, for every card:
   - its answer from the material, and the page/slide it relies on;
   - whether the answer can be guessed from the question alone;
   - cards that cannot be answered from the material;
   - cards that look scientifically wrong or over-general, independent of the
     material;
   - cards that are a two-option coin flip (increases/decreases, inside/outside,
     alpha/beta);
   - questions that give away another card's answer.
4. Compare. If its answer disagrees with your back, go back to the material and
   fix the card; if it still disagrees after a second look, drop the card.
5. Every issue the helper raises is either fixed or explained in one line in
   the delivery report. Nothing is silently ignored.

If no helper is available, do the same check yourself without looking at the
backs, and say in the report that the blind check was done by the author.
