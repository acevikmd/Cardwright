# Getting started

This guide assumes no programming experience.

## 1. Install the skill

**claude.ai or the Claude desktop/mobile app**
1. Turn on code execution: *Settings → Capabilities* (on individual plans this
   is called "Create and edit files").
2. Download `cardwright-skill.zip` from the
   [releases page](https://github.com/acevikmd/cardwright/releases).
3. *Settings → Capabilities → Skills → Upload skill*, choose the zip.

**Claude Code**
```bash
claude plugin marketplace add acevikmd/cardwright
claude plugin install cardwright@cardwright
```

## 2. (Optional) Make a profile

Download one of the files in [`profiles/`](../profiles/), edit it in any text
editor, and save it as `cardwright.profile.md`. Attach it to the conversation
(or keep it in your Claude Code working folder). At minimum set the card
language and how you want decks named.

## 3. Make your first deck

Start a new conversation and attach:
- the lecture slides (PDF or PowerPoint),
- optionally your class notes,
- optionally past exam questions for this subject.

Then write, for example:

> Make Anki cards from this lecture. Deck name: Biochemistry::Lecture 05 - Glycolysis.

Claude extracts the text, weighs the lecture, writes the cards, checks them
and sends you:
- `….apkg`: double-click it (desktop) or open it with AnkiMobile / AnkiDroid;
- `cards.json`: **save it** next to your slides. It is your deck's registry;
  bring it (or an export of your deck) when you want corrections later.

Read the short report: it says how the lecture was weighed and lists anything
Claude was unsure about.

## 4. Correct cards later

Export the deck from Anki (*File → Export → Anki Deck Package*), attach it,
and say what is wrong:

> Card about GLUT2 is wrong, slide 14 says liver and pancreatic beta cells. Fix it without resetting my reviews.

Claude rebuilds the card under the same ID and tests the import on a copy of
your deck. After importing, open the corrected card once: the new text should
be there and the card should not be due again.

If you are told some cards carry the `cw-delete` tag: search `tag:cw-delete` in
Anki's browser, select all, delete.

## 5. Tips

- One lecture per conversation keeps quality high.
- Tell Claude when a card is "too much" or "exactly right": it applies your
  feedback to the rest of the lecture and can add it to your profile.
- Keep your slides, exams and profile out of public places. Cardwright's
  repository blocks them, but your own folders are your responsibility.
