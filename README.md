# Cardwright

**Turn lecture slides into Anki cards you can trust, and fix them later without losing your progress.**

Cardwright is an open-source [Agent Skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview)
for Claude, plus a small set of command-line tools. Claude reads your slides,
handouts and class notes, decides what is worth memorising for *your* exam, and writes
short one-question cards. The tools then check every card against the source,
catch common card-writing mistakes, and package the deck for Anki with IDs that never change.

It grew out of a medical student's daily study workflow and is built for
memorisation-heavy, exam-driven courses (medicine, dentistry, pharmacy,
nursing, law, ...), in any language.

[![CI](https://github.com/acevikmd/cardwright/actions/workflows/ci.yml/badge.svg)](https://github.com/acevikmd/cardwright/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

---

## The problem

AI flashcard generators are easy to find. Using them for real exam preparation
is harder:

- **Invented or distorted facts.** One pass of a language model can add
  "facts" that are not in your material, or generalise a slide into something
  false.
- **Too many cards.** Every sentence on a slide becomes a card, and your daily
  reviews grow faster than your time.
- **Overloaded cards.** Two questions in one, answers hidden in parentheses,
  lists of eight items. These are the cards you keep failing.
- **Corrections destroy progress.** Most generators give each card an ID
  derived from its text. Fix a typo and Anki sees a *new* card: you get a
  duplicate, or you lose the review history of the old one.

## What Cardwright does differently

| | |
|---|---|
| **Source-faithful** | Every card carries a short verbatim quote and the page it came from. `cw sources` checks mechanically that the quote is really in your file. A separate *blind check* has a helper answer each card from the material without seeing the answer. |
| **Exam-focused** | Before writing, Claude weighs the lecture: how the subject examines, how many questions the topic gets, what the lecturer stressed, what past exams asked. Facts from past exams are always carded and tagged. Trivia is left out on purpose. |
| **Minimum information, enforced** | One question per card, short answers, no list cards, no answer leaking from one card into another. `cw lint` catches what code can catch; the review pass catches the rest. |
| **Progress-safe updates** | Cards get a random, permanent GUID. Corrections are imported as *updates*, so your reviews and intervals stay. `cw simulate` proves it on a copy of your deck before you import. |
| **Works with what you have** | Input: PDF, PowerPoint, Word, text, Markdown. Output: `.apkg`, or TSV/CSV with GUIDs. Basic and cloze cards. Any card language. |
| **Private by default** | Nothing is uploaded anywhere by the tools. No API keys. The repository blocks slides, decks and secrets from being committed. |

### How it compares

| | Cardwright | Typical AI card generators | Anki MCP servers |
|---|---|---|---|
| Writes cards from your material | ✅ | ✅ | ❌ (they move cards in and out of Anki) |
| Checks each card against the source | ✅ quote check + blind check | ❌ | ❌ |
| Prioritises by past exams | ✅ | ❌ | ❌ |
| Lints for overloaded / leaking cards | ✅ | rarely | ❌ |
| Updates cards without losing history | ✅ stable GUIDs + simulation | usually ❌ | ✅ (edits in place, needs Anki running) |
| Needs Anki running / an API key | ❌ / ❌ | varies | ✅ / — |

Cardwright complements Anki MCP servers rather than replacing them: it is the
quality pipeline, they are the transport.

---

## Install

You need Claude with Skills: Claude Code, or claude.ai / the Claude apps with
code execution turned on.

**Claude Code (plugin marketplace)**

```bash
claude plugin marketplace add acevikmd/cardwright
claude plugin install cardwright@cardwright
```

**Claude Code (manual)**: copy `skills/cardwright/` to `~/.claude/skills/cardwright/`.

**claude.ai**: download `cardwright-skill.zip` from the
[latest release](https://github.com/acevikmd/cardwright/releases), then upload it under
*Settings → Capabilities → Skills*. Code execution must be enabled.

**Command-line tools only** (Python 3.10+):

```bash
pip install "cardwright[all] @ git+https://github.com/acevikmd/cardwright"
cw --help
```

The tools also run straight from the skill folder with `python scripts/cw.py`,
using only Python's standard library for everything except building `.apkg`
(`genanki`), reading PDFs (`pypdf` or `pdftotext`) and update simulation (`anki`).

## Use

Talk to Claude as you would to a study partner:

> Make Anki cards from this lecture. *(attach the slides, optionally your class notes and past exam questions)*

> Here is my deck (.apkg). Card 12 is wrong according to slide 7; fix it without resetting my reviews.

> These are the questions I got wrong in my mock exam. Make cards for the facts I'm missing.

What you get back:

- an `.apkg` file to double-click (or a `.tsv` for Anki's text import);
- `cards.json`, your editable registry of the deck. Keep it, because it makes
  later fixes safe;
- a short report: how many cards, how the lecture was weighed, what the
  review and blind check changed, and anything uncertain.

### Personalise it

Put a `cardwright.profile.md` in your working folder: card language, deck
naming, tag names, answer-length limits, and your own rules in plain words
("biostatistics only asks which test fits a scenario", "my notes mark exam hints with ⭐").
Start from [`profiles/`](profiles/). Your profile is ignored by git.

### The tools

```text
cw extract  slides.pdf --plan        page/slide sizes and chunk plan for large files
cw extract  slides.pdf --out s.md    page-numbered text for Claude to read
cw ids      cards.json               give new cards a permanent random GUID
cw check    cards.json               lint + source quotes + duplicates
cw questions cards.json --out q.md   questions without answers, for the blind check
cw build    cards.json               → cards.apkg
cw export   cards.json --format tsv  → cards.tsv (no dependencies)
cw inspect  my-deck.apkg --out c.json  existing deck → cards.json (GUIDs kept)
cw simulate new.apkg --base my-deck.apkg  prove an update keeps your history
```

See [`docs/`](docs/) for the full guide and
[`examples/`](examples/) for complete sample decks in English and Turkish.

---

## How it works

```text
 your material ──► cw extract ──► Claude weighs the lecture ──► cards.json
                                    (methodology, past exams)       │
                                                                    ▼
             .apkg / .tsv ◄── cw build ◄── review + blind check ◄── cw check
                                                                (lint, sources, dupes)
```

The judgement (what deserves a card) lives in
[`skills/cardwright/references/`](skills/cardwright/references/) as readable
Markdown. The mechanics (IDs, packaging, checks) live in tested Python. Each
side can be improved without breaking the other.

## Limitations

- Cardwright reduces errors; it does not eliminate them. Cards are study aids
  generated from *your* material: they inherit its errors and are not a
  medical or professional reference. Review cards that matter.
- The quote check proves a quote exists, not that the card interprets it
  correctly; that is what the blind check and your review are for.
- Image-only slides have no text to verify against; their cards rely on the
  blind check.
- An `.apkg` import cannot delete cards, move them between decks or change
  their type. Cardwright tags such cards and tells you the one-click step in Anki.
- Image occlusion is not implemented yet ([help wanted](CONTRIBUTING.md)).

## Contributing

Contributions of every size are welcome: a new lint rule, a writing guide for
your language, a subject guide (e.g. pharmacology, law), an example deck from
openly licensed material, or documentation. Start with
[CONTRIBUTING.md](CONTRIBUTING.md) and the issues labelled
[`good first issue`](https://github.com/acevikmd/cardwright/labels/good%20first%20issue).

Please never commit real slides, exam questions or your Anki collection;
see [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE). Example source texts in `examples/` are CC BY 4.0.
Cardwright is an independent project and is not affiliated with Anki or Anthropic.
