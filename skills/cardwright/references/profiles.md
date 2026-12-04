# Profiles: personal settings and rules

A profile is a Markdown file named `cardwright.profile.md`. The tools look
for it next to cards.json, then in the current folder; `--profile PATH` points
to another one. It has two parts:

1. **Settings** in a TOML block between `+++` lines, read by the tools.
2. **Rules** in plain prose below it, read by Claude. They override this
   skill's defaults where they conflict (the hard rules in SKILL.md still
   apply).

```markdown
+++
language = "en"              # language the cards are written in
priority_tag = "past-exam"   # tag for facts asked in past exams
delete_tag = "cw-delete"     # tag that marks notes for deletion
allowed_tags = []            # extra tags you allow
restrict_tags = false        # warn about tags not listed above
max_answer_chars = 160       # longer answers get a warning
max_list_items = 4           # answers that look like longer lists get a warning
max_cloze_numbers = 3        # more cloze numbers per note get a warning
require_sources = false      # warn about cards without a source quote
+++

# My rules

- Deck pattern: `Year 2::Block 4::<Subject>::Lecture NN - <Title>`.
- My class notes mark the instructor's emphasis with ⭐; treat ⭐ facts as
  high priority.
- Pharmacology: always card the drug class, never brand names.

## Decisions I agreed with
- Cardiology lecture 3: dropped the history of the ECG; kept every lead
  placement because practical exams ask it.
```

## What belongs in a profile
- Card language and plain-language level.
- Deck naming pattern and the subject codes or names you use.
- How your class notes mark emphasis, exclusions or doubts (for example
  "[contradiction]" or "[unsure: ...]") and what to do with them.
- How each subject examines ("biostatistics only asks which test fits a
  scenario"), and which subjects never ask numbers.
- Where your past exams and existing cards.json files are kept.
- Worked decisions with their reasons (see the example in methodology.md):
  the best way to teach the next run your taste.

## What does not belong in a profile
Passwords, API keys, personal identifiers, or the content of private course
material. A profile is meant to be shareable; keep it free of anything you
would not post publicly. Keep your real profile out of public repositories
(`*.local.md` and `private/` are ignored by this project's `.gitignore`).

`profiles/` in the project repository has example profiles to start from.
