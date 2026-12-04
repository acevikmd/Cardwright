#!/usr/bin/env python3
"""Stop private course material, Anki collections and secrets from being committed.

Runs in CI and as a pre-commit hook. Checks the files git would commit:
  * course material and Anki files (PDF, PowerPoint, Word, .apkg, ...) outside
    the small allow-listed test fixture folder;
  * personal profiles (cardwright.profile.md, *.local.md) and private folders;
  * files larger than 1 MB;
  * things that look like API keys, tokens or private keys;
  * e-mail addresses other than placeholder or no-reply ones.

Usage: python tools/check_repo_hygiene.py [FILES...]   (default: all tracked files)
"""

from __future__ import annotations

import os
import re
import subprocess
import sys

BLOCKED_EXT = {
    ".pdf", ".ppt", ".pptx", ".key", ".odp", ".doc", ".docx", ".odt", ".rtf",
    ".apkg", ".colpkg", ".anki2", ".anki21", ".anki21b", ".db", ".sqlite",
    ".mp3", ".m4a", ".wav", ".mp4", ".mov", ".zip",
}
ALLOWED_PREFIXES = ("tests/fixtures/",)
BLOCKED_NAMES = {"cardwright.profile.md", ".env"}
BLOCKED_PARTS = {"private", "input", "work", "materials"}
MAX_BYTES = 1_000_000
SECRET_PATTERNS = [
    (re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}"), "Anthropic API key"),
    (re.compile(r"sk-[A-Za-z0-9]{32,}"), "API key"),
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"), "GitHub token"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS key"),
    (re.compile(r"AIza[0-9A-Za-z_-]{35}"), "Google API key"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "private key"),
    (re.compile(r"xox[abpr]-[A-Za-z0-9-]{10,}"), "Slack token"),
]
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
EMAIL_OK = ("@users.noreply.github.com", "@example.com", "@example.org", "@noreply.anthropic.com",
            "noreply@", "@anthropic.com")
SKIP_CONTENT = {"tools/check_repo_hygiene.py", "tests/test_repo_hygiene.py"}


def tracked_files() -> list[str]:
    try:
        out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                             capture_output=True, text=True, check=True).stdout
        return [line for line in out.splitlines() if line]
    except (OSError, subprocess.CalledProcessError):
        files = []
        for root, dirs, names in os.walk("."):
            dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", ".venv", "venv")]
            files += [os.path.relpath(os.path.join(root, n)).replace(os.sep, "/") for n in names]
        return files


def check(paths: list[str]) -> list[str]:
    problems = []
    for path in paths:
        norm = path.replace(os.sep, "/")
        if not os.path.isfile(path):
            continue
        name = os.path.basename(norm)
        ext = os.path.splitext(name)[1].lower()
        allowed = norm.startswith(ALLOWED_PREFIXES)
        if ext in BLOCKED_EXT and not allowed:
            problems.append("%s: course material / Anki / archive files must not be committed" % norm)
        if name in BLOCKED_NAMES or name.endswith(".local.md"):
            problems.append("%s: personal profile or environment file" % norm)
        if set(norm.split("/")[:-1]) & BLOCKED_PARTS:
            problems.append("%s: inside a private working folder" % norm)
        if os.path.getsize(path) > MAX_BYTES:
            problems.append("%s: larger than 1 MB" % norm)
        if norm in SKIP_CONTENT or ext in BLOCKED_EXT:
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
        except (UnicodeDecodeError, OSError):
            continue
        for pattern, label in SECRET_PATTERNS:
            if pattern.search(text):
                problems.append("%s: looks like it contains a %s" % (norm, label))
        for email in set(EMAIL_RE.findall(text)):
            if not any(ok in email for ok in EMAIL_OK):
                problems.append("%s: contains an e-mail address (%s)" % (norm, email))
    return problems


def main(argv: list[str]) -> int:
    paths = argv or tracked_files()
    problems = check(paths)
    for p in problems:
        print("BLOCKED " + p)
    if problems:
        print("\nThese files look private or unsafe to publish. Remove them from the commit "
              "(git rm --cached FILE) or, if this is a false alarm, explain it in the pull request.")
        return 1
    print("repo hygiene: %d file(s) checked, nothing private found" % len(paths))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
