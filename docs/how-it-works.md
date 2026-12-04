# How it works

## Two halves: judgement and mechanics

Deciding *what* deserves a card is a judgement call that depends on the
subject, the lecturer and the exam. That part lives in plain-English Markdown
(`skills/cardwright/references/`), which Claude reads and contributors can
edit without code.

Everything that must be exactly right every time (IDs, note types, packaging,
checks) lives in small, tested Python tools. The model writes `cards.json`; the
tools never improvise.

## Why GUIDs are random and permanent

Anki decides whether an imported note is an update by its GUID (and note
type). Many generators compute the GUID from the card's text; then any
correction yields a new GUID, so Anki imports a second card and the old card
keeps the review history. Cardwright assigns a random GUID once (`cw ids`),
stores it in `cards.json`, and never derives it from content. The note types
`Cardwright Basic` and `Cardwright Cloze` have fixed IDs and field names for
the same reason.

`cw simulate` imports a package into a temporary copy of your deck and checks
that corrected notes were updated, nothing conflicted, and no review history
or interval changed. It also catches a subtle case: Anki only applies an
update if the package's copy is *newer* than the deck's, so a card edited in
Anki after the package was built would silently keep its old text.

## Three layers against unfaithful cards

1. **Quote check (mechanical).** Each card stores a short verbatim quote and
   the page it came from. `cw sources` extracts the text and verifies the quote
   is there (exact after normalising case, spacing, quotes and hyphenation;
   near matches are flagged). A card whose quote is not found is not
   supported by the material.
2. **Blind check (independent).** A separate helper gets the material and
   `cw questions` output, but not the answers, and answers each card from the
   material. Disagreements send the card back to the source.
3. **Science check.** Reviewers look for cards that are correct to the slide
   but scientifically wrong or over-generalised; the card follows the material
   (the exam does) and adds a one-line "Current sources: ..." note.

None of these proves a card is correct; together they make silent errors much
less likely, and every disagreement is reported rather than hidden.

## Exam focus

The methodology asks Claude to weigh a lecture before writing: how the
subject examines, how many questions the topic gets, what the lecturer
stressed, and how the slide presents each fact. Facts asked in past exams are
always carded and tagged; trivia, history and mechanisms are left out by
design. The aim is the smallest deck that gets the exam questions right.

## Why a skill and not an app

A skill runs inside Claude, which already reads PDFs and images and can reason
about what matters. No API key, server or account is needed, and anyone can
read and change the method. The `cw` tools also work on their own, e.g. to
check or package cards written by hand.
