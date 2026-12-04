# Changing cards the user already studies

## Scope
Do exactly what was asked. "Only tag them" means content is not touched.
"Check / review them" means: report the problems in the chat first and fix
only when the user asks. Never touch other notes, note types or deck options.

If the user asks "is this too many?", do not answer from the slide alone:
read their class notes and past exams for the subject, weigh the lecture
(`methodology.md`), then answer.

Correct content **against the material**. Without the material, do not change
facts; only improve wording, and say so.

## Get the current state
The user may have edited cards in Anki since the last package. The current
state is their deck, not your memory.
- If they sent a package: `cw inspect their.apkg --out current.json`. Notes of
  other note types are listed under `foreign` (read-only; use them for
  duplicate checks).
- If they did not and you do not know the exact current content of a card you
  must change, ask for the deck's .apkg (Anki: File → Export → "Anki Deck
  Package", **with** scheduling is fine, it is only read). Do not guess.
- If their cards.json and their package disagree, the package wins; update
  cards.json to match.

## Make the change
Edit cards.json, keep every GUID, keep the deck's current tags (including
`leech` and `marked`), then `cw check` and `cw build`.

## Prove it before delivering (mandatory)
`cw simulate new.apkg --base their.apkg` imports the new package into a copy
of their deck in a temporary folder and checks:
- corrected notes are **updated**, not new;
- `conflicting` is 0 (otherwise a note's type changed, see below);
- `not_updated` is 0 (otherwise their deck's copy is as new as or newer than
  the package, e.g. edited in Anki after you read it: inspect again);
- the note count grows only by the notes you added;
- review history (revlog) and intervals did not change.
Deliver only when it reports OK. Without the `anki` library, say that the
simulation could not run.

## What an .apkg cannot do, and what to tell the user
- **Delete:** mark the note `"delete": true`; it ships with the delete tag
  (`cw-delete`). The user searches `tag:cw-delete` in Anki's browser and
  deletes. When merging two notes, keep the one with more reviews. If the user
  has not imported the earlier package yet, simply leave the note out.
- **Move to another deck:** existing cards stay in their deck on import. The
  user moves them in the browser (select → Change Deck); history is kept.
  Give them the list.
- **Change note type** (basic ↔ cloze): the same GUID with another type is
  skipped without an error (`conflicting`). Try to fix it within the same
  type first. If the type really must change: on desktop Anki the user can use
  Browse → Notes → Change Note Type (history kept); otherwise ship the old note
  with the delete tag and a new note with a new GUID, and warn that the new
  one starts without history.
- **Remove tags:** an import replaces a note's tags with the package's tags,
  so always carry the current tags over. If a tag was renamed, tell the user
  to use "Clear Unused Tags" in the browser sidebar afterwards.
- **Empty cards:** when cloze numbers shrink, leftover cards become empty;
  the user removes them with Tools → Empty Cards.

## Tell the user (short)
What changed (fixed, split, added, sent for deletion); the `tag:cw-delete`
step if any; on the first update: "after importing, open one corrected card
and check that the new text is there and the card is not due again".

## Installing a package
Desktop: double-click the .apkg (or File → Import). AnkiMobile: save it to
Files, long-press → Share → AnkiMobile. AnkiDroid: open the file with
AnkiDroid. Importing never removes reviews already done.
