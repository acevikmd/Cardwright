"""User profile: settings in TOML front matter plus free-text rules.

A profile is a Markdown file (``cardwright.profile.md``) that starts with a
TOML block between ``+++`` lines. The tools read the TOML settings; Claude
reads the whole file, including the prose rules below the block.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field

try:  # Python 3.11+
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.10
    tomllib = None

PROFILE_NAME = "cardwright.profile.md"


@dataclass
class Profile:
    language: str = "en"
    priority_tag: str = "past-exam"
    delete_tag: str = "cw-delete"
    allowed_tags: list[str] = field(default_factory=list)
    restrict_tags: bool = False
    max_answer_chars: int = 160
    max_list_items: int = 4
    max_cloze_numbers: int = 3
    require_sources: bool = False
    path: str | None = None

    def tag_whitelist(self) -> set[str]:
        # Anki's own tags are always allowed so they survive updates.
        return set(self.allowed_tags) | {self.priority_tag, self.delete_tag, "leech", "marked"}


def _front_matter(text: str) -> str | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "+++":
        return None
    for i in range(1, len(lines)):
        if lines[i].strip() == "+++":
            return "\n".join(lines[1:i])
    return None


def _simple_toml(block: str) -> dict:
    """Minimal reader for the flat settings a profile uses (Python 3.10 has no tomllib).

    Supports ``key = value`` with strings, integers, true/false and lists of strings,
    plus ``#`` comments.
    """
    out = {}
    for line in block.splitlines():
        line = re.sub(r"\s+#.*$", "", line).strip() if not line.strip().startswith("#") else ""
        if not line or "=" not in line:
            continue
        key, value = (part.strip() for part in line.split("=", 1))
        if value in ("true", "false"):
            out[key] = value == "true"
        elif re.fullmatch(r"-?\d+", value):
            out[key] = int(value)
        else:
            try:
                out[key] = json.loads(value)
            except json.JSONDecodeError:
                raise ValueError("cannot read profile setting %s = %s" % (key, value)) from None
    return out


def load_profile(path: str | None = None, search_from: str | None = None) -> Profile:
    """Load a profile from ``path``, or look for cardwright.profile.md nearby.

    Search order when no path is given: the directory of ``search_from``,
    then the current directory. No profile means defaults.
    """
    if path is None:
        candidates = []
        if search_from:
            candidates.append(os.path.join(os.path.dirname(os.path.abspath(search_from)), PROFILE_NAME))
        candidates.append(os.path.join(os.getcwd(), PROFILE_NAME))
        path = next((c for c in candidates if os.path.isfile(c)), None)
        if path is None:
            return Profile()

    with open(path, encoding="utf-8") as fh:
        block = _front_matter(fh.read())
    profile = Profile(path=path)
    if not block:
        return profile
    settings = tomllib.loads(block) if tomllib is not None else _simple_toml(block)
    for key, value in settings.items():
        if hasattr(profile, key) and key != "path":
            expected = type(getattr(profile, key))
            if expected is int and isinstance(value, bool):
                raise ValueError("profile setting %s must be a number" % key)
            if not isinstance(value, expected):
                raise ValueError("profile setting %s must be %s" % (key, expected.__name__))
            setattr(profile, key, value)
    return profile
