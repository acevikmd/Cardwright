"""Operations that need Anki's own Python library (``pip install anki``).

* ``simulate``: import a new package into a copy of the user's deck and prove
  that corrected cards are *updated* (not duplicated) and that no review
  history or interval changes.
* ``inspect``: turn an existing .apkg/.colpkg into cards.json, keeping GUIDs,
  so existing cards can be corrected without losing progress.

Everything happens in a temporary folder; the user's files are only read.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from contextlib import contextmanager

from .apkg import BASIC_ID, BASIC_NAME, CLOZE_ID, CLOZE_NAME


class AnkiMissing(RuntimeError):
    pass


def _anki():
    try:
        from anki.collection import (  # type: ignore
            Collection,  # type: ignore
            ImportAnkiPackageOptions,
            ImportAnkiPackageRequest,
        )
    except ImportError:
        raise AnkiMissing("this command needs Anki's library: pip install anki") from None
    return Collection, ImportAnkiPackageRequest, ImportAnkiPackageOptions


@contextmanager
def _collection_from(package: str | None):
    """Open a throwaway collection, optionally filled from a .apkg or .colpkg."""
    Collection, Req, Opts = _anki()
    work = tempfile.mkdtemp(prefix="cardwright-")
    col = None
    try:
        col_path = os.path.join(work, "collection.anki2")
        if package and package.lower().endswith(".colpkg"):
            from anki._backend import RustBackend  # type: ignore

            RustBackend().import_collection_package(
                col_path=col_path, backup_path=os.path.abspath(package),
                media_folder=os.path.join(work, "collection.media"), media_db=os.path.join(work, "collection.mdb"))
            col = Collection(col_path)
        else:
            col = Collection(col_path)
            if package:
                col.import_anki_package(Req(package_path=os.path.abspath(package),
                                            options=Opts(with_scheduling=True)))
        yield col
    finally:
        if col is not None:
            col.close()
        shutil.rmtree(work, ignore_errors=True)


def _snapshot(col):
    cards = {cid: (ivl, due, reps) for cid, ivl, due, reps in col.db.all("select id, ivl, due, reps from cards")}
    return cards, col.db.scalar("select count() from revlog"), col.note_count()


def simulate(new_package: str, base: str | None = None) -> dict:
    """Import ``new_package`` the way the user would and report what happens."""
    _, Req, Opts = _anki()
    from anki import import_export_pb2 as ie  # type: ignore

    with _collection_from(new_package) as pkg:
        incoming = {pkg.get_note(nid).guid: list(pkg.get_note(nid).values()) for nid in pkg.find_notes("")}

    with _collection_from(base) as col:
        cards_before, revlog_before, notes_before = _snapshot(col)
        result = col.import_anki_package(Req(
            package_path=os.path.abspath(new_package),
            options=Opts(with_scheduling=False,
                         update_notes=ie.IMPORT_ANKI_PACKAGE_UPDATE_CONDITION_IF_NEWER,
                         update_notetypes=ie.IMPORT_ANKI_PACKAGE_UPDATE_CONDITION_IF_NEWER)))
        log = result.log
        cards_after, revlog_after, notes_after = _snapshot(col)
        changed = [cid for cid, v in cards_before.items() if cid in cards_after and cards_after[cid] != v]
        current = {}
        for nid in col.find_notes(""):
            n = col.get_note(nid)
            current[n.guid] = list(n.values())
        # Same GUID, different content after import: Anki kept the deck's version,
        # because the deck's copy was not older than the package's.
        stale = sorted(g for g, fields in incoming.items() if g in current and current[g] != fields
                       and len(current[g]) == len(fields))
        empty = col.get_empty_cards()
        report = {
            "notes_before": notes_before,
            "notes_after": notes_after,
            "new": len(log.new),
            "updated": len(log.updated),
            "duplicate": len(log.duplicate),
            "conflicting": len(log.conflicting),
            "first_field_match": len(log.first_field_match),
            "revlog_before": revlog_before,
            "revlog_after": revlog_after,
            "scheduling_changed": len(changed),
            "not_updated": len(stale),
            "not_updated_guids": stale[:20],
            "empty_cards": sum(len(n.card_ids) for n in empty.notes),
            "decks": sorted(d.name for d in col.decks.all_names_and_ids()),
        }
    problems = []
    if report["conflicting"]:
        problems.append("%d notes conflict: same GUID but a different note type, so Anki skipped them"
                        % report["conflicting"])
    if report["revlog_after"] != report["revlog_before"]:
        problems.append("review history changed")
    if report["scheduling_changed"]:
        problems.append("%d existing cards changed interval or due date" % report["scheduling_changed"])
    if report["not_updated"]:
        problems.append("%d corrected notes were NOT applied: the deck's copy is the same age or newer "
                        "(edited in Anki after this package was built?). Rebuild the package from the "
                        "user's current deck (cw inspect) and try again" % report["not_updated"])
    if report["first_field_match"]:
        problems.append("%d notes matched an existing note only by their first field (check for duplicates)"
                        % report["first_field_match"])
    report["problems"] = problems
    report["ok"] = not problems
    return report


def inspect(package: str) -> dict:
    """Return a cards.json-shaped dict for the notes in an existing package.

    Notes of the Cardwright note types are converted fully. Other notes are
    listed under ``foreign`` (GUID, note type, first two fields) so they can
    still be used for duplicate checks.
    """
    from .textutil import strip_html

    notes, foreign, decks = [], [], {}
    with _collection_from(package) as col:
        for nid in col.find_notes(""):
            note = col.get_note(nid)
            model = note.note_type()
            cids = note.card_ids()
            deck = col.decks.name(col.get_card(cids[0]).did) if cids else ""
            decks[deck] = decks.get(deck, 0) + 1
            tags = [t for t in note.tags]
            if model["id"] == BASIC_ID or model["name"] == BASIC_NAME:
                notes.append({"guid": note.guid, "type": "basic", "front": _plain(note["Front"]),
                              "back": _plain(note["Back"]), "tags": tags, "deck": deck,
                              **({"source_label": note["Source"]} if note["Source"] else {})})
            elif model["id"] == CLOZE_ID or model["name"] == CLOZE_NAME:
                notes.append({"guid": note.guid, "type": "cloze", "text": _plain(note["Text"]),
                              "extra": _plain(note["Extra"]), "tags": tags, "deck": deck,
                              **({"source_label": note["Source"]} if note["Source"] else {})})
            else:
                vals = note.values()
                foreign.append({"guid": note.guid, "notetype": model["name"], "deck": deck,
                                "front": strip_html(vals[0]) if vals else "",
                                "back": strip_html(vals[1]) if len(vals) > 1 else "", "tags": tags})
    main_deck = max(decks, key=decks.get) if decks else "Default"
    for n in notes:
        if n["deck"] == main_deck:
            del n["deck"]
    return {"cardwright": 1, "deck": main_deck, "notes": notes, "foreign": foreign}


def _plain(html_text: str) -> str:
    """Convert stored HTML back to the plain-text-with-few-tags format of cards.json."""
    import html
    import re

    text = re.sub(r"<br\s*/?>", "\n", html_text, flags=re.IGNORECASE)
    text = re.sub(r"<(?!/?(?:b|i|u|em|strong|sub|sup|code|img)\b)[^>]+>", "", text, flags=re.IGNORECASE)
    return html.unescape(text)
