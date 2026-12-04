# Writing cards

## One question
- The front asks **one** question that wants **one kind** of answer. "Where
  and on which day does it form?" is two questions even with one question mark.
  "What is X and where is it found?" is two cards, or one card after dropping
  the half that would not discriminate in an exam.
- The back is only the answer to that question, 1–2 lines.
- Parentheses are only for a plain-language gloss of a term. A second
  examinable fact never hides in a parenthesis or an added sentence: it gets
  its own card or it goes. (Giving away another card's answer in a
  parenthesis is the most common real-world error; `cw lint` looks for it.)
- Two exceptions: (1) 2–3 short facts that the exam asks together, as a cloze
  with the *same* number; (2) a contrast pair asked as one question
  ("cortex vs medulla"), with an answer of at most two short parts.

## Phrasing
- Short and directional: "Which X is Y?", "Where is X found?". Example:
  "Which GLUT mediates insulin-dependent glucose uptake?" → "GLUT4".
- Build the card in the direction the exam asks. If the subject swaps pairs,
  the card separates the pair; if it asks for the exception, the card asks for
  the exception.
- A series gets one card per member (GLUT2, GLUT4, GLUT5), not one list card.
- "All / only some" patterns: ask for the small, distinguishing group ("Which
  structures occur in only some synovial joints?" → "menisci, articular discs,
  labrum"). The large group becomes a card only if it has 4 or fewer items.
  "Except / does not contain / only": ask for the exception directly.
- No list of more than 4 items on one card or in one cloze sentence: card the
  distinguishing item, drop the obvious ones, or split into meaningful groups
  of 2–3.
- The same fact is never asked on two cards, and no card shows another card's
  answer. Merge or rewrite.
- Do not copy slide sentences. Rewrite so the card is short, clear and
  understandable without the slide. Keep scientific terms and numbers exactly
  as in the material.
- Never drop words that change meaning: always, usually, most common, least,
  first, except, only, rarely, never.
- **Plain language.** Keep the term the exam uses; the first time a difficult
  term appears in a card, add a plain gloss in parentheses: "anastomosis
  (a connection between vessels)". Do not gloss words the learner certainly
  knows. Do not carry over compressed slide shorthand or unexplained
  analogies; write a full sentence with a clear subject and verb. Simplify
  without changing the fact. Test: *would the learner understand this answer
  with the slide closed, on first reading, without a dictionary?*
- **Material vs science.** If the material contradicts current knowledge,
  the card follows the material (the exam comes from it) and the end of the
  back (or the cloze Extra field) gets one short sentence: "Current sources:
  ...". If you are not sure there is a contradiction, add nothing and tell the
  user.

## Basic or cloze
- Default is basic (question → answer). Cloze is for a short, exact term,
  number or a small group of facts.
- Parts of one answer share one number (2–3 short facts at most).
  Wrong: `cervical {{c1::8}}, thoracic {{c2::12}}, lumbar {{c3::5}}`.
  Right: all three as `c1`.
- Independent facts are separate notes, even if they share a sentence
  (red cell lifespan and platelet lifespan are two notes).
- The visible text must not give the answer away through a number, a
  comparison or another hint.

## Images
Not a default. Use one only when the user asks, or when an image on the back
gives useful context to a memorisation card. Take images only from the user's
own material (render the page, crop if needed), never from the internet, and
never an unreadable one. Default placement is the back; an image on the front
only if the user asks. Hiding labels (image occlusion) is only worth trying
when the labels are real text in the PDF and their positions are reliable.
File names must be unique across the whole collection, e.g.
`physio-l03-p12-a1b2c3.png` (subject, lecture, page, short hash): Anki keeps
all media in one folder, so a generic `image1.png` overwrites another card's
image.

## Formatting in cards.json
Write plain text. The builder escapes `<`, `>` and `&`, so `pH < 7` is fine.
Allowed tags: `<b> <i> <u> <em> <strong> <sub> <sup> <br> <code>` and
`<img src="file.png">` (the file listed in the note's `media`). A newline
becomes a line break. Do not write HTML entities such as `&lt;`.
