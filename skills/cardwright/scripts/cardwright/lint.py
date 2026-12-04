"""Mechanical card-quality checks.

These checks catch what can be caught by code: overloaded cards, answers that
leak into other cards, broken cloze syntax, unknown tags, GUID problems. They
do not judge whether a card is worth having; that is the reviewer's job.

Each finding has a code, a severity (``error`` stops packaging, ``warning``
needs a look) and a message. Codes are documented in references/checks.md.
"""

from __future__ import annotations

import os
import re
from collections import Counter
from dataclasses import dataclass

from .cardsfile import CardsFile, Note
from .profile import Profile
from .textutil import CLOZE_RE, IMG_SRC_RE, cloze_blanked, cloze_parts, normalize, strip_html

ERROR = "error"
WARNING = "warning"

_LIST_SPLIT_RE = re.compile(r"\s*(?:,|;|\n|<br\s*/?>|•|\s-\s)\s*", re.IGNORECASE)
_PAREN_RE = re.compile(r"\(([^()]*)\)")
_ENTITY_RE = re.compile(r"&(?:[a-zA-Z]+|#\d+);")
_RAW_TAG_RE = re.compile(r"<\s*([a-zA-Z]+)")


@dataclass
class Finding:
    code: str
    severity: str
    note: str
    message: str

    def as_dict(self) -> dict:
        return {"code": self.code, "severity": self.severity, "note": self.note, "message": self.message}

    def __str__(self) -> str:
        return "%s %s [%s] %s" % (self.severity.upper(), self.code, self.note, self.message)


def _list_items(text: str) -> int:
    plain = strip_html(text.replace("<br>", "\n"))
    items = [p for p in _LIST_SPLIT_RE.split(plain) if p.strip()]
    return len(items)


def _contains_term(haystack: str, term: str) -> bool:
    """Whole-word, normalised containment."""
    t = normalize(term)
    if len(t) < 4:
        return False
    return re.search(r"(?<!\w)%s(?!\w)" % re.escape(t), normalize(haystack)) is not None


def lint(cards: CardsFile, profile: Profile | None = None) -> list[Finding]:
    profile = profile or Profile()
    out: list[Finding] = []

    def add(code, sev, note: Note | None, msg):
        out.append(Finding(code, sev, note.label if note else "file", msg))

    deck_names = {cards.deck} | {n.deck for n in cards.notes if n.deck}
    for name in deck_names:
        parts = name.split("::")
        if any(not p.strip() for p in parts) or name != name.strip():
            add("E010", ERROR, None, "deck name %r has an empty part or stray spaces" % name)

    guids = Counter(n.guid for n in cards.notes if n.guid)
    for g, count in guids.items():
        if count > 1:
            add("E011", ERROR, None, "GUID %r is used by %d notes" % (g, count))

    whitelist = profile.tag_whitelist()
    for note in cards.notes:
        if not note.guid:
            add("E001", ERROR, note, "missing guid (run: cw ids cards.json)")
        for tag in note.tags:
            if " " in tag or not tag:
                add("E012", ERROR, note, "tag %r is empty or contains a space" % tag)
            elif profile.restrict_tags and tag not in whitelist:
                add("W030", WARNING, note, "tag %r is not in the profile's allowed_tags" % tag)

        fields = [note.front, note.back] if note.type == "basic" else [note.text, note.extra]
        for value in fields:
            if _ENTITY_RE.search(value):
                add("W031", WARNING, note, "write plain characters, not HTML entities (%s); the builder escapes them"
                    % _ENTITY_RE.search(value).group(0))
            for tag in _RAW_TAG_RE.findall(value):
                if tag.lower() not in ("b", "i", "u", "em", "strong", "sub", "sup", "br", "code", "img"):
                    add("W032", WARNING, note, "HTML tag <%s> will be shown as text" % tag)

        for src in IMG_SRC_RE.findall(" ".join(fields)):
            if src not in note.media:
                add("E013", ERROR, note, "image %r is used but not listed in 'media'" % src)
        for m in note.media:
            if not os.path.isfile(os.path.join(cards.base_dir, m)):
                add("E014", ERROR, note, "media file not found: %s" % m)

        if note.delete:
            continue

        if note.type == "basic":
            if not note.front.strip() or not note.back.strip():
                add("E002", ERROR, note, "front and back must both be filled")
                continue
            if CLOZE_RE.search(note.front + note.back):
                add("E003", ERROR, note, "basic note contains cloze syntax; use type 'cloze'")
            if strip_html(note.front).count("?") > 1:
                add("W001", WARNING, note, "front asks more than one question (split it, or keep only the part an exam would ask)")
            back_plain = strip_html(note.back)
            if len(back_plain) > profile.max_answer_chars:
                add("W002", WARNING, note, "answer is %d characters (limit %d); a card should be answerable in seconds"
                    % (len(back_plain), profile.max_answer_chars))
            if _list_items(note.back) > profile.max_list_items:
                add("W003", WARNING, note, "answer looks like a list of more than %d items; split it or keep the distinguishing items"
                    % profile.max_list_items)
            if _contains_term(note.front, note.back):
                add("W004", WARNING, note, "the answer appears in the question")
        else:
            parts = cloze_parts(note.text)
            if not parts:
                add("E004", ERROR, note, "cloze note has no {{c1::...}} deletion")
                continue
            numbers = sorted({n for n, _ in parts})
            if numbers != list(range(1, len(numbers) + 1)):
                add("W010", WARNING, note, "cloze numbers are not consecutive from c1: %s" % numbers)
            if len(numbers) > profile.max_cloze_numbers:
                add("W011", WARNING, note, "%d separate cloze cards from one note; independent facts belong in separate notes"
                    % len(numbers))
            for num, answer in parts:
                if not answer.strip():
                    add("E005", ERROR, note, "cloze c%d is empty" % num)
                if "}}" in answer or "{{" in answer:
                    add("E006", ERROR, note, "cloze c%d contains braces" % num)
            blanked = cloze_blanked(note.text)
            for _num, answer in parts:
                if _contains_term(blanked, answer):
                    add("W004", WARNING, note, "cloze answer %r is visible elsewhere in the text" % answer)
            if note.text.count("{{") != note.text.count("}}"):
                add("E007", ERROR, note, "unbalanced {{ }} in cloze text")

        if profile.require_sources:
            src = note.source or {}
            if not src.get("file") or not src.get("quote"):
                add("W020", WARNING, note, "no source file/quote; the card cannot be traced back to the material")

    _leaks(cards, add)
    return out


def _leaks(cards: CardsFile, add) -> None:
    """A card must not reveal another card's answer (most common real-world error)."""
    live = [n for n in cards.notes if not n.delete]
    answers = []
    for n in live:
        for a in n.answers():
            plain = strip_html(a).strip()
            # Only short, specific answers are meaningful to search for.
            if 4 <= len(plain) <= 60:
                answers.append((n, plain))
    for other in live:
        visible = other.front if other.type == "basic" else cloze_blanked(other.text)
        parens = " ".join(_PAREN_RE.findall(strip_html(other.back if other.type == "basic" else other.extra)))
        for owner, ans in answers:
            if owner is other:
                continue
            if _contains_term(visible, ans):
                add("W005", WARNING, other, "question shows the answer of %s (%r)" % (owner.label, ans))
            elif parens and _contains_term(parens, ans):
                add("W006", WARNING, other, "a parenthesis gives away the answer of %s (%r)" % (owner.label, ans))
