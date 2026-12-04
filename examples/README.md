# Examples

Each folder has a small source text and the `cards.json` Cardwright produced
from it. CI checks that every card's quote really is in the source and that
the cards pass `cw lint`. Build any of them yourself:

```bash
python skills/cardwright/scripts/cw.py check examples/cell-junctions/cards.json
python skills/cardwright/scripts/cw.py build examples/cell-junctions/cards.json --out cell-junctions.apkg
```

| Folder | Language | Shows |
|---|---|---|
| `cell-junctions/` | English | basic and cloze cards, a past-exam tag, a contrast card, source quotes |
| `hucre-baglantilari/` | Turkish | the same topic written in Turkish (`references/languages/tr.md`) |

## Decisions in `cell-junctions` (why some facts are *not* cards)

The source is written for these examples, so there are no past exams; the
`past-exam` tag on the pemphigus card is only there to show the format.

- **Not carded:** "From apical to basal: tight junction, adherens junction,
  desmosome." It is an order that follows from the structure once understood,
  and the individual junctions already have cards.
- **Not carded:** "Cadherin binding requires calcium." A general fact the
  learner already knows from cell biology; it rarely discriminates.
- **Not carded:** "In epithelia these intermediate filaments are keratins." A
  reasonable card if your exams ask filament types; left out here to keep the
  deck to its core.
- **Not carded:** hemidesmosome autoantigens BP180 / BP230. Too detailed for a
  first-year exam in most curricula; the blister-level contrast card carries
  the clinically important part.
- **One card, two facts?** The pemphigus vs pemphigoid card is the allowed
  exception: a contrast pair asked as one question, answer in two short parts.

## License

The example source texts and cards are original and licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Never add real
course slides, handouts or exam questions here: they belong to their authors
or institutions. CI blocks PDF, PowerPoint and Word files in this repository.
