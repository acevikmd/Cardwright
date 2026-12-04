"""Read, validate and write ``cards.json``: the single source of truth for a deck.

Format (see references/cards-format.md for the full description)::

    {
      "cardwright": 1,
      "deck": "Medicine::Physiology::Lecture 03 - Cell Junctions",
      "notes": [
        {"guid": "...", "type": "basic", "front": "...", "back": "...",
         "tags": ["past-exam"],
         "source": {"file": "lecture03.pdf", "page": 4, "quote": "..."}},
        {"guid": "...", "type": "cloze", "text": "... {{c1::...}} ...", "extra": ""}
      ]
    }
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass, field
from typing import Any

FORMAT_VERSION = 1
NOTE_TYPES = ("basic", "cloze")
_GUID_ALPHABET = (
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!#$%&()*+,-./:;<=>?@[]^_`{|}~"
)


class CardsFileError(ValueError):
    """Raised when cards.json cannot be used at all."""


@dataclass
class Note:
    index: int
    type: str
    guid: str | None = None
    front: str = ""
    back: str = ""
    text: str = ""
    extra: str = ""
    tags: list[str] = field(default_factory=list)
    deck: str | None = None
    source: dict[str, Any] | None = None
    media: list[str] = field(default_factory=list)
    delete: bool = False
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def label(self) -> str:
        return "note %d%s" % (self.index + 1, " (%s)" % self.guid if self.guid else "")

    @property
    def question(self) -> str:
        """What the learner sees before answering (front, or cloze text)."""
        return self.front if self.type == "basic" else self.text

    def answers(self) -> list[str]:
        from .textutil import cloze_parts

        if self.type == "basic":
            return [self.back]
        return [a for _, a in cloze_parts(self.text)]


@dataclass
class CardsFile:
    path: str
    deck: str
    notes: list[Note]
    data: dict[str, Any]

    @property
    def base_dir(self) -> str:
        return os.path.dirname(os.path.abspath(self.path))

    def deck_for(self, note: Note) -> str:
        return note.deck or self.deck


def new_guid() -> str:
    """A random Anki-style GUID (10 characters from Anki's base91 alphabet).

    GUIDs are random on purpose: deriving them from the content would change
    the GUID whenever a card is corrected, and Anki would then treat the
    corrected card as a new card and lose its review history.
    """
    n = uuid.uuid4().int & ((1 << 64) - 1)
    chars = []
    while n:
        n, r = divmod(n, len(_GUID_ALPHABET))
        chars.append(_GUID_ALPHABET[r])
    return "".join(reversed(chars)) or _GUID_ALPHABET[0]


def _as_str(value: Any, where: str, key: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise CardsFileError("%s: '%s' must be a string" % (where, key))
    return value


def load(path: str) -> CardsFile:
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        raise CardsFileError("file not found: %s" % path) from None
    except json.JSONDecodeError as exc:
        raise CardsFileError("%s is not valid JSON: %s" % (path, exc)) from None

    if not isinstance(data, dict):
        raise CardsFileError("top level of cards.json must be an object")
    version = data.get("cardwright", FORMAT_VERSION)
    if version != FORMAT_VERSION:
        raise CardsFileError("unsupported cards.json version %r (expected %d)" % (version, FORMAT_VERSION))
    deck = data.get("deck")
    if not isinstance(deck, str) or not deck.strip():
        raise CardsFileError("cards.json needs a non-empty 'deck' name")
    raw_notes = data.get("notes")
    if not isinstance(raw_notes, list):
        raise CardsFileError("cards.json needs a 'notes' list")

    notes = []
    for i, raw in enumerate(raw_notes):
        where = "note %d" % (i + 1)
        if not isinstance(raw, dict):
            raise CardsFileError("%s must be an object" % where)
        ntype = raw.get("type", "basic")
        if ntype not in NOTE_TYPES:
            raise CardsFileError("%s: type must be one of %s" % (where, ", ".join(NOTE_TYPES)))
        tags = raw.get("tags") or []
        if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
            raise CardsFileError("%s: 'tags' must be a list of strings" % where)
        source = raw.get("source")
        if source is not None and not isinstance(source, dict):
            raise CardsFileError("%s: 'source' must be an object" % where)
        media = raw.get("media") or []
        if not isinstance(media, list):
            raise CardsFileError("%s: 'media' must be a list of file names" % where)
        guid = raw.get("guid")
        if guid is not None and (not isinstance(guid, str) or not guid.strip()):
            raise CardsFileError("%s: 'guid' must be a non-empty string" % where)
        deck_override = raw.get("deck")
        if deck_override is not None and not isinstance(deck_override, str):
            raise CardsFileError("%s: 'deck' must be a string" % where)
        notes.append(
            Note(
                index=i,
                type=ntype,
                guid=guid,
                front=_as_str(raw.get("front"), where, "front"),
                back=_as_str(raw.get("back"), where, "back"),
                text=_as_str(raw.get("text"), where, "text"),
                extra=_as_str(raw.get("extra"), where, "extra"),
                tags=list(tags),
                deck=deck_override,
                source=source,
                media=list(media),
                delete=bool(raw.get("delete", False)),
                raw=raw,
            )
        )
    return CardsFile(path=path, deck=deck.strip(), notes=notes, data=data)


def assign_guids(path: str) -> int:
    """Give every note without a GUID a new random one; returns how many were added.

    Existing GUIDs are never touched. The file is rewritten in place, keeping
    the order and all other fields.
    """
    cards = load(path)
    seen = {n.guid for n in cards.notes if n.guid}
    added = 0
    for raw in cards.data["notes"]:
        if not raw.get("guid"):
            g = new_guid()
            while g in seen:
                g = new_guid()
            seen.add(g)
            # Put the guid first so the file stays readable.
            items = list(raw.items())
            raw.clear()
            raw["guid"] = g
            raw.update(items)
            added += 1
    if added:
        save(path, cards.data)
    return added


def save(path: str, data: dict[str, Any]) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(tmp, path)
