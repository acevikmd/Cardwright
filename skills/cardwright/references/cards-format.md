# cards.json, decks, tags and GUIDs

## The file
One file per lecture. It is both the input to the builder and the user's
**registry**: kept next to their material, it is what makes later
corrections safe.

```json
{
  "cardwright": 1,
  "deck": "Medicine::Histology::Lecture 01 - Cell Junctions",
  "notes": [
    {
      "guid": "f3Kp#2xQ@a",
      "type": "basic",
      "front": "Which plaque protein anchors desmosomes to intermediate filaments?",
      "back": "Desmoplakin",
      "tags": [],
      "source": {"file": "lecture01.pdf", "page": 7, "quote": "desmoplakin anchors them to intermediate filaments"}
    },
    {
      "guid": "Q9r!m0Zt1b",
      "type": "cloze",
      "text": "Each connexon is made of {{c1::six}} connexins.",
      "extra": "",
      "source": {"file": "lecture01.pdf", "page": 9, "quote": "Each connexon is made of six connexins."}
    }
  ]
}
```

| Field | Meaning |
|---|---|
| `cardwright` | format version, always `1` |
| `deck` | full deck name for every note in the file |
| `notes[].guid` | stable ID; `cw ids` fills it in for new notes, never edit it |
| `notes[].type` | `basic` (front/back) or `cloze` (text/extra) |
| `notes[].tags` | list of tags, no spaces inside a tag |
| `notes[].source` | `file` (relative to cards.json), `page` (unit number from `cw extract`), `quote` (short, verbatim) |
| `notes[].deck` | optional: a different deck for this note |
| `notes[].media` | optional: image files (next to cards.json) used in the fields |
| `notes[].delete` | optional `true`: ship the note with the delete tag (see updating.md) |

The `source` is not shown on the card; the package keeps it in a hidden
`Source` field (file and page) so the user can trace a card in Anki's browser.
The quote should be the shortest exact phrase that supports the answer
(roughly 4–20 words), copied from the extracted text.

## Decks
- Pattern: `Subject::Lecture NN - Title` by default, or the profile's pattern
  (for example `Year 1::Block 2::Anatomy::Lecture 03 - Locomotor System 3`).
  `NN` is two digits; the title uses the course's own wording, without file
  numbers or extensions, and never contains `::`.
- If the user already has a deck for this lecture, use its name exactly.
- All cards from one lecture go to the same, lowest-level deck. Practical
  sessions with their own material get their own deck.
- Deck IDs are derived from the name, so the same name always lands in the
  same deck.

## Tags
Keep tags minimal; the deck already says subject and lecture.
- Priority tag (default `past-exam`, set in the profile): only on facts that
  were a correct answer or stem in a past exam.
- Delete tag (default `cw-delete`): added automatically to notes with
  `"delete": true`.
- Never remove Anki's `leech` or `marked`; when you rebuild a note from
  cards.json, keep the tags the user's current deck has.

## GUIDs: the one thing that must not go wrong
- Created once, kept forever. Anki recognises a corrected card by its GUID
  and note type; same GUID = update with history kept; new GUID = a new card
  and the old one stays behind with its history.
- New notes: leave `guid` out and run `cw ids cards.json`. GUIDs are random
  on purpose; never derive them from the content.
- Existing notes: keep the GUID from cards.json or from `cw inspect` exactly.
- Splitting a card: the first part keeps the old GUID, the others get new
  ones; the priority tag stays only on the part carrying the past-exam fact.
- Note types (`Cardwright Basic`, `Cardwright Cloze`) have fixed IDs and
  field names. Never rename them; a renamed or re-fielded note type makes
  Anki create a new one and updates stop working.
