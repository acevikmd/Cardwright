"""Find cards that ask the same thing, inside one file or across a whole collection.

Compares the normalised question text with difflib. This finds near-identical
wording, not paraphrases; the reviewer still has to catch those.
"""

from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher

from .textutil import cloze_blanked, normalize, strip_html


@dataclass
class Entry:
    origin: str  # file name
    label: str
    question: str  # what is asked
    answer: str
    guid: str | None = None


@dataclass
class Pair:
    a: Entry
    b: Entry
    score: float
    reason: str

    def as_dict(self) -> dict:
        return {
            "score": round(self.score, 3),
            "reason": self.reason,
            "a": {"origin": self.a.origin, "note": self.a.label, "question": self.a.question},
            "b": {"origin": self.b.origin, "note": self.b.label, "question": self.b.question},
        }

    def __str__(self) -> str:
        return "%.0f%% %s\n  %s: %s\n  %s: %s" % (
            self.score * 100, self.reason, self.a.origin, self.a.question[:90],
            self.b.origin, self.b.question[:90])


def entries_from_cards(cards, origin: str) -> list[Entry]:
    out = []
    for n in cards.notes:
        if n.delete:
            continue
        if n.type == "basic":
            q, a = n.front, n.back
        else:
            q, a = n.text, " / ".join(n.answers())
        out.append(Entry(origin, n.label, strip_html(q), strip_html(a), n.guid))
    return out


def find(new: list[Entry], existing: list[Entry] | None = None, threshold: float = 0.85) -> list[Pair]:
    """Pairs within ``new``, plus pairs between ``new`` and ``existing``."""
    existing = existing or []
    pairs = []
    norm = {id(e): normalize(e.question) for e in new + existing}
    blank = {id(e): normalize(cloze_blanked(e.question)) for e in new + existing}

    def compare(a: Entry, b: Entry):
        if a.guid and a.guid == b.guid:
            return
        qa, qb = norm[id(a)], norm[id(b)]
        if not qa or not qb:
            return
        score = SequenceMatcher(None, qa, qb).ratio()
        reason = "similar question"
        if score < threshold:
            # Cloze notes on the same sentence look different only in their blanks.
            ba, bb = blank[id(a)], blank[id(b)]
            if ba and bb and len(ba) > 20:
                s2 = SequenceMatcher(None, ba, bb).ratio()
                if s2 >= threshold:
                    score, reason = s2, "same sentence with different blanks"
        if score >= threshold:
            if normalize(a.answer) == normalize(b.answer):
                reason += ", same answer"
            pairs.append(Pair(a, b, score, reason))

    for i, a in enumerate(new):
        for b in new[i + 1:]:
            compare(a, b)
        for b in existing:
            compare(a, b)
    pairs.sort(key=lambda p: -p.score)
    return pairs
