"""Write Anki-importable text files (TSV/CSV) with GUID, deck and note type columns.

Anki's text importer (2.1.55+) reads the ``#...`` header lines and uses the
GUID column to update notes it already has, so this path also keeps review
history. It needs only the standard library, which makes it the fallback when
genanki cannot be installed.

The importer looks the note type up by name, so the note types must already
exist in the user's collection (import one .apkg first) or the user picks
equivalent types in the import dialog.
"""

from __future__ import annotations

import csv
import io

from .apkg import BASIC_NAME, CLOZE_NAME, source_label
from .cardsfile import CardsFile
from .profile import Profile
from .textutil import render_field


def export_text(cards: CardsFile, out_path: str, sep: str = "\t", profile: Profile | None = None) -> int:
    profile = profile or Profile()
    buf = io.StringIO()
    sep_name = {"\t": "tab", ",": "comma", ";": "semicolon"}[sep]
    buf.write("#separator:%s\n#html:true\n#guid column:1\n#notetype column:2\n#deck column:3\n#tags column:7\n" % sep_name)
    writer = csv.writer(buf, delimiter=sep, quoting=csv.QUOTE_MINIMAL, lineterminator="\n")
    count = 0
    for n in cards.notes:
        tags = list(n.tags)
        if n.delete and profile.delete_tag not in tags:
            tags.append(profile.delete_tag)
        if n.type == "basic":
            row = [n.guid or "", BASIC_NAME, cards.deck_for(n), render_field(n.front), render_field(n.back)]
        else:
            row = [n.guid or "", CLOZE_NAME, cards.deck_for(n), render_field(n.text), render_field(n.extra)]
        row += [source_label(n.source), " ".join(tags)]
        writer.writerow(row)
        count += 1
    with open(out_path, "w", encoding="utf-8", newline="") as fh:
        fh.write(buf.getvalue())
    return count
