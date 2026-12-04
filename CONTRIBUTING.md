# Contributing to Cardwright

Thank you for helping! You do not need to be an experienced programmer:
many of the most useful contributions are Markdown.

## Ways to help

| You are... | You could... |
|---|---|
| a student who uses Anki | report a bad card pattern, share a (de-identified) decision record, improve a guide |
| fluent in a language | write `skills/cardwright/references/languages/<code>.md` |
| studying a specific field | write or improve `references/domains/<field>.md` |
| comfortable with Python | add a lint rule, improve extraction, fix a bug |
| good at explaining | improve `docs/` and the README |

Look for issues labelled **good first issue** or **help wanted**.

## Ground rules

1. **No private material.** Never commit real slides, handouts, exam
   questions, Anki collections, class notes or anything identifying a person.
   Examples must be original or openly licensed (e.g. CC BY), with the license
   stated. CI blocks PDF, PowerPoint, Word and Anki files.
2. **Do not break progress safety.** The note type IDs, names and field names
   in `apkg.py` and the GUID rules must not change; if they changed, every
   user's next update would create duplicates. Changes there need a test in
   `tests/test_anki_roundtrip.py`.
3. **No invented claims.** Do not add performance numbers, user counts or
   benchmark results to docs without a reproducible source.
4. **Methodology changes need reasons.** When you change what the skill
   considers worth a card, explain why in the PR, ideally with a worked
   example in the style of `references/methodology.md`.

## Development setup

```bash
git clone https://github.com/<you>/cardwright
cd cardwright
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest -q
ruff check .
python tools/check_repo_hygiene.py
```

Optional: `pip install pre-commit && pre-commit install` runs the privacy guard
and ruff before every commit.

Try your change on the examples:

```bash
cw check examples/cell-junctions/cards.json
cw build examples/cell-junctions/cards.json --out /tmp/test.apkg
cw simulate /tmp/test.apkg
```

## Project layout

```text
skills/cardwright/SKILL.md          the skill Claude reads first (keep it short)
skills/cardwright/references/       methodology and guides, loaded when needed
skills/cardwright/scripts/cw.py     entry point for the tools
skills/cardwright/scripts/cardwright/  the Python package (stdlib-first)
tests/                              pytest suite (Anki round-trip tests use the real anki library)
examples/                           sample sources + cards.json, verified in CI
profiles/                           example profiles
tools/check_repo_hygiene.py         privacy and secrets guard
```

Code guidelines:
- Standard library first. `genanki`, `pypdf` and `anki` are optional and
  imported lazily, so the skill keeps working where packages cannot be installed.
- Every new lint rule gets a code (`E0xx` error, `W0xx` warning), a test, and
  a row in `references/checks.md`.
- Keep `SKILL.md` under 200 lines and its description under 200 characters
  (a test enforces both).

## Pull requests

- One topic per PR. Fill in the template.
- Add an entry under *Unreleased* in `CHANGELOG.md`.
- CI must pass (tests on Python 3.10–3.13, ruff, privacy guard).
- Be patient and kind in reviews; see the [Code of Conduct](CODE_OF_CONDUCT.md).

## Releasing (maintainers)

Bump the version in `pyproject.toml`, `.claude-plugin/plugin.json` and
`skills/cardwright/scripts/cardwright/__init__.py` (a test checks they match),
move *Unreleased* to the new version in the changelog, then tag `vX.Y.Z`. The
release workflow builds `cardwright-skill.zip` for claude.ai.
