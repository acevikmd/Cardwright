"""Build an .apkg with fixed note types and stable GUIDs (needs ``genanki``).

The note type IDs, names and field names below must never change: Anki
recognises an updated card by its GUID *and* its note type. If either
changes, the import creates a new card and the review history stays behind.
"""

from __future__ import annotations

import hashlib
import os

from .cardsfile import CardsFile
from .profile import Profile
from .textutil import render_field

BASIC_ID = 1765400001
CLOZE_ID = 1765400002
BASIC_NAME = "Cardwright Basic"
CLOZE_NAME = "Cardwright Cloze"

CSS = """.card {
  font-family: -apple-system, "Segoe UI", Helvetica, Arial, sans-serif;
  font-size: 20px;
  line-height: 1.45;
  text-align: center;
  color: #1f2328;
  background: #ffffff;
}
.night_mode .card { color: #e6edf3; background: #1e1e1e; }
.cloze { font-weight: bold; color: #0b57d0; }
.night_mode .cloze { color: #8ab4f8; }
img { max-width: 100%; height: auto; }
"""

BASIC_FIELDS = ["Front", "Back", "Source"]
CLOZE_FIELDS = ["Text", "Extra", "Source"]
BASIC_TEMPLATE = {"name": "Card 1", "qfmt": "{{Front}}", "afmt": "{{FrontSide}}<hr id=answer>{{Back}}"}
CLOZE_TEMPLATE = {
    "name": "Cloze",
    "qfmt": "{{cloze:Text}}",
    "afmt": "{{cloze:Text}}{{#Extra}}<br><br>{{Extra}}{{/Extra}}",
}


class BuildError(RuntimeError):
    pass


def deck_id(name: str) -> int:
    """Deterministic deck ID, so the same deck name always maps to the same deck."""
    return int(hashlib.md5(name.encode("utf-8")).hexdigest()[:8], 16)


def source_label(source: dict | None) -> str:
    """Short provenance kept in a hidden field (not shown on the card)."""
    if not source or not source.get("file"):
        return ""
    page = source.get("page")
    return "%s%s" % (os.path.basename(str(source["file"])), " p.%s" % page if page is not None else "")


def _models(genanki):
    basic = genanki.Model(
        BASIC_ID, BASIC_NAME, fields=[{"name": f} for f in BASIC_FIELDS], templates=[BASIC_TEMPLATE], css=CSS
    )
    cloze = genanki.Model(
        CLOZE_ID, CLOZE_NAME, fields=[{"name": f} for f in CLOZE_FIELDS], templates=[CLOZE_TEMPLATE], css=CSS,
        model_type=genanki.Model.CLOZE,
    )
    return basic, cloze


def build(cards: CardsFile, out_path: str, profile: Profile | None = None) -> dict:
    try:
        import genanki  # type: ignore
    except ImportError:
        raise BuildError("building .apkg needs genanki: pip install genanki "
                         "(or use 'cw export' to write a TSV file, which needs nothing)") from None
    profile = profile or Profile()
    missing = [n.label for n in cards.notes if not n.guid]
    if missing:
        raise BuildError("notes without guid: %s (run: cw ids)" % ", ".join(missing[:5]))

    basic, cloze = _models(genanki)
    decks: dict[str, object] = {}
    media: list[str] = []
    stats = {"notes": 0, "deleted": 0, "decks": [], "media": 0}
    for n in cards.notes:
        name = cards.deck_for(n)
        if name not in decks:
            decks[name] = genanki.Deck(deck_id(name), name)
        tags = list(n.tags)
        if n.delete:
            stats["deleted"] += 1
            if profile.delete_tag not in tags:
                tags.append(profile.delete_tag)
        if n.type == "basic":
            fields = [render_field(n.front), render_field(n.back), source_label(n.source)]
            model = basic
        else:
            fields = [render_field(n.text), render_field(n.extra), source_label(n.source)]
            model = cloze
        decks[name].add_note(genanki.Note(model=model, fields=fields, guid=n.guid, tags=tags))
        stats["notes"] += 1
        for m in n.media:
            path = os.path.join(cards.base_dir, m)
            if not os.path.isfile(path):
                raise BuildError("media file not found: %s" % path)
            if path not in media:
                media.append(path)

    package = genanki.Package(list(decks.values()))
    package.media_files = media
    package.write_to_file(out_path)
    stats["decks"] = sorted(decks)
    stats["media"] = len(media)
    return stats
