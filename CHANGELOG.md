# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-04

First public release.

### Added
- `cardwright` Agent Skill: exam-focused card methodology (weighing a lecture,
  information types, past-exam priority, worked decision records), card-writing
  rules, a three-part review with a blind check, and a safe workflow for
  updating decks the learner already studies.
- `cards.json` format: one editable file per lecture with GUIDs, tags and a
  verbatim source quote for every card.
- `cw` command-line tools: `extract` (PDF, PPTX with speaker notes, DOCX, TXT,
  Markdown; chunk plans for large files), `ids`, `lint`, `sources`, `dupes`,
  `check`, `questions`, `build` (.apkg), `export` (TSV/CSV with GUID column),
  `inspect` (existing deck → cards.json) and `simulate` (prove an update keeps
  review history).
- Fixed note types `Cardwright Basic` and `Cardwright Cloze` with a hidden
  `Source` field and highlighted cloze answers.
- Profiles (`cardwright.profile.md`) for language, deck naming, tags, limits
  and personal rules; example profiles for general use, medicine (English)
  and medicine (Turkish).
- Guides for medical courses and for writing cards in Turkish.
- Example decks in English and Turkish, built and verified in CI.
- Claude Code plugin marketplace manifest and a release workflow that builds
  the claude.ai upload zip.
- Repository guard that blocks course material, Anki collections, personal
  profiles, e-mail addresses and secrets from being committed.
