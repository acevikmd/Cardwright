# Security and privacy

## Reporting a vulnerability

Please **do not open a public issue** for security problems. Use GitHub's
private reporting instead: *Security → Report a vulnerability* on this
repository. You will get an answer within 7 days. Please include steps to
reproduce and the version you used.

Examples of what to report: a crafted `.apkg`, `.pptx`, `.docx` or
`cards.json` that makes the tools read or write files outside the working
folder, run code, or hang; any way the tools could send data off the machine.

## What the tools do with your data

- The `cw` tools work only on local files. They make **no network requests**
  and need **no API keys or accounts**.
- `cw inspect` and `cw simulate` open your Anki package in a temporary folder
  that is deleted afterwards. Your own files are only read.
- What Claude itself does with files you share depends on the Claude product
  and your settings, not on this project.

## Keeping private material out of public repositories

Lecture slides, handouts and exam questions usually belong to their authors or
your institution, and your Anki collection and class notes are personal. This
repository protects against accidents:

- `.gitignore` excludes PDF, PowerPoint, Word, Anki packages, TSV/CSV exports,
  `cardwright.profile.md`, `*.local.md` and the folders `private/`, `input/`,
  `work/` and `materials/`.
- `tools/check_repo_hygiene.py` runs in CI (and optionally as a pre-commit
  hook) and fails if such files, files over 1 MB, e-mail addresses or
  anything that looks like an API key or private key are committed.
- CI also runs a gitleaks secret scan.

If you fork Cardwright to keep your own decks or profile in git, make that
repository **private**.

If you notice that private material was committed here, report it privately as
above. We will remove it and rewrite history if needed.
